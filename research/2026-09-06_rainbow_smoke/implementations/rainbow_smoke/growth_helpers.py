"""Shared helpers for the Rainbow Smoke growth algorithms."""

from functools import cache

import numpy as np
from numba import njit

UNFILLED = -1


@cache
def get_nearest_query(distance_metric):
    """Bind the boundary lookup to the given distance distance metric.

    A number selects the Lp metric with that exponent, for any exponent >= 1. Metrics outside the Lp family would be
    named by string, and none are supported yet.

    Selecting the query here rather than inside the growth loop keeps the metric a compile-time constant, so the loop
    carries no per-lookup branch. Exponent 2 uses the index's dedicated Euclidean query rather than the general Lp
    one, which is both faster and bit-for-bit what the algorithm did before it took a metric at all.
    """
    assert isinstance(distance_metric, int | float), f'Unsupported distance metric: {distance_metric!r}'
    assert distance_metric >= 1.0, 'An Lp distance metric needs an exponent of at least 1.'

    if distance_metric == 1.0:

        @njit
        def nearest_query(structure, point):
            return structure.nearest_l1(point)

    elif distance_metric == 2.0:

        @njit
        def nearest_query(structure, point):
            return structure.nearest(point)

    elif distance_metric == np.inf:

        @njit
        def nearest_query(structure, point):
            return structure.nearest_linf(point)

    else:

        @njit
        def nearest_query(structure, point):
            return structure.nearest_lp(point, distance_metric)

    return nearest_query
