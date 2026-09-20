"""Check the cumulative offset ceiling and exact updates across retirement, optionally with JIT."""

import numpy as np


def test_startup_is_included_in_the_total_allowance():
    from runtime_adversaries_image_budget import image_budget_grid_class

    index = image_budget_grid_class(32, 8, 1, 64, 65536)(np.array([[0.0] * 3, [1.0] * 3]), 16)
    index[9] = np.full(3, 0.01)
    index[2] = np.full(3, 0.01)
    assert index.nearest(np.ones(3))[0] == 2
    assert index.switched_at == 1 and index.grid_work[14] == 2
    assert 16 < index.grid_work[1] <= 16 + 256
    assert index.migrated == 2
    index[1] = np.full(3, 0.01)
    assert index.nearest(np.ones(3))[0] == 1
    index.remove(1)
    index[2] = np.ones(3)
    assert index.nearest(np.zeros(3))[0] == 9


def test_total_survives_window_resets_and_uses_label_capacity():
    from runtime_adversaries_image_budget import image_budget_grid_class

    budget, capacity = 16, 32
    index = image_budget_grid_class(8, 8, budget, 1, 65536)(np.array([[0.0] * 3, [1.0] * 3]), capacity)
    point = np.full(3, 0.31)
    index[7] = point
    assert index.nearest(point)[0] == 7
    per_query = index.grid_work[1]
    assert 0 < per_query < budget * capacity
    # Seed accumulated historical work to isolate the boundary without a long checking loop.
    index.grid_work[1] = budget * capacity - per_query
    assert index.nearest(point)[0] == 7
    assert index.switched_at == 0 and index.grid_work[1] == budget * capacity
    assert index.nearest(point)[0] == 7
    assert index.switched_at == 3 and index.grid_work[14] == 2
    assert index.grid_work[1] <= budget * capacity + 256
