"""Composable orbit metrics, directional reducers, and scalar tone transforms.

Every metric accepts either a string name (see :data:`ORBIT_METRICS`) or a callable
``(stats: OrbitStats) -> np.ndarray``. Every transform works both directly on an
array (``normalize_log(arr)``) and as a configured callable
(``normalize_log(gain=2.0)``) that can be passed into high-level renderers.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np

from vir.core.base.math import sawtooth, tau

from .solver import LatticeField, OrbitStats

OrbitMetricFn = Callable[[OrbitStats], np.ndarray]
OrbitMetricSpec = str | OrbitMetricFn
ReducerFn = Callable[[np.ndarray, np.ndarray], np.ndarray]
ReducerSpec = str | ReducerFn
TransformFn = Callable[[np.ndarray], np.ndarray]


# ---------------------------------------------------------------------------
# 1. Orbit Metrics & Weight Builders
# ---------------------------------------------------------------------------


def _hash_ids(n: int, seed: int = 0) -> np.ndarray:
    """Deterministic splitmix64-style hash mapping orbit IDs to [0, 1)."""
    offset = (int(seed) * 0x9E3779B97F4A7C15 + 1) & 0xFFFFFFFFFFFFFFFF
    x = np.arange(n, dtype=np.uint64) + np.uint64(offset)
    with np.errstate(over="ignore"):
        x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        x = x ^ (x >> np.uint64(31))
    return (x >> np.uint64(11)).astype(np.float64) * (1.0 / float(1 << 53))


ORBIT_METRICS: dict[str, OrbitMetricFn] = {
    "ones": lambda s: np.ones(len(s), dtype=np.float64),
    "is_cycle": lambda s: s.is_cycle.astype(np.float64),
    "is_unresolved": lambda s: s.is_unresolved.astype(np.float64),
    "period": lambda s: s.period.astype(np.float64),
    "log_period": lambda s: np.log1p(s.period.astype(np.float64)),
    "sqrt_period": lambda s: np.sqrt(s.period.astype(np.float64)),
    "inv_period": lambda s: 1.0 / np.maximum(s.period.astype(np.float64), 1.0),
    "inv_log_period": lambda s: 1.0 / np.maximum(np.log1p(s.period.astype(np.float64)), 1.0),
    "prime_hits": lambda s: s.prime_hits.astype(np.float64),
    "log_prime_hits": lambda s: np.log1p(s.prime_hits.astype(np.float64)),
    "ramified_hits": lambda s: s.ramified_hits.astype(np.float64),
    "inert_hits": lambda s: s.inert_hits.astype(np.float64),
    "split_hits": lambda s: s.split_hits.astype(np.float64),
    "prime_density": lambda s: s.prime_density.copy(),
    "mean_free_path": lambda s: s.mean_free_path.copy(),
    "log_mean_free_path": lambda s: np.log1p(s.mean_free_path),
    "area": lambda s: s.abs_area.copy(),
    "abs_area": lambda s: s.abs_area.copy(),
    "signed_area": lambda s: s.signed_area.copy(),
    "area_sign": lambda s: np.sign(s.signed_area),
    "log_area": lambda s: np.log1p(s.abs_area),
    "sqrt_area": lambda s: np.sqrt(s.abs_area),
    "inv_area": lambda s: np.where(s.abs_area >= 1e-12, 1.0 / np.where(s.abs_area >= 1e-12, s.abs_area, 1.0), 0.0),
    "inv_sqrt_area": lambda s: np.where(
        s.abs_area >= 1e-12, 1.0 / np.sqrt(np.where(s.abs_area >= 1e-12, s.abs_area, 1.0)), 0.0
    ),
    "compactness": lambda s: s.compactness.copy(),
    "centroid_radius": lambda s: np.hypot(s.centroid_x, s.centroid_y),
    "centroid_angle": lambda s: (np.arctan2(s.centroid_y, s.centroid_x) % tau) / tau,
    "radius_mean": lambda s: s.radius_mean.copy(),
    "radius_min": lambda s: s.radius_min.copy(),
    "radius_max": lambda s: s.radius_max.copy(),
    "radial_span": lambda s: s.radial_span.copy(),
    "log_radial_span": lambda s: np.log1p(s.radial_span),
    "bbox_width": lambda s: (s.bbox_max_a - s.bbox_min_a).astype(np.float64),
    "bbox_height": lambda s: (s.bbox_max_b - s.bbox_min_b).astype(np.float64),
    "bbox_aspect": lambda s: (
        np.maximum(s.bbox_max_a - s.bbox_min_a, s.bbox_max_b - s.bbox_min_b).astype(np.float64)
        / np.maximum(np.minimum(s.bbox_max_a - s.bbox_min_a, s.bbox_max_b - s.bbox_min_b).astype(np.float64), 1.0)
    ),
    "exit_angle": lambda s: s.exit_angle.copy(),
    "exit_angle_norm": lambda s: np.where(np.isnan(s.exit_angle), np.nan, (s.exit_angle % tau) / tau),
    "universe_mask": lambda s: s.universe_mask.astype(np.float64),
    "is_bridged": lambda s: (s.universe_mask == 3).astype(np.float64),
    "orbit_hash": lambda s: _hash_ids(len(s), seed=0),
}


def resolve_orbit_metric(metric: OrbitMetricSpec, field_or_stats: LatticeField | OrbitStats) -> np.ndarray:
    """Evaluate a named or callable orbit metric to a 1D ``float64`` array of shape ``(n_orbits,)``."""
    stats = field_or_stats.stats if isinstance(field_or_stats, LatticeField) else field_or_stats
    if isinstance(metric, str):
        if metric not in ORBIT_METRICS:
            names = ", ".join(sorted(ORBIT_METRICS))
            raise ValueError(f"Unknown orbit metric {metric!r}. Available: {names}")
        out = np.asarray(ORBIT_METRICS[metric](stats), dtype=np.float64)
    else:
        out = np.asarray(metric(stats), dtype=np.float64)
    expected = (len(stats),)
    if out.shape != expected:
        raise ValueError(f"Orbit metric must have shape {expected}, got {out.shape}")
    return out


def orbit_hash_metric(seed: int = 0) -> OrbitMetricFn:
    """Deterministic pseudo-random value in [0, 1) per orbit ID (for mosaic coloring)."""

    def _fn(stats: OrbitStats) -> np.ndarray:
        return _hash_ids(len(stats), seed=seed)

    return _fn


def power_weight(metric: OrbitMetricSpec = "period", power: float = -1.0, offset: float = 0.0) -> OrbitMetricFn:
    """Return ``(metric + offset) ** power`` per orbit.

    Preserves negative bases for negative integer powers (mapping near-zero bases
    with ``|base| < 1e-12`` to ``0.0``). For fractional powers, non-positive bases
    map to ``0.0`` (avoiding large spikes when ``power < 0``).
    """
    p = float(power)
    is_int_power = p.is_integer()

    def _fn(stats: OrbitStats) -> np.ndarray:
        shifted = resolve_orbit_metric(metric, stats) + float(offset)
        if not is_int_power:
            if p < 0.0:
                pos = shifted >= 1e-12
                safe = np.where(pos, shifted, 1.0)
                return np.where(pos, np.power(safe, p), 0.0)
            return np.power(np.maximum(shifted, 0.0), p)
        if p < 0.0:
            nonzero = np.abs(shifted) >= 1e-12
            safe = np.where(nonzero, shifted, 1.0)
            return np.where(nonzero, np.power(safe, p), 0.0)
        return np.power(shifted, p)

    return _fn


def log_weight(metric: OrbitMetricSpec = "period", *, scale: float = 1.0, offset: float = 1.0) -> OrbitMetricFn:
    """Return ``np.log(offset + scale * metric)`` per orbit (``NaN`` where non-positive)."""

    def _fn(stats: OrbitStats) -> np.ndarray:
        arg = float(offset) + float(scale) * resolve_orbit_metric(metric, stats)
        positive = arg > 0.0
        return np.where(positive, np.log(np.where(positive, arg, 1.0)), np.nan)

    return _fn


def band_mask(
    metric: OrbitMetricSpec = "period",
    lo: float = -np.inf,
    hi: float = np.inf,
    *,
    weight: OrbitMetricSpec = "ones",
) -> OrbitMetricFn:
    """Hard bandpass weight: equals ``weight`` where ``lo <= metric < hi``, else 0."""

    def _fn(stats: OrbitStats) -> np.ndarray:
        vals = resolve_orbit_metric(metric, stats)
        w = resolve_orbit_metric(weight, stats)
        return np.where((vals >= lo) & (vals < hi), w, 0.0)

    return _fn


def smooth_band(
    metric: OrbitMetricSpec = "log_period",
    center: float = 4.0,
    width: float = 1.5,
    *,
    weight: OrbitMetricSpec = "ones",
) -> OrbitMetricFn:
    """Gaussian soft bandpass weight centered at ``center`` with standard deviation ``width``."""

    def _fn(stats: OrbitStats) -> np.ndarray:
        vals = resolve_orbit_metric(metric, stats)
        w = resolve_orbit_metric(weight, stats)
        z = (vals - center) / max(width, 1e-9)
        return w * np.exp(-0.5 * z * z)

    return _fn


def cycle_filter_band(metric: OrbitMetricSpec = "period", lo: float = -np.inf, hi: float = np.inf) -> OrbitMetricFn:
    """Return a boolean mask of cycles whose ``metric`` lies in ``[lo, hi)``."""

    def _fn(stats: OrbitStats) -> np.ndarray:
        vals = resolve_orbit_metric(metric, stats)
        return stats.is_cycle & (vals >= lo) & (vals < hi)

    return _fn


def combine_metrics(
    m1: OrbitMetricSpec,
    m2: OrbitMetricSpec,
    op: str | Callable[[np.ndarray, np.ndarray], np.ndarray] = "mul",
) -> OrbitMetricFn:
    """Combine two orbit metrics via ``'mul'``, ``'add'``, ``'sub'``, ``'div'``, or a callable."""

    def _fn(stats: OrbitStats) -> np.ndarray:
        a = resolve_orbit_metric(m1, stats)
        b = resolve_orbit_metric(m2, stats)
        if callable(op):
            return np.asarray(op(a, b), dtype=np.float64)
        if op == "mul":
            return a * b
        if op == "add":
            return a + b
        if op == "sub":
            return a - b
        if op == "div":
            return a / np.where(np.abs(b) > 1e-12, b, np.nan)
        raise ValueError(f"Unknown combine op {op!r}")

    return _fn


# ---------------------------------------------------------------------------
# 2. Masked Reducers (collapsing directions at a vertex or edges on a square)
# ---------------------------------------------------------------------------


def _reduce_masked(values: np.ndarray, mask: np.ndarray, reduce: ReducerSpec) -> np.ndarray:
    """Reduce ``values[..., K]`` along the last axis using boolean ``mask[..., K]``."""
    if callable(reduce):
        return np.asarray(reduce(values, mask), dtype=np.float64)

    valid = mask & np.isfinite(values)
    counts = np.sum(valid, axis=-1)
    has_any = counts > 0

    if reduce == "count":
        return counts.astype(np.float64)

    if reduce == "sum":
        out = np.sum(np.where(valid, values, 0.0), axis=-1)
        return np.where(has_any, out, np.nan)

    if reduce == "mean":
        s = np.sum(np.where(valid, values, 0.0), axis=-1)
        return np.where(has_any, s / np.maximum(counts, 1), np.nan)

    if reduce == "min":
        out = np.min(np.where(valid, values, np.inf), axis=-1)
        return np.where(has_any, out, np.nan)

    if reduce == "max":
        out = np.max(np.where(valid, values, -np.inf), axis=-1)
        return np.where(has_any, out, np.nan)

    if reduce == "ptp":
        lo = np.min(np.where(valid, values, np.inf), axis=-1)
        hi = np.max(np.where(valid, values, -np.inf), axis=-1)
        return np.where(has_any, hi - lo, np.nan)

    if reduce == "std":
        s = np.sum(np.where(valid, values, 0.0), axis=-1)
        mean = s / np.maximum(counts, 1)
        diff2 = np.where(valid, (values - mean[..., None]) ** 2, 0.0)
        return np.where(has_any, np.sqrt(np.sum(diff2, axis=-1) / np.maximum(counts, 1)), np.nan)

    if reduce == "rms":
        s2 = np.sum(np.where(valid, values * values, 0.0), axis=-1)
        return np.where(has_any, np.sqrt(s2 / np.maximum(counts, 1)), np.nan)

    if reduce == "geom_mean":
        nonneg = valid & (values >= 0.0)
        n_counts = np.sum(nonneg, axis=-1)
        has_zero = np.any(nonneg & (values == 0.0), axis=-1)
        pos_valid = nonneg & (values > 0.0)
        log_s = np.sum(np.where(pos_valid, np.log(np.where(pos_valid, values, 1.0)), 0.0), axis=-1)
        gm = np.exp(log_s / np.maximum(n_counts, 1))
        return np.where(n_counts == 0, np.nan, np.where(has_zero, 0.0, gm))

    if reduce == "harmonic_mean":
        nonneg = valid & (values >= 0.0)
        n_counts = np.sum(nonneg, axis=-1)
        has_zero = np.any(nonneg & (values == 0.0), axis=-1)
        pos_valid = nonneg & (values > 0.0)
        inv_s = np.sum(np.where(pos_valid, 1.0 / np.where(pos_valid, values, 1.0), 0.0), axis=-1)
        safe_inv_s = np.where(inv_s > 0.0, inv_s, 1.0)
        hm = n_counts / safe_inv_s
        return np.where(n_counts == 0, np.nan, np.where(has_zero, 0.0, hm))

    if reduce == "median":
        out = np.full(values.shape[:-1], np.nan, dtype=np.float64)
        if np.any(has_any):
            masked = np.where(valid[has_any], values[has_any], np.nan)
            out[has_any] = np.nanmedian(masked, axis=-1)
        return out

    if reduce == "lse":
        m = np.max(np.where(valid, values, -np.inf), axis=-1)
        shifted = np.where(valid, np.exp(np.where(valid, values - m[..., None], 0.0)), 0.0)
        return np.where(has_any, m + np.log(np.maximum(np.sum(shifted, axis=-1), 1e-300)), np.nan)

    if reduce == "first":
        idx = np.argmax(valid, axis=-1)
        chosen = np.take_along_axis(values, idx[..., None], axis=-1)[..., 0]
        return np.where(has_any, chosen, np.nan)

    if reduce == "circular_mean":
        cx = np.sum(np.where(valid, np.cos(values), 0.0), axis=-1)
        cy = np.sum(np.where(valid, np.sin(values), 0.0), axis=-1)
        defined = has_any & (np.hypot(cx, cy) > 1e-12)
        return np.where(defined, np.arctan2(cy, cx), np.nan)

    raise ValueError(
        f"Unknown reducer {reduce!r}. Choose from: min, max, mean, sum, std, rms, ptp, "
        "median, geom_mean, harmonic_mean, lse, count, first, circular_mean, or pass a callable."
    )


# ---------------------------------------------------------------------------
# 3. Composable Scalar Transforms / Tone Curves
# ---------------------------------------------------------------------------


def _make_transform(fn: Callable[..., np.ndarray], arr: np.ndarray | None, **kwargs: Any) -> Any:
    if arr is not None:
        return fn(np.asarray(arr, dtype=np.float64), **kwargs)

    def _bound(x: np.ndarray) -> np.ndarray:
        return fn(np.asarray(x, dtype=np.float64), **kwargs)

    return _bound


def _finite_bounds(arr: np.ndarray, q_lo: float = 0.0, q_hi: float = 1.0) -> tuple[float, float]:
    vals = arr[np.isfinite(arr)]
    if vals.size == 0:
        return 0.0, 1.0
    if q_lo <= 0.0 and q_hi >= 1.0:
        lo, hi = float(vals.min()), float(vals.max())
    else:
        lo = float(np.quantile(vals, q_lo))
        hi = float(np.quantile(vals, q_hi))
    if hi <= lo:
        return lo, lo + 1.0
    return lo, hi


def _normalize_linear_impl(arr: np.ndarray, *, lo: float | None = None, hi: float | None = None) -> np.ndarray:
    auto_lo, auto_hi = _finite_bounds(arr)
    a = auto_lo if lo is None else float(lo)
    b = auto_hi if hi is None else float(hi)
    span = max(b - a, 1e-12)
    return np.clip((arr - a) / span, 0.0, 1.0)


def normalize_linear(arr: np.ndarray | None = None, *, lo: float | None = None, hi: float | None = None):
    """Linearly rescale finite values to ``[0, 1]``."""
    return _make_transform(_normalize_linear_impl, arr, lo=lo, hi=hi)


def _normalize_log_impl(arr: np.ndarray, *, gain: float = 1.0, q_hi: float = 0.995) -> np.ndarray:
    shifted = np.maximum(arr, 0.0)
    logged = np.log1p(gain * shifted)
    _, hi = _finite_bounds(logged, 0.0, q_hi)
    return np.clip(logged / max(hi, 1e-12), 0.0, 1.0)


def normalize_log(arr: np.ndarray | None = None, *, gain: float = 1.0, q_hi: float = 0.995):
    """Logarithmic compression ``log1p(gain * max(x, 0))`` rescaled to ``[0, 1]``."""
    return _make_transform(_normalize_log_impl, arr, gain=gain, q_hi=q_hi)


def _normalize_symlog_impl(arr: np.ndarray, *, linthresh: float = 1.0, q: float = 0.995) -> np.ndarray:
    t = max(float(linthresh), 1e-12)
    mapped = np.sign(arr) * np.log1p(np.abs(arr) / t)
    vals = np.abs(mapped[np.isfinite(mapped)])
    scale = float(np.quantile(vals, q)) if vals.size > 0 else 1.0
    scale = max(scale, 1e-12)
    return np.clip(0.5 + 0.5 * (mapped / scale), 0.0, 1.0)


def normalize_symlog(arr: np.ndarray | None = None, *, linthresh: float = 1.0, q: float = 0.995):
    """Symmetric log normalization centered at 0.5 (for signed fields like winding)."""
    return _make_transform(_normalize_symlog_impl, arr, linthresh=linthresh, q=q)


def _normalize_asinh_impl(arr: np.ndarray, *, scale: float = 1.0, q: float = 0.995, signed: bool = True) -> np.ndarray:
    s = max(float(scale), 1e-12)
    mapped = np.arcsinh(arr / s)
    if signed:
        vals = np.abs(mapped[np.isfinite(mapped)])
        hi = float(np.quantile(vals, q)) if vals.size > 0 else 1.0
        return np.clip(0.5 + 0.5 * (mapped / max(hi, 1e-12)), 0.0, 1.0)
    lo, hi = _finite_bounds(mapped, 0.0, q)
    return np.clip((mapped - lo) / max(hi - lo, 1e-12), 0.0, 1.0)


def normalize_asinh(arr: np.ndarray | None = None, *, scale: float = 1.0, q: float = 0.995, signed: bool = True):
    """Smooth ``arcsinh`` compression (works for both signed and non-negative fields)."""
    return _make_transform(_normalize_asinh_impl, arr, scale=scale, q=q, signed=signed)


def _normalize_quantile_impl(arr: np.ndarray, *, lo: float = 0.005, hi: float = 0.995) -> np.ndarray:
    q0, q1 = _finite_bounds(arr, lo, hi)
    return np.clip((arr - q0) / max(q1 - q0, 1e-12), 0.0, 1.0)


def normalize_quantile(arr: np.ndarray | None = None, *, lo: float = 0.005, hi: float = 0.995):
    """Robust percentile-clipped linear normalization to ``[0, 1]``."""
    return _make_transform(_normalize_quantile_impl, arr, lo=lo, hi=hi)


def _normalize_signed_quantile_impl(arr: np.ndarray, *, q: float = 0.99) -> np.ndarray:
    vals = np.abs(arr[np.isfinite(arr)])
    scale = float(np.quantile(vals, q)) if vals.size > 0 else 1.0
    scale = max(scale, 1e-12)
    return np.clip(0.5 + 0.5 * (arr / scale), 0.0, 1.0)


def normalize_signed_quantile(arr: np.ndarray | None = None, *, q: float = 0.99):
    """Zero-centered symmetric percentile normalization mapping ``[-s, +s] -> [0, 1]``."""
    return _make_transform(_normalize_signed_quantile_impl, arr, q=q)


def _normalize_rank_impl(arr: np.ndarray) -> np.ndarray:
    """Histogram equalization: map finite values to their tie-aware empirical rank in ``[0, 1]``."""
    out = np.full_like(arr, np.nan, dtype=np.float64)
    mask = np.isfinite(arr)
    vals = arr[mask]
    if vals.size == 0:
        return out
    _, inverse, counts = np.unique(vals, return_inverse=True, return_counts=True)
    if counts.size == 1:
        out[mask] = 0.0
        return out
    cum = np.cumsum(counts, dtype=np.float64)
    mid = (cum - counts) + 0.5 * (counts - 1.0)
    span = mid[-1] - mid[0]
    group_ranks = (mid - mid[0]) / span
    out[mask] = group_ranks[inverse]
    return out


def normalize_rank(arr: np.ndarray | None = None):
    """Histogram-equalizing rank transform (brings out subtle heavy-tailed detail)."""
    return _make_transform(_normalize_rank_impl, arr)


def _normalize_power_impl(arr: np.ndarray, *, gamma: float = 0.5) -> np.ndarray:
    return np.power(np.clip(arr, 0.0, 1.0), float(gamma))


def normalize_power(arr: np.ndarray | None = None, *, gamma: float = 0.5):
    """Gamma / power curve on ``[0, 1]`` values."""
    return _make_transform(_normalize_power_impl, arr, gamma=gamma)


def _wrap_cyclic_impl(arr: np.ndarray, *, cycles: float = 4.0, phase: float = 0.0) -> np.ndarray:
    return np.mod(arr * float(cycles) + float(phase), 1.0)


def wrap_cyclic(arr: np.ndarray | None = None, *, cycles: float = 4.0, phase: float = 0.0):
    """Repeat a ``[0, 1]`` field ``cycles`` times modulo 1 (great with cyclic colormaps)."""
    return _make_transform(_wrap_cyclic_impl, arr, cycles=cycles, phase=phase)


def _sawtooth_wrap_impl(arr: np.ndarray, *, cycles: float = 4.0, phase: float = 0.0) -> np.ndarray:
    wrapped = np.mod(arr * float(cycles) + float(phase), 1.0)
    return np.asarray(sawtooth(wrapped), dtype=np.float64)


def sawtooth_wrap(arr: np.ndarray | None = None, *, cycles: float = 4.0, phase: float = 0.0):
    """Triangle-wave mirror wrap (seam-free repetition for non-cyclic colormaps)."""
    return _make_transform(_sawtooth_wrap_impl, arr, cycles=cycles, phase=phase)


def _modulo_transform_impl(arr: np.ndarray, *, k: int = 2) -> np.ndarray:
    kk = max(int(k), 2)
    return np.mod(np.round(arr), kk) / float(kk - 1)


def modulo_transform(arr: np.ndarray | None = None, *, k: int = 2):
    """Integer modulo ``k`` parity mapped to ``[0, 1]`` (``k=2`` gives crisp XOR fill)."""
    return _make_transform(_modulo_transform_impl, arr, k=k)


def _sigmoid_contrast_impl(arr: np.ndarray, *, gain: float = 6.0, center: float = 0.5) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-float(gain) * (arr - float(center))))


def sigmoid_contrast(arr: np.ndarray | None = None, *, gain: float = 6.0, center: float = 0.5):
    """S-curve contrast enhancement around ``center``."""
    return _make_transform(_sigmoid_contrast_impl, arr, gain=gain, center=center)


def _smoothstep_impl(arr: np.ndarray, *, lo: float = 0.0, hi: float = 1.0) -> np.ndarray:
    t = np.clip((arr - float(lo)) / max(float(hi - lo), 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def smoothstep(arr: np.ndarray | None = None, *, lo: float = 0.0, hi: float = 1.0):
    """Cubic Hermite smoothstep between ``lo`` and ``hi``."""
    return _make_transform(_smoothstep_impl, arr, lo=lo, hi=hi)


def compose_transforms(*transforms: TransformFn) -> TransformFn:
    """Chain multiple transforms left-to-right into a single callable."""

    def _composed(arr: np.ndarray) -> np.ndarray:
        out = np.asarray(arr, dtype=np.float64)
        for fn in transforms:
            out = np.asarray(fn(out), dtype=np.float64)
        return out

    return _composed
