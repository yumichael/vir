"""Small exactness and accounting checks for the allrgb guard comparisons, with either JIT mode."""

import importlib

import numpy as np
import pytest

GLOBAL_MODULES = ('allrgb_offset_allowance', 'allrgb_template_budget')


def exercise_retired_index(index):
    point = np.full(3, 0.25)
    for label in (21, 5, 17, 2):
        index[label] = point
    assert index.nearest(point)[0] == 2
    assert index.switched_at == 1 and index.migrated == 4
    index.remove(2)
    assert index.nearest(point)[0] == 5
    index.remove(5)
    index[5] = np.ones(3)
    assert index.nearest(point)[0] == 17
    for label in (5, 17, 21):
        index.remove(label)
    assert len(index) == 0
    index[9] = np.zeros(3)
    index[3] = np.ones(3)
    assert index.nearest(np.full(3, 0.5))[0] == 3


@pytest.mark.parametrize('module', GLOBAL_MODULES)
def test_exact_live_updates_after_global_retirement(module):
    cls = importlib.import_module(module).grid_class(8, 8, 0)
    exercise_retired_index(cls(np.array([[0.0] * 3, [1.0] * 3]), 32))


@pytest.mark.parametrize('module', GLOBAL_MODULES)
def test_global_allowance_survives_a_local_window_reset(module):
    budget, capacity = 16, 32
    cls = importlib.import_module(module).grid_class(8, 8, budget)
    index = cls(np.array([[0.0] * 3, [1.0] * 3]), capacity)
    point = np.full(3, 0.31)
    index[7] = point
    assert index.nearest(point)[0] == 7
    per_query = index.grid_work[1]
    assert 0 < per_query < budget * capacity
    # Seed history to check both sides of the exact limit without thousands of repeated queries.
    index.grid_work[1] = budget * capacity - per_query
    index.grid_work[0] = 4096
    assert index.nearest(point)[0] == 7
    assert index.switched_at == 0 and index.grid_work[1] == budget * capacity
    assert index.nearest(point)[0] == 7
    assert index.switched_at == 4098 and index.grid_work[14] == 2
    assert budget * capacity < index.grid_work[1] <= budget * capacity + 256


@pytest.mark.parametrize('kind', ('adaptive', 'tight', 'rebuild'))
def test_matched_tail_backup_updates_and_empty_reuse(kind):
    from allrgb_tail_fallback import grid_class

    cls = grid_class(8, 8, kind, 0)
    exercise_retired_index(cls(np.array([[0.0] * 3, [1.0] * 3]), 32))
