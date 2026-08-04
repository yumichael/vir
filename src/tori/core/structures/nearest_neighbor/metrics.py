"""Distance metrics shared by the kd-tree nearest-neighbor implementations.

Queries never take a root. Each metric defines a *measure*, a strictly increasing function of the true distance, and every
comparison happens in that measure's space:

- ``METRIC_L1``: the true L1 (Manhattan) distance, ``sum_d |x_d|``.
- ``METRIC_LINF``: the true L-infinity (Chebyshev) distance, ``max_d |x_d|``.
- ``METRIC_LP``: the p-th power of the true Lp distance, ``sum_d |x_d| ** p``, for any ``p >= 1``.

Pruning bounds are expressed in the same measure space as the point distances so that every comparison is exact. That
exactness is what the smallest-label tie-breaking contract rests on: a radius converted to true distance and back could
round down and prune a subtree holding a tied point with a smaller label.

Both bounds below are exact for every Lp. The closest point of an axis-aligned box is the coordinate-wise clamp of the
query point under any Lp, and the closest point of the halfspace across a splitting hyperplane differs from the query
point in the split coordinate alone.

``METRIC_LP`` also covers ``p = 1`` and ``p = 2``, at the cost of a ``pow`` per coordinate rather than an add or a
multiply. ``|x| ** p`` overflows for extreme exponents, so very large ``p`` should use ``METRIC_LINF`` instead.
"""

from numba import njit

METRIC_L1 = 0
METRIC_LINF = 1
METRIC_LP = 2


@njit(inline='always')
def axis_excess(value, low, high):
    """How far ``value`` lies outside the interval ``[low, high]``; zero when inside it."""
    if value < low:
        return low - value
    if value > high:
        return value - high
    return 0.0


@njit(inline='always')
def point_distance_measure(points, node_idx, reference_point, dim, metric_code, p):
    """Distance from ``reference_point`` to ``points[node_idx]``, in the metric's measure space."""
    if metric_code == METRIC_L1:
        total = 0.0
        for d in range(dim):
            total += abs(points[node_idx, d] - reference_point[d])
        return total

    if metric_code == METRIC_LINF:
        largest = 0.0
        for d in range(dim):
            gap = abs(points[node_idx, d] - reference_point[d])
            if gap > largest:
                largest = gap
        return largest

    total = 0.0
    for d in range(dim):
        total += abs(points[node_idx, d] - reference_point[d]) ** p
    return total


@njit(inline='always')
def axis_gap_measure(axis_diff, metric_code, p):
    """Lower bound on the distance to anything across a splitting hyperplane, in the metric's measure space.

    ``axis_diff`` is the signed offset of the query point from the hyperplane along the split axis.
    """
    gap = abs(axis_diff)
    if metric_code == METRIC_LP:
        return gap**p
    return gap


# Unmeasured optimization available to METRIC_LP callers of aabb_distance_measure. Box bounds are where most of a
# query's pow calls go, since the AABB tree evaluates one bound per child on top of one point distance per visited
# node. Because ``max_d e_d <= ||e||_p``, the pow-free L-infinity measure is a valid lower bound on the Lp one, and it
# sits within a factor of ``dim ** (1 / p)`` of it, so it would reject most boxes before any pow runs and leave the
# exact measure for the few survivors. It compares against a radius rather than a p-th power, which costs one root per
# improvement to the best distance rather than one per node. That radius must be rounded up: underestimating it would
# prune a subtree that could hold a tied point with a smaller label, whereas overestimating it only costs extra visits.
@njit(inline='always')
def aabb_distance_measure(reference_point, bounds, dim, metric_code, p):
    """Distance from ``reference_point`` to an axis-aligned bounding box, in the metric's measure space.

    Bounds layout: ``(dim, 2)`` where ``[d, 0]`` is min and ``[d, 1]`` is max.
    """
    if metric_code == METRIC_L1:
        total = 0.0
        for d in range(dim):
            total += axis_excess(reference_point[d], bounds[d, 0], bounds[d, 1])
        return total

    if metric_code == METRIC_LINF:
        largest = 0.0
        for d in range(dim):
            gap = axis_excess(reference_point[d], bounds[d, 0], bounds[d, 1])
            if gap > largest:
                largest = gap
        return largest

    total = 0.0
    for d in range(dim):
        total += axis_excess(reference_point[d], bounds[d, 0], bounds[d, 1]) ** p
    return total
