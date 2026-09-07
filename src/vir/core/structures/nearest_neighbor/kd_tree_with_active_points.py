"""A balanced k-d tree over fixed points whose active subset can change.

Input rows retain their indices. Activation assigns an external label to a row; deactivation removes that row from
queries without changing the tree's geometry. Bounds contain only active points. Nearest queries break computed-distance
ties by the smallest label, then the smallest input row for repeated labels.
"""

from functools import cache

import numba as nb
import numpy as np
from numba import njit
from numba.experimental import jitclass

from vir.core.structures.nearest_neighbor.metrics import (
    METRIC_L1,
    METRIC_LINF,
    METRIC_LP,
    point_distance_measure,
)
from vir.core.structures.nearest_neighbor.quickselect import quickselect_indices

_METRIC_L2 = 3


@njit(inline='always')
def _box_distance_measure(reference, bounds, dim, metric_code, p):
    measure = 0.0
    for d in range(dim):
        # Keep the subtraction's dtype so float32 powers round as they do for point distances.
        if reference[d] < bounds[d, 0]:
            gap = bounds[d, 0] - reference[d]
        elif reference[d] > bounds[d, 1]:
            gap = reference[d] - bounds[d, 1]
        else:
            continue
        if metric_code == METRIC_L1:
            measure += gap
        elif metric_code == METRIC_LINF:
            measure = max(measure, gap)
        elif metric_code == _METRIC_L2:
            measure += gap * gap
        else:
            measure += gap**p
    return measure


@njit
def _build_tree(points, children, parents, indices, row_ids, workspace, start, stop, depth, parent):
    if start == stop:
        return -1
    median = (start + stop) // 2
    if stop - start > 1:
        axis = depth % points.shape[1]
        for i in range(start, stop):
            workspace[i] = points[indices[i], axis]
        quickselect_indices(indices[start:stop], workspace[start:stop], row_ids, median - start)
    node = indices[median]
    parents[node] = parent
    children[node, 0] = _build_tree(
        points, children, parents, indices, row_ids, workspace, start, median, depth + 1, node
    )
    children[node, 1] = _build_tree(
        points, children, parents, indices, row_ids, workspace, median + 1, stop, depth + 1, node
    )
    return node


@cache
def _make_nearest_query(metric_code):
    """Specialize the traversal by metric so Euclidean queries do not dispatch per coordinate."""

    @njit
    def query(tree, reference_point, p):
        if tree.num_active == 0:
            raise ValueError('Tree is empty.')
        if len(reference_point) != tree.dim:
            raise ValueError('Reference point has incorrect dimension.')
        for d in range(tree.dim):
            if not np.isfinite(reference_point[d]):
                raise ValueError('Reference point must be finite.')

        stack = tree._query_stack
        measures = tree._query_measures
        stack[0] = tree.root
        measures[0] = 0.0
        stack_top = 1
        best_idx = -1
        best_measure = np.inf

        while stack_top:
            stack_top -= 1
            curr = stack[stack_top]
            # A better point found since this node was queued may now exclude its whole subtree.
            if measures[stack_top] > best_measure:
                continue

            if tree.active[curr]:
                if metric_code == _METRIC_L2:
                    measure = 0.0
                    for d in range(tree.dim):
                        diff = tree.points[curr, d] - reference_point[d]
                        measure += diff * diff
                else:
                    measure = point_distance_measure(tree.points, curr, reference_point, tree.dim, metric_code, p)
                if (
                    best_idx == -1
                    or measure < best_measure
                    or (
                        measure == best_measure
                        and (
                            tree.tree_labels[curr] < tree.tree_labels[best_idx]
                            or (tree.tree_labels[curr] == tree.tree_labels[best_idx] and curr < best_idx)
                        )
                    )
                ):
                    best_idx = curr
                    best_measure = measure

            near = tree.tree_children[curr, 0]
            far = tree.tree_children[curr, 1]
            near_measure = np.inf
            far_measure = np.inf
            if near != -1:
                if tree.tree_bounds[near, 0, 0] > tree.tree_bounds[near, 0, 1]:
                    near = -1
                else:
                    near_measure = _box_distance_measure(
                        reference_point, tree.tree_bounds[near], tree.dim, metric_code, p
                    )
            if far != -1:
                if tree.tree_bounds[far, 0, 0] > tree.tree_bounds[far, 0, 1]:
                    far = -1
                else:
                    far_measure = _box_distance_measure(
                        reference_point, tree.tree_bounds[far], tree.dim, metric_code, p
                    )
            if far_measure < near_measure:
                near, far = far, near
                near_measure, far_measure = far_measure, near_measure

            # Visit the more promising live box first. Include equal bounds to preserve label ties.
            if far != -1 and far_measure <= best_measure:
                stack[stack_top] = far
                measures[stack_top] = far_measure
                stack_top += 1
            if near != -1 and near_measure <= best_measure:
                stack[stack_top] = near
                measures[stack_top] = near_measure
                stack_top += 1

        return tree.tree_labels[best_idx], tree.points[best_idx]

    return query


@cache
def get_kd_tree_with_active_points_jitclass(count_type, coordinate_type, label_type):
    """Create a tree class for a fixed array of points, initially all inactive.

    Construct with a finite ``(point_count, dimension_count)`` array. The tree owns a copy converted to coordinate_type;
    its coordinates and topology remain fixed. Call ``activate(input_row, label)`` and ``deactivate(input_row)`` to
    change membership. Labels may repeat. Activating an already active row is an error; deactivate it before relabeling.

    count_type and label_type support int32 and int64, and coordinate_type supports float32 and float64. Queries use
    the existing distance measures and return ``(label, point)``. Treat the returned point and storage arrays as read-only.
    Bounds refit along parent paths, stopping at the first unchanged box. The query stack uses space proportional to
    the balanced tree's height; construction scratch arrays are released after the build.
    """
    count_type = np.dtype(count_type).type
    coordinate_type = np.dtype(coordinate_type).type
    label_type = np.dtype(label_type).type
    if count_type not in (np.int32, np.int64) or label_type not in (np.int32, np.int64):
        raise TypeError('Counts and labels require int32 or int64.')
    if coordinate_type not in (np.float32, np.float64):
        raise TypeError('Coordinates require float32 or float64.')
    max_count = np.iinfo(count_type).max
    min_label, max_label = np.iinfo(label_type).min, np.iinfo(label_type).max
    count_numba = nb.from_dtype(count_type)
    coordinate_numba = nb.from_dtype(coordinate_type)
    label_numba = nb.from_dtype(label_type)
    query_l2 = _make_nearest_query(_METRIC_L2)
    query_l1 = _make_nearest_query(METRIC_L1)
    query_linf = _make_nearest_query(METRIC_LINF)
    query_lp = _make_nearest_query(METRIC_LP)

    spec = [
        ('points', coordinate_numba[:, :]),
        ('tree_children', count_numba[:, :]),
        ('tree_parents', count_numba[:]),
        ('tree_bounds', coordinate_numba[:, :, :]),
        ('tree_labels', label_numba[:]),
        ('active', nb.boolean[:]),
        ('root', count_numba),
        ('num_active', count_numba),
        ('dim', count_numba),
        ('_query_stack', count_numba[:]),
        ('_query_measures', nb.float64[:]),
    ]

    @jitclass(spec)
    class KdTreeWithActivePoints:
        def __init__(self, points):
            if points.ndim != 2:
                raise ValueError('Points must be a two-dimensional array.')
            size, dim = points.shape
            if size > max_count or dim > max_count:
                raise ValueError('Point array dimensions exceed count_type.')
            if dim == 0:
                raise ValueError('Points must have at least one coordinate.')
            self.dim = dim
            self.num_active = 0
            self.points = np.empty((size, dim), dtype=coordinate_type)
            for i in range(size):
                for d in range(dim):
                    value = coordinate_type(points[i, d])
                    if not np.isfinite(value):
                        raise ValueError('Point coordinates must be finite.')
                    self.points[i, d] = value
            self.tree_children = np.full((size, 2), -1, dtype=count_type)
            self.tree_parents = np.full(size, -1, dtype=count_type)
            self.tree_bounds = np.empty((size, dim, 2), dtype=coordinate_type)
            self.tree_bounds[:, :, 0] = np.inf
            self.tree_bounds[:, :, 1] = -np.inf
            self.tree_labels = np.zeros(size, dtype=label_type)
            self.active = np.zeros(size, dtype=np.bool_)

            stack_size = 1
            subtree_size = size
            while subtree_size > 1:
                stack_size += 1
                subtree_size //= 2
            self._query_stack = np.empty(stack_size, dtype=count_type)
            self._query_measures = np.empty(stack_size, dtype=np.float64)
            row_ids = np.arange(size, dtype=count_type)
            indices = row_ids.copy()
            workspace = np.empty(size, dtype=coordinate_type)
            self.root = _build_tree(
                self.points, self.tree_children, self.tree_parents, indices, row_ids, workspace, 0, size, 0, -1
            )

        def __len__(self):
            return self.num_active

        def activate(self, point_index, label):
            """Activate a previously inactive input row with the supplied query label."""
            if point_index < 0 or point_index >= len(self.points):
                raise IndexError('Point index out of bounds.')
            if label < min_label or label > max_label:
                raise IndexError('Label out of bounds for label_type.')
            if self.active[point_index]:
                raise ValueError('Point is already active.')
            self.tree_labels[point_index] = label
            self.active[point_index] = True
            self.num_active += 1

            curr = point_index
            while curr != -1:
                changed = False
                for d in range(self.dim):
                    value = self.points[point_index, d]
                    if value < self.tree_bounds[curr, d, 0]:
                        self.tree_bounds[curr, d, 0] = value
                        changed = True
                    if value > self.tree_bounds[curr, d, 1]:
                        self.tree_bounds[curr, d, 1] = value
                        changed = True
                if not changed:
                    break
                curr = self.tree_parents[curr]

        def deactivate(self, point_index):
            """Deactivate an input row and shrink the bounds that depended on it."""
            if point_index < 0 or point_index >= len(self.points):
                raise IndexError('Point index out of bounds.')
            if not self.active[point_index]:
                raise KeyError('Point is not active.')
            self.active[point_index] = False
            self.num_active -= 1
            curr = point_index
            while curr != -1:
                changed = False
                for d in range(self.dim):
                    low = np.inf
                    high = -np.inf
                    if self.active[curr]:
                        low = self.points[curr, d]
                        high = low
                    for side in (0, 1):
                        child = self.tree_children[curr, side]
                        if child != -1:
                            low = min(low, self.tree_bounds[child, d, 0])
                            high = max(high, self.tree_bounds[child, d, 1])
                    if low != self.tree_bounds[curr, d, 0] or high != self.tree_bounds[curr, d, 1]:
                        self.tree_bounds[curr, d, 0] = low
                        self.tree_bounds[curr, d, 1] = high
                        changed = True
                if not changed:
                    break
                curr = self.tree_parents[curr]

        def nearest(self, reference_point):
            """Return the nearest active label and point under squared Euclidean distance."""
            return query_l2(self, reference_point, 0.0)

        def nearest_l1(self, reference_point):
            """Return the nearest active label and point under Manhattan distance."""
            return query_l1(self, reference_point, 0.0)

        def nearest_linf(self, reference_point):
            """Return the nearest active label and point under Chebyshev distance."""
            return query_linf(self, reference_point, 0.0)

        def nearest_lp(self, reference_point, p):
            """Return the nearest active label and point under Lp for finite p >= 1.

            Large powers can overflow; use nearest_linf for the limiting metric.
            """
            if not np.isfinite(p) or p < 1.0:
                raise ValueError('Lp queries require finite p >= 1.')
            return query_lp(self, reference_point, p)

    return KdTreeWithActivePoints
