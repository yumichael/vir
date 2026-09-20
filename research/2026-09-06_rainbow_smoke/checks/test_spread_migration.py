"""Preserve minimum-label representatives while migrating into the fixed spread tree."""

import numpy as np


def test_compacted_labels_survive_fixed_palette_migration():
    from runtime_adversaries_spread_migration import spread_grid_class

    palette = np.repeat(np.array([0.2, 0.2, 0.2, 0.3, 0.3, 0.2, 0.3, 0.8, 0.0, 1.0])[:, None], 3, axis=1)
    index = spread_grid_class(8, 0)(palette, 32)
    supplied = {}
    labels = (19, 7, 13, 23, 5, 3, 2, 29)
    for row, label in enumerate(labels[:5]):
        index.activate(row, label)
        supplied[label] = palette[row]
    assert len(index) == 2
    assert index.nearest(np.full(3, 0.2))[0] == 7
    assert index.grid is None
    assert index.migrated == 2 and index.switched_at == 1
    for row in range(5, len(labels)):
        index.activate(row, labels[row])
        supplied[labels[row]] = palette[row]
    for point in (np.zeros(3), np.full(3, 0.3), np.ones(3)):
        expected = min(supplied, key=lambda label: (sum((supplied[label] - point) ** 2), label))
        actual, coordinates = index.nearest(point)
        assert actual == expected
        np.testing.assert_array_equal(coordinates, supplied[expected])


def test_grid_retains_compaction_when_no_migration_is_needed():
    from runtime_adversaries_spread_migration import spread_grid_class

    palette = np.repeat(np.array([0.2, 0.2, 0.3, 0.3, 0.0, 1.0])[:, None], 3, axis=1)
    index = spread_grid_class(8, 1000000)(palette, 16)
    for row, label in enumerate((9, 3, 7, 2)):
        index.activate(row, label)
    assert len(index) == 2
    assert index.nearest(palette[0])[0] == 3
    assert index.nearest(palette[2])[0] == 2
    assert index.grid is not None and index.switched_at == 0
