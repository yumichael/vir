"""Forced partial-query retries, live mutations, and exact growth through a one-time migration."""

from functools import cache

import numpy as np
import pytest
from test_candidates import Workload, capture, make_grow, run_growth
from test_compacting_grid import check_query


def test_incomplete_query_migrates_every_live_entry():
    from grid_migration import migrating_grid_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    index = migrating_grid_class(8, 8, 0, 4, 0)(palette, 1024)
    supplied = {label: np.full(3, 0.20 + label / 10000) for label in range(600)}
    for label, point in supplied.items():
        index[label] = point
    index.remove(13)
    del supplied[13]
    supplied[27] = np.full(3, 0.201)
    index[27] = supplied[27]
    assert index.grid is not None and index.backup is None
    check_query(index, supplied, np.zeros(3), 2)
    assert index.grid is None and index.backup is not None
    assert index.switched_at == 1 and index.migrated == len(supplied)
    assert 0 < index.grid_work[2] < len(supplied)
    # Deletion, reuse and movement continue in the fallback, including equal-coordinate ties.
    index.remove(0)
    del supplied[0]
    supplied[13] = supplied[1].copy()
    index[13] = supplied[13]
    supplied[27] = np.full(3, 0.99)
    index[27] = supplied[27]
    for query in (np.zeros(3), np.ones(3), supplied[1]):
        check_query(index, supplied, query, 2)
    for label in supplied:
        index.remove(label)
    assert len(index) == 0
    with pytest.raises(ValueError):
        index.nearest(np.zeros(3))


def test_empty_cell_probes_can_trigger_migration():
    from grid_migration import migrating_grid_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    index = migrating_grid_class(32, 8, 10**9, 1, 0, 1)(palette, 1024)
    supplied = {label: np.full(3, 0.8) for label in range(512)}
    for label, point in supplied.items():
        index[label] = point
    check_query(index, supplied, np.zeros(3), 2)
    assert index.switched_at == 1 and index.grid_work[14] == 2


@pytest.mark.parametrize('cell_boxes', (False, True))
def test_uninterrupted_query_counters_match_grid(cell_boxes):
    from grid_box_pruning import get_box_grid_class
    from grid_migration import migrating_grid_class
    from lattice_boundary_indexes import get_grid_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    index = migrating_grid_class(8, 8, 10**9, 4, 0, 1024, cell_boxes=cell_boxes)(palette, 64)
    factory = get_box_grid_class if cell_boxes else get_grid_class
    ordinary = factory('grid', 2, grid_side=8, instrument=True)(palette, 64)
    rng = np.random.default_rng(611)
    supplied = dict(enumerate(rng.random((48, 3))))
    for label, point in supplied.items():
        index[label] = ordinary[label] = point
    for query in rng.random((24, 3)):
        check_query(index, supplied, query, 2)
        check_query(ordinary, supplied, query, 2)
    assert index.switched_at == 0 and index.backup is None
    np.testing.assert_array_equal(index.grid_work[:5], ordinary.stats[:5])


def test_fallback_allowance_retains_raw_work_and_triggers_on_repetition():
    from grid_migration import migrating_grid_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    supplied = {label: np.full(3, label / 100000) for label in range(50)}
    for divisor in (1, 16):
        index = migrating_grid_class(32, 8, 1, 4, 0, 10**6, divisor)(palette, 64)
        for label, point in supplied.items():
            index[label] = point
        check_query(index, supplied, np.ones(3), 2)
        assert index.grid_work[4] == 50
        if divisor == 16:
            assert index.switched_at == 0
            check_query(index, supplied, np.ones(3), 2)
            assert index.grid_work[4] == 100
            assert index.switched_at == 2
        else:
            assert index.switched_at == 1
        assert index.grid_work[14] == 1 and index.migrated == len(supplied)


@pytest.mark.parametrize('divisor', (0, -1))
def test_invalid_fallback_allowance(divisor):
    from grid_migration import migrating_grid_class

    with pytest.raises(ValueError, match='Invalid migration budget'):
        migrating_grid_class(fallback_divisor=divisor)


@pytest.fixture(scope='module')
def reference_growths(research_runtime):
    @cache
    def prepare(workload):
        captured = capture(workload)
        return captured, run_growth(captured, make_grow(workload, captured, 'reference'))

    return prepare


@pytest.mark.parametrize('algorithm,nra', ((0, 'a'), (1, 'a'), (1, 'mn'), (1, 'mx'), (2, 'a')))
@pytest.mark.parametrize('custom', (False, True))
@pytest.mark.parametrize('divisor', (1, 16))
@pytest.mark.parametrize('cell_boxes', (False, True))
def test_forced_migration_preserves_growth(algorithm, nra, custom, divisor, cell_boxes, reference_growths):
    from dispatch_safeguards import compiled_grow

    captured, expected = reference_growths(Workload('color', algorithm, nra, custom=custom))
    variant = f'guard8_to8_p0_f{divisor}' + ('' if cell_boxes else '_plain')
    grow = compiled_grow(algorithm, tuple(captured['factory'].items()), variant, '{}', False)
    actual = run_growth(captured, grow)
    np.testing.assert_array_equal(actual[0], expected[0])
    assert actual[1] == expected[1]


@pytest.mark.parametrize('nra', ('a', 'mn', 'mx'))
def test_heap_adaptive_preserves_growth(nra, reference_growths):
    from dispatch_safeguards import compiled_grow

    captured, expected = reference_growths(Workload('color', 1, nra, custom=True))
    grow = compiled_grow(1, tuple(captured['factory'].items()), 'adaptive_heap8_2', '{}', False)
    actual = run_growth(captured, grow)
    np.testing.assert_array_equal(actual[0], expected[0])
    assert actual[1] == expected[1]
