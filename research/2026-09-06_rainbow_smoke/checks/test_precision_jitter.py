"""Optional isolated checks for float32 research storage, ties, and cell boundaries."""

import importlib

import numpy as np
import pytest


@pytest.fixture(scope='module')
def indexes():
    import precision_jitter_sources as sources

    loader = sources.install()
    modules = {
        name: importlib.import_module(name)
        for name in ('lattice_boundary_indexes', 'adaptive_color_indexes', 'bucket_octree', 'expanding_rgb_lattice')
    }
    yield modules
    import sys

    sys.meta_path.remove(loader)


@pytest.mark.parametrize('metric', [1, 2, np.inf])
def test_float32_dynamic_exact_queries(indexes, metric):
    from precision_jitter_reference import brute_class

    palette = np.array([[0, 0, 0], [1, 1, 1]], np.float32)
    factories = [
        indexes['lattice_boundary_indexes'].get_grid_class('grid', metric, grid_side=8),
        indexes['adaptive_color_indexes'].hierarchy_class(metric),
    ]
    for factory in factories:
        actual, reference = factory(palette, 48), brute_class(np.float32, metric)(palette, 48)
        assert actual.points.dtype == np.float32
        rng = np.random.default_rng(90271)
        for step in range(240):
            label = int(rng.integers(48))
            if step % 5 == 0 and reference.active[label]:
                actual.remove(label)
                reference.remove(label)
            else:
                point = rng.integers(0, 9, 3).astype(np.float32) / np.float32(8)
                actual[label] = reference[label] = point
            query = rng.integers(0, 9, 3).astype(np.float32) / np.float32(8)
            assert actual.nearest(query)[0] == reference.nearest(query)[0]
        assert len(actual) == len(reference)


@pytest.mark.parametrize('metric', [1, 2, np.inf])
def test_float32_lattice(indexes, metric):
    from precision_jitter_reference import brute_class

    rng = np.random.default_rng(712)
    points = np.indices((8, 8, 8)).reshape(3, -1).T.astype(np.float64) * (32 / 255)
    points += rng.random(points.shape) * 1e-9
    points = points.astype(np.float32)
    rng.shuffle(points)
    actual = indexes['expanding_rgb_lattice'].lattice_class(distance_metric=metric)(points, 8, 1e-9)
    reference = brute_class(np.float32, metric)(points, len(points))
    assert actual.points.dtype == np.float32
    for row, point in enumerate(points):
        if row:
            assert actual.nearest(row)[0] == reference.nearest(point)[0]
        actual.activate(row, row)
        reference[row] = point


def test_transform_preserves_geometry_and_measure_precision(indexes):
    import precision_jitter_sources as sources

    grid = sources.transform(
        (sources.PROJECT / 'classic/experiments/lattice_boundary_indexes.py').read_text(),
        sources.PROJECT / 'classic/experiments/lattice_boundary_indexes.py',
    )
    assert "('points', nb.float32[:, :])" in grid
    assert "('origin', nb.float64[:])" in grid
    assert "('widths', nb.float64[:])" in grid
