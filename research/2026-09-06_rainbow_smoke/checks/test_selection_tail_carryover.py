"""Check that the portable canvas fallback really evaluates the requested Lp metric."""

import numpy as np


def test_general_pixel_metric_uses_exact_portable_index():
    from selection_tail_carryover import pixel_factory

    index = pixel_factory('hybrid_scan32', 3.0)(9, 9)
    index[4] = np.array([0.0, 4.0])
    index[30] = np.array([3.0, 3.0])
    query = np.zeros(2)
    assert index.nearest(query)[0] == 4
    assert index.nearest_lp(query, 3.0)[0] == 30
    index.remove(30)
    assert index.nearest_lp(query, 3.0)[0] == 4
