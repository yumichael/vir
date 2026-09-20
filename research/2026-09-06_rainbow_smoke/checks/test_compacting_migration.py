"""Minimum labels and fresh additive updates survive compacting-grid migration."""

import numpy as np


def test_compacted_minimum_labels_survive_migration():
    from compacting_grid_migration import compacting_migration_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    index = compacting_migration_class(8, 8, 0)(palette, 32)
    supplied = {}
    for label, value in ((19, 0.2), (7, 0.2), (13, 0.2), (23, 0.3), (5, 0.3)):
        point = np.full(3, value)
        index[label] = point
        supplied[label] = point
    assert len(index) == 2
    assert index.nearest(np.full(3, 0.2))[0] == 7
    assert index.grid is None
    assert index.migrated == 2
    for label, value in ((3, 0.2), (2, 0.3), (29, 0.8)):
        point = np.full(3, value)
        index[label] = point
        supplied[label] = point
    for point in (np.zeros(3), np.full(3, 0.3), np.ones(3)):
        expected = min(supplied, key=lambda label: (sum((supplied[label] - point) ** 2), label))
        actual, coordinates = index.nearest(point)
        assert actual == expected
        np.testing.assert_array_equal(coordinates, supplied[expected])


def test_query_work_charges_the_whole_upcoming_compaction_bucket():
    from compacting_grid_migration import compacting_migration_class

    palette = np.array([[0.0] * 3, [1.0] * 3])
    index = compacting_migration_class(8, 8, 1000000)(palette, 32)
    for label in range(24):
        index[label] = np.full(3, 0.2 + label * 1e-5)
    comparisons = int(index.grid_work[2])
    point = np.full(3, 0.200001)
    index.nearest(point)
    assert index.grid_work[2] - comparisons >= 24
    index[24] = point
    assert len(index) == 25
