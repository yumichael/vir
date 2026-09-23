"""Nearest-label oracles for query-position templates; run separately from timing workers."""

import numpy as np
import pytest


@pytest.mark.parametrize('phases,boxed,guarded', [(2, False, False), (4, True, False), (2, True, True)])
def test_mutable_queries(phases, boxed, guarded):
    from allrgb_phase_grid import grid_class

    rng = np.random.default_rng(9361)
    palette = np.indices((8,) * 3).reshape(3, -1).T / 7
    capacity = 48
    index = grid_class(phases, 8, cell_boxes=boxed, guarded=guarded, fallback=8, point_budget=0 if guarded else 512)(
        palette, capacity
    )
    live = {}
    for step in range(120):
        label = int(rng.integers(capacity))
        if step % 5 == 0 and label in live:
            index.remove(label)
            del live[label]
        else:
            members = palette[rng.integers(len(palette), size=3)]
            point = members.mean(axis=0) if step % 3 else members.min(axis=0)
            index[label] = point
            live[label] = point.copy()
        if live:
            query = palette[int(rng.integers(len(palette)))]
            labels = sorted(live)
            distances = [sum((live[label][d] - query[d]) ** 2 for d in range(3)) for label in labels]
            expected = labels[int(np.argmin(distances))]
            actual, point = index.nearest(query)
            assert actual == expected
            np.testing.assert_array_equal(point, live[expected])
    if guarded:
        assert index.switched_at > 0


@pytest.mark.parametrize('phases', [2, 4])
def test_distant_cell_and_equal_distance_labels(phases):
    from allrgb_phase_grid import grid_class

    palette = np.indices((4,) * 3).reshape(3, -1).T / 3
    index = grid_class(phases, 64, instrument=True)(palette, 16)
    index[8] = np.ones(3)
    index[3] = np.ones(3)
    assert index.nearest(np.zeros(3))[0] == 3
    assert index.stats[3] > 0
    index.remove(3)
    assert index.nearest(np.zeros(3))[0] == 8
    index[2] = np.zeros(3)
    assert index.nearest(np.zeros(3))[0] == 2
