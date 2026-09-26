"""Check nearer-box-first queries through updates, rebuilds, ties, and guarded migration."""

import numpy as np


def test_ordered_queries_match_mutable_oracle():
    from selection_tail_ordered_kd import ordered_factory

    index = ordered_factory(True)(np.int32, np.float64, np.int32, maintain_tight_bounds=True)(256, 3, 128)
    live = {}
    rng = np.random.default_rng(8291)
    for step in range(1600):
        label = int(rng.integers(96))
        if label in live and step % 4 == 0:
            index.remove(label)
            del live[label]
        else:
            point = rng.integers(-4, 5, 3).astype(float)
            if step % 3:
                point *= [1.0, 1e-9, 1e-9]
            index[label] = point
            live[label] = point
        for query in (np.zeros(3), rng.random(3)):
            expected = min(live, key=lambda k: (sum((live[k] - query) ** 2), k))
            actual, coordinates = index.nearest(query)
            assert actual == expected
            np.testing.assert_array_equal(coordinates, live[expected])
    assert index.query_stats[1] > 0
    assert index.query_stats[2] > 0


def test_ordered_grid_and_depth_migrations():
    from selection_tail_ordered_kd import ordered_grid_class

    index = ordered_grid_class(4, 8, 8, 0)(np.array([[0.0] * 3, [1.0] * 3]), 64)
    for label in range(32):
        index[label] = np.full(3, label / 100)
    assert index.nearest(np.ones(3))[0] == 31
    assert index.grid is None
    assert index.backup.primary is None
    index[2] = np.ones(3)
    assert index.nearest(np.ones(3))[0] == 2
    index.remove(2)
    assert index.nearest(np.zeros(3))[0] == 0
