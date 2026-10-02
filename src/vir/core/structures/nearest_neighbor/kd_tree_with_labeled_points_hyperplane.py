import math
from functools import cache

import numba as nb
import numpy as np
from numba import njit

from vir.core.base.jit import from_dtype, jitclass
from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
    at2,
)
from vir.core.structures.nearest_neighbor.metrics import (
    METRIC_L1,
    METRIC_LINF,
    METRIC_LP,
    axis_gap_measure,
    point_distance_measure,
)


@njit
def _build_tree_recursive_njit(
    points: Matrix[StandardFloat | StandardInt],
    tree_data: Matrix[StandardInt],
    indices: Vector[StandardInt],
    depth: int,
    dim: int,
    count_type: StandardIntType,
    coordinate_type: StandardFloatType | StandardIntType,
) -> Integer:
    """
    External njit helper function to recursively build a balanced KD-Tree.
    (Numba jitclass does not support recursive methods.)

    tree_data layout (per node):
    [0] = left child index
    [1] = right child index
    [2] = axis
    [3] = valid flag (as count_type: 0 or 1)
    """
    N = len(indices)
    if N == 0:
        return -1

    axis = depth % dim
    mid = N // 2

    # Sort indices based on points[idx, axis] to find median
    vals = np.empty(N, dtype=coordinate_type)
    for i in range(N):
        vals[i] = points[indices[i], axis]

    sorted_arg_indices = np.argsort(vals)
    sorted_indices = indices[sorted_arg_indices]

    node_idx = at1(sorted_indices, mid)
    tree_data[node_idx, 2] = axis  # axis

    left_indices = sorted_indices[:mid]
    right_indices = sorted_indices[mid + 1 :]

    tree_data[node_idx, 0] = _build_tree_recursive_njit(
        points, tree_data, left_indices, depth + 1, dim, count_type, coordinate_type
    )
    tree_data[node_idx, 1] = _build_tree_recursive_njit(
        points, tree_data, right_indices, depth + 1, dim, count_type, coordinate_type
    )

    return node_idx


@cache
def get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass(
    count_type: StandardIntType,
    coordinate_type: StandardFloatType | StandardIntType,
    label_type: StandardIntType,
    *,
    prune_empty_subtrees: bool = False,
):
    """
    Factory to create a specialized JIT-compiled KD-Tree class.

    Args:
        count_type: Dtype for internal indexing (e.g., np.int32).
        coordinate_type: Dtype for point coordinates (e.g., np.float32 or np.float64).
        label_type: Dtype for external labels (e.g., np.int32).
        prune_empty_subtrees: Track whether each subtree contains live points, so queries can skip empty branches.

    Empty-subtree pruning adds one parent index and one boolean per storage slot. It retains the original
    split-plane distance tests. The default allocates no subtree-tracking storage per slot.
    """

    # Rebuild constant: Trigger rebuild if next_free_idx / num_active > REBUILD_RATIO
    REBUILD_RATIO = 2.0

    count_type_numba = from_dtype(count_type)
    coordinate_type_numba = from_dtype(coordinate_type)
    label_type_numba = from_dtype(label_type)

    if np.issubdtype(label_type, np.integer):
        LARGEST_POSSIBLE_LABEL = label_type(np.iinfo(label_type).max)
    else:
        assert False, 'Unsupported label type'

    DEFAULT_ABSOLUTE_TOLERANCE = 0.0

    # Tree data indices (for AoS structure)
    IDX_LEFT = 0
    IDX_RIGHT = 1
    IDX_AXIS = 2
    IDX_VALID = 3

    kd_tree_with_labeled_points_spec = [
        # --- Tree Storage (Array of Structures approach) ---
        ('points', coordinate_type_numba[:, :]),
        # (max_size,) - External labels
        ('tree_labels', label_type_numba[:]),
        # (max_size, 4) - Combined tree data: [left, right, axis, valid]
        ('tree_data', count_type_numba[:, :]),
        # Optional live-subtree tracking; empty arrays when disabled.
        ('tree_parents', count_type_numba[:]),
        ('subtree_has_live_points', nb.boolean[:]),
        # --- Tree State ---
        ('root', count_type_numba),
        ('next_free_idx', count_type_numba),
        ('num_active', count_type_numba),
        ('dim', count_type_numba),
        ('capacity', count_type_numba),
        # --- Direct Array Mapping ---
        ('label_to_index_map', count_type_numba[:]),
        ('max_label_size', count_type_numba),
        # --- Pre-allocated Query Stack (adaptive size) ---
        ('_query_stack', count_type_numba[:]),
        ('_max_query_depth', count_type_numba),
        # --- Floating point tolerance ---
        ('atol', coordinate_type_numba),
    ]

    @jitclass(kd_tree_with_labeled_points_spec)
    class KdTreeWithLabeledPointsHyperplanePruning:
        def __init__(self, max_size: int, dimension_count: int, max_label_size: int):
            '''Initialize the data structure allowing for at most max_size number of points
            and labels bounded by max_label_size. Dimension is set upfront.'''
            self.capacity: int = max_size
            self.num_active: int = 0
            self.next_free_idx: int = 0
            self.root: Integer = -1
            self.dim: int = dimension_count
            self.max_label_size: int = max_label_size
            self.atol: float = DEFAULT_ABSOLUTE_TOLERANCE

            self._max_query_depth: int = max_size

            # Initialize Tree Arrays
            self.points: Matrix[StandardFloat | StandardInt] = np.zeros(
                (max_size, dimension_count), dtype=coordinate_type
            )
            self.tree_labels: Vector[StandardInt] = np.zeros(max_size, dtype=label_type)

            # Combined tree data: [left, right, axis, valid]
            self.tree_data: Matrix[StandardInt] = np.zeros((max_size, 4), dtype=count_type)
            self.tree_data[:, IDX_LEFT] = -1
            self.tree_data[:, IDX_RIGHT] = -1
            tracking_capacity = max_size if prune_empty_subtrees else 0
            self.tree_parents: Vector[StandardInt] = np.full(tracking_capacity, -1, dtype=count_type)
            self.subtree_has_live_points: Vector[np.bool_] = np.zeros(tracking_capacity, dtype=np.bool_)

            # Initialize Direct Array Map
            self.label_to_index_map: Vector[StandardInt] = np.full(max_label_size, -1, dtype=count_type)

            # Pre-allocated stack for nearest neighbor queries
            self._query_stack: Vector[StandardInt] = np.empty(self._max_query_depth, dtype=count_type)

        def set_absolute_tolerance(self, atol: float):
            assert atol == 0.0, 'Only 0.0 tolerance supported right now.'
            self.atol = atol

        def _map_get(self, label: Integer) -> Integer:
            """Returns index in tree arrays, or -1 if not found."""
            if label < 0 or label >= self.max_label_size:
                return -1
            return at1(self.label_to_index_map, label)

        def _map_put(self, label: Integer, tree_idx: int):
            """Insert or Update mapping label -> tree_idx."""
            self.label_to_index_map[label] = tree_idx

        def _map_delete(self, label: Integer):
            """Delete label mapping."""
            if label < 0 or label >= self.max_label_size:
                return
            self.label_to_index_map[label] = -1

        def __len__(self) -> int:
            return self.num_active

        def _rebuild(self):
            """Compacts arrays and rebuilds a balanced KD-Tree."""
            if self.num_active == 0:
                self.root = -1
                self.next_free_idx = 0
                return

            write_ptr = 0
            for read_ptr in range(self.next_free_idx):
                if at2(self.tree_data, read_ptr, IDX_VALID) == 1:
                    if read_ptr != write_ptr:
                        self.points[write_ptr] = self.points[read_ptr, :]
                        self.tree_labels[write_ptr] = at1(self.tree_labels, read_ptr)
                    write_ptr += 1

            self.next_free_idx = write_ptr
            # Deleted labels are already unmapped; remap only the compacted live labels.
            for i in range(self.next_free_idx):
                lbl = at1(self.tree_labels, i)
                self._map_put(lbl, i)
                self.tree_data[i, IDX_VALID] = 1
                self.tree_data[i, IDX_LEFT] = -1
                self.tree_data[i, IDX_RIGHT] = -1

            indices = np.arange(self.next_free_idx, dtype=count_type)
            self.root = _build_tree_recursive_njit(
                self.points, self.tree_data, indices, 0, self.dim, count_type, coordinate_type
            )

            if prune_empty_subtrees:
                # Rebuilding compacts to live points, so every rebuilt subtree is nonempty.
                self.subtree_has_live_points[: self.next_free_idx] = True
                self.tree_parents[self.root] = -1
                for idx in range(self.next_free_idx):
                    for side in (IDX_LEFT, IDX_RIGHT):
                        child = at2(self.tree_data, idx, side)
                        if child != -1:
                            self.tree_parents[child] = idx

        def _refresh_live_subtrees(self, idx: Integer):
            """Propagate changed liveness through the first unchanged ancestor."""
            while idx != -1:
                has_live_points = int(at2(self.tree_data, idx, IDX_VALID)) == 1
                if not has_live_points:
                    for side in (IDX_LEFT, IDX_RIGHT):
                        child = at2(self.tree_data, idx, side)
                        if child != -1 and self.subtree_has_live_points[child]:
                            has_live_points = True
                            break
                if has_live_points == self.subtree_has_live_points[idx]:
                    break
                self.subtree_has_live_points[idx] = has_live_points
                idx = at1(self.tree_parents, idx)

        def __setitem__(self, label: Integer, point: Vector[StandardFloat | StandardInt]):
            if label < 0 or label >= self.max_label_size:
                raise IndexError("Label out of bounds for direct mapping.")

            existing_idx = self._map_get(label)
            if existing_idx != -1:
                self.tree_data[existing_idx, IDX_VALID] = 0
                self.num_active -= 1
                if prune_empty_subtrees:
                    self._refresh_live_subtrees(existing_idx)

            rebuild_needed = self.next_free_idx >= self.capacity or self.next_free_idx > self.num_active * REBUILD_RATIO
            if rebuild_needed:
                # Unmap the pending replacement even if inserting its new point fails after the rebuild.
                if existing_idx != -1:
                    self._map_delete(label)
                self._rebuild()
                if self.next_free_idx >= self.capacity:
                    raise IndexError("KdTreeWithLabeledPoints capacity full.")

            idx = self.next_free_idx
            self.next_free_idx += 1
            self.points[idx] = point
            self.tree_labels[idx] = label
            self.tree_data[idx, IDX_VALID] = 1
            self.tree_data[idx, IDX_LEFT] = -1
            self.tree_data[idx, IDX_RIGHT] = -1
            if prune_empty_subtrees:
                self.tree_parents[idx] = -1
                self.subtree_has_live_points[idx] = True

            self._map_put(label, idx)
            self.num_active += 1

            if self.root == -1:
                self.root = idx
                self.tree_data[idx, IDX_AXIS] = 0
                return

            curr = self.root
            while True:
                axis = at2(self.tree_data, curr, IDX_AXIS)
                if at1(point, axis) < at2(self.points, curr, axis):
                    next_node = at2(self.tree_data, curr, IDX_LEFT)
                    if next_node == -1:
                        self.tree_data[curr, IDX_LEFT] = idx
                        self.tree_data[idx, IDX_AXIS] = (axis + 1) % self.dim
                        if prune_empty_subtrees:
                            self.tree_parents[idx] = curr
                            self._refresh_live_subtrees(curr)
                        break
                    curr = next_node
                else:
                    next_node = at2(self.tree_data, curr, IDX_RIGHT)
                    if next_node == -1:
                        self.tree_data[curr, IDX_RIGHT] = idx
                        self.tree_data[idx, IDX_AXIS] = (axis + 1) % self.dim
                        if prune_empty_subtrees:
                            self.tree_parents[idx] = curr
                            self._refresh_live_subtrees(curr)
                        break
                    curr = next_node

        def remove(self, label: Integer):
            idx = self._map_get(label)
            if idx == -1:
                raise KeyError("Label not found for deletion.")
            self.tree_data[idx, IDX_VALID] = 0
            self._map_delete(label)
            self.num_active -= 1
            if prune_empty_subtrees:
                self._refresh_live_subtrees(idx)

        def nearest(
            self, reference_point: Vector[StandardFloat | StandardInt]
        ) -> tuple[Integer, Vector[StandardFloat | StandardInt]]:
            '''Return the nearest point's label and coordinates as measured from the reference point.
            In case of ties, return the point with the smallest label.'''
            if self.root == -1 or self.num_active == 0:
                raise ValueError("Tree is empty.")

            stack = self._query_stack
            stack[0] = self.root
            stack_top = 1

            min_dist_sq = np.inf
            best_idx = -1
            best_label = LARGEST_POSSIBLE_LABEL

            while stack_top > 0:
                stack_top -= 1
                curr = at1(stack, stack_top)

                dist_sq = 0.0
                for d in range(self.dim):
                    diff = at2(self.points, curr, d) - at1(reference_point, d)
                    dist_sq += diff * diff

                if at2(self.tree_data, curr, IDX_VALID) == 1:
                    curr_label = at1(self.tree_labels, curr)
                    if dist_sq < min_dist_sq:
                        # Clear winner
                        min_dist_sq = dist_sq
                        best_idx = curr
                        best_label = curr_label
                    elif dist_sq == min_dist_sq:
                        # Tie-break zone
                        if curr_label < best_label:
                            best_idx = curr
                            best_label = curr_label

                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)
                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                if (
                    far_child != -1
                    and (not prune_empty_subtrees or self.subtree_has_live_points[far_child])
                    and diff * diff <= min_dist_sq
                ):
                    stack[stack_top] = far_child
                    stack_top += 1
                if near_child != -1 and (not prune_empty_subtrees or self.subtree_has_live_points[near_child]):
                    stack[stack_top] = near_child
                    stack_top += 1

            return at1(self.tree_labels, best_idx), self.points[best_idx, :]

        def _nearest_metric(
            self, reference_point: Vector[StandardFloat | StandardInt], metric_code: int, p: float
        ) -> tuple[Integer, Vector[StandardFloat | StandardInt]]:
            '''Shared traversal behind the non-Euclidean queries, comparing distances in the measure space of
            metric_code (see vir.core.structures.nearest_neighbor.metrics).

            The bound is the gap to the splitting plane along one axis. That is exact for every Lp and costs a single
            op to evaluate, but it is loose, and how loose depends on the metric: it never grows with dimension while
            an L1 radius does, so L1 barely prunes at all here. Measured over 50k points in 8 dimensions, this visits
            23x the nodes the AABB tree visits for L1, against 5x to 8x for the other metrics.'''
            if self.root == -1 or self.num_active == 0:
                raise ValueError("Tree is empty.")

            stack = self._query_stack
            stack[0] = self.root
            stack_top = 1

            min_measure = np.inf
            best_idx = -1
            best_label = LARGEST_POSSIBLE_LABEL

            while stack_top > 0:
                stack_top -= 1
                curr = at1(stack, stack_top)

                if at2(self.tree_data, curr, IDX_VALID) == 1:
                    measure = point_distance_measure(self.points, curr, reference_point, self.dim, metric_code, p)
                    curr_label = at1(self.tree_labels, curr)
                    if measure < min_measure:
                        # Clear winner
                        min_measure = measure
                        best_idx = curr
                        best_label = curr_label
                    elif measure == min_measure:
                        # Tie-break zone
                        if curr_label < best_label:
                            best_idx = curr
                            best_label = curr_label

                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)
                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                # Use <= so that a subtree exactly at the current best radius is still searched: it may hold a tied
                # point with a smaller label.
                if (
                    far_child != -1
                    and (not prune_empty_subtrees or self.subtree_has_live_points[far_child])
                    and axis_gap_measure(diff, metric_code, p) <= min_measure
                ):
                    stack[stack_top] = far_child
                    stack_top += 1
                if near_child != -1 and (not prune_empty_subtrees or self.subtree_has_live_points[near_child]):
                    stack[stack_top] = near_child
                    stack_top += 1

            return at1(self.tree_labels, best_idx), self.points[best_idx, :]

        def nearest_l1(
            self, reference_point: Vector[StandardFloat | StandardInt]
        ) -> tuple[Integer, Vector[StandardFloat | StandardInt]]:
            '''Return the nearest point's label and coordinates under the L1 (Manhattan) distance.
            In case of ties, return the point with the smallest label.'''
            return self._nearest_metric(reference_point, METRIC_L1, 0.0)

        def nearest_linf(
            self, reference_point: Vector[StandardFloat | StandardInt]
        ) -> tuple[Integer, Vector[StandardFloat | StandardInt]]:
            '''Return the nearest point's label and coordinates under the L-infinity (Chebyshev) distance.
            In case of ties, return the point with the smallest label.'''
            return self._nearest_metric(reference_point, METRIC_LINF, 0.0)

        def nearest_lp(
            self, reference_point: Vector[StandardFloat | StandardInt], p: float
        ) -> tuple[Integer, Vector[StandardFloat | StandardInt]]:
            '''Return the nearest point's label and coordinates under the Lp distance, for any p >= 1.
            In case of ties, return the point with the smallest label.

            Costs a pow per coordinate, so prefer nearest, nearest_l1 or nearest_linf where they apply. Very large p
            overflows the p-th powers; use nearest_linf for that limit.'''
            assert p >= 1.0, 'Lp queries require p >= 1.'
            return self._nearest_metric(reference_point, METRIC_LP, p)

        def nearest_with_tolerance(
            self, reference_point: Vector[StandardFloat | StandardInt]
        ) -> tuple[Integer, Vector[StandardFloat | StandardInt]]:
            '''!!! Legacy function. Not kept up to date.

            Return the nearest point's label and coordinates as measured from the reference point.
            In case of ties (within tolerance), return the point with the smallest label.'''
            if self.root == -1 or self.num_active == 0:
                raise ValueError("Tree is empty.")

            stack = self._query_stack
            stack[0] = self.root
            stack_top = 1

            min_dist = np.inf
            best_idx = -1
            best_label = LARGEST_POSSIBLE_LABEL

            while stack_top > 0:
                stack_top -= 1
                curr = at1(stack, stack_top)

                dist_sq = 0.0
                for d in range(self.dim):
                    diff = at2(self.points, curr, d) - at1(reference_point, d)
                    dist_sq += diff * diff
                dist = math.sqrt(dist_sq)

                if at2(self.tree_data, curr, IDX_VALID) == 1:
                    curr_label = at1(self.tree_labels, curr)
                    if dist < min_dist - self.atol:
                        # Clear winner
                        min_dist = dist
                        best_idx = curr
                        best_label = curr_label
                    elif abs(dist - min_dist) <= self.atol:
                        # Tie-break zone
                        if curr_label < best_label:
                            best_idx = curr
                            best_label = curr_label
                        # ALWAYS track the true mathematical minimum to keep the window tight
                        if dist < min_dist:
                            min_dist = dist

                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)
                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                if (
                    far_child != -1
                    and (not prune_empty_subtrees or self.subtree_has_live_points[far_child])
                    and abs(diff) <= min_dist + self.atol
                ):
                    stack[stack_top] = far_child
                    stack_top += 1
                if near_child != -1 and (not prune_empty_subtrees or self.subtree_has_live_points[near_child]):
                    stack[stack_top] = near_child
                    stack_top += 1

            return at1(self.tree_labels, best_idx), self.points[best_idx, :]

        # One pass algorithm, worse if many ties can occur at all levels in the tree
        def nearest_ties_labels_assign(
            self, reference_point: Vector[StandardFloat | StandardInt], labels_buffer: Vector[StandardInt]
        ) -> int:
            '''!!! Legacy function. Not kept up to date.'''
            if self.root == -1 or self.num_active == 0:
                return 0

            stack = self._query_stack
            stack[0] = self.root
            stack_top = 1

            min_dist_sq = np.inf
            buffer_count = 0
            max_buffer_len = len(labels_buffer)

            while stack_top > 0:
                stack_top -= 1
                curr = at1(stack, stack_top)

                dist_sq = 0.0
                for d in range(self.dim):
                    diff = at2(self.points, curr, d) - at1(reference_point, d)
                    dist_sq += diff * diff

                if at2(self.tree_data, curr, IDX_VALID) == 1:
                    is_close = np.isclose(dist_sq, min_dist_sq, rtol=0.0, atol=self.atol)
                    if dist_sq < min_dist_sq and not is_close:
                        min_dist_sq = dist_sq
                        buffer_count = 0
                        labels_buffer[buffer_count] = at1(self.tree_labels, curr)
                        buffer_count += 1
                    elif is_close:
                        if buffer_count < max_buffer_len:
                            labels_buffer[buffer_count] = at1(self.tree_labels, curr)
                            buffer_count += 1
                        else:
                            raise IndexError("labels_buffer too small to hold all closest points.")

                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)
                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                if (
                    far_child != -1
                    and (not prune_empty_subtrees or self.subtree_has_live_points[far_child])
                    and (diff * diff <= min_dist_sq or np.isclose(diff * diff, min_dist_sq, rtol=0.0, atol=self.atol))
                ):
                    stack[stack_top] = far_child
                    stack_top += 1
                if near_child != -1 and (not prune_empty_subtrees or self.subtree_has_live_points[near_child]):
                    stack[stack_top] = near_child
                    stack_top += 1

            return buffer_count

        # Two pass algorithm. Too slow when there aren't many ties.
        def nearest_ties_labels_assign_two_pass(
            self,
            reference_point: Vector[StandardFloat | StandardInt],
            labels_buffer: Vector[StandardInt],
        ) -> int:
            """
            !!! Legacy function. Not kept up to date.

            Writes the labels of all points tied for nearest distance into labels_buffer.
            Returns the number of labels written.
            """

            # -------------------------------
            # Phase 1: find minimum distance
            # -------------------------------
            stack = self._query_stack
            stack_top = 0
            stack[stack_top] = self.root
            stack_top += 1

            min_dist_sq = np.inf

            while stack_top > 0:
                stack_top -= 1
                curr = at1(stack, stack_top)
                if curr == -1:
                    continue

                # Distance
                dist_sq = 0.0
                for d in range(self.dim):
                    diff = at2(self.points, curr, d) - at1(reference_point, d)
                    dist_sq += diff * diff

                if at2(self.tree_data, curr, IDX_VALID) == 1 and (
                    dist_sq < min_dist_sq and not np.isclose(dist_sq, min_dist_sq, rtol=0.0, atol=self.atol)
                ):
                    min_dist_sq = dist_sq

                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)

                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                if near_child != -1 and (not prune_empty_subtrees or self.subtree_has_live_points[near_child]):
                    stack[stack_top] = near_child
                    stack_top += 1

                # Strict pruning in phase 1
                if (
                    far_child != -1
                    and (not prune_empty_subtrees or self.subtree_has_live_points[far_child])
                    and (
                        diff * diff < min_dist_sq and not np.isclose(diff * diff, min_dist_sq, rtol=0.0, atol=self.atol)
                    )
                ):
                    stack[stack_top] = far_child
                    stack_top += 1

            # -------------------------------
            # Phase 2: collect all ties
            # -------------------------------
            stack_top = 0
            stack[stack_top] = self.root
            stack_top += 1

            buffer_count = 0
            max_buffer_len = len(labels_buffer)

            while stack_top > 0:
                stack_top -= 1
                curr = at1(stack, stack_top)
                if curr == -1:
                    continue

                # Distance
                dist_sq = 0.0
                for d in range(self.dim):
                    diff = at2(self.points, curr, d) - at1(reference_point, d)
                    dist_sq += diff * diff

                if at2(self.tree_data, curr, IDX_VALID) == 1 and np.isclose(
                    dist_sq, min_dist_sq, rtol=0.0, atol=self.atol
                ):
                    if buffer_count < max_buffer_len:
                        labels_buffer[buffer_count] = at1(self.tree_labels, curr)
                        buffer_count += 1
                    else:
                        raise IndexError("labels_buffer too small to hold all nearest ties.")

                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)

                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                if near_child != -1 and (not prune_empty_subtrees or self.subtree_has_live_points[near_child]):
                    stack[stack_top] = near_child
                    stack_top += 1

                # Tie-safe pruning in phase 2
                if (
                    far_child != -1
                    and (not prune_empty_subtrees or self.subtree_has_live_points[far_child])
                    and (diff * diff <= min_dist_sq or np.isclose(diff * diff, min_dist_sq, rtol=0.0, atol=self.atol))
                ):
                    stack[stack_top] = far_child
                    stack_top += 1

            return buffer_count

    return KdTreeWithLabeledPointsHyperplanePruning
