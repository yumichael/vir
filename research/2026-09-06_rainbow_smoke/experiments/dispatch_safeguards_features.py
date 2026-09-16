"""Bounded coordinate-support diagnostics for compacting-grid selection research."""

import numpy as np


def compaction_support(colors, sample_size=16384):
    """Read exact computed coordinates; approximately even spacing is only a performance predictor."""
    edges = np.linspace(0, len(colors), min(len(colors), sample_size) + 1, dtype=np.int64)
    rows = edges[:-1] + np.random.default_rng(1933).integers(0, np.diff(edges))
    sample = colors[rows]
    axes = []
    for axis in sample.T:
        levels = np.unique(axis)
        gaps = np.diff(levels)
        extent = float(levels[-1] - levels[0])
        mean_gap = extent / max(1, len(gaps))
        axes.append(
            dict(
                distinct_levels=len(levels),
                extent=extent,
                gap_quantiles=np.quantile(gaps, [0, 0.5, 1]).tolist() if len(gaps) else [0, 0, 0],
                relative_gap_deviation=float(np.max(np.abs(gaps / mean_gap - 1))) if mean_gap else 0.0,
            )
        )
    distinct = len(np.unique(sample, axis=0))
    joint_capacity = int(np.prod([axis['distinct_levels'] for axis in axes], dtype=np.int64))
    following = np.minimum(rows + 1, len(colors) - 1)
    repeats = np.all(colors[rows] == colors[following], axis=1) & (rows != following)
    return dict(
        sample_size=len(sample),
        distinct_rows=distinct,
        axes=axes,
        sampled_cartesian_coverage=distinct / joint_capacity,
        adjacent_exact_fraction=float(np.mean(repeats)),
        phase_adjacent_exact_fractions=[float(np.mean(part)) for part in np.array_split(repeats, min(8, len(repeats)))],
    )
