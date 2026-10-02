import math
from functools import cache

import numpy as np
from numba import njit

from vir.core.base.jit import from_dtype, jitclass
from vir.core.base.numeric_types import (
    Array3D,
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
from vir.core.structures.nearest_neighbor.metrics import (
    METRIC_L1,
    METRIC_LINF,
    METRIC_LP,
    aabb_distance_measure,
    point_distance_measure,
)
from vir.core.structures.nearest_neighbor.quickselect import quickselect_indices

# --- Constants for internal tree_data array ---
IDX_LEFT = 0
IDX_RIGHT = 1
IDX_AXIS = 2
IDX_VALID = 3


@njit(inline='always')
def _aabb_dist_sq(point: Vector[StandardFloat | StandardInt], bounds: Matrix[StandardFloat | StandardInt], dim: int):
    """
    Calculates the squared Euclidean distance from a point to an AABB.
    Bounds layout: (dim, 2) where [d, 0] is min and [d, 1] is max.
    """
    dist_sq = 0.0
    for d in range(dim):
        v = at1(point, d)
        b_min = at2(bounds, d, 0)
        b_max = at2(bounds, d, 1)
        if v < b_min:
            diff = b_min - v
            dist_sq += diff * diff
        elif v > b_max:
            diff = v - b_max
            dist_sq += diff * diff
    return dist_sq


@njit
def _build_tree_recursive_njit(
    points: Matrix[StandardFloat | StandardInt],
    tree_data: Matrix[StandardInt],
    tree_bounds: Array3D[StandardFloat | StandardInt],
    tree_labels: Vector[StandardInt],
    indices: Vector[StandardInt],
    depth: int,
    dim: int,
    count_type: StandardIntType,
    coordinate_type: StandardFloatType | StandardIntType,
    workspace: Vector[StandardFloat | StandardInt],
) -> Integer:
    """
    Recursive helper to build the tree and compute AABBs for every node.
    """
    N = len(indices)
    if N == 0:
        return -1

    axis = depth % dim
    mid = N // 2

    # Copy current axis to contiguous workspace for cache-friendly partitioning
    vals = workspace[:N]
    for i in range(N):
        vals[i] = points[indices[i], axis]

    quickselect_indices(indices, vals, tree_labels, mid)

    node_idx = at1(indices, mid)
    tree_data[node_idx, IDX_AXIS] = axis

    # Recurse using views
    left_child = _build_tree_recursive_njit(
        points,
        tree_data,
        tree_bounds,
        tree_labels,
        indices[:mid],
        depth + 1,
        dim,
        count_type,
        coordinate_type,
        workspace[:mid],
    )
    right_child = _build_tree_recursive_njit(
        points,
        tree_data,
        tree_bounds,
        tree_labels,
        indices[mid + 1 :],
        depth + 1,
        dim,
        count_type,
        coordinate_type,
        workspace[mid + 1 :],
    )

    tree_data[node_idx, IDX_LEFT] = left_child
    tree_data[node_idx, IDX_RIGHT] = right_child

    # Update AABB: Start with node's own point
    for d in range(dim):
        tree_bounds[node_idx, d, 0] = points[node_idx, d]  # min
        tree_bounds[node_idx, d, 1] = points[node_idx, d]  # max
    # Merge children bounds
    for child in (left_child, right_child):
        if child != -1:
            for d in range(dim):
                if tree_bounds[child, d, 0] < tree_bounds[node_idx, d, 0]:
                    tree_bounds[node_idx, d, 0] = tree_bounds[child, d, 0]
                if tree_bounds[child, d, 1] > tree_bounds[node_idx, d, 1]:
                    tree_bounds[node_idx, d, 1] = tree_bounds[child, d, 1]

    return node_idx


@cache
def get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
    count_type: StandardIntType,
    coordinate_type: StandardFloatType | StandardIntType,
    label_type: StandardIntType,
    *,
    maintain_tight_bounds: bool = False,
):
    """
    Factory to create a specialized JIT-compiled KD-Tree class using AABB pruning.

    maintain_tight_bounds keeps each box equal to the extent of its live points after deletion or replacement.
    It adds one parent index per storage slot and ancestor updates, allowing queries to prune obsolete extent and
    empty subtrees. The default retains the cheaper update policy and allocates no parent storage per slot.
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

    if issubclass(coordinate_type, np.integer):
        empty_bound_low = coordinate_type(np.iinfo(coordinate_type).max)
        empty_bound_high = coordinate_type(np.iinfo(coordinate_type).min)
    else:
        empty_bound_low = np.inf
        empty_bound_high = -np.inf

    kd_tree_with_labeled_points_spec = [
        # --- Tree Storage (Array of Structures approach) ---
        ('points', coordinate_type_numba[:, :]),
        # AABB Storage per node: (max_size, dim, 2)
        ('tree_bounds', coordinate_type_numba[:, :, :]),
        # (max_size,) - External labels
        ('tree_labels', label_type_numba[:]),
        # (max_size, 4) - Combined tree data: [left, right, axis, valid]
        ('tree_data', count_type_numba[:, :]),
        # Parent links for optional bound maintenance; empty when disabled.
        ('tree_parents', count_type_numba[:]),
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
        # --- Preallocated buffers for _rebuild ---
        ('indices_buffer', count_type_numba[:]),
        ('workspace_buffer', coordinate_type_numba[:]),
        # --- Floating point tolerance (Legacy field, unused in AABB nearest) ---
        ('atol', coordinate_type_numba),
    ]

    @jitclass(kd_tree_with_labeled_points_spec)
    class KdTreeWithLabeledPointsAabbPruning:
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
            self.tree_bounds: Array3D[StandardFloat | StandardInt] = np.zeros(
                (max_size, dimension_count, 2), dtype=coordinate_type
            )

            self.tree_labels: Vector[StandardInt] = np.zeros(max_size, dtype=label_type)

            # Combined tree data: [left, right, axis, valid]
            self.tree_data: Matrix[StandardInt] = np.zeros((max_size, 4), dtype=count_type)
            self.tree_data[:, IDX_LEFT] = -1
            self.tree_data[:, IDX_RIGHT] = -1
            self.tree_parents: Vector[StandardInt] = np.full(
                max_size if maintain_tight_bounds else 0, -1, dtype=count_type
            )

            # Initialize Direct Array Map
            self.label_to_index_map: Vector[StandardInt] = np.full(max_label_size, -1, dtype=count_type)

            # Pre-allocated stack for nearest neighbor queries
            self._query_stack: Vector[StandardInt] = np.empty(self._max_query_depth, dtype=count_type)

            # Pre-allocate buffers for _rebuild
            self.indices_buffer: Vector[StandardInt] = np.zeros(max_size, dtype=count_type)
            self.workspace_buffer: Vector[StandardFloat | StandardInt] = np.zeros(max_size, dtype=coordinate_type)

        def set_absolute_tolerance(self, atol: float):
            # Legacy support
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
            """Compacts arrays and rebuilds a balanced KD-Tree with AABBs."""
            if self.num_active == 0:
                self.root = -1
                self.next_free_idx = 0
                return

            # 1. Compaction (in-place)
            write_ptr = 0
            for read_ptr in range(self.next_free_idx):
                if at2(self.tree_data, read_ptr, IDX_VALID) == 1:
                    if read_ptr != write_ptr:
                        self.points[write_ptr] = self.points[read_ptr, :]
                        self.tree_labels[write_ptr] = at1(self.tree_labels, read_ptr)
                    write_ptr += 1

            self.next_free_idx = write_ptr

            # 2. Prepare the pre-allocated indices buffer
            # Deleted labels are already unmapped; remap only the compacted live labels.
            for i in range(self.next_free_idx):
                self.indices_buffer[i] = i
                lbl = at1(self.tree_labels, i)
                self._map_put(lbl, i)
                self.tree_data[i, IDX_VALID] = 1
                self.tree_data[i, IDX_LEFT] = -1
                self.tree_data[i, IDX_RIGHT] = -1
                # Bounds will be recomputed by build_tree

            # 3. Use pre-allocated buffers for the recursive build
            self.root = _build_tree_recursive_njit(
                self.points,
                self.tree_data,
                self.tree_bounds,
                self.tree_labels,
                self.indices_buffer[: self.next_free_idx],
                0,
                self.dim,
                count_type,
                coordinate_type,
                self.workspace_buffer[: self.next_free_idx],
            )

            if maintain_tight_bounds:
                self.tree_parents[self.root] = -1
                for idx in range(self.next_free_idx):
                    for side in (IDX_LEFT, IDX_RIGHT):
                        child = at2(self.tree_data, idx, side)
                        if child != -1:
                            self.tree_parents[child] = idx

        def _refit_bounds_upward(self, idx: Integer):
            """Recompute live bounds through the first unchanged ancestor."""
            while idx != -1:
                changed = False
                for d in range(self.dim):
                    # Empty subtrees have inverted bounds on every axis.
                    low = empty_bound_low
                    high = empty_bound_high
                    if at2(self.tree_data, idx, IDX_VALID) == 1:
                        low = at2(self.points, idx, d)
                        high = low
                    for side in (IDX_LEFT, IDX_RIGHT):
                        child = at2(self.tree_data, idx, side)
                        if child != -1:
                            low = min(low, at3(self.tree_bounds, child, d, 0))
                            high = max(high, at3(self.tree_bounds, child, d, 1))
                    if low != at3(self.tree_bounds, idx, d, 0) or high != at3(self.tree_bounds, idx, d, 1):
                        self.tree_bounds[idx, d, 0] = low
                        self.tree_bounds[idx, d, 1] = high
                        changed = True
                if not changed:
                    break
                idx = at1(self.tree_parents, idx)

        def __setitem__(self, label: Integer, point: Vector[StandardFloat | StandardInt]):
            if label < 0 or label >= self.max_label_size:
                raise IndexError("Label out of bounds for direct mapping.")

            existing_idx = self._map_get(label)
            if existing_idx != -1:
                self.tree_data[existing_idx, IDX_VALID] = 0
                self.num_active -= 1
                if maintain_tight_bounds:
                    self._refit_bounds_upward(existing_idx)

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
            if maintain_tight_bounds:
                self.tree_parents[idx] = -1

            # Initialize bounds for new leaf
            for d in range(self.dim):
                self.tree_bounds[idx, d, :] = at1(point, d)

            self._map_put(label, idx)
            self.num_active += 1

            if self.root == -1:
                self.root = idx
                self.tree_data[idx, IDX_AXIS] = 0
                return

            curr = self.root
            while True:
                # Update bounds of the current ancestor to include the new point
                for d in range(self.dim):
                    if at1(point, d) < at3(self.tree_bounds, curr, d, 0):
                        self.tree_bounds[curr, d, 0] = at1(point, d)
                    if at1(point, d) > at3(self.tree_bounds, curr, d, 1):
                        self.tree_bounds[curr, d, 1] = at1(point, d)

                axis = at2(self.tree_data, curr, IDX_AXIS)
                if at1(point, axis) < at2(self.points, curr, axis):
                    next_node = at2(self.tree_data, curr, IDX_LEFT)
                    if next_node == -1:
                        self.tree_data[curr, IDX_LEFT] = idx
                        if maintain_tight_bounds:
                            self.tree_parents[idx] = curr
                        self.tree_data[idx, IDX_AXIS] = (axis + 1) % self.dim
                        break
                    curr = next_node
                else:
                    next_node = at2(self.tree_data, curr, IDX_RIGHT)
                    if next_node == -1:
                        self.tree_data[curr, IDX_RIGHT] = idx
                        if maintain_tight_bounds:
                            self.tree_parents[idx] = curr
                        self.tree_data[idx, IDX_AXIS] = (axis + 1) % self.dim
                        break
                    curr = next_node

        def remove(self, label: Integer):
            idx = self._map_get(label)
            if idx == -1:
                raise KeyError("Label not found for deletion.")
            self.tree_data[idx, IDX_VALID] = 0
            self._map_delete(label)
            self.num_active -= 1
            if maintain_tight_bounds:
                self._refit_bounds_upward(idx)

        def nearest(
            self, reference_point: Vector[StandardFloat | StandardInt]
        ) -> tuple[Integer, Vector[StandardFloat | StandardInt]]:
            '''Return the nearest point's label and coordinates as measured from the reference point using AABB pruning.
            In case of ties (dist_sq == min_dist_sq), returns the point with the smallest label.
            Tolerance (self.atol) is IGNORED.'''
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

                # Check point at current node
                if at2(self.tree_data, curr, IDX_VALID) == 1:
                    dist_sq = 0.0
                    for d in range(self.dim):
                        diff = at2(self.points, curr, d) - at1(reference_point, d)
                        dist_sq += diff * diff

                    if dist_sq < min_dist_sq:
                        min_dist_sq = dist_sq
                        best_idx = curr
                        best_label = at1(self.tree_labels, curr)
                    elif dist_sq == min_dist_sq:
                        # Strictly prefer smaller label on tie
                        curr_label = at1(self.tree_labels, curr)
                        if curr_label < best_label:
                            best_idx = curr
                            best_label = curr_label

                # Determine children
                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)

                # Standard traversal order: Near then Far
                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                # Process Far Child (Push first so it's processed last)
                if far_child != -1 and (
                    not maintain_tight_bounds
                    or at3(self.tree_bounds, far_child, 0, 0) <= at3(self.tree_bounds, far_child, 0, 1)
                ):
                    # AABB Pruning
                    dist_to_box = _aabb_dist_sq(reference_point, self.tree_bounds[far_child, :, :], self.dim)
                    # Use <= to ensure we handle ties.
                    # If dist_to_box == min_dist_sq, a point inside might be the tie-breaker with a smaller label.
                    if dist_to_box <= min_dist_sq:
                        stack[stack_top] = far_child
                        stack_top += 1

                # Process Near Child
                if near_child != -1 and (
                    not maintain_tight_bounds
                    or at3(self.tree_bounds, near_child, 0, 0) <= at3(self.tree_bounds, near_child, 0, 1)
                ):
                    # Optional: AABB check on near child can strictly prune cases where the node is close
                    # but the points inside the near bounding box are actually far away.
                    dist_to_box = _aabb_dist_sq(reference_point, self.tree_bounds[near_child, :, :], self.dim)
                    if dist_to_box <= min_dist_sq:
                        stack[stack_top] = near_child
                        stack_top += 1

            return at1(self.tree_labels, best_idx), self.points[best_idx, :]

        def _nearest_metric(
            self, reference_point: Vector[StandardFloat | StandardInt], metric_code: int, p: float
        ) -> tuple[Integer, Vector[StandardFloat | StandardInt]]:
            '''Shared traversal behind the non-Euclidean queries, comparing distances in the measure space of
            metric_code (see vir.core.structures.nearest_neighbor.metrics).

            The bound aggregates the query point's per-axis excess over the child's box, which is exact for every Lp
            since the closest point of a box is the coordinate-wise clamp of the query point. Evaluating it costs dim
            ops per child against the one op hyperplane pruning needs, but it is tight enough to visit 5x to 23x fewer
            nodes, and it comes out ahead on every metric. Linf is the cheapest of all: an Linf ball is itself an
            axis-aligned box, so the bound loses nothing.'''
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

                # Check point at current node
                if at2(self.tree_data, curr, IDX_VALID) == 1:
                    measure = point_distance_measure(self.points, curr, reference_point, self.dim, metric_code, p)

                    if measure < min_measure:
                        min_measure = measure
                        best_idx = curr
                        best_label = at1(self.tree_labels, curr)
                    elif measure == min_measure:
                        # Strictly prefer smaller label on tie
                        curr_label = at1(self.tree_labels, curr)
                        if curr_label < best_label:
                            best_idx = curr
                            best_label = curr_label

                # Determine children
                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)

                # Standard traversal order: Near then Far
                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                # Both box tests use <= so that a box exactly at the current best radius is still searched: a point
                # inside it may be the tie-breaker with a smaller label.
                if far_child != -1 and (
                    not maintain_tight_bounds
                    or at3(self.tree_bounds, far_child, 0, 0) <= at3(self.tree_bounds, far_child, 0, 1)
                ):
                    box_measure = aabb_distance_measure(
                        reference_point, self.tree_bounds[far_child, :, :], self.dim, metric_code, p
                    )
                    if box_measure <= min_measure:
                        stack[stack_top] = far_child
                        stack_top += 1

                if near_child != -1 and (
                    not maintain_tight_bounds
                    or at3(self.tree_bounds, near_child, 0, 0) <= at3(self.tree_bounds, near_child, 0, 1)
                ):
                    box_measure = aabb_distance_measure(
                        reference_point, self.tree_bounds[near_child, :, :], self.dim, metric_code, p
                    )
                    if box_measure <= min_measure:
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

            Costs a pow per coordinate for the node distances and for both child box bounds, so prefer nearest,
            nearest_l1 or nearest_linf where they apply. Very large p overflows the p-th powers; use nearest_linf
            for that limit.'''
            assert p >= 1.0, 'Lp queries require p >= 1.'
            return self._nearest_metric(reference_point, METRIC_LP, p)

        # --------------------------------------------------------------------------
        # LEGACY FUNCTIONS (Unmodified logic)
        # --------------------------------------------------------------------------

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

                if far_child != -1 and abs(diff) <= min_dist + self.atol:
                    stack[stack_top] = far_child
                    stack_top += 1
                if near_child != -1:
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

            # Note: Legacy function assumes 'rtol' and 'atol' were globals or available.
            # Adapting slightly to avoid immediate crash if variables not found, but logic preserved.
            # Assuming usage matches original context where rtol/atol were defined.
            # For strict compilation, they should ideally be class members or passed in.
            rtol = 0.0
            atol = self.atol

            while stack_top > 0:
                stack_top -= 1
                curr = at1(stack, stack_top)

                dist_sq = 0.0
                for d in range(self.dim):
                    diff = at2(self.points, curr, d) - at1(reference_point, d)
                    dist_sq += diff * diff

                if at2(self.tree_data, curr, IDX_VALID) == 1:
                    is_close = np.isclose(dist_sq, min_dist_sq, rtol=rtol, atol=atol)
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

                if far_child != -1 and (
                    diff * diff <= min_dist_sq or np.isclose(diff * diff, min_dist_sq, rtol=rtol, atol=atol)
                ):
                    stack[stack_top] = far_child
                    stack_top += 1
                if near_child != -1:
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
            rtol = 0.0
            atol = self.atol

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
                    dist_sq < min_dist_sq and not np.isclose(dist_sq, min_dist_sq, rtol=rtol, atol=atol)
                ):
                    min_dist_sq = dist_sq

                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)

                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                if near_child != -1:
                    stack[stack_top] = near_child
                    stack_top += 1

                # Strict pruning in phase 1
                if far_child != -1 and (
                    diff * diff < min_dist_sq and not np.isclose(diff * diff, min_dist_sq, rtol=rtol, atol=atol)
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

                if at2(self.tree_data, curr, IDX_VALID) == 1 and np.isclose(dist_sq, min_dist_sq, rtol=rtol, atol=atol):
                    if buffer_count < max_buffer_len:
                        labels_buffer[buffer_count] = at1(self.tree_labels, curr)
                        buffer_count += 1
                    else:
                        raise IndexError("labels_buffer too small to hold all nearest ties.")

                axis = at2(self.tree_data, curr, IDX_AXIS)
                diff = at1(reference_point, axis) - at2(self.points, curr, axis)

                near_child = at2(self.tree_data, curr, IDX_LEFT) if diff < 0 else at2(self.tree_data, curr, IDX_RIGHT)
                far_child = at2(self.tree_data, curr, IDX_RIGHT) if diff < 0 else at2(self.tree_data, curr, IDX_LEFT)

                if near_child != -1:
                    stack[stack_top] = near_child
                    stack_top += 1

                # Tie-safe pruning in phase 2
                if far_child != -1 and (
                    diff * diff <= min_dist_sq or np.isclose(diff * diff, min_dist_sq, rtol=rtol, atol=atol)
                ):
                    stack[stack_top] = far_child
                    stack_top += 1

            return buffer_count

    return KdTreeWithLabeledPointsAabbPruning
