"""Compare metric buckets, crowded-leaf trees and grid migration against live exact coordinates."""

import numpy as np
import pytest


@pytest.mark.parametrize('metric', [1, np.inf])
@pytest.mark.parametrize('guarded', [False, True])
def test_metric_adaptive_mutations(metric, guarded):
    from allrgb_metric_adaptive import adaptive_class, guarded_class

    rng = np.random.default_rng(5019)
    palette = np.array([[0.0] * 3, [1.0] * 3])
    cls = guarded_class(metric, 8, 8, 0, 4, 0) if guarded else adaptive_class(metric, 8, 4)
    index = cls(palette, 128)
    live = {}
    for label in range(80):
        live[label] = np.full(3, 0.5) if label % 3 == 0 else rng.random(3) * 0.04 + 0.49
        index[label] = live[label]
    for step in range(80):
        label = step % 48
        if step % 3 == 0 and label in live:
            index.remove(label)
            del live[label]
        else:
            live[label] = rng.integers(0, 5, 3).astype(float) / 4
            index[label] = live[label]
        for query in (rng.random(3), np.full(3, 0.5), np.zeros(3)):

            def key(label, live=live, query=query):
                delta = abs(live[label] - query)
                return (delta.sum() if metric == 1 else delta.max(), label)

            actual, point = index.nearest(query)
            assert actual == min(live, key=key)
            np.testing.assert_array_equal(point, live[actual])
    active = index.backup if guarded else index
    assert active is not None
    assert np.any(active.roots != -2)
    assert len(active) == len(live)
    for label in live:
        index.remove(label)
    assert len(index) == 0


@pytest.mark.parametrize('metric', [1, 2, np.inf])
def test_additive_metric_migration_and_ties(metric):
    from allrgb_additive_metric import grid_class

    rng = np.random.default_rng(2903)
    palette = rng.integers(0, 5, (96, 3)).astype(float) / 4
    labels = rng.permutation(len(palette))
    for budget in (0, 10**9):
        index = grid_class(metric, 8, budget, 4, 0)(palette, len(palette))
        live = {}
        for row, label in enumerate(labels):
            index.activate(row, label)
            live[label] = palette[row]
            query = rng.random(3) if row % 2 else np.full(3, 0.5)

            def key(label, live=live, query=query):
                delta = abs(live[label] - query)
                distance = delta.sum() if metric == 1 else (delta * delta).sum() if metric == 2 else delta.max()
                return distance, label

            actual, point = index.nearest(query)
            assert actual == min(live, key=key)
            np.testing.assert_array_equal(point, live[actual])
        if budget == 0:
            assert index.backup is not None
        assert len(index) == len(palette)
