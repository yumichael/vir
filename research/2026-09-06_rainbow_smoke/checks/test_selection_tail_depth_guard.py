"""Check exact updates across the one-time KD-depth migration and its outer grid wrapper."""

import numpy as np
import pytest


@pytest.mark.parametrize('direction', [1, -1])
def test_ordered_insertions_migrate_without_losing_labels(direction):
    from selection_tail_depth_guard import guarded_factory

    index = guarded_factory(8)(np.int32, np.float64, np.int32)(128, 3, 128)
    live = {}
    for label in range(40):
        point = direction * np.full(3, label / 100)
        index[label] = point
        live[label] = point
    assert index.primary is None
    assert index.maximum_insert_depth == 9
    assert len(index) == len(live)
    rng = np.random.default_rng(172)
    for step in range(80):
        label = int(rng.integers(40))
        if step % 3 == 0 and label in live:
            index.remove(label)
            del live[label]
        else:
            point = rng.integers(-2, 3, 3).astype(float) / 2
            index[label] = point
            live[label] = point
        for query in (np.zeros(3), rng.random(3)):
            expected = min(live, key=lambda k: (sum((live[k] - query) ** 2), k))
            actual, coordinates = index.nearest(query)
            assert actual == expected
            np.testing.assert_array_equal(coordinates, live[expected])


def test_guarded_outer_grid_preserves_both_migrations():
    from selection_tail_depth_guard import guarded_grid_class, storage

    index = guarded_grid_class(4, 8, 8, 0)(np.array([[0.0] * 3, [1.0] * 3]), 64)
    for label in range(32):
        index[label] = np.full(3, label / 100)
    assert index.nearest(np.ones(3))[0] == 31
    assert index.grid is None
    assert index.backup.primary is None
    index[2] = np.ones(3)
    assert index.nearest(np.ones(3))[0] == 2
    index.remove(2)
    assert index.nearest(np.zeros(3))[0] == 0
    details = storage(index)
    assert details['migration']['live_entries'] == 32
    assert details['tree_guard']['switched']
    assert details['array_bytes'] > 0


def test_ordinary_small_updates_stay_on_kd():
    from selection_tail_depth_guard import guarded_factory

    index = guarded_factory()(np.int32, np.float64, np.int32)(128, 3, 128)
    rng = np.random.default_rng(316)
    points = rng.random((64, 3))
    for label, point in enumerate(points):
        index[label] = point
    for query in rng.random((16, 3)):
        expected = min(range(64), key=lambda k: (sum((points[k] - query) ** 2), k))
        assert index.nearest(query)[0] == expected
    assert index.backup is None
