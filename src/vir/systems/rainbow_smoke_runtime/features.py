"""Bounded coordinate samples and optional exact bucket-population screening.

These empirical cost predictors never interpret the order DSL. Their private,
fixed sampling generators do not consume any artwork RNG stream. Statistics use
float64 on the actual stored coordinates, including when growth uses float32.
"""

from dataclasses import dataclass
from typing import cast

import numpy as np
from numpy.typing import NDArray

from vir.core.base.numeric_types import DoubleArray, FloatArray, LongArray, at1


@dataclass(frozen=True)
class PaletteFeatures:
    size: int
    extent: float
    duplicate_fraction: float = 0.0
    largest_exact_mass: float = 0.0
    grid32_max_mass: float = 0.0
    local_ratio: float = 0.0
    has_local_sample: bool = False
    eigen_ratio: float = 0.0
    unique_ratio: float = 0.0
    line: bool = False
    order_correlation: float = 0.0
    midpoint_ratio: float = 0.0
    median_jump: float = 0.0
    minimum_phase_duplicates: float = 0.0
    regular_axes: bool = False
    adjacent_exact_fraction: float = 0.0
    estimated_grid_work: float = 0.0
    exact_grid_work: float | None = None


def _rows(size: int, seed: int, limit: int) -> LongArray:
    edges = np.linspace(0, size, min(size, limit) + 1, dtype=np.int64)
    return edges[:-1] + np.random.default_rng(seed).integers(0, np.diff(edges))


def _eigenvalues(points: DoubleArray) -> DoubleArray:
    if len(points) < 2:
        return np.zeros(3, np.float64)
    return cast(DoubleArray, np.linalg.eigvalsh(np.cov(points.T)))


def _ratio(values: DoubleArray, position: int = 0) -> float:
    largest = at1(values, -1)
    return float(at1(values, position) / largest) if largest > 0 else 0.0


def _rank_correlation(values: DoubleArray, positions: DoubleArray) -> float:
    _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    ranks = (np.cumsum(counts) - 0.5 * counts)[inverse]
    ranks -= cast(np.float64, ranks.mean())
    positions = positions - cast(np.float64, positions.mean())
    numerator = float(cast(np.float64, np.dot(ranks, positions)))
    denominator = float(cast(np.float64, np.dot(ranks, ranks))) * float(cast(np.float64, np.dot(positions, positions)))
    return numerator / denominator**0.5 if denominator else 0.0


def _cell_ids(points: DoubleArray, side: int) -> LongArray:
    cells = np.clip(np.floor(points * side), 0, side - 1).astype(np.int64)
    return (cells[:, 0] * side + cells[:, 1]) * side + cells[:, 2]


def palette_features(colors: FloatArray, grid_side: int, *, sample_limit: int = 16384) -> PaletteFeatures:
    """Read full extrema and use at most 16,384 anchors per diagnostic stream."""
    if colors.ndim != 2 or colors.shape[1] != 3 or not len(colors):
        raise ValueError('Color selection requires a nonempty (N, 3) palette.')
    size = len(colors)
    low, high = (
        cast(FloatArray, colors.min(axis=0)).astype(np.float64),
        cast(FloatArray, colors.max(axis=0)).astype(np.float64),
    )
    if not np.isfinite(low).all() or not np.isfinite(high).all():
        raise ValueError('Color coordinates must be finite.')
    with np.errstate(over='ignore'):
        extent = float(cast(np.float64, (high - low).max()))
    # The selector routes these cases directly to trees. Avoid unstable diagnostics.
    if extent < 1e-150 or extent > 1e150:
        return PaletteFeatures(size=size, extent=extent)
    rows = _rows(size, 1138, sample_limit)
    sample = colors[rows].astype(np.float64)
    normalized = (sample - low) / extent
    eigenvalues = _eigenvalues(normalized)
    unique, counts = np.unique(sample, axis=0, return_counts=True)
    unique_eigenvalues = _eigenvalues((unique - low) / extent)
    ids = _cell_ids(normalized, 32)
    cells, cell_counts = np.unique(ids, return_counts=True)
    dominant = normalized[ids == at1(cells, int(cell_counts.argmax()))]
    local_ratio = 0.0
    if len(dominant) >= 8:
        local_scale = float(cast(np.float64, cast(DoubleArray, np.ptp(dominant, axis=0)).max())) or 1.0
        local_ratio = _ratio(_eigenvalues((dominant - cast(DoubleArray, dominant.min(axis=0))) / local_scale))
    jump_rows = rows[rows < size - 1]
    first, second = colors[jump_rows].astype(np.float64), colors[jump_rows + 1].astype(np.float64)
    jumps = cast(DoubleArray, np.linalg.norm((second - first) / extent, axis=1))
    adjacent = ((first - low) / extent + (second - low) / extent) / 2
    palette_variance = float(cast(np.float64, cast(DoubleArray, np.var(normalized, axis=0)).sum()))
    midpoint_variance = (
        float(cast(np.float64, cast(DoubleArray, np.var(adjacent, axis=0)).sum())) if len(adjacent) else 0.0
    )
    phases = np.array_split(normalized, min(8, len(normalized)))
    positions = np.arange(len(rows), dtype=np.float64)
    _, grid_counts = np.unique(_cell_ids(normalized, grid_side), return_counts=True)
    masses = grid_counts / len(sample)
    pair_mass = float(cast(np.float64, np.dot(masses, masses)))
    probability = max(0.0, (len(sample) * pair_mass - 1) / max(1, len(sample) - 1))
    support_rows = _rows(size, 1933, sample_limit)
    support = colors[support_rows].astype(np.float64)
    regular_axes = True
    for dimension in range(3):
        levels = np.unique(support[:, dimension])
        gaps = np.diff(levels)
        mean_gap = float(at1(levels, -1) - at1(levels, 0)) / max(1, len(gaps))
        deviation = float(cast(np.float64, np.abs(gaps / mean_gap - 1).max())) if mean_gap else 0.0
        regular_axes &= 2 <= len(levels) <= 128 and deviation <= 1e-8
    following = np.minimum(support_rows + 1, size - 1)
    repeats = cast(
        NDArray[np.bool_],
        np.all(cast(NDArray[np.bool_], colors[support_rows] == colors[following]), axis=1)
        & (support_rows != following),
    )
    return PaletteFeatures(
        size=size,
        extent=extent,
        duplicate_fraction=1 - len(unique) / len(sample),
        largest_exact_mass=float(cast(np.int64, counts.max())) / len(sample),
        grid32_max_mass=float(cast(np.int64, cell_counts.max())) / len(sample),
        local_ratio=local_ratio,
        has_local_sample=len(dominant) >= 8,
        eigen_ratio=_ratio(eigenvalues),
        unique_ratio=_ratio(unique_eigenvalues),
        line=bool(at1(eigenvalues, -1) > 0) and _ratio(eigenvalues, 1) < 0.01,
        order_correlation=max(abs(_rank_correlation(normalized[:, d], positions)) for d in range(3)),
        midpoint_ratio=midpoint_variance / palette_variance if palette_variance else 0.0,
        median_jump=float(cast(np.float64, np.median(jumps))) if len(jumps) else 0.0,
        minimum_phase_duplicates=min(1 - len(np.unique(part, axis=0)) / len(part) for part in phases),
        regular_axes=regular_axes,
        adjacent_exact_fraction=float(cast(np.float64, np.mean(repeats))),
        estimated_grid_work=(size - 1) * probability / 2,
    )


def exact_grid_work(colors: FloatArray, side: int, starts_count: int) -> float:
    """Count own-cell comparisons for insertion-only growth, excluding seed pairs.

    Use a chunked int32 address array and sorting, without allocating dense heads.
    This is a full-population check, not a constant-size sampling promise.
    """
    if not 1 <= side <= 512:
        raise ValueError('Population screening requires a grid side through 512.')
    origin = cast(FloatArray, colors.min(axis=0)).astype(np.float64)
    padding = 1e-6 if colors.dtype == np.float32 else 1e-12
    width = (
        max(float(cast(np.float64, (cast(FloatArray, colors.max(axis=0)).astype(np.float64) - origin).max())), padding)
        / side
    )
    addresses: NDArray[np.int32] = np.empty(len(colors), np.int32)
    for begin in range(0, len(colors), 262144):
        end = min(len(colors), begin + 262144)
        cells = np.clip(np.floor((colors[begin:end] - origin) / width), 0, side - 1).astype(np.int32)
        addresses[begin:end] = (cells[:, 0] * side + cells[:, 1]) * side + cells[:, 2]
    _, seed_counts = np.unique(addresses[:starts_count], return_counts=True)
    _, counts = np.unique(addresses, return_counts=True)
    pairs = (int(cast(np.int64, np.dot(counts, counts))) - len(colors)) // 2
    seed_pairs = (int(cast(np.int64, np.dot(seed_counts, seed_counts))) - min(starts_count, len(colors))) // 2
    return (pairs - seed_pairs) / len(colors)
