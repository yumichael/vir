"""A balanced k-d tree over fixed points whose active subset can change.

Input rows retain their indices. Activation assigns an external label to a row; deactivation removes that row from
queries without changing the tree's geometry. Bounds contain only active points. Nearest queries break computed-distance
ties by the smallest label, then the smallest input row for repeated labels.
"""

from collections.abc import Callable
from functools import cache
from typing import cast, final

import numba as nb
import numpy as np

from vir.core.base.jit import from_dtype, jitclass, njit
from vir.core.base.numeric_types import (
    Array3D,
    Floating,
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
    at2,
    at3,
)
from vir.core.structures.nearest_neighbor.color_index import FixedTreeState
from vir.core.structures.nearest_neighbor.metrics import (
    METRIC_L1,
    METRIC_LINF,
    METRIC_LP,
    point_distance_measure,
)
from vir.core.structures.nearest_neighbor.quickselect import quickselect_indices

# Existing shared Numba kernels have dynamically inferred signatures.
_point_measure = cast(
    Callable[[Matrix[StandardFloat], Integer, Vector[StandardFloat], Integer, int, Floating], Floating],
    cast(object, point_distance_measure),
)
_partition = cast(
    Callable[[Vector[StandardInt], Vector[StandardFloat], Vector[StandardInt], Integer], None],
    cast(object, quickselect_indices),
)

_METRIC_L2 = 3


@njit(inline='always')
def _box_distance_measure(
    reference: Vector[StandardFloat], bounds: Matrix[StandardFloat], dim: Integer, metric_code: int, p: Floating
):
    measure = 0.0
    for d in range(dim):
        # Keep the subtraction's dtype so float32 powers round as they do for point distances.
        if at1(reference, d) < at2(bounds, d, 0):
            gap = at2(bounds, d, 0) - at1(reference, d)
        elif at1(reference, d) > at2(bounds, d, 1):
            gap = at1(reference, d) - at2(bounds, d, 1)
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
def _build_tree(
    points: Matrix[StandardFloat],
    children: Matrix[StandardInt],
    parents: Vector[StandardInt],
    indices: Vector[StandardInt],
    row_ids: Vector[StandardInt],
    workspace: Vector[StandardFloat],
    start: Integer,
    stop: Integer,
    depth: Integer,
    parent: Integer,
) -> Integer:
    if start == stop:
        return -1
    median = (start + stop) // 2
    if stop - start > 1:
        axis, widest = 0, -1.0
        for d in range(points.shape[1]):
            lo, hi = np.inf, -np.inf
            for i in range(start, stop):
                value = at2(points, at1(indices, i), d)
                lo, hi = min(lo, value), max(hi, value)
            if hi - lo > widest:
                axis, widest = d, hi - lo
        for i in range(start, stop):
            workspace[i] = at2(points, at1(indices, i), axis)
        _partition(indices[start:stop], workspace[start:stop], row_ids, median - start)
    node = at1(indices, median)
    parents[node] = parent
    children[node, 0] = _build_tree(
        points, children, parents, indices, row_ids, workspace, start, median, depth + 1, node
    )
    children[node, 1] = _build_tree(
        points, children, parents, indices, row_ids, workspace, median + 1, stop, depth + 1, node
    )
    return node


@cache
def _make_nearest_query(metric_code: int):
    """Specialize the traversal by metric so Euclidean queries do not dispatch per coordinate."""

    @njit
    def query(tree: FixedTreeState, reference_point: Vector[StandardFloat], p: Floating):
        if tree.num_active == 0:
            raise ValueError('Tree is empty.')
        if len(reference_point) != tree.dim:
            raise ValueError('Reference point has incorrect dimension.')
        for d in range(tree.dim):
            if not np.isfinite(at1(reference_point, d)):
                raise ValueError('Reference point must be finite.')

        stack = tree.query_stack
        measures = tree.query_measures
        stack[0] = tree.root
        measures[0] = 0.0
        stack_top = 1
        best_idx = at1(tree.tree_minimum_rows, tree.root)
        if metric_code == _METRIC_L2:
            best_measure = 0.0
            for d in range(tree.dim):
                diff = at2(tree.points, best_idx, d) - at1(reference_point, d)
                best_measure += diff * diff
        else:
            best_measure = _point_measure(tree.points, best_idx, reference_point, tree.dim, metric_code, p)

        while stack_top:
            stack_top -= 1
            curr = at1(stack, stack_top)
            # A better point found since this node was queued may now exclude its whole subtree.
            minimum = at1(tree.tree_minimum_rows, curr)
            if minimum == -1:
                continue
            if best_idx != -1 and at1(measures, stack_top) == best_measure:
                if (at1(tree.tree_labels, minimum), minimum) >= (at1(tree.tree_labels, best_idx), best_idx):
                    continue
            if at1(measures, stack_top) > best_measure:
                continue

            if at1(tree.active, curr):
                if metric_code == _METRIC_L2:
                    measure = 0.0
                    for d in range(tree.dim):
                        diff = at2(tree.points, curr, d) - at1(reference_point, d)
                        measure += diff * diff
                else:
                    measure = _point_measure(tree.points, curr, reference_point, tree.dim, metric_code, p)
                if (
                    best_idx == -1
                    or measure < best_measure
                    or (
                        measure == best_measure
                        and (
                            at1(tree.tree_labels, curr) < at1(tree.tree_labels, best_idx)
                            or (at1(tree.tree_labels, curr) == at1(tree.tree_labels, best_idx) and curr < best_idx)
                        )
                    )
                ):
                    best_idx = curr
                    best_measure = measure

            near = at2(tree.tree_children, curr, 0)
            far = at2(tree.tree_children, curr, 1)
            near_measure = np.inf
            far_measure = np.inf
            if near != -1:
                if at3(tree.tree_bounds, near, 0, 0) > at3(tree.tree_bounds, near, 0, 1):
                    near = -1
                else:
                    near_measure = _box_distance_measure(
                        reference_point, tree.tree_bounds[near, :], tree.dim, metric_code, p
                    )
            if far != -1:
                if at3(tree.tree_bounds, far, 0, 0) > at3(tree.tree_bounds, far, 0, 1):
                    far = -1
                else:
                    far_measure = _box_distance_measure(
                        reference_point, tree.tree_bounds[far, :], tree.dim, metric_code, p
                    )
            prefer_far = far_measure < near_measure
            if far != -1 and near != -1 and far_measure == near_measure:
                far_minimum = at1(tree.tree_minimum_rows, far)
                near_minimum = at1(tree.tree_minimum_rows, near)
                prefer_far = (at1(tree.tree_labels, far_minimum), far_minimum) < (
                    at1(tree.tree_labels, near_minimum),
                    near_minimum,
                )
            if prefer_far:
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

        return at1(tree.tree_labels, best_idx), tree.points[best_idx, :]

    return query


@cache
def get_kd_tree_with_active_points_jitclass(
    count_type: StandardIntType, coordinate_type: StandardFloatType, label_type: StandardIntType
):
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
    count_numba = from_dtype(count_type)
    coordinate_numba = from_dtype(coordinate_type)
    label_numba = from_dtype(label_type)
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
        ('tree_minimum_rows', count_numba[:]),
        ('root', count_numba),
        ('num_active', count_numba),
        ('dim', count_numba),
        ('query_stack', count_numba[:]),
        ('_query_stack', count_numba[:]),
        ('query_measures', nb.float64[:]),
    ]

    @final
    @jitclass(spec)
    class KdTreeWithActivePoints:
        def __init__(self, points: Matrix[StandardFloat]) -> None:
            if points.ndim != 2:
                raise ValueError('Points must be a two-dimensional array.')
            size, dim = points.shape
            if size > max_count or dim > max_count:
                raise ValueError('Point array dimensions exceed count_type.')
            if dim == 0:
                raise ValueError('Points must have at least one coordinate.')
            self.dim = dim
            self.num_active = 0
            self.points: Matrix[StandardFloat] = np.empty((size, dim), dtype=coordinate_type)
            for i in range(size):
                for d in range(dim):
                    value = coordinate_type(at2(points, i, d))
                    if not np.isfinite(value):
                        raise ValueError('Point coordinates must be finite.')
                    self.points[i, d] = value
            self.tree_children: Matrix[StandardInt] = np.full((size, 2), -1, dtype=count_type)
            self.tree_parents: Vector[StandardInt] = np.full(size, -1, dtype=count_type)
            self.tree_bounds: Array3D[StandardFloat] = np.empty((size, dim, 2), dtype=coordinate_type)
            self.tree_bounds[:, :, 0] = np.inf
            self.tree_bounds[:, :, 1] = -np.inf
            self.tree_labels: Vector[StandardInt] = np.zeros(size, dtype=label_type)
            self.active: Vector[np.bool_] = np.zeros(size, dtype=np.bool_)
            self.tree_minimum_rows: Vector[StandardInt] = np.full(size, -1, dtype=count_type)

            stack_size = 1
            subtree_size = size
            while subtree_size > 1:
                stack_size += 1
                subtree_size //= 2
            self.query_stack: Vector[StandardInt] = np.empty(stack_size, dtype=count_type)
            self._query_stack = self.query_stack
            self.query_measures: Vector[np.float64] = np.empty(stack_size, dtype=np.float64)
            row_ids = np.arange(size, dtype=count_type)
            indices = row_ids.copy()
            workspace = np.empty(size, dtype=coordinate_type)
            self.root = _build_tree(
                self.points, self.tree_children, self.tree_parents, indices, row_ids, workspace, 0, size, 0, -1
            )

        def _refit_minimum_row(self, node: Integer):
            minimum = node if at1(self.active, node) else -1
            for side in (0, 1):
                child = at2(self.tree_children, node, side)
                if child != -1:
                    candidate = at1(self.tree_minimum_rows, child)
                    if candidate != -1:
                        if minimum == -1 or (at1(self.tree_labels, candidate), candidate) < (
                            at1(self.tree_labels, minimum),
                            minimum,
                        ):
                            minimum = candidate
            changed = minimum != at1(self.tree_minimum_rows, node)
            self.tree_minimum_rows[node] = minimum
            return changed

        def __len__(self):
            return self.num_active

        def activate(self, point_index: Integer, label: Integer):
            """Activate a previously inactive input row with the supplied query label."""
            if point_index < 0 or point_index >= len(self.points):
                raise IndexError('Point index out of bounds.')
            if label < min_label or label > max_label:
                raise IndexError('Label out of bounds for label_type.')
            if at1(self.active, point_index):
                raise ValueError('Point is already active.')
            self.tree_labels[point_index] = label
            self.active[point_index] = True
            self.num_active += 1

            curr = point_index
            while curr != -1:
                changed = self._refit_minimum_row(curr)
                for d in range(self.dim):
                    value = at2(self.points, point_index, d)
                    if value < at3(self.tree_bounds, curr, d, 0):
                        self.tree_bounds[curr, d, 0] = value
                        changed = True
                    if value > at3(self.tree_bounds, curr, d, 1):
                        self.tree_bounds[curr, d, 1] = value
                        changed = True
                if not changed:
                    break
                curr = at1(self.tree_parents, curr)

        def deactivate(self, point_index: Integer):
            """Deactivate an input row and shrink the bounds that depended on it."""
            if point_index < 0 or point_index >= len(self.points):
                raise IndexError('Point index out of bounds.')
            if not at1(self.active, point_index):
                raise KeyError('Point is not active.')
            self.active[point_index] = False
            self.num_active -= 1
            curr = point_index
            while curr != -1:
                changed = self._refit_minimum_row(curr)
                for d in range(self.dim):
                    low = np.inf
                    high = -np.inf
                    if at1(self.active, curr):
                        low = at2(self.points, curr, d)
                        high = low
                    for side in (0, 1):
                        child = at2(self.tree_children, curr, side)
                        if child != -1:
                            low = min(low, at3(self.tree_bounds, child, d, 0))
                            high = max(high, at3(self.tree_bounds, child, d, 1))
                    if low != at3(self.tree_bounds, curr, d, 0) or high != at3(self.tree_bounds, curr, d, 1):
                        self.tree_bounds[curr, d, 0] = low
                        self.tree_bounds[curr, d, 1] = high
                        changed = True
                if not changed:
                    break
                curr = at1(self.tree_parents, curr)

        def nearest(self, reference_point: Vector[StandardFloat]):
            """Return the nearest active label and point under squared Euclidean distance."""
            return query_l2(self, reference_point, 0.0)

        def nearest_l1(self, reference_point: Vector[StandardFloat]):
            """Return the nearest active label and point under Manhattan distance."""
            return query_l1(self, reference_point, 0.0)

        def nearest_linf(self, reference_point: Vector[StandardFloat]):
            """Return the nearest active label and point under Chebyshev distance."""
            return query_linf(self, reference_point, 0.0)

        def nearest_lp(self, reference_point: Vector[StandardFloat], p: Floating):
            """Return the nearest active label and point under Lp for finite p >= 1.

            Large powers can overflow; use nearest_linf for the limiting metric.
            """
            if not np.isfinite(p) or p < 1.0:
                raise ValueError('Lp queries require finite p >= 1.')
            return query_lp(self, reference_point, p)

    return KdTreeWithActivePoints
