"""Check radial-interval pruning inside/outside a shell and throughout mutable-index operations."""

import numpy as np
import pytest


@pytest.mark.parametrize('coordinate', [0.1, 1.4])
def test_radial_interval_strengthens_the_old_bound(coordinate):
    from selection_tail_radial import ORIGINAL_DISTANCE, radial_interval_distance

    points = np.concatenate((np.eye(3), -np.eye(3)))
    bounds = np.empty((1, 4, 2))
    bounds[0, :3, 0], bounds[0, :3, 1] = -1, 1
    bounds[0, 3] = 1
    query, anchor = np.full(3, coordinate), np.zeros(3)
    lower = radial_interval_distance(bounds, 0, query, anchor)
    assert lower > ORIGINAL_DISTANCE(bounds, 0, query, anchor)
    assert lower <= min(sum((point - query) ** 2) for point in points)


def test_radial_interval_matches_live_descendants(monkeypatch):
    import runtime_adversaries_lifted_bounds as original
    from selection_tail_radial import radial_hierarchy_class, radial_interval_distance
    from test_lifted_bounds import (
        test_extreme_palette_disables_the_extra_bound,
        test_lifted_bounds_and_queries_during_updates,
    )

    monkeypatch.setattr(original, 'lifted_hierarchy_class', radial_hierarchy_class)
    monkeypatch.setattr(original, 'lifted_box_distance', radial_interval_distance)
    test_lifted_bounds_and_queries_during_updates()
    test_extreme_palette_disables_the_extra_bound()
