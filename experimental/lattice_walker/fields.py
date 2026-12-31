"""2D scalar and vector field extractors over dual faces and lattice vertices.

Every public function returns arrays oriented for immediate image display:
axis 0 runs top-to-bottom (``+b`` pointing up) and axis 1 runs left-to-right
(``+a`` pointing right).

For Eisenstein lattices (``slots_per_row == 2``), face-based functions return a
pair ``(up_triangles, down_triangles)`` or a combined ``(H-1, W-1, 2)`` array
ready for :func:`lattice_walker.render.rasterize_eisenstein_triangles`.
"""

from __future__ import annotations

import numpy as np
from numba import njit

from .metrics import (
    OrbitMetricSpec,
    ReducerSpec,
    _reduce_masked,
    resolve_orbit_metric,
)
from .solver import LatticeField


def _flip_y(arr: np.ndarray) -> np.ndarray:
    """Convert internal ``iy = b - b_min`` orientation to image top-down orientation."""
    return np.ascontiguousarray(arr[::-1])


def _resolve_cycle_mask(field: LatticeField, cycle_filter: OrbitMetricSpec | np.ndarray | None) -> np.ndarray:
    mask = field.stats.is_cycle.copy()
    if cycle_filter is None:
        return mask
    if isinstance(cycle_filter, np.ndarray):
        arr = np.asarray(cycle_filter, dtype=np.bool_)
        expected = (field.n_orbits,)
        if arr.shape != expected:
            raise ValueError(f"cycle_filter must have shape {expected}, got {arr.shape}")
        return mask & arr
    return mask & (resolve_orbit_metric(cycle_filter, field) != 0.0)


# ---------------------------------------------------------------------------
# Numba kernels for exact dual-face winding, enclosure, and mosaic
# ---------------------------------------------------------------------------


@njit
def _signed_winding_kernel(
    scan_offsets: np.ndarray,
    scan_sx: np.ndarray,
    scan_slot: np.ndarray,
    scan_sign: np.ndarray,
    active: np.ndarray,
    weights: np.ndarray,
    sq_w: int,
    n_slots_pad: int,
    slot_y0: int,
    slot_y1: int,
) -> np.ndarray:
    """Exact O(W * H_pad) signed weighted winding via single scanline prefix sum."""
    diff = np.zeros((n_slots_pad, sq_w), dtype=np.float64)
    n_orbits = len(active)
    for oid in range(n_orbits):
        if not active[oid]:
            continue
        w = weights[oid]
        if w == 0.0 or not np.isfinite(w):
            continue
        start = scan_offsets[oid]
        end = scan_offsets[oid + 1]
        for k in range(start, end):
            diff[scan_slot[k], scan_sx[k]] += w * float(scan_sign[k])

    # Vertical prefix sum per column.
    for x in range(sq_w):
        acc = 0.0
        for s in range(n_slots_pad):
            acc += diff[s, x]
            diff[s, x] = acc

    return np.ascontiguousarray(diff[slot_y0:slot_y1, :])


@njit
def _enclosure_kernel(
    scan_offsets: np.ndarray,
    scan_sx: np.ndarray,
    scan_slot: np.ndarray,
    scan_sign: np.ndarray,
    scan_xmin: np.ndarray,
    scan_xmax: np.ndarray,
    scan_slot_min: np.ndarray,
    scan_slot_max: np.ndarray,
    active: np.ndarray,
    weights: np.ndarray,
    sq_w: int,
    n_slots_pad: int,
    slot_y0: int,
    slot_y1: int,
    mode_code: int,  # 0=sum_abs, 1=count, 2=sum_weighted_nonzero
) -> np.ndarray:
    """Exact per-cycle bounding-box scanline for unsigned enclosure / nesting depth."""
    out_h = slot_y1 - slot_y0
    out = np.zeros((out_h, sq_w), dtype=np.float64)
    # Sparse column-local accumulation buffer.
    col_buf = np.zeros((n_slots_pad, sq_w), dtype=np.int32)
    touched_cols = np.empty(sq_w, dtype=np.int32)
    col_stamp = np.full(sq_w, -1, dtype=np.int32)

    n_orbits = len(active)
    for oid in range(n_orbits):
        if not active[oid]:
            continue
        start = scan_offsets[oid]
        end = scan_offsets[oid + 1]
        if start >= end:
            continue
        w = weights[oid]
        if mode_code != 1 and (w == 0.0 or not np.isfinite(w)):
            continue
        smin = scan_slot_min[oid]
        smax = scan_slot_max[oid]
        if smax < slot_y0 or smin >= slot_y1:
            continue

        n_touched = 0
        for k in range(start, end):
            x = scan_sx[k]
            s = scan_slot[k]
            col_buf[s, x] += int(scan_sign[k])
            if col_stamp[x] != oid:
                col_stamp[x] = oid
                touched_cols[n_touched] = x
                n_touched += 1

        s_stop = min(smax + 1, slot_y1)
        for ci in range(n_touched):
            x = touched_cols[ci]
            acc = 0
            for s in range(smin, s_stop):
                d = col_buf[s, x]
                if d != 0:
                    acc += d
                    col_buf[s, x] = 0
                if s >= slot_y0 and acc != 0:
                    oy = s - slot_y0
                    if mode_code == 0:
                        out[oy, x] += w * float(abs(acc))
                    elif mode_code == 1:
                        out[oy, x] += 1.0
                    else:
                        out[oy, x] += w
            # Clear any remaining diff entries above s_stop.
            for s in range(s_stop, smax + 1):
                if col_buf[s, x] != 0:
                    col_buf[s, x] = 0

    return out


@njit
def _mosaic_select_kernel(
    scan_offsets: np.ndarray,
    scan_sx: np.ndarray,
    scan_slot: np.ndarray,
    scan_sign: np.ndarray,
    scan_slot_min: np.ndarray,
    scan_slot_max: np.ndarray,
    active: np.ndarray,
    scores: np.ndarray,
    sq_w: int,
    n_slots_pad: int,
    slot_y0: int,
    slot_y1: int,
    pick_max: bool,
) -> tuple[np.ndarray, np.ndarray]:
    """Select the enclosing cycle minimizing or maximizing ``scores[oid]`` at each dual cell.

    Returns ``(best_oid, best_winding)`` with ``-1`` where no active cycle encloses the cell.
    """
    out_h = slot_y1 - slot_y0
    best_oid = np.full((out_h, sq_w), -1, dtype=np.int32)
    best_w = np.zeros((out_h, sq_w), dtype=np.int32)
    best_score = np.full((out_h, sq_w), -np.inf if pick_max else np.inf, dtype=np.float64)

    col_buf = np.zeros((n_slots_pad, sq_w), dtype=np.int32)
    touched_cols = np.empty(sq_w, dtype=np.int32)
    col_stamp = np.full(sq_w, -1, dtype=np.int32)

    n_orbits = len(active)
    for oid in range(n_orbits):
        if not active[oid]:
            continue
        start = scan_offsets[oid]
        end = scan_offsets[oid + 1]
        if start >= end:
            continue
        sc = scores[oid]
        if not np.isfinite(sc):
            continue
        smin = scan_slot_min[oid]
        smax = scan_slot_max[oid]
        if smax < slot_y0 or smin >= slot_y1:
            continue

        n_touched = 0
        for k in range(start, end):
            x = scan_sx[k]
            s = scan_slot[k]
            col_buf[s, x] += int(scan_sign[k])
            if col_stamp[x] != oid:
                col_stamp[x] = oid
                touched_cols[n_touched] = x
                n_touched += 1

        s_stop = min(smax + 1, slot_y1)
        for ci in range(n_touched):
            x = touched_cols[ci]
            acc = 0
            for s in range(smin, s_stop):
                d = col_buf[s, x]
                if d != 0:
                    acc += d
                    col_buf[s, x] = 0
                if s >= slot_y0 and acc != 0:
                    oy = s - slot_y0
                    better = (sc > best_score[oy, x]) if pick_max else (sc < best_score[oy, x])
                    if better:
                        best_score[oy, x] = sc
                        best_oid[oy, x] = oid
                        best_w[oy, x] = acc
            for s in range(s_stop, smax + 1):
                if col_buf[s, x] != 0:
                    col_buf[s, x] = 0

    return best_oid, best_w


def _unpack_dual_slots(raw: np.ndarray, field: LatticeField) -> np.ndarray | tuple[np.ndarray, np.ndarray]:
    """Unpack ``(slots_per_row * (H-1), W-1)`` into image-oriented square or ``(up, down)`` arrays."""
    if field.slots_per_row == 1:
        return _flip_y(raw)
    up = _flip_y(raw[0::2])
    down = _flip_y(raw[1::2])
    return up, down


# ---------------------------------------------------------------------------
# 1. Dual-Square (Gaussian) & Dual-Triangle (Eisenstein) Fields
# ---------------------------------------------------------------------------


def winding_field(
    field: LatticeField,
    weight: OrbitMetricSpec = "ones",
    *,
    cycle_filter: OrbitMetricSpec | np.ndarray | None = None,
) -> np.ndarray | tuple[np.ndarray, np.ndarray]:
    """Exact signed weighted winding number field ``sum_C alpha_C * w_C(q)``.

    For Gaussian lattices returns ``float64[H-1, W-1]`` (unit square centers).
    For Eisenstein lattices returns ``(up_triangles, down_triangles)`` each of shape ``(H-1, W-1)``.
    """
    active = _resolve_cycle_mask(field, cycle_filter)
    weights = resolve_orbit_metric(weight, field)
    sq_h, sq_w = field.square_shape
    spr = field.slots_per_row
    raw = _signed_winding_kernel(
        field.scan_offsets,
        field.scan_sx,
        field.scan_slot,
        field.scan_sign,
        active,
        weights,
        sq_w,
        spr * field.pad_h,
        spr * field.pad_bottom,
        spr * (field.pad_bottom + sq_h),
    )
    return _unpack_dual_slots(raw, field)


def enclosure_field(
    field: LatticeField,
    weight: OrbitMetricSpec = "ones",
    *,
    mode: str = "sum_abs",
    mod_k: int = 2,
    cycle_filter: OrbitMetricSpec | np.ndarray | None = None,
) -> np.ndarray | tuple[np.ndarray, np.ndarray]:
    """Enclosure depth, weighted unsigned winding, or XOR/modulo parity per dual cell.

    Parameters
    ----------
    mode:
        - ``"sum_abs"``: ``sum_C weight[C] * |w_C(q)|`` (weighted nesting depth)
        - ``"count"``: count of distinct cycles enclosing ``q`` (``sum_C 1[w_C(q) != 0]``)
        - ``"weighted_count"``: ``sum_C weight[C] * 1[w_C(q) != 0]``
        - ``"xor"``: ``(sum_C w_C(q)) mod 2`` (fast O(WH) signed parity)
        - ``"mod"``: ``(sum_C w_C(q)) mod mod_k``
        - ``"abs_mod"``: ``(sum_C |w_C(q)|) mod mod_k``
    """
    if mode in ("xor", "mod"):
        k = 2 if mode == "xor" else max(int(mod_k), 2)
        w = winding_field(field, weight="ones", cycle_filter=cycle_filter)
        if isinstance(w, tuple):
            return np.mod(np.round(w[0]), k), np.mod(np.round(w[1]), k)
        return np.mod(np.round(w), k)

    mode_map = {"sum_abs": 0, "count": 1, "weighted_count": 2, "abs_mod": 0}
    if mode not in mode_map:
        raise ValueError(f"Unknown enclosure mode {mode!r}")

    active = _resolve_cycle_mask(field, cycle_filter)
    weights = resolve_orbit_metric("ones" if mode in ("count", "abs_mod") else weight, field)
    sq_h, sq_w = field.square_shape
    spr = field.slots_per_row
    raw = _enclosure_kernel(
        field.scan_offsets,
        field.scan_sx,
        field.scan_slot,
        field.scan_sign,
        field.scan_xmin,
        field.scan_xmax,
        field.scan_slot_min,
        field.scan_slot_max,
        active,
        weights,
        sq_w,
        spr * field.pad_h,
        spr * field.pad_bottom,
        spr * (field.pad_bottom + sq_h),
        mode_map[mode],
    )
    if mode == "abs_mod":
        raw = np.mod(np.round(raw), max(int(mod_k), 2))
    return _unpack_dual_slots(raw, field)


def enclosing_owner_ids(
    field: LatticeField,
    *,
    select: OrbitMetricSpec = "period",
    select_mode: str = "min",
    cycle_filter: OrbitMetricSpec | np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray] | tuple[tuple[np.ndarray, np.ndarray], tuple[np.ndarray, np.ndarray]]:
    """Return ``(owner_orbit_id, owner_winding)`` of the selected enclosing cycle per dual cell.

    ``select_mode="min"`` with ``select="period"`` or ``"area"`` gives the innermost
    enclosing cycle; ``select_mode="max"`` gives the outermost enclosing cycle.
    """
    if select_mode not in ("min", "max"):
        raise ValueError(f"select_mode must be 'min' or 'max', got {select_mode!r}")
    active = _resolve_cycle_mask(field, cycle_filter)
    scores = resolve_orbit_metric(select, field)
    sq_h, sq_w = field.square_shape
    spr = field.slots_per_row
    raw_oid, raw_w = _mosaic_select_kernel(
        field.scan_offsets,
        field.scan_sx,
        field.scan_slot,
        field.scan_sign,
        field.scan_slot_min,
        field.scan_slot_max,
        active,
        scores,
        sq_w,
        spr * field.pad_h,
        spr * field.pad_bottom,
        spr * (field.pad_bottom + sq_h),
        select_mode == "max",
    )
    return _unpack_dual_slots(raw_oid, field), _unpack_dual_slots(raw_w, field)


def mosaic_field(
    field: LatticeField,
    *,
    select: OrbitMetricSpec = "period",
    select_mode: str = "min",
    value: OrbitMetricSpec = "log_period",
    background: float = np.nan,
    signed_by_winding: bool = False,
    cycle_filter: OrbitMetricSpec | np.ndarray | None = None,
) -> np.ndarray | tuple[np.ndarray, np.ndarray]:
    """Stained-glass mosaic: assign each dual cell to one enclosing cycle and read ``value``."""
    owners, windings = enclosing_owner_ids(field, select=select, select_mode=select_mode, cycle_filter=cycle_filter)
    vals = resolve_orbit_metric(value, field)

    def _map(oid: np.ndarray, w: np.ndarray) -> np.ndarray:
        out = np.full(oid.shape, background, dtype=np.float64)
        valid = oid >= 0
        mapped = vals[np.where(valid, oid, 0)]
        if signed_by_winding:
            mapped = mapped * np.sign(w)
        out[valid] = mapped[valid]
        return out

    if isinstance(owners, tuple):
        assert isinstance(windings, tuple)
        return _map(owners[0], windings[0]), _map(owners[1], windings[1])
    assert isinstance(windings, np.ndarray)
    return _map(owners, windings)


def _square_boundary_orbit_ids(field: LatticeField) -> tuple[np.ndarray, np.ndarray]:
    """For Gaussian lattices, gather the 8 directed boundary edges per unit square.

    Returns ``(ccw_oids, cw_oids)`` each of shape ``(H-1, W-1, 4)`` in internal
    ``iy = b - b_min`` orientation:
        CCW order: bottom-East, right-North, top-West, left-South
        CW order:  bottom-West, left-North, top-East, right-South
    """
    if field.lattice != "gaussian":
        raise ValueError("Square perimeter helpers require a Gaussian lattice field")
    oid = field.orbit_id
    ccw = np.stack(
        [
            oid[:-1, :-1, 0],  # bottom East
            oid[:-1, 1:, 1],  # right North
            oid[1:, 1:, 2],  # top West
            oid[1:, :-1, 3],  # left South
        ],
        axis=-1,
    )
    cw = np.stack(
        [
            oid[:-1, 1:, 2],  # bottom West
            oid[:-1, :-1, 1],  # left North
            oid[1:, :-1, 0],  # top East
            oid[1:, 1:, 3],  # right South
        ],
        axis=-1,
    )
    return ccw, cw


def square_perimeter_field(
    field: LatticeField,
    metric: OrbitMetricSpec = "log_period",
    *,
    reduce: ReducerSpec = "mean",
    edge_set: str = "all",
    cycles_only: bool = True,
) -> np.ndarray:
    """Aggregate an orbit metric over the directed edges bordering each Gaussian unit square.

    Parameters
    ----------
    edge_set:
        - ``"all"``: all 8 directed boundary edges
        - ``"ccw"``: 4 counter-clockwise edges around the square
        - ``"cw"``: 4 clockwise edges around the square
        - ``"universe_a"``: the 4 boundary edges belonging to Gaussian Universe A
        - ``"universe_b"``: the 4 boundary edges belonging to Gaussian Universe B
    """
    ccw, cw = _square_boundary_orbit_ids(field)
    if edge_set == "all":
        edge_oids = np.concatenate([ccw, cw], axis=-1)
    elif edge_set == "ccw":
        edge_oids = ccw
    elif edge_set == "cw":
        edge_oids = cw
    elif edge_set in ("universe_a", "universe_b"):
        # For square (sy, sx), bottom edge has b = b_min + sy (even -> A, odd -> B),
        # left edge has a = a_min + sx (odd -> A, even -> B).
        sq_h, sq_w = field.square_shape
        b_even = ((field.b_min + np.arange(sq_h)) & 1) == 0  # [sq_h]
        a_odd = ((field.a_min + np.arange(sq_w)) & 1) != 0  # [sq_w]
        want_a = edge_set == "universe_a"
        bot_is_target = b_even[:, None] if want_a else ~b_even[:, None]
        left_is_target = a_odd[None, :] if want_a else ~a_odd[None, :]
        # Pick the 2 horizontal edges on whichever horizontal side belongs to target universe,
        # and the 2 vertical edges on whichever vertical side belongs to target universe.
        h1 = np.where(bot_is_target, ccw[..., 0], cw[..., 2])  # East edge on target row
        h2 = np.where(bot_is_target, cw[..., 0], ccw[..., 2])  # West edge on target row
        v1 = np.where(left_is_target, cw[..., 1], ccw[..., 1])  # North edge on target col
        v2 = np.where(left_is_target, ccw[..., 3], cw[..., 3])  # South edge on target col
        edge_oids = np.stack([h1, h2, v1, v2], axis=-1)
    else:
        raise ValueError(f"Unknown edge_set {edge_set!r}")

    vals = resolve_orbit_metric(metric, field)[edge_oids]
    mask = field.stats.is_cycle[edge_oids] if cycles_only else np.ones(edge_oids.shape, dtype=np.bool_)
    return _flip_y(_reduce_masked(vals, mask, reduce))


def square_curl_field(
    field: LatticeField,
    weight: OrbitMetricSpec = "ones",
    *,
    cycles_only: bool = True,
) -> np.ndarray:
    """Discrete local circulation per unit square: ``sum(CCW edges) - sum(CW edges)``."""
    ccw, cw = _square_boundary_orbit_ids(field)
    w = resolve_orbit_metric(weight, field)
    w = np.where(np.isfinite(w), w, 0.0)
    if cycles_only:
        w = np.where(field.stats.is_cycle, w, 0.0)
    curl = np.sum(w[ccw], axis=-1) - np.sum(w[cw], axis=-1)
    return _flip_y(curl)


def square_distinct_cycles(field: LatticeField, *, cycles_only: bool = True) -> np.ndarray:
    """Count distinct orbits (0..8) touching the 4 sides of each Gaussian unit square."""
    ccw, cw = _square_boundary_orbit_ids(field)
    edge_oids = np.concatenate([ccw, cw], axis=-1)
    if cycles_only:
        edge_oids = np.where(field.stats.is_cycle[edge_oids], edge_oids, -1)
    sorted_ids = np.sort(edge_oids, axis=-1)
    valid = sorted_ids >= 0
    is_new = valid.copy()
    is_new[..., 1:] &= sorted_ids[..., 1:] != sorted_ids[..., :-1]
    return _flip_y(np.sum(is_new, axis=-1).astype(np.float64))


def enclosing_centroid_vectors(
    field: LatticeField,
    *,
    select: OrbitMetricSpec = "period",
    select_mode: str = "min",
    cycle_filter: OrbitMetricSpec | np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Offset vectors ``(vx, vy, valid)`` from each Gaussian square center to its owner cycle's centroid."""
    if field.lattice != "gaussian":
        raise ValueError("enclosing_centroid_vectors currently supports Gaussian square centers")
    owners, _ = enclosing_owner_ids(field, select=select, select_mode=select_mode, cycle_filter=cycle_filter)
    assert isinstance(owners, np.ndarray)
    sq_h, sq_w = field.square_shape
    # Image-oriented square center coordinates (row 0 is top = b_max - 0.5).
    ax = (field.a_min + 0.5) + np.arange(sq_w, dtype=np.float64)[None, :]
    by = (field.b_max - 0.5) - np.arange(sq_h, dtype=np.float64)[:, None]
    valid = owners >= 0
    safe_oid = np.where(valid, owners, 0)
    vx = np.where(valid, field.stats.centroid_a[safe_oid] - ax, 0.0)
    vy = np.where(valid, field.stats.centroid_b[safe_oid] - by, 0.0)
    return vx, vy, valid


# ---------------------------------------------------------------------------
# 2. Lattice-Point (Vertex) Fields
# ---------------------------------------------------------------------------


def _vertex_direction_mask(field: LatticeField, *, cycles_only: bool, escaping_only: bool, universe: str | None):
    oid = field.orbit_id
    if cycles_only and escaping_only:
        raise ValueError("cycles_only and escaping_only cannot both be True")
    if cycles_only:
        mask = field.stats.is_cycle[oid]
    elif escaping_only:
        mask = (~field.stats.is_cycle[oid]) & (~field.stats.is_unresolved[oid])
    else:
        mask = np.ones(oid.shape, dtype=np.bool_)

    if universe is not None:
        if field.lattice != "gaussian":
            raise ValueError("Universe filtering ('A'/'B'/'bridged') applies only to Gaussian lattices")
        u = universe.lower()
        if u == "a":
            mask = mask & ((field.stats.universe_mask[oid] & 1) != 0)
        elif u == "b":
            mask = mask & ((field.stats.universe_mask[oid] & 2) != 0)
        elif u == "bridged":
            mask = mask & (field.stats.universe_mask[oid] == 3)
        else:
            raise ValueError(f"Unknown universe {universe!r}; expected 'A', 'B', or 'bridged'")
    return mask


def vertex_field(
    field: LatticeField,
    metric: OrbitMetricSpec = "log_period",
    *,
    reduce: ReducerSpec = "mean",
    cycles_only: bool = True,
    escaping_only: bool = False,
    universe: str | None = None,
) -> np.ndarray:
    """Aggregate any orbit metric over the 4 (or 6) outgoing directions at each lattice point."""
    vals = resolve_orbit_metric(metric, field)[field.orbit_id]
    mask = _vertex_direction_mask(field, cycles_only=cycles_only, escaping_only=escaping_only, universe=universe)
    return _flip_y(_reduce_masked(vals, mask, reduce))


def vertex_cycle_count(field: LatticeField) -> np.ndarray:
    """Number of directions at each lattice point that belong to closed cycles (0..4 or 0..6)."""
    return _flip_y(np.sum(field.stats.is_cycle[field.orbit_id], axis=-1).astype(np.float64))


def vertex_distinct_orbits(field: LatticeField, *, cycles_only: bool = False) -> np.ndarray:
    """Count distinct orbits visiting each lattice point (separates knot cores from crossroads)."""
    oids = field.orbit_id
    if cycles_only:
        oids = np.where(field.stats.is_cycle[oids], oids, -1)
    sorted_ids = np.sort(oids, axis=-1)
    valid = sorted_ids >= 0
    is_new = valid.copy()
    is_new[..., 1:] &= sorted_ids[..., 1:] != sorted_ids[..., :-1]
    return _flip_y(np.sum(is_new, axis=-1).astype(np.float64))


def vertex_escape_steps(field: LatticeField, *, reduce: ReducerSpec = "min") -> np.ndarray:
    """Steps remaining to exit the padded boundary across confirmed escaping directions at each vertex."""
    steps = field.edge_step.astype(np.float64)
    oid = field.orbit_id
    mask = (~field.stats.is_cycle[oid]) & (~field.stats.is_unresolved[oid]) & (field.edge_step > 0)
    return _flip_y(_reduce_masked(steps, mask, reduce))


def vertex_exit_angle(field: LatticeField) -> tuple[np.ndarray, np.ndarray]:
    """Circular mean exit angle ``[-tau/2, tau/2)`` and directional coherence ``[0, 1]`` of escaping walks."""
    oid = field.orbit_id
    angles = field.stats.exit_angle[oid]
    mask = (~field.stats.is_cycle[oid]) & (~field.stats.is_unresolved[oid]) & np.isfinite(angles)
    counts = np.sum(mask, axis=-1)
    cx = np.sum(np.where(mask, np.cos(angles), 0.0), axis=-1)
    cy = np.sum(np.where(mask, np.sin(angles), 0.0), axis=-1)
    has_any = counts > 0
    mag = np.hypot(cx, cy)
    defined = has_any & (mag > 1e-12)
    mean_angle = np.where(defined, np.arctan2(cy, cx), np.nan)
    coherence = np.where(has_any, mag / np.maximum(counts, 1), 0.0)
    return _flip_y(mean_angle), _flip_y(coherence)


def vertex_centroid_vectors(
    field: LatticeField,
    *,
    select: OrbitMetricSpec = "period",
    select_mode: str = "min",
    cycles_only: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Offset vectors ``(vx, vy, valid)`` from each lattice point to its selected cycle's centroid."""
    oids = field.orbit_id
    scores = resolve_orbit_metric(select, field)[oids]
    mask = field.stats.is_cycle[oids] if cycles_only else np.ones(oids.shape, dtype=np.bool_)
    valid_dir = mask & np.isfinite(scores)
    valid_pt = np.any(valid_dir, axis=-1)

    if select_mode == "min":
        best_d = np.argmin(np.where(valid_dir, scores, np.inf), axis=-1)
    elif select_mode == "max":
        best_d = np.argmax(np.where(valid_dir, scores, -np.inf), axis=-1)
    else:
        raise ValueError(f"select_mode must be 'min' or 'max', got {select_mode!r}")

    chosen = np.take_along_axis(oids, best_d[..., None], axis=-1)[..., 0]
    ca = field.stats.centroid_a[chosen]
    cb = field.stats.centroid_b[chosen]
    aa = field.a_min + np.arange(field.width, dtype=np.float64)[None, :]
    bb = field.b_min + np.arange(field.height, dtype=np.float64)[:, None]
    da = np.where(valid_pt, ca - aa, 0.0)
    db = np.where(valid_pt, cb - bb, 0.0)

    if field.lattice == "gaussian":
        vx, vy = da, db
    else:
        vx = da - 0.5 * db
        vy = (np.sqrt(3.0) / 2.0) * db
    return _flip_y(vx), _flip_y(vy), _flip_y(valid_pt)


def prime_mask_field(field: LatticeField) -> np.ndarray:
    """Image-oriented prime class grid (``0``=comp, ``1``=ramified, ``2``=inert, ``3``=split)."""
    return _flip_y(field.prime_kind)


# ---------------------------------------------------------------------------
# 3. Differential / Perturbation Fields
# ---------------------------------------------------------------------------


def diff_orbit_changed(field_a: LatticeField, field_b: LatticeField) -> np.ndarray:
    """Count directions per vertex whose orbit properties changed between two rules.

    Ideal for visualizing the ramified-portal shockwave (comparing ``turn0=+1`` vs
    ``turn0=0``) or chiral asymmetry (``turn1=+1`` vs ``turn1=-1``).
    """
    if field_a.orbit_id.shape != field_b.orbit_id.shape:
        raise ValueError("Both LatticeField objects must have matching viewport shapes")

    sa, sb = field_a.stats, field_b.stats
    oa, ob = field_a.orbit_id, field_b.orbit_id
    changed = (
        (sa.is_cycle[oa] != sb.is_cycle[ob])
        | (sa.is_unresolved[oa] != sb.is_unresolved[ob])
        | (sa.period[oa] != sb.period[ob])
        | (sa.prime_hits[oa] != sb.prime_hits[ob])
        | (np.abs(sa.signed_area[oa] - sb.signed_area[ob]) > 1e-6)
        | (np.abs(sa.centroid_a[oa] - sb.centroid_a[ob]) > 1e-6)
        | (np.abs(sa.centroid_b[oa] - sb.centroid_b[ob]) > 1e-6)
    )
    return _flip_y(np.sum(changed, axis=-1).astype(np.float64))


def diff_fields(arr_a: np.ndarray, arr_b: np.ndarray, *, mode: str = "sub") -> np.ndarray:
    """Combine two aligned 2D scalar fields via ``'sub'``, ``'abs_sub'``, ``'ratio'``, or ``'xor'``."""
    a = np.asarray(arr_a, dtype=np.float64)
    b = np.asarray(arr_b, dtype=np.float64)
    if mode == "sub":
        return a - b
    if mode == "abs_sub":
        return np.abs(a - b)
    if mode == "ratio":
        return (a + 1.0) / (b + 1.0)
    if mode == "xor":
        return np.mod(np.round(a) + np.round(b), 2.0)
    raise ValueError(f"Unknown diff mode {mode!r}")
