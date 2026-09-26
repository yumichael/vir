"""Check external incumbents, label ties, and mutable promoted-cell queries against brute force."""

import numpy as np


def test_external_incumbent_prunes_and_preserves_label_ties():
    from selection_tail_seeded_adaptive import seeded_hierarchy_class

    index = seeded_hierarchy_class(2.0, True)(np.empty((0, 3)), 32)
    index[7] = np.array([1.0, 0.0, 0.0])
    index[9] = np.array([-1.0, 0.0, 0.0])
    query = np.zeros(3)
    # An unpromoted cell can supply a valid best point through the shared coordinate array.
    index.points[0] = query
    assert index.label_to_leaf[0] == -1
    assert index.nearest_with_incumbent(query, 0.0, np.int32(0))[0] == 0
    assert index.stats[2] == 0
    index.points[12] = np.array([0.0, 1.0, 0.0])
    assert index.nearest_with_incumbent(query, 1.0, np.int32(12))[0] == 7
    assert index.nearest(query)[0] == 7


def test_seeded_promoted_cells_match_mutable_brute_force():
    from selection_tail_seeded_adaptive import seeded_adaptive_class

    index = seeded_adaptive_class(8, 4, True)(np.array([[0.0] * 3, [1.0] * 3]), 128)
    live = {}
    rng = np.random.default_rng(8147)
    for step in range(600):
        label = int(rng.integers(96))
        if label in live and step % 5 == 0:
            index.remove(label)
            del live[label]
        else:
            point = rng.random(3)
            if step % 3:
                point = np.where(point < 0.5, 0.24, 0.76) + (point - 0.5) * 1e-5
            if step % 7 == 0:
                point[:] = 0.5
            index[label] = point
            live[label] = point
        for query in (np.full(3, 0.5), rng.random(3)):
            expected = min(live, key=lambda k: (sum((live[k] - query) ** 2), k))
            actual, point = index.nearest(query)
            assert actual == expected
            np.testing.assert_array_equal(point, live[expected])
    assert len(index.forest) > 0
    assert index.leaf_counts.sum() == len(live) == len(index)
