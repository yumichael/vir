"""Check live minimum labels across KD rebuilding, replacement, deletion, and migration."""

import numpy as np


def test_protected_kd_matches_live_brute_force():
    from runtime_adversaries_protected_kd import protected_factory

    index = protected_factory()(np.int32, np.float64, np.int32, maintain_tight_bounds=True)(64, 3, 64)
    live = {}
    rng = np.random.default_rng(4793)
    for step in range(160):
        label = int(rng.integers(48))
        if label in live and step % 3 == 0:
            index.remove(label)
            del live[label]
        else:
            point = rng.integers(0, 3, 3).astype(float) / 2
            index[label] = point
            live[label] = point
        if step % 17 == 0:
            index._rebuild()
        if live:
            assert index.tree_minimum_labels[index.root] == min(live)
            for query in (np.zeros(3), np.full(3, 0.5), rng.random(3)):
                expected = min(live, key=lambda k: (sum((live[k][d] - query[d]) ** 2 for d in range(3)), k))
                assert index.nearest(query)[0] == expected


def test_protected_kd_migrates_tied_labels():
    from runtime_adversaries_protected_kd import protected_grid_class

    index = protected_grid_class(8, 8, 0)(np.array([[0.0] * 3, [1.0] * 3]), 32)
    for label in (17, 3, 24, 9):
        index[label] = np.full(3, 0.25)
    assert index.nearest(np.ones(3))[0] == 3
    assert index.switched_at == 1 and index.migrated == 4
    index.remove(3)
    index[9] = np.ones(3)
    assert index.nearest(np.zeros(3))[0] == 17
    assert index.nearest(np.ones(3))[0] == 9
