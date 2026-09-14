"""Small cell-edge, tie and update oracles for the occupied-cell box prototype."""

import numpy as np
import pytest
from test_compacting_grid import check_query


@pytest.mark.parametrize('metric', (1.0, 2.0, np.inf))
@pytest.mark.parametrize('origin,extent', ((-1.0, 2.0), (1e8, 1e-6), (0.0, 1e-200), (1e140, 1e130)))
def test_box_queries_and_updates(metric, origin, extent):
    from grid_box_pruning import get_box_grid_class

    palette = np.array([[origin] * 3, [origin + extent] * 3])
    index = get_box_grid_class('grid', metric, grid_side=4, instrument=True)(palette, 32)
    fractions = np.array(
        [[0, 0, 0], [1, 1, 1], [0.25, 0.5, 0.75], [0.75, 0.5, 0.25], [0.5, 0.5, 0.5], [0.25, 0.5, 0.75]]
    )
    supplied = dict(zip((21, 17, 13, 9, 5, 1), origin + extent * fractions, strict=True))
    for label, point in supplied.items():
        index[label] = point
    random_queries = origin + extent * np.random.default_rng(19).random((24, 3))
    for query in [*supplied.values(), *random_queries]:
        check_query(index, supplied, query, metric)
    del supplied[1]
    index.remove(1)
    supplied[21] = palette[1].copy()
    index[21] = supplied[21]
    for query in [*supplied.values(), *random_queries]:
        check_query(index, supplied, query, metric)


def test_box_pruning_reduces_neighbor_scans():
    from grid_box_pruning import get_box_grid_class
    from lattice_boundary_indexes import get_grid_class

    palette = np.array([[0, 0, 0], [1, 1, 1]], dtype=float)
    ordinary = get_grid_class('grid', 2.0, grid_side=8, instrument=True)(palette, 32)
    boxed = get_box_grid_class('grid', 2.0, grid_side=8, instrument=True)(palette, 32)
    supplied = {15: np.full(3, 0.001), 3: np.array([0.1875, 0.001, 0.001])}
    for index in (ordinary, boxed):
        for label, point in supplied.items():
            index[label] = point
        check_query(index, supplied, supplied[15], 2.0)
    assert boxed.stats[2] < ordinary.stats[2]
    assert boxed.stats[1] == ordinary.stats[1]


def test_box_factory_rejects_lattice():
    from grid_box_pruning import get_box_grid_class

    with pytest.raises(ValueError, match='general grid'):
        get_box_grid_class('lattice', 2.0)
