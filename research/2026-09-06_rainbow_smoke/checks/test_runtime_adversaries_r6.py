"""Sparse-population offset limits respect startup grace and exact labels through migration."""

import numpy as np


def test_post_startup_offset_cap_migrates_sparse_grid():
    from runtime_adversaries_r6 import bounded_grid_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    index = bounded_grid_class(32, 8, 1, 1, 0)(palette, 16)
    index[9] = np.full(3, 0.01)
    index[2] = np.full(3, 0.01)
    assert index.nearest(np.ones(3))[0] == 2
    assert index.switched_at == 1 and index.grid_work[14] == 2
    assert 0 < index.grid_work[1] <= 256
    assert index.migrated == 2
    index[1] = np.full(3, 0.01)
    assert index.nearest(np.ones(3))[0] == 1
    index.remove(1)
    index[2] = np.ones(3)
    assert index.nearest(np.zeros(3))[0] == 9


def test_sparse_startup_retains_its_original_allowance():
    from runtime_adversaries_r6 import bounded_grid_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    index = bounded_grid_class(32, 8, 1, 1, 64)(palette, 16)
    index[2] = np.full(3, 0.01)
    assert index.nearest(np.ones(3))[0] == 2
    assert index.switched_at == 0
    assert index.grid_work[1] > 256
