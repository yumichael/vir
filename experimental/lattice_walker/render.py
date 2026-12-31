"""Procedural colorizers, composite renderers, and Eisenstein/sub-pixel rasterizers."""

from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

import cmasher as _cmasher  # noqa: F401  # Registers `cmr.*` colormaps with Matplotlib.
import imageio.v3 as iio
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Colormap
from numba import njit

from vir.core.base.math import tau
from vir.core.color.color_utilities import format_image_255

from .fields import (
    _square_boundary_orbit_ids,
    enclosure_field,
    vertex_escape_steps,
    vertex_exit_angle,
    vertex_field,
    winding_field,
)
from .metrics import (
    OrbitMetricSpec,
    TransformFn,
    band_mask,
    normalize_log,
    normalize_quantile,
    normalize_signed_quantile,
    resolve_orbit_metric,
)
from .solver import SQRT3_2, LatticeField


def _get_cmap(cmap: str | Colormap) -> Colormap:
    return plt.get_cmap(cmap) if isinstance(cmap, str) else cmap


def _apply_transform(arr: np.ndarray, transform: TransformFn | None) -> np.ndarray:
    if transform is None:
        return np.clip(np.asarray(arr, dtype=np.float64), 0.0, 1.0)
    return np.clip(np.asarray(transform(arr), dtype=np.float64), 0.0, 1.0)


def _hsv_to_rgb(h: np.ndarray, s: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Vectorized HSV -> RGB in ``[0, 1]``."""
    h6 = np.mod(h, 1.0) * 6.0
    i = np.floor(h6).astype(np.int32) % 6
    f = h6 - np.floor(h6)
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=-1)


# ---------------------------------------------------------------------------
# 1. General Scalar & Signed Colormapping
# ---------------------------------------------------------------------------


def colorize_scalar(
    arr: np.ndarray,
    *,
    cmap: str | Colormap = "cmr.ember",
    transform: TransformFn | None = normalize_log,
    background: tuple[float, float, float] = (0.05, 0.05, 0.07),
    mask_zero: bool = False,
) -> np.ndarray:
    """Map any 2D scalar field to an RGB ``float64`` image in ``[0, 1]``."""
    data = np.asarray(arr, dtype=np.float64)
    valid = np.isfinite(data)
    if mask_zero:
        valid = valid & (data != 0.0)
    normed = _apply_transform(np.where(valid, data, np.nan), transform)
    rgb = _get_cmap(cmap)(np.where(valid, normed, 0.0))[..., :3].astype(np.float64)
    bg = np.asarray(background, dtype=np.float64)
    rgb[~valid] = bg
    return np.clip(rgb, 0.0, 1.0)


def colorize_signed(
    arr: np.ndarray,
    *,
    cmap: str | Colormap = "cmr.iceburn",
    transform: TransformFn | None = normalize_signed_quantile,
    background: tuple[float, float, float] = (0.06, 0.06, 0.08),
) -> np.ndarray:
    """Map a signed 2D field (e.g. winding number, curl, diff) with a diverging colormap."""
    return colorize_scalar(arr, cmap=cmap, transform=transform, background=background, mask_zero=False)


def render_duotone(
    field_a: np.ndarray,
    field_b: np.ndarray,
    *,
    color_a: tuple[float, float, float] = (0.96, 0.43, 0.19),
    color_b: tuple[float, float, float] = (0.16, 0.72, 0.90),
    background: tuple[float, float, float] = (0.05, 0.06, 0.08),
    transform: TransformFn | None = normalize_quantile,
    blend: str = "screen",
) -> np.ndarray:
    """Blend two aligned scalar fields into a duotone image (great for Universe A vs B)."""
    a = np.nan_to_num(_apply_transform(field_a, transform), nan=0.0)
    b = np.nan_to_num(_apply_transform(field_b, transform), nan=0.0)
    ca = np.asarray(color_a, dtype=np.float64)[None, None, :]
    cb = np.asarray(color_b, dtype=np.float64)[None, None, :]
    bg = np.asarray(background, dtype=np.float64)[None, None, :]

    layer_a = a[..., None] * ca
    layer_b = b[..., None] * cb
    if blend == "screen":
        combined = 1.0 - (1.0 - layer_a) * (1.0 - layer_b)
        rgb = bg + (1.0 - bg) * combined
    elif blend == "add":
        rgb = bg + layer_a + layer_b
    elif blend == "lerp":
        denom = np.maximum(a + b, 1e-12)
        mix = (a / denom)[..., None] * ca + (b / denom)[..., None] * cb
        strength = np.maximum(a, b)[..., None]
        rgb = bg * (1.0 - strength) + mix * strength
    else:
        raise ValueError(f"Unknown blend mode {blend!r}; expected 'screen', 'add', or 'lerp'")
    return np.clip(rgb, 0.0, 1.0)


# ---------------------------------------------------------------------------
# 2. Nebulabrot / Multi-Scale Bandpass RGB
# ---------------------------------------------------------------------------


def render_bandpass_rgb(
    field: LatticeField,
    *,
    domain: str = "square",
    bands: Sequence[tuple[float, float]] | None = None,
    band_metric: OrbitMetricSpec = "period",
    weight: OrbitMetricSpec = "ones",
    mode: str = "enclosure",
    transform: TransformFn | None = normalize_log,
    colors: Sequence[tuple[float, float, float]] | None = None,
    background: tuple[float, float, float] = (0.03, 0.03, 0.05),
    eisenstein_scale: int = 5,
) -> np.ndarray:
    """Nebulabrot-style multi-scale spectral composition across orbit bands.

    Parameters
    ----------
    domain:
        ``"square"`` (uses dual faces via ``mode="enclosure"`` or ``"winding"``) or
        ``"vertex"`` (sums orbit weights across the 4/6 directions per lattice point).
    bands:
        Sequence of ``(lo, hi)`` ranges on ``band_metric``. Defaults to 3 automatic
        quantile-spaced bands on cycle periods (short, medium, long).
    mode:
        When ``domain="square"``: ``"enclosure"`` (``sum_abs``), ``"winding"``
        (``abs(signed winding)``), or ``"count"``.
    colors:
        Optional RGB tint per band; defaults to pure R, G, B (or warm-gold / teal / violet).
    """
    if bands is None:
        cyc_vals = resolve_orbit_metric(band_metric, field)[field.stats.is_cycle]
        cyc_vals = cyc_vals[np.isfinite(cyc_vals)]
        if cyc_vals.size >= 3:
            q1 = float(np.quantile(cyc_vals, 0.50))
            q2 = float(np.quantile(cyc_vals, 0.88))
            if q2 <= q1:
                q2 = q1 + 1.0
            bands = [(-np.inf, q1), (q1, q2), (q2, np.inf)]
        else:
            bands = [(-np.inf, 40.0), (40.0, 400.0), (400.0, np.inf)]
    if len(bands) == 0:
        raise ValueError("bands must not be empty")

    if colors is None:
        if len(bands) == 3:
            colors = [(1.0, 0.30, 0.18), (0.20, 0.88, 0.62), (0.28, 0.45, 1.0)]
        else:
            cmap = _get_cmap("cmr.rainbow")
            colors = [tuple(cmap(i / max(len(bands) - 1, 1))[:3]) for i in range(len(bands))]

    channels: list[np.ndarray] = []
    for lo, hi in bands:
        bw = band_mask(band_metric, lo, hi, weight=weight)
        if domain == "vertex":
            ch = vertex_field(field, metric=bw, reduce="sum", cycles_only=True)
            ch = np.nan_to_num(ch, nan=0.0)
            if field.lattice == "eisenstein":
                ch = rasterize_eisenstein_vertices(ch, scale=eisenstein_scale)
        elif domain == "square":
            if mode == "winding":
                raw = winding_field(field, weight=bw)
                ch = (np.abs(raw[0]), np.abs(raw[1])) if isinstance(raw, tuple) else np.abs(raw)
            elif mode == "count":
                bm = band_mask(band_metric, lo, hi, weight="ones")
                ch = enclosure_field(field, weight="ones", mode="count", cycle_filter=bm)
            else:
                ch = enclosure_field(field, weight=bw, mode="sum_abs")
            if isinstance(ch, tuple):
                ch = rasterize_eisenstein_triangles(ch[0], ch[1], scale=eisenstein_scale)
        else:
            raise ValueError(f"Unknown domain {domain!r}; expected 'square' or 'vertex'")
        channels.append(np.nan_to_num(_apply_transform(ch, transform), nan=0.0))

    h, w = channels[0].shape
    rgb = np.broadcast_to(np.asarray(background, dtype=np.float64), (h, w, 3)).copy()
    for ch, tint in zip(channels, colors, strict=True):
        layer = ch[..., None] * np.asarray(tint, dtype=np.float64)[None, None, :]
        rgb = 1.0 - (1.0 - rgb) * (1.0 - np.clip(layer, 0.0, 1.0))
    return np.clip(rgb, 0.0, 1.0)


# ---------------------------------------------------------------------------
# 3. Escape-Basin & Chaotic-Scattering Coloring (Mandelbrot/Newton Style)
# ---------------------------------------------------------------------------


def render_escape_basin(
    field: LatticeField,
    *,
    cycle_metric: OrbitMetricSpec = "log_period",
    cycle_reduce: str = "max",
    cycle_cmap: str | Colormap = "cmr.amber",
    cycle_transform: TransformFn | None = normalize_quantile,
    escape_mode: str = "exit_angle",
    escape_cmap: str | Colormap = "twilight",
    escape_transform: TransformFn | None = normalize_log,
    blend_mixed: bool = True,
) -> np.ndarray:
    """Style cyclic vertices and escaping vertices independently (Mandelbrot/Newton style).

    ``escape_mode``:
        - ``"exit_angle"``: hue = circular mean exit angle, value = escape steps / coherence
        - ``"steps"``: minimum steps to exit the padded box
        - ``"bounces"``: mean prime hits along escaping orbits
    """
    oid = field.orbit_id
    cyc_count = np.sum(field.stats.is_cycle[oid], axis=-1)[::-1]
    esc_count = np.sum((~field.stats.is_cycle[oid]) & (~field.stats.is_unresolved[oid]), axis=-1)[::-1]
    resolved = cyc_count + esc_count
    cyc_frac = np.where(resolved > 0, cyc_count / np.maximum(resolved, 1), 0.0)
    cyc_vals = vertex_field(field, metric=cycle_metric, reduce=cycle_reduce, cycles_only=True)
    cyc_rgb = colorize_scalar(cyc_vals, cmap=cycle_cmap, transform=cycle_transform, background=(0.04, 0.04, 0.06))

    if escape_mode == "exit_angle":
        angle, coherence = vertex_exit_angle(field)
        steps = vertex_escape_steps(field, reduce="min")
        step_val = np.nan_to_num(_apply_transform(steps, escape_transform), nan=0.0)
        has_esc = esc_count > 0
        has_dir = np.isfinite(angle)
        hue = np.where(has_dir, (angle % tau) / tau, 0.0)
        sat = np.where(has_dir, np.clip(0.35 + 0.65 * coherence, 0.0, 1.0), 0.0)
        val = np.clip(0.28 + 0.72 * step_val, 0.0, 1.0)
        esc_rgb = _hsv_to_rgb(hue, sat, val)
        esc_rgb[~has_esc] = (0.04, 0.04, 0.06)
    elif escape_mode == "steps":
        steps = vertex_escape_steps(field, reduce="min")
        esc_rgb = colorize_scalar(steps, cmap=escape_cmap, transform=escape_transform, background=(0.04, 0.04, 0.06))
    elif escape_mode == "bounces":
        bounces = vertex_field(field, metric="prime_hits", reduce="mean", cycles_only=False, escaping_only=True)
        esc_rgb = colorize_scalar(bounces, cmap=escape_cmap, transform=escape_transform, background=(0.04, 0.04, 0.06))
    else:
        raise ValueError(f"Unknown escape_mode {escape_mode!r}; expected 'exit_angle', 'steps', or 'bounces'")

    if blend_mixed:
        alpha = cyc_frac[..., None]
        return np.clip(alpha * cyc_rgb + (1.0 - alpha) * esc_rgb, 0.0, 1.0)
    is_pure_cycle = (cyc_frac >= 0.5)[..., None]
    return np.where(is_pure_cycle, cyc_rgb, esc_rgb)


# ---------------------------------------------------------------------------
# 4. Centroid Vector Field (Domain Coloring & 3D Embossed/Beveled Tiles)
# ---------------------------------------------------------------------------


def render_vector_field(
    vx: np.ndarray,
    vy: np.ndarray,
    valid: np.ndarray | None = None,
    *,
    style: str = "lit_tiles",
    base_rgb: np.ndarray | None = None,
    light_dir: tuple[float, float, float] = (-0.55, 0.65, 0.52),
    relief: float = 1.6,
    ambient: float = 0.28,
    specular: float = 0.35,
    shininess: float = 18.0,
    background: tuple[float, float, float] = (0.06, 0.06, 0.08),
) -> np.ndarray:
    """Render a 2D displacement vector field as domain coloring or 3D beveled relief.

    ``style``:
        - ``"domain"``: HSV color wheel (angle -> hue, log magnitude -> value)
        - ``"emboss"``: grayscale directional lighting treating ``(vx, vy)`` as slope
        - ``"lit_tiles"``: directional lighting + specular highlight over ``base_rgb``
          (or domain-colored hue if ``base_rgb`` is omitted)
    """
    vx = np.asarray(vx, dtype=np.float64)
    vy = np.asarray(vy, dtype=np.float64)
    if valid is None:
        valid = np.isfinite(vx) & np.isfinite(vy) & ((vx != 0.0) | (vy != 0.0))

    mag = np.hypot(vx, vy)
    mag_norm = np.nan_to_num(normalize_log(np.where(valid, mag, np.nan)), nan=0.0)
    hue = (np.arctan2(vy, vx) % tau) / tau

    if style == "domain":
        rgb = _hsv_to_rgb(hue, np.full_like(hue, 0.82), 0.25 + 0.75 * mag_norm)
        rgb[~valid] = background
        return np.clip(rgb, 0.0, 1.0)

    # Build unit surface normal from normalized inward slope.
    scale = np.where(mag > 1e-12, relief * mag_norm / np.maximum(mag, 1e-12), 0.0)
    nx = -vx * scale
    ny = -vy * scale
    nz = np.ones_like(nx)
    n_len = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= n_len
    ny /= n_len
    nz /= n_len

    lx, ly, lz = light_dir
    l_len = math.sqrt(lx * lx + ly * ly + lz * lz)
    if l_len <= 1e-12:
        raise ValueError("light_dir must be a non-zero 3D vector")
    lx, ly, lz = lx / l_len, ly / l_len, lz / l_len
    diffuse = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)

    # Blinn-Phong half-vector with viewer at (0, 0, 1).
    hx, hy, hz = lx, ly, lz + 1.0
    h_len = math.sqrt(hx * hx + hy * hy + hz * hz)
    if h_len > 1e-12:
        spec = np.power(np.clip(nx * (hx / h_len) + ny * (hy / h_len) + nz * (hz / h_len), 0.0, 1.0), shininess)
    else:
        spec = np.zeros_like(diffuse)

    shade = ambient + (1.0 - ambient) * diffuse
    if style == "emboss":
        lum = np.clip(shade + specular * spec, 0.0, 1.0)
        rgb = np.stack([lum, lum, lum], axis=-1)
    elif style == "lit_tiles":
        if base_rgb is None:
            base_rgb = _hsv_to_rgb(hue, np.full_like(hue, 0.65), np.full_like(hue, 0.85))
        rgb = base_rgb * shade[..., None] + specular * spec[..., None]
    else:
        raise ValueError(f"Unknown vector style {style!r}; expected 'domain', 'emboss', or 'lit_tiles'")

    rgb[~valid] = background
    return np.clip(rgb, 0.0, 1.0)


# ---------------------------------------------------------------------------
# 5. Sub-Pixel 4-Triangle / 2x2 Directional Tiles
# ---------------------------------------------------------------------------


@njit
def _render_triangle_tiles_numba(
    s_val: np.ndarray,  # float64[H, W] bottom (South)
    e_val: np.ndarray,  # float64[H, W] right (East)
    n_val: np.ndarray,  # float64[H, W] top (North)
    w_val: np.ndarray,  # float64[H, W] left (West)
    tile_px: int,
) -> np.ndarray:
    h, w = s_val.shape
    out = np.empty((h * tile_px, w * tile_px), dtype=np.float64)
    half = 0.5 * float(tile_px)
    for y in range(h):
        oy = y * tile_px
        for x in range(w):
            ox = x * tile_px
            sv = s_val[y, x]
            ev = e_val[y, x]
            nv = n_val[y, x]
            wv = w_val[y, x]
            for py in range(tile_px):
                dy = (float(py) + 0.5) - half  # positive downward (South)
                for px in range(tile_px):
                    dx = (float(px) + 0.5) - half  # positive rightward (East)
                    if abs(dx) >= abs(dy):
                        out[oy + py, ox + px] = ev if dx >= 0.0 else wv
                    else:
                        out[oy + py, ox + px] = sv if dy >= 0.0 else nv
    return out


def render_subpixel_tiles(
    field: LatticeField,
    metric: OrbitMetricSpec = "log_period",
    *,
    style: str = "triangles",
    tile_px: int = 6,
    cmap: str | Colormap = "cmr.tropical",
    transform: TransformFn | None = normalize_quantile,
    cycles_only: bool = True,
    background: tuple[float, float, float] = (0.05, 0.05, 0.07),
) -> np.ndarray:
    """Render fine directional sub-tiles for Gaussian lattices.

    ``style``:
        - ``"triangles"``: each unit square is split into 4 triangles (N, E, S, W),
          colored by the orbit on its corresponding side (averaged over CCW/CW edges).
        - ``"quads"``: each lattice point is split into a ``2x2`` directional block
          (top-right=N, bottom-right=E, bottom-left=S, top-left=W).
    """
    if field.lattice != "gaussian":
        raise ValueError("render_subpixel_tiles requires a Gaussian lattice field")
    tile_px = int(tile_px)
    if tile_px < 2:
        raise ValueError("tile_px must be >= 2")
    vals_1d = resolve_orbit_metric(metric, field)
    if cycles_only:
        vals_1d = np.where(field.stats.is_cycle, vals_1d, np.nan)

    if style == "triangles":
        ccw, cw = _square_boundary_orbit_ids(field)
        # CCW: 0=bottom, 1=right, 2=top, 3=left
        # CW:  0=bottom, 1=left,  2=top, 3=right
        v_ccw = vals_1d[ccw]
        v_cw = vals_1d[cw]

        def _pair_mean(a: np.ndarray, b: np.ndarray) -> np.ndarray:
            va = np.isfinite(a)
            vb = np.isfinite(b)
            cnt = va.astype(np.float64) + vb.astype(np.float64)
            s = np.where(va, a, 0.0) + np.where(vb, b, 0.0)
            return np.where(cnt > 0.0, s / np.maximum(cnt, 1.0), np.nan)[::-1]

        south = _pair_mean(v_ccw[..., 0], v_cw[..., 0])
        east = _pair_mean(v_ccw[..., 1], v_cw[..., 3])
        north = _pair_mean(v_ccw[..., 2], v_cw[..., 2])
        west = _pair_mean(v_ccw[..., 3], v_cw[..., 1])
        canvas = _render_triangle_tiles_numba(
            np.ascontiguousarray(south),
            np.ascontiguousarray(east),
            np.ascontiguousarray(north),
            np.ascontiguousarray(west),
            tile_px,
        )
        return colorize_scalar(canvas, cmap=cmap, transform=transform, background=background)

    if style == "quads":
        if tile_px % 2 != 0:
            raise ValueError("style='quads' requires an even tile_px >= 2")
        # Outgoing directions: 0=East, 1=North, 2=West, 3=South
        v = vals_1d[field.orbit_id][::-1]  # [H, W, 4]
        h, w, _ = v.shape
        out = np.empty((h * 2, w * 2), dtype=np.float64)
        out[0::2, 0::2] = v[..., 2]  # top-left: West
        out[0::2, 1::2] = v[..., 1]  # top-right: North
        out[1::2, 0::2] = v[..., 3]  # bottom-left: South
        out[1::2, 1::2] = v[..., 0]  # bottom-right: East
        if tile_px > 2:
            rep = tile_px // 2
            out = np.repeat(np.repeat(out, rep, axis=0), rep, axis=1)
        return colorize_scalar(out, cmap=cmap, transform=transform, background=background)

    raise ValueError(f"Unknown tile style {style!r}; expected 'triangles' or 'quads'")


# ---------------------------------------------------------------------------
# 6. Eisenstein Distortion-Free Rasterizers (Voronoi Hexagons & Dual Triangles)
# ---------------------------------------------------------------------------


@njit
def rasterize_eisenstein_vertices(values: np.ndarray, scale: int = 4, clip_hex: bool = True) -> np.ndarray:
    """Rasterize an image-oriented Eisenstein vertex array ``[H, W]`` as Voronoi hexagons.

    Each lattice point ``(a, b)`` maps to ``x = a - 0.5*b, y = (sqrt(3)/2)*b``.
    When ``clip_hex=True``, masks to the inscribed regular hexagon around the window center.
    Out-of-bounds pixels are filled with ``NaN``.
    """
    h, w = values.shape
    vals_up = values[::-1]
    ca = 0.5 * float(w - 1)
    cb = 0.5 * float(h - 1)
    hex_r = 0.5 * float(min(w - 1, h - 1))

    if clip_hex:
        x_min = -hex_r - 0.6
        x_max = hex_r + 0.6
        y_min = -SQRT3_2 * hex_r - 0.6
        y_max = SQRT3_2 * hex_r + 0.6
    else:
        cx_min = (0.0 - ca) - 0.5 * (float(h - 1) - cb)
        cx_max = (float(w - 1) - ca) - 0.5 * (0.0 - cb)
        cy_min = SQRT3_2 * (0.0 - cb)
        cy_max = SQRT3_2 * (float(h - 1) - cb)
        x_min, x_max = cx_min - 0.6, cx_max + 0.6
        y_min, y_max = cy_min - 0.6, cy_max + 0.6

    out_w = max(math.ceil((x_max - x_min) * scale), 1)
    out_h = max(math.ceil((y_max - y_min) * scale), 1)
    out = np.full((out_h, out_w), np.nan, dtype=np.float64)

    for py in range(out_h):
        y = y_max - (float(py) + 0.5) / float(scale)
        bf = y / SQRT3_2 + cb
        b0 = math.floor(bf)
        for px in range(out_w):
            x = x_min + (float(px) + 0.5) / float(scale)
            af = x + 0.5 * (bf - cb) + ca
            a0 = math.floor(af)
            best_d2 = 1.0e300
            best_a = -1
            best_b = -1
            for db in range(2):
                bb = b0 + db
                for da in range(2):
                    aa = a0 + da
                    cx = (float(aa) - ca) - 0.5 * (float(bb) - cb)
                    cy = SQRT3_2 * (float(bb) - cb)
                    d2 = (x - cx) * (x - cx) + (y - cy) * (y - cy)
                    if d2 < best_d2:
                        best_d2 = d2
                        best_a = aa
                        best_b = bb
            if 0 <= best_a < w and 0 <= best_b < h:
                if clip_hex:
                    ra = float(best_a) - ca
                    rb = float(best_b) - cb
                    if max(abs(ra), abs(rb), abs(ra - rb)) > hex_r + 1e-6:
                        continue
                out[py, px] = vals_up[best_b, best_a]
    return out


@njit
def rasterize_eisenstein_triangles(
    up: np.ndarray, down: np.ndarray, scale: int = 5, clip_hex: bool = True
) -> np.ndarray:
    """Rasterize image-oriented Eisenstein ``(up, down)`` dual triangle fields with true geometry.

    When ``clip_hex=True``, crops cleanly to the inscribed regular hexagon around the window center.
    """
    h, w = up.shape
    up_flip = up[::-1]
    down_flip = down[::-1]
    ca = 0.5 * float(w)
    cb = 0.5 * float(h)
    hex_r = 0.5 * float(min(w, h))

    if clip_hex:
        x_min = -hex_r
        x_max = hex_r
        y_min = -SQRT3_2 * hex_r
        y_max = SQRT3_2 * hex_r
    else:
        x_min = -ca - 0.5 * (float(h) - cb)
        x_max = (float(w) - ca) - 0.5 * (-cb)
        y_min = SQRT3_2 * (-cb)
        y_max = SQRT3_2 * (float(h) - cb)

    out_w = max(math.ceil((x_max - x_min) * scale), 1)
    out_h = max(math.ceil((y_max - y_min) * scale), 1)
    out = np.full((out_h, out_w), np.nan, dtype=np.float64)

    for py in range(out_h):
        y = y_max - (float(py) + 0.5) / float(scale)
        bf = y / SQRT3_2 + cb
        bi = math.floor(bf)
        if bi < 0 or bi >= h:
            continue
        fb = bf - float(bi)
        for px in range(out_w):
            x = x_min + (float(px) + 0.5) / float(scale)
            af = x + 0.5 * (bf - cb) + ca
            ai = math.floor(af)
            if ai < 0 or ai >= w:
                continue
            fa = af - float(ai)
            is_up = fa >= fb
            if clip_hex:
                ra = (float(ai) + (2.0 / 3.0 if is_up else 1.0 / 3.0)) - ca
                rb = (float(bi) + (1.0 / 3.0 if is_up else 2.0 / 3.0)) - cb
                if max(abs(ra), abs(rb), abs(ra - rb)) > hex_r:
                    continue
            out[py, px] = up_flip[bi, ai] if is_up else down_flip[bi, ai]
    return out


# ---------------------------------------------------------------------------
# 7. Notebook Display & Lossless Export Helpers
# ---------------------------------------------------------------------------


def contact_sheet(
    panels: Sequence[tuple[str, np.ndarray]],
    *,
    cols: int = 3,
    panel_size: float = 4.6,
    bg: str = "#101318",
    title_color: str = "#ebe6dd",
    suptitle: str | None = None,
) -> plt.Figure:
    """Display a clean grid of labeled RGB (or scalar) panels in a notebook."""
    n = len(panels)
    cols = max(1, min(cols, n))
    rows = math.ceil(n / cols)
    fig, axes = plt.subplots(rows, cols, figsize=(cols * panel_size, rows * panel_size), facecolor=bg)
    axes_flat = np.atleast_1d(axes).ravel()
    for ax in axes_flat:
        ax.set_facecolor(bg)
        ax.axis("off")

    for ax, (title, img) in zip(axes_flat, panels, strict=False):
        ax.imshow(img, interpolation="nearest")
        ax.set_title(title, color=title_color, fontsize=10, pad=6)

    if suptitle:
        fig.suptitle(suptitle, color=title_color, fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout()
    return fig


def blend_layers(
    base_rgb: np.ndarray,
    top_rgb: np.ndarray,
    *,
    mode: str = "screen",
    alpha: float = 1.0,
) -> np.ndarray:
    """Composite two aligned ``[0, 1]`` RGB images (e.g., lighting over a color field).

    ``mode``: ``"lerp"``, ``"screen"``, ``"multiply"``, ``"overlay"``, ``"soft_light"``,
    ``"add"``, or ``"diff"``.
    """
    a = np.clip(np.asarray(base_rgb, dtype=np.float64), 0.0, 1.0)
    b = np.clip(np.asarray(top_rgb, dtype=np.float64), 0.0, 1.0)
    if a.ndim == 2:
        a = np.stack([a, a, a], axis=-1)
    if b.ndim == 2:
        b = np.stack([b, b, b], axis=-1)

    if mode == "lerp":
        blended = b
    elif mode == "screen":
        blended = 1.0 - (1.0 - a) * (1.0 - b)
    elif mode == "multiply":
        blended = a * b
    elif mode == "overlay":
        blended = np.where(a < 0.5, 2.0 * a * b, 1.0 - 2.0 * (1.0 - a) * (1.0 - b))
    elif mode == "soft_light":
        blended = (1.0 - 2.0 * b) * a * a + 2.0 * b * a
    elif mode == "add":
        blended = a + b
    elif mode == "diff":
        blended = np.abs(a - b)
    else:
        raise ValueError(f"Unknown blend mode {mode!r}")

    t = float(np.clip(alpha, 0.0, 1.0))
    return np.clip((1.0 - t) * a + t * blended, 0.0, 1.0)


def plot_orbit_diagnostics(field: LatticeField, *, figsize: tuple[float, float] = (14, 3.8)) -> plt.Figure:
    """Plot log-period, log-area, and compactness distributions for tuning weights and bands."""
    cyc = field.stats.is_cycle
    fig, axes = plt.subplots(1, 3, figsize=figsize)
    if not np.any(cyc):
        for ax in axes:
            ax.text(0.5, 0.5, "No closed cycles", ha="center", va="center")
        return fig

    periods = field.stats.period[cyc]
    areas = field.stats.abs_area[cyc]
    compact = field.stats.compactness[cyc]

    axes[0].hist(np.log10(np.maximum(periods, 1)), bins=40, color="#c84b31", alpha=0.85)
    axes[0].set_title(f"Cycle log10(period)  (n={len(periods):,})")
    axes[0].set_xlabel("log10(period)")

    axes[1].hist(np.log10(np.maximum(areas, 0.5)), bins=40, color="#2d6a4f", alpha=0.85)
    axes[1].set_title("Cycle log10(|area|)")
    axes[1].set_xlabel("log10(|area|)")

    axes[2].hist(compact, bins=40, color="#3a6ea5", alpha=0.85)
    axes[2].set_title("Isoperimetric compactness (2*tau*|A|/P^2)")
    axes[2].set_xlabel("compactness")

    fig.tight_layout()
    return fig


def save_image(rgb: np.ndarray, path: str | Path) -> Path:
    """Save a ``[0, 1]`` float RGB image (or ``uint8`` array) as a lossless PNG."""
    dest = Path(path).expanduser()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if rgb.dtype == np.uint8:
        out = rgb
    else:
        out = format_image_255(np.asarray(rgb, dtype=np.float64))
    iio.imwrite(dest, out)
    return dest
