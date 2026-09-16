"""Exact promoted-root pruning, its comparison counts, and complete-growth agreement."""

from functools import cache

import numpy as np
import pytest
from test_candidates import Workload, capture, make_grow, run_growth
from test_compacting_grid import check_query


@pytest.mark.parametrize('heap', (False, True))
def test_promoted_cell_bounds_preserve_updates_and_queries(heap):
    from adaptive_bucket_index import adaptive_octree_class
    from adaptive_root_bounds import root_bound_class
    from dispatch_safeguards import heap_adaptive_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    original = (heap_adaptive_class if heap else adaptive_octree_class)(8, 4, True)(palette, 128)
    bounded = root_bound_class(8, 4, True, heap)(palette, 128)
    supplied = {}
    for label in range(64):
        corner = label // 8
        point = np.array([0.5 + (1 if corner & (1 << axis) else -1) * 2e-14 for axis in range(3)])
        supplied[label] = point
        original[label] = bounded[label] = point
    query = supplied[56]
    for index in (original, bounded):
        check_query(index, supplied, query, 2)
    assert bounded.stats[1] == original.stats[1]
    assert bounded.stats[2] == original.stats[2]
    assert bounded.stats[3] < original.stats[3]
    # A smaller label moves into the nearest cell; then removal restores the prior tie winner.
    supplied[0] = query.copy()
    for index in (original, bounded):
        index[0] = query
        check_query(index, supplied, query, 2)
    del supplied[0]
    for index in (original, bounded):
        index.remove(0)
        check_query(index, supplied, query, 2)


@pytest.fixture(scope='module')
def reference_growths(research_runtime):
    @cache
    def prepare(workload):
        captured = capture(workload)
        return captured, run_growth(captured, make_grow(workload, captured, 'reference'))

    return prepare


@pytest.mark.parametrize('algorithm,nra', ((0, 'a'), (1, 'a'), (1, 'mn'), (1, 'mx'), (2, 'a')))
@pytest.mark.parametrize('variant', ('adaptive_bound8_2', 'adaptive_bound_heap8_2'))
def test_root_bounds_preserve_growth(algorithm, nra, variant, reference_growths):
    from adaptive_root_bounds import compiled_grow

    captured, expected = reference_growths(Workload('color', algorithm, nra, custom=True))
    grow = compiled_grow(algorithm, tuple(captured['factory'].items()), variant, '{}', False)
    actual = run_growth(captured, grow)
    np.testing.assert_array_equal(actual[0], expected[0])
    assert actual[1] == expected[1]
