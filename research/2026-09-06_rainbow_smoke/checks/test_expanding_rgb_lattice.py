"""Exact fallback oracles, including a sparse startup and expensive late empty regions."""

import numpy as np
import pytest


@pytest.mark.parametrize('metric', (1.0, 2.0, np.inf))
def test_expansion_matches_exhaustive_search_with_ties_and_jitter(metric):
    from expanding_rgb_lattice import lattice_class

    cells = np.indices((32, 32, 32)).reshape(3, -1).T
    rng = np.random.default_rng(719)
    points = cells * (8 / 255) + rng.random(cells.shape) * 1e-9
    index = lattice_class(distance_metric=metric, scan_divisor=1000, instrument=True)(points, 32, 1e-9)
    active = np.flatnonzero(np.min(cells, axis=1) >= 24)
    labels = rng.permutation(len(active)).astype(np.int32)
    for row, label in zip(active, labels, strict=True):
        index.activate(row, label)
    for cell in ([0, 0, 0], [0, 15, 31], [31, 0, 31]):
        query = int((cell[0] * 32 + cell[1]) * 32 + cell[2])
        distances = np.zeros(len(active))
        for d in range(3):
            delta = np.abs(points[active, d] - points[query, d])
            if metric == 2:
                distances += delta * delta
            elif metric == 1:
                distances += delta
            else:
                distances = np.maximum(distances, delta)
        expected = min(range(len(active)), key=lambda i: (distances[i], labels[i], active[i]))
        label, point = index.nearest(query)
        assert label == labels[expected]
        np.testing.assert_array_equal(point, points[active[expected]])
    assert index.stats[3] == 3
    assert index.stats[6] >= 3
    assert index.stats[8] == 0


def test_sparse_startup_retains_bounded_linear_fallback():
    from expanding_rgb_lattice import lattice_class

    points = np.array([[0, 0, 0], [248, 248, 248]], dtype=float) / 255
    index = lattice_class(instrument=True)(points, 32, 0)
    index.activate(0, 7)
    assert index.nearest(1)[0] == 7
    assert index.stats[8] == 1
    assert index.stats[5] == 1


def test_counted_original_fallback_reports_exhaustive_comparisons():
    from expanding_rgb_lattice import lattice_class

    points = np.array([[0, 0, 0], [248, 248, 248]], dtype=float) / 255
    index = lattice_class(instrument=True, expand=False)(points, 32, 0)
    index.activate(0, 7)
    assert index.nearest(1)[0] == 7
    assert index.stats[8] == 1
    assert index.stats[5] == 1
    assert index.stats[6] == 0


def test_nominal_shell_ties_use_labels_after_expansion():
    from expanding_rgb_lattice import lattice_class

    cells = np.array([[0, 24, 24], [24, 0, 24], [24, 24, 0], [0, 0, 0]])
    index = lattice_class(scan_divisor=100000, instrument=True)(cells * (8 / 255), 32, 0)
    for row, label in enumerate([19, 3, 11]):
        index.activate(row, label)
    assert index.nearest(3)[0] == 3
    assert index.stats[6] == 1
