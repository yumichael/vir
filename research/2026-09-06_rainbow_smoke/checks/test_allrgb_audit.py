"""Check metric-specific bounds, exact migration, and public-parameter selection boundaries."""

import numpy as np
import pytest


@pytest.mark.parametrize('metric', [1, np.inf])
@pytest.mark.parametrize('fallback', ['hierarchy', 'tight'])
def test_metric_grid_mutations_and_forced_migration(metric, fallback):
    from allrgb_audit import metric_grid_class

    rng = np.random.default_rng(4521)
    palette = np.array([[0.0] * 3, [1.0] * 3])
    for budget in (0, 10**9):
        index = metric_grid_class(metric, 8, fallback, budget, 4, 0)(palette, 96)
        live = dict(enumerate(rng.random((48, 3))))
        live[2] = live[1].copy()
        for label, point in live.items():
            index[label] = point
        for step in range(20):
            label = step % 12
            if step % 3 == 0 and label in live:
                index.remove(label)
                del live[label]
            else:
                live[label] = rng.integers(0, 5, 3).astype(float) / 4
                index[label] = live[label]
            for query in (rng.random(3), np.zeros(3), live[1]):

                def key(label, live=live, query=query):
                    delta = np.abs(live[label] - query)
                    return (delta.sum() if metric == 1 else delta.max(), label)

                actual, point = index.nearest(query)
                assert actual == min(live, key=key)
                np.testing.assert_array_equal(point, live[actual])
        assert (index.backup is not None) == (budget == 0)


@pytest.mark.parametrize('metric', [1, np.inf])
def test_template_bounds_are_sorted_and_conservative(metric):
    from allrgb_audit import metric_templates

    delta, lower = metric_templates(4, metric)
    rng = np.random.default_rng(139)
    for number in range(64):
        assert np.all(np.diff(lower[number]) >= 0)
        phase = np.array(np.unravel_index(number, (4, 4, 4)))
        query = (phase + rng.random(3)) / 4
        gap = np.maximum(0, np.maximum(delta[number] - query, query - (delta[number] + 1)))
        actual = gap.sum(axis=1) if metric == 1 else gap.max(axis=1)
        assert np.all(lower[number] <= actual + 1e-14)


def test_proposal_does_not_interpret_color_orders():
    from allrgb_audit import proposed_variant

    for algorithm in (0, 1, 2):
        for space in (0, 1):
            for metric in (1, 2, 3, 'inf'):
                for jitter in (0, 1e-9):
                    case = dict(c='allrgb', a=algorithm, q=space, cd=metric, cj=jitter)
                    choice = proposed_variant(case)
                    assert proposed_variant(case | dict(order={'kind': 'unseen_future_dsl'})) == choice
                    assert proposed_variant(case | dict(c='custom')) == 'selected'
                    assert proposed_variant(case | dict(cj=0.01)) == 'selected'
