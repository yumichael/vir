"""Bijective bidirectional orbit decomposition for Gaussian and Eisenstein prime walkers."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from numba import njit

from vir.core.base.math import tau

from .primes import PRIME_INERT, PRIME_NONE, PRIME_RAMIFIED, PRIME_SPLIT, build_prime_grid

SQRT3_2 = math.sqrt(3.0) / 2.0

DIRS_GAUSS_DA = np.array([1, 0, -1, 0], dtype=np.int8)
DIRS_GAUSS_DB = np.array([0, 1, 0, -1], dtype=np.int8)

DIRS_EIS_DA = np.array([1, 1, 0, -1, -1, 0], dtype=np.int8)
DIRS_EIS_DB = np.array([0, 1, 1, 0, -1, -1], dtype=np.int8)


@dataclass(slots=True)
class OrbitStats:
    """Vectorized per-orbit statistics indexed by ``orbit_id`` (``0 .. n_orbits - 1``)."""

    is_cycle: np.ndarray  # bool
    is_unresolved: np.ndarray  # bool (True only when an explicit max_steps cap truncated the orbit)
    period: np.ndarray  # int32 (cycle length, or traced length for escaping/unresolved orbits)
    prime_hits: np.ndarray  # int32
    ramified_hits: np.ndarray  # int32
    inert_hits: np.ndarray  # int32
    split_hits: np.ndarray  # int32
    signed_area: np.ndarray  # float64 (Euclidean area; 0 for escaping orbits)
    abs_area: np.ndarray  # float64
    compactness: np.ndarray  # float64 (2 * tau * |A| / P^2 in [0, 1])
    prime_density: np.ndarray  # float64 (prime_hits / period)
    mean_free_path: np.ndarray  # float64 (period / max(prime_hits, 1))
    centroid_a: np.ndarray  # float64 (lattice coordinate a)
    centroid_b: np.ndarray  # float64 (lattice coordinate b)
    centroid_x: np.ndarray  # float64 (Cartesian x)
    centroid_y: np.ndarray  # float64 (Cartesian y)
    radius_mean: np.ndarray  # float64 (mean Euclidean distance from origin)
    radius_min: np.ndarray  # float64
    radius_max: np.ndarray  # float64
    radial_span: np.ndarray  # float64 (radius_max - radius_min)
    bbox_min_a: np.ndarray  # int64
    bbox_max_a: np.ndarray  # int64
    bbox_min_b: np.ndarray  # int64
    bbox_max_b: np.ndarray  # int64
    exit_angle: np.ndarray  # float64 (radians in [-tau/2, tau/2); NaN for cycles)
    back_exit_angle: np.ndarray  # float64 (radians; NaN for cycles)
    universe_mask: np.ndarray  # uint8 (Gaussian: 1=A, 2=B, 3=bridged; Eisenstein: 0)

    def __len__(self) -> int:
        return len(self.period)


@dataclass(slots=True)
class LatticeField:
    """Complete solved orbit decomposition over a lattice viewport.

    Internal lattice arrays (``prime_kind``, ``orbit_id``, ``edge_step``) are stored
    with axis 0 increasing with ``b`` (``iy = b - b_min``) and axis 1 increasing
    with ``a`` (``ix = a - a_min``). High-level field extractors in
    :mod:`lattice_walker.fields` flip axis 0 automatically so row 0 is the top
    of displayed images (``+b`` pointing up).
    """

    lattice: str
    a_min: int
    a_max: int
    b_min: int
    b_max: int
    turn0: int
    turn1: int
    pad: int
    max_steps: int | None
    n_dirs: int
    slots_per_row: int  # 1 for Gaussian unit squares, 2 for Eisenstein dual triangles
    pad_h: int
    pad_bottom: int
    prime_kind: np.ndarray  # int8[H_view, W_view]
    orbit_id: np.ndarray  # int32[H_view, W_view, n_dirs]
    edge_step: np.ndarray  # int32[H_view, W_view, n_dirs] (cycle phase or steps-to-exit)
    stats: OrbitStats
    # Compact CSR scanline edge table for all closed cycles crossing viewport columns:
    scan_offsets: np.ndarray  # int64[n_orbits + 1]
    scan_sx: np.ndarray  # int32[total_scan_edges] in [0, W_view - 1)
    scan_slot: np.ndarray  # int32[total_scan_edges] in [0, slots_per_row * pad_h)
    scan_sign: np.ndarray  # int8[total_scan_edges] (+1 or -1)
    scan_xmin: np.ndarray  # int32[n_orbits] (min viewport square col touched)
    scan_xmax: np.ndarray  # int32[n_orbits] (max viewport square col touched)
    scan_slot_min: np.ndarray  # int32[n_orbits]
    scan_slot_max: np.ndarray  # int32[n_orbits]

    @property
    def width(self) -> int:
        return int(self.a_max - self.a_min + 1)

    @property
    def height(self) -> int:
        return int(self.b_max - self.b_min + 1)

    @property
    def square_shape(self) -> tuple[int, int]:
        """Shape ``(H - 1, W - 1)`` of dual unit squares (or rhombuses for Eisenstein)."""
        return (self.height - 1, self.width - 1)

    @property
    def n_orbits(self) -> int:
        return len(self.stats)

    @property
    def n_cycles(self) -> int:
        return int(np.count_nonzero(self.stats.is_cycle))

    @property
    def cycle_mask(self) -> np.ndarray:
        return self.stats.is_cycle

    def summary(self) -> str:
        cycles = self.stats.is_cycle
        unresolved = self.stats.is_unresolved
        n_cyc = int(np.count_nonzero(cycles))
        n_unres = int(np.count_nonzero(unresolved))
        n_esc = self.n_orbits - n_cyc - n_unres
        cyc_frac = float(np.mean(cycles[self.orbit_id])) if self.n_orbits > 0 else 0.0
        if n_cyc > 0:
            p = self.stats.period[cycles]
            period_desc = f"period min={int(p.min())}, median={int(np.median(p))}, max={int(p.max())}"
        else:
            period_desc = "no closed cycles"
        extra = ""
        if self.lattice == "gaussian" and n_cyc > 0:
            bridged = int(np.count_nonzero(self.stats.universe_mask[cycles] == 3))
            extra = f" | portal-bridged cycles={bridged}"
        unres_str = f", unresolved={n_unres:,}" if n_unres > 0 else ""
        return (
            f"LatticeField({self.lattice}, a=[{self.a_min}, {self.a_max}], b=[{self.b_min}, {self.b_max}], "
            f"turns=({self.turn0}, {self.turn1}), pad={self.pad})\n"
            f"  orbits={self.n_orbits:,} (cycles={n_cyc:,}, escaping={n_esc:,}{unres_str}) | "
            f"cyclic edge fraction={cyc_frac:.1%}{extra}\n"
            f"  {period_desc}"
        )


@njit(inline="always")
def _turn_delta(pk: np.int8, turn0: int, turn1: int) -> int:
    if pk == PRIME_NONE:
        return 0
    if pk == PRIME_RAMIFIED:
        return turn0
    return turn1


@njit(inline="always")
def _to_cartesian(a: float, b: float, is_gaussian: bool) -> tuple[float, float]:
    if is_gaussian:
        return a, b
    return a - 0.5 * b, SQRT3_2 * b


@njit
def _grow_i32(arr: np.ndarray, needed: int) -> np.ndarray:
    cap = len(arr)
    while cap < needed:
        cap = cap * 2
    out = np.empty(cap, dtype=np.int32)
    out[: len(arr)] = arr
    return out


@njit
def _grow_i64(arr: np.ndarray, needed: int) -> np.ndarray:
    cap = len(arr)
    while cap < needed:
        cap = cap * 2
    out = np.empty(cap, dtype=np.int64)
    out[: len(arr)] = arr
    return out


@njit
def _grow_f64(arr: np.ndarray, needed: int) -> np.ndarray:
    cap = len(arr)
    while cap < needed:
        cap = cap * 2
    out = np.empty(cap, dtype=np.float64)
    out[: len(arr)] = arr
    return out


@njit
def _grow_u8(arr: np.ndarray, needed: int) -> np.ndarray:
    cap = len(arr)
    while cap < needed:
        cap = cap * 2
    out = np.empty(cap, dtype=np.uint8)
    out[: len(arr)] = arr
    return out


@njit
def _grow_i8(arr: np.ndarray, needed: int) -> np.ndarray:
    cap = len(arr)
    while cap < needed:
        cap = cap * 2
    out = np.empty(cap, dtype=np.int8)
    out[: len(arr)] = arr
    return out


@njit
def _decompose_orbits_numba(
    prime_pad: np.ndarray,
    da_arr: np.ndarray,
    db_arr: np.ndarray,
    a_pad_min: int,
    b_pad_min: int,
    pad_left: int,
    pad_bottom: int,
    view_w: int,
    view_h: int,
    turn0: int,
    turn1: int,
    max_steps: int,
    is_gaussian: bool,
):
    """Decompose all orbits touching or enclosing the viewport in one bijective sweep."""
    pad_h, pad_w = prime_pad.shape
    n_dirs = len(da_arr)
    orbit_pad = np.full((pad_h, pad_w, n_dirs), -1, dtype=np.int32)
    edge_step_view = np.full((view_h, view_w, n_dirs), -1, dtype=np.int32)

    # Dynamically grown scratch buffers for forward & backward traces of a single orbit.
    buf_cap = min(max_steps + 2, 65_536)
    fwd_y = np.empty(buf_cap, dtype=np.int32)
    fwd_x = np.empty(buf_cap, dtype=np.int32)
    fwd_d = np.empty(buf_cap, dtype=np.int8)
    bwd_y = np.empty(buf_cap, dtype=np.int32)
    bwd_x = np.empty(buf_cap, dtype=np.int32)
    bwd_d = np.empty(buf_cap, dtype=np.int8)

    # Dynamic per-orbit arrays.
    cap_orbits = max(1024, (view_w * view_h) // 8)
    is_cycle = np.empty(cap_orbits, dtype=np.uint8)
    is_unresolved = np.empty(cap_orbits, dtype=np.uint8)
    period = np.empty(cap_orbits, dtype=np.int32)
    prime_hits = np.empty(cap_orbits, dtype=np.int32)
    ramified_hits = np.empty(cap_orbits, dtype=np.int32)
    inert_hits = np.empty(cap_orbits, dtype=np.int32)
    split_hits = np.empty(cap_orbits, dtype=np.int32)
    signed_area = np.empty(cap_orbits, dtype=np.float64)
    centroid_a = np.empty(cap_orbits, dtype=np.float64)
    centroid_b = np.empty(cap_orbits, dtype=np.float64)
    radius_mean = np.empty(cap_orbits, dtype=np.float64)
    radius_min = np.empty(cap_orbits, dtype=np.float64)
    radius_max = np.empty(cap_orbits, dtype=np.float64)
    bbox_min_a = np.empty(cap_orbits, dtype=np.int64)
    bbox_max_a = np.empty(cap_orbits, dtype=np.int64)
    bbox_min_b = np.empty(cap_orbits, dtype=np.int64)
    bbox_max_b = np.empty(cap_orbits, dtype=np.int64)
    exit_angle = np.empty(cap_orbits, dtype=np.float64)
    back_exit_angle = np.empty(cap_orbits, dtype=np.float64)
    universe_mask = np.empty(cap_orbits, dtype=np.uint8)
    scan_offsets = np.empty(cap_orbits + 1, dtype=np.int64)
    scan_offsets[0] = 0
    scan_xmin = np.empty(cap_orbits, dtype=np.int32)
    scan_xmax = np.empty(cap_orbits, dtype=np.int32)
    scan_slot_min = np.empty(cap_orbits, dtype=np.int32)
    scan_slot_max = np.empty(cap_orbits, dtype=np.int32)

    # Dynamic CSR scanline buffers for closed cycles crossing viewport columns.
    cap_scan = max(4096, view_w * view_h)
    scan_sx = np.empty(cap_scan, dtype=np.int32)
    scan_slot = np.empty(cap_scan, dtype=np.int32)
    scan_sign = np.empty(cap_scan, dtype=np.int8)
    n_scan = 0

    n_orbits = 0
    view_x0 = pad_left
    view_x1 = pad_left + view_w
    view_y0 = pad_bottom
    view_y1 = pad_bottom + view_h
    sq_w = view_w - 1
    area_scale = 0.5 if is_gaussian else 0.5 * SQRT3_2

    # Seeding all rows in the padded box along the viewport columns guarantees by the
    # Jordan curve theorem that every cycle either touching OR enclosing any viewport
    # square/triangle is discovered.
    for sy0 in range(pad_h):
        for sx0 in range(view_x0, view_x1):
            for sd0 in range(n_dirs):
                if orbit_pad[sy0, sx0, sd0] != -1:
                    continue

                oid = n_orbits
                # Grow orbit arrays if needed.
                if oid >= cap_orbits:
                    needed = oid + 1
                    is_cycle = _grow_u8(is_cycle, needed)
                    is_unresolved = _grow_u8(is_unresolved, needed)
                    period = _grow_i32(period, needed)
                    prime_hits = _grow_i32(prime_hits, needed)
                    ramified_hits = _grow_i32(ramified_hits, needed)
                    inert_hits = _grow_i32(inert_hits, needed)
                    split_hits = _grow_i32(split_hits, needed)
                    signed_area = _grow_f64(signed_area, needed)
                    centroid_a = _grow_f64(centroid_a, needed)
                    centroid_b = _grow_f64(centroid_b, needed)
                    radius_mean = _grow_f64(radius_mean, needed)
                    radius_min = _grow_f64(radius_min, needed)
                    radius_max = _grow_f64(radius_max, needed)
                    bbox_min_a = _grow_i64(bbox_min_a, needed)
                    bbox_max_a = _grow_i64(bbox_max_a, needed)
                    bbox_min_b = _grow_i64(bbox_min_b, needed)
                    bbox_max_b = _grow_i64(bbox_max_b, needed)
                    exit_angle = _grow_f64(exit_angle, needed)
                    back_exit_angle = _grow_f64(back_exit_angle, needed)
                    universe_mask = _grow_u8(universe_mask, needed)
                    scan_xmin = _grow_i32(scan_xmin, needed)
                    scan_xmax = _grow_i32(scan_xmax, needed)
                    scan_slot_min = _grow_i32(scan_slot_min, needed)
                    scan_slot_max = _grow_i32(scan_slot_max, needed)
                    cap_orbits = len(period)
                    scan_offsets = _grow_i64(scan_offsets, cap_orbits + 1)

                # --- Forward trace ---
                cy = sy0
                cx = sx0
                cd = sd0
                fwd_len = 0
                closed = False
                fwd_exited = False
                fwd_exit_x = cx
                fwd_exit_y = cy

                for _ in range(max_steps):
                    if fwd_len >= len(fwd_y):
                        needed_f = fwd_len + 1
                        fwd_y = _grow_i32(fwd_y, needed_f)
                        fwd_x = _grow_i32(fwd_x, needed_f)
                        fwd_d = _grow_i8(fwd_d, needed_f)
                    orbit_pad[cy, cx, cd] = oid
                    fwd_y[fwd_len] = cy
                    fwd_x[fwd_len] = cx
                    fwd_d[fwd_len] = cd
                    fwd_len += 1

                    nx = cx + int(da_arr[cd])
                    ny = cy + int(db_arr[cd])
                    if nx < 0 or nx >= pad_w or ny < 0 or ny >= pad_h:
                        fwd_exited = True
                        fwd_exit_x = nx
                        fwd_exit_y = ny
                        break

                    pk = prime_pad[ny, nx]
                    nd = (cd + _turn_delta(pk, turn0, turn1)) % n_dirs
                    if ny == sy0 and nx == sx0 and nd == sd0:
                        closed = True
                        break
                    if orbit_pad[ny, nx, nd] != -1:
                        # Collided with an earlier unresolved fragment; leave fwd_exited=False.
                        break
                    cx = nx
                    cy = ny
                    cd = nd

                # --- Backward trace (only if not closed) ---
                bwd_len = 0
                bwd_exited = False
                bwd_exit_x = sx0
                bwd_exit_y = sy0
                if not closed:
                    cy = sy0
                    cx = sx0
                    cd = sd0
                    for _ in range(max_steps + 1):
                        pk = prime_pad[cy, cx]
                        prev_d = (cd - _turn_delta(pk, turn0, turn1)) % n_dirs
                        px = cx - int(da_arr[prev_d])
                        py = cy - int(db_arr[prev_d])
                        if px < 0 or px >= pad_w or py < 0 or py >= pad_h:
                            bwd_exited = True
                            bwd_exit_x = px
                            bwd_exit_y = py
                            break
                        if orbit_pad[py, px, prev_d] != -1:
                            if orbit_pad[py, px, prev_d] == oid:
                                closed = True
                            break
                        if bwd_len >= max_steps:
                            break
                        if bwd_len >= len(bwd_y):
                            needed_b = bwd_len + 1
                            bwd_y = _grow_i32(bwd_y, needed_b)
                            bwd_x = _grow_i32(bwd_x, needed_b)
                            bwd_d = _grow_i8(bwd_d, needed_b)
                        orbit_pad[py, px, prev_d] = oid
                        bwd_y[bwd_len] = py
                        bwd_x[bwd_len] = px
                        bwd_d[bwd_len] = prev_d
                        bwd_len += 1
                        cx = px
                        cy = py
                        cd = prev_d

                unresolved = (not closed) and ((not fwd_exited) or (not bwd_exited))
                total_len = bwd_len + fwd_len
                is_cycle[oid] = np.uint8(1 if closed else 0)
                is_unresolved[oid] = np.uint8(1 if unresolved else 0)
                period[oid] = total_len

                # --- Compute statistics over the full ordered trace ---
                # Order: bwd[bwd_len - 1 .. 0], then fwd[0 .. fwd_len - 1].
                if bwd_len > 0:
                    y_first = bwd_y[bwd_len - 1]
                    x_first = bwd_x[bwd_len - 1]
                else:
                    y_first = fwd_y[0]
                    x_first = fwd_x[0]
                a0 = a_pad_min + int(x_first)
                b0 = b_pad_min + int(y_first)

                sum_ra = 0.0
                sum_rb = 0.0
                sum_r = 0.0
                r_min = 1.0e300
                r_max = 0.0
                min_a = a0
                max_a = a0
                min_b = b0
                max_b = b0
                p_hits = 0
                ram_hits = 0
                in_hits = 0
                sp_hits = 0
                umask = np.uint8(0)
                shoelace2 = 0

                # Scanline bounds for this cycle.
                s_xmin = sq_w
                s_xmax = -1
                s_smin = 2 * pad_h + 1
                s_smax = -1

                for idx in range(total_len):
                    if idx < bwd_len:
                        bi = bwd_len - 1 - idx
                        yy = int(bwd_y[bi])
                        xx = int(bwd_x[bi])
                        dd = int(bwd_d[bi])
                    else:
                        fi = idx - bwd_len
                        yy = int(fwd_y[fi])
                        xx = int(fwd_x[fi])
                        dd = int(fwd_d[fi])

                    # Record phase / escape steps for viewport edges.
                    if view_x0 <= xx < view_x1 and view_y0 <= yy < view_y1:
                        if closed:
                            edge_step_view[yy - view_y0, xx - view_x0, dd] = idx
                        elif not unresolved:
                            edge_step_view[yy - view_y0, xx - view_x0, dd] = total_len - idx

                    aa = a_pad_min + xx
                    bb = b_pad_min + yy
                    ra = aa - a0
                    rb = bb - b0
                    sum_ra += ra
                    sum_rb += rb

                    if aa < min_a:
                        min_a = aa
                    if aa > max_a:
                        max_a = aa
                    if bb < min_b:
                        min_b = bb
                    if bb > max_b:
                        max_b = bb

                    cart_x, cart_y = _to_cartesian(float(aa), float(bb), is_gaussian)
                    rad = math.hypot(cart_x, cart_y)
                    sum_r += rad
                    if rad < r_min:
                        r_min = rad
                    if rad > r_max:
                        r_max = rad

                    pk = prime_pad[yy, xx]
                    if pk != PRIME_NONE:
                        p_hits += 1
                        if pk == PRIME_RAMIFIED:
                            ram_hits += 1
                        elif pk == PRIME_INERT:
                            in_hits += 1
                        elif pk == PRIME_SPLIT:
                            sp_hits += 1

                    if is_gaussian:
                        # Universe A: even-b horizontal OR odd-a vertical.
                        # Universe B: odd-b horizontal OR even-a vertical.
                        if dd == 0 or dd == 2:
                            if (bb & 1) == 0:
                                umask |= np.uint8(1)
                            else:
                                umask |= np.uint8(2)
                        else:
                            if (aa & 1) != 0:
                                umask |= np.uint8(1)
                            else:
                                umask |= np.uint8(2)

                    if closed:
                        ra_next = ra + int(da_arr[dd])
                        rb_next = rb + int(db_arr[dd])
                        shoelace2 += ra * rb_next - ra_next * rb

                        # Record scanline crossing edge if inside viewport square columns.
                        rec = False
                        esx = 0
                        eslot = 0
                        esign = np.int8(0)
                        if is_gaussian:
                            if dd == 0:
                                esx = xx - view_x0
                                eslot = yy
                                esign = np.int8(1)
                                rec = True
                            elif dd == 2:
                                esx = xx - 1 - view_x0
                                eslot = yy
                                esign = np.int8(-1)
                                rec = True
                        else:
                            if dd == 0:
                                esx = xx - view_x0
                                eslot = 2 * yy
                                esign = np.int8(1)
                                rec = True
                            elif dd == 3:
                                esx = xx - 1 - view_x0
                                eslot = 2 * yy
                                esign = np.int8(-1)
                                rec = True
                            elif dd == 1:
                                esx = xx - view_x0
                                eslot = 2 * yy + 1
                                esign = np.int8(1)
                                rec = True
                            elif dd == 4:
                                esx = xx - 1 - view_x0
                                eslot = 2 * (yy - 1) + 1
                                esign = np.int8(-1)
                                rec = True

                        if rec and 0 <= esx < sq_w and 0 <= eslot < (pad_h if is_gaussian else 2 * pad_h):
                            if n_scan >= cap_scan:
                                needed_s = n_scan + 1
                                scan_sx = _grow_i32(scan_sx, needed_s)
                                scan_slot = _grow_i32(scan_slot, needed_s)
                                scan_sign = _grow_i8(scan_sign, needed_s)
                                cap_scan = len(scan_sx)
                            scan_sx[n_scan] = esx
                            scan_slot[n_scan] = eslot
                            scan_sign[n_scan] = esign
                            n_scan += 1
                            if esx < s_xmin:
                                s_xmin = esx
                            if esx > s_xmax:
                                s_xmax = esx
                            if eslot < s_smin:
                                s_smin = eslot
                            if eslot > s_smax:
                                s_smax = eslot

                prime_hits[oid] = p_hits
                ramified_hits[oid] = ram_hits
                inert_hits[oid] = in_hits
                split_hits[oid] = sp_hits
                signed_area[oid] = float(shoelace2) * area_scale if closed else 0.0
                centroid_a[oid] = float(a0) + sum_ra / float(total_len)
                centroid_b[oid] = float(b0) + sum_rb / float(total_len)
                radius_mean[oid] = sum_r / float(total_len)
                radius_min[oid] = r_min
                radius_max[oid] = r_max
                bbox_min_a[oid] = min_a
                bbox_max_a[oid] = max_a
                bbox_min_b[oid] = min_b
                bbox_max_b[oid] = max_b
                universe_mask[oid] = umask

                if closed or unresolved:
                    exit_angle[oid] = np.nan
                    back_exit_angle[oid] = np.nan
                else:
                    ex_a = float(a_pad_min + fwd_exit_x)
                    ex_b = float(b_pad_min + fwd_exit_y)
                    ex_x, ex_y = _to_cartesian(ex_a, ex_b, is_gaussian)
                    exit_angle[oid] = math.atan2(ex_y, ex_x)

                    bx_a = float(a_pad_min + bwd_exit_x)
                    bx_b = float(b_pad_min + bwd_exit_y)
                    bx_x, bx_y = _to_cartesian(bx_a, bx_b, is_gaussian)
                    back_exit_angle[oid] = math.atan2(bx_y, bx_x)

                scan_offsets[oid + 1] = n_scan
                scan_xmin[oid] = s_xmin
                scan_xmax[oid] = s_xmax
                scan_slot_min[oid] = s_smin
                scan_slot_max[oid] = s_smax
                n_orbits += 1

    orbit_view = np.ascontiguousarray(orbit_pad[view_y0:view_y1, view_x0:view_x1, :])
    return (
        orbit_view,
        edge_step_view,
        is_cycle[:n_orbits],
        is_unresolved[:n_orbits],
        period[:n_orbits],
        prime_hits[:n_orbits],
        ramified_hits[:n_orbits],
        inert_hits[:n_orbits],
        split_hits[:n_orbits],
        signed_area[:n_orbits],
        centroid_a[:n_orbits],
        centroid_b[:n_orbits],
        radius_mean[:n_orbits],
        radius_min[:n_orbits],
        radius_max[:n_orbits],
        bbox_min_a[:n_orbits],
        bbox_max_a[:n_orbits],
        bbox_min_b[:n_orbits],
        bbox_max_b[:n_orbits],
        exit_angle[:n_orbits],
        back_exit_angle[:n_orbits],
        universe_mask[:n_orbits],
        scan_offsets[: n_orbits + 1],
        scan_sx[:n_scan],
        scan_slot[:n_scan],
        scan_sign[:n_scan],
        scan_xmin[:n_orbits],
        scan_xmax[:n_orbits],
        scan_slot_min[:n_orbits],
        scan_slot_max[:n_orbits],
    )


def solve_lattice(
    radius: int = 200,
    *,
    center: tuple[int, int] = (0, 0),
    bounds: tuple[int, int, int, int] | None = None,
    lattice: str = "gaussian",
    turn0: int = 1,
    turn1: int = 1,
    pad: int | None = None,
    max_steps: int | None = None,
) -> LatticeField:
    """Decompose all Gaussian or Eisenstein prime walks over a lattice viewport.

    Parameters
    ----------
    radius:
        Half-width of the square viewport centered at ``center`` (ignored if
        ``bounds`` is supplied). The viewport spans ``2 * radius + 1`` lattice
        points per axis.
    center:
        Integer lattice center ``(a, b)``. Supports far-from-origin coordinates up
        to roughly ``±2.5e9``.
    bounds:
        Optional explicit ``(a_min, a_max, b_min, b_max)`` inclusive viewport.
    lattice:
        ``"gaussian"`` (4 directions, 90° steps) or ``"eisenstein"`` (6 directions,
        60° steps).
    turn0:
        Direction-step turn on ramified primes (Gaussian N=2, Eisenstein N=3).
    turn1:
        Direction-step turn on inert and split primes.
    pad:
        Extra lattice margin around the viewport used to let cycles close without
        clipping the frame. Defaults to ``max(radius // 2, 64)`` (capped at 512).
    max_steps:
        Optional maximum steps traced in each direction for a single orbit.
        Defaults to ``None`` (unbounded within the finite padded box, guaranteeing
        every orbit resolves completely as either a closed cycle or a confirmed
        boundary escape). When set to a finite cap, traces that exhaust it are
        flagged via ``stats.is_unresolved``.
    """
    if lattice not in ("gaussian", "eisenstein"):
        raise ValueError(f"Unsupported lattice {lattice!r}; expected 'gaussian' or 'eisenstein'")

    if bounds is not None:
        a_min, a_max, b_min, b_max = (int(v) for v in bounds)
    else:
        ca, cb = int(center[0]), int(center[1])
        r = int(radius)
        if r < 1:
            raise ValueError("radius must be >= 1")
        a_min, a_max = ca - r, ca + r
        b_min, b_max = cb - r, cb + r

    view_w = a_max - a_min + 1
    view_h = b_max - b_min + 1
    if view_w < 2 or view_h < 2:
        raise ValueError("Viewport must be at least 2x2 lattice points")

    if pad is None:
        pad = min(512, max(max(view_w, view_h) // 4, 64))
    pad = int(max(0, pad))

    a_pad_min = a_min - pad
    a_pad_max = a_max + pad
    b_pad_min = b_min - pad
    b_pad_max = b_max + pad

    prime_pad = build_prime_grid(a_pad_min, a_pad_max, b_pad_min, b_pad_max, lattice=lattice)
    is_gaussian = lattice == "gaussian"
    da_arr = DIRS_GAUSS_DA if is_gaussian else DIRS_EIS_DA
    db_arr = DIRS_GAUSS_DB if is_gaussian else DIRS_EIS_DB
    n_dirs = len(da_arr)

    t0 = int(turn0) % n_dirs
    t1 = int(turn1) % n_dirs
    if max_steps is None:
        step_limit = int(prime_pad.shape[0] * prime_pad.shape[1] * n_dirs)
    else:
        step_limit = int(max_steps)
        if step_limit < 1:
            raise ValueError("max_steps must be >= 1 or None")

    (
        orbit_view,
        edge_step_view,
        is_cycle_u8,
        is_unresolved_u8,
        period,
        prime_hits,
        ramified_hits,
        inert_hits,
        split_hits,
        signed_area,
        centroid_a,
        centroid_b,
        radius_mean,
        radius_min,
        radius_max,
        bbox_min_a,
        bbox_max_a,
        bbox_min_b,
        bbox_max_b,
        exit_angle,
        back_exit_angle,
        universe_mask,
        scan_offsets,
        scan_sx,
        scan_slot,
        scan_sign,
        scan_xmin,
        scan_xmax,
        scan_slot_min,
        scan_slot_max,
    ) = _decompose_orbits_numba(
        prime_pad,
        da_arr,
        db_arr,
        a_pad_min,
        b_pad_min,
        pad,
        pad,
        view_w,
        view_h,
        t0,
        t1,
        step_limit,
        is_gaussian,
    )

    is_cycle = is_cycle_u8.astype(np.bool_)
    is_unresolved = is_unresolved_u8.astype(np.bool_)
    abs_area = np.abs(signed_area)
    period_f = np.maximum(period.astype(np.float64), 1.0)
    compactness = np.where(is_cycle, (2.0 * tau * abs_area) / (period_f * period_f), 0.0)
    prime_density = prime_hits.astype(np.float64) / period_f
    mean_free_path = period_f / np.maximum(prime_hits.astype(np.float64), 1.0)
    radial_span = radius_max - radius_min
    if is_gaussian:
        centroid_x = centroid_a.copy()
        centroid_y = centroid_b.copy()
    else:
        centroid_x = centroid_a - 0.5 * centroid_b
        centroid_y = SQRT3_2 * centroid_b

    stats = OrbitStats(
        is_cycle=is_cycle,
        is_unresolved=is_unresolved,
        period=period,
        prime_hits=prime_hits,
        ramified_hits=ramified_hits,
        inert_hits=inert_hits,
        split_hits=split_hits,
        signed_area=signed_area,
        abs_area=abs_area,
        compactness=compactness,
        prime_density=prime_density,
        mean_free_path=mean_free_path,
        centroid_a=centroid_a,
        centroid_b=centroid_b,
        centroid_x=centroid_x,
        centroid_y=centroid_y,
        radius_mean=radius_mean,
        radius_min=radius_min,
        radius_max=radius_max,
        radial_span=radial_span,
        bbox_min_a=bbox_min_a,
        bbox_max_a=bbox_max_a,
        bbox_min_b=bbox_min_b,
        bbox_max_b=bbox_max_b,
        exit_angle=exit_angle,
        back_exit_angle=back_exit_angle,
        universe_mask=universe_mask,
    )

    prime_view = np.ascontiguousarray(prime_pad[pad : pad + view_h, pad : pad + view_w])
    return LatticeField(
        lattice=lattice,
        a_min=a_min,
        a_max=a_max,
        b_min=b_min,
        b_max=b_max,
        turn0=int(turn0),
        turn1=int(turn1),
        pad=pad,
        max_steps=None if max_steps is None else int(max_steps),
        n_dirs=n_dirs,
        slots_per_row=1 if is_gaussian else 2,
        pad_h=prime_pad.shape[0],
        pad_bottom=pad,
        prime_kind=prime_view,
        orbit_id=orbit_view,
        edge_step=edge_step_view,
        stats=stats,
        scan_offsets=scan_offsets,
        scan_sx=scan_sx,
        scan_slot=scan_slot,
        scan_sign=scan_sign,
        scan_xmin=scan_xmin,
        scan_xmax=scan_xmax,
        scan_slot_min=scan_slot_min,
        scan_slot_max=scan_slot_max,
    )


def trace_walk(
    start: tuple[int, int],
    direction: int = 0,
    *,
    lattice: str = "gaussian",
    turn0: int = 1,
    turn1: int = 1,
    max_steps: int = 20_000,
    bound_radius: int | None = None,
) -> tuple[np.ndarray, bool]:
    """Trace a single local walk starting at ``(a, b)`` with outgoing ``direction``.

    Returns ``(points, is_cycle)`` where ``points`` has shape ``(N, 2)`` of ``(a, b)``
    lattice coordinates (including the closing vertex when ``is_cycle`` is True).
    """
    from .primes import is_prime_u64

    if lattice not in ("gaussian", "eisenstein"):
        raise ValueError(f"Unsupported lattice {lattice!r}; expected 'gaussian' or 'eisenstein'")
    is_gaussian = lattice == "gaussian"
    da_arr = DIRS_GAUSS_DA if is_gaussian else DIRS_EIS_DA
    db_arr = DIRS_GAUSS_DB if is_gaussian else DIRS_EIS_DB
    n_dirs = len(da_arr)

    a0, b0 = int(start[0]), int(start[1])
    d0 = int(direction) % n_dirs
    t0 = int(turn0) % n_dirs
    t1 = int(turn1) % n_dirs

    a, b, d = a0, b0, d0
    pts = [(a, b)]
    closed = False

    for _ in range(max_steps):
        a += int(da_arr[d])
        b += int(db_arr[d])
        pts.append((a, b))
        if bound_radius is not None:
            da_r = a - a0
            db_r = b - b0
            dist = max(abs(da_r), abs(db_r)) if is_gaussian else max(abs(da_r), abs(db_r), abs(da_r - db_r))
            if dist > bound_radius:
                break
        if is_gaussian:
            norm = a * a + b * b
            if norm == 2:
                d = (d + t0) % n_dirs
            elif norm > 2:
                if a == 0 or b == 0:
                    k = abs(b) if a == 0 else abs(a)
                    if (k & 3) == 3 and bool(is_prime_u64(np.uint64(k))):
                        d = (d + t1) % n_dirs
                elif (norm & 1) == 1 and bool(is_prime_u64(np.uint64(norm))):
                    d = (d + t1) % n_dirs
        else:
            norm = a * a - a * b + b * b
            if norm == 3:
                d = (d + t0) % n_dirs
            elif norm > 3:
                if a == 0 or b == 0 or a == b:
                    k = abs(b) if a == 0 else abs(a)
                    if k % 3 == 2 and bool(is_prime_u64(np.uint64(k))):
                        d = (d + t1) % n_dirs
                elif norm % 3 != 0 and bool(is_prime_u64(np.uint64(norm))):
                    d = (d + t1) % n_dirs
        if a == a0 and b == b0 and d == d0:
            closed = True
            break

    return np.asarray(pts, dtype=np.int64), closed
