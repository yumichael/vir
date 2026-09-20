"""Check exact live updates after the existing hierarchy becomes a monitored grid's backup."""

import numpy as np


def test_hierarchy_migration_updates_and_empty_reuse():
    from runtime_adversaries_hierarchy_fallback import hierarchy_grid_class

    index = hierarchy_grid_class(8, 8, 0)(np.array([[0.0] * 3, [1.0] * 3]), 32)
    point = np.full(3, 0.25)
    for label in (21, 5, 17, 2):
        index[label] = point
    assert index.nearest(point)[0] == 2
    assert index.switched_at == 1 and index.migrated == 4
    index.remove(2)
    assert index.nearest(point)[0] == 5
    index[5] = np.ones(3)
    assert index.nearest(point)[0] == 17
    for label in (5, 17, 21):
        index.remove(label)
    assert len(index) == 0
    index[9] = np.zeros(3)
    index[3] = np.ones(3)
    assert index.nearest(np.full(3, 0.5))[0] == 3
