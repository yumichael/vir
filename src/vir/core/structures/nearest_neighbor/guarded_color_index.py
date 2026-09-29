"""One-time exact migration when color-grid work exceeds its allowance.

The initial grid can interrupt a query. Its wrapper transfers current live points
and retries on the selected fallback, including moving neighborhood representatives.
Fixed-palette fallbacks retain the original input-row identity of inserted colors.
"""

from functools import cache
from typing import cast, final

import numba as nb
import numpy as np

from vir.core.base.jit import from_dtype, instance_type, jitclass
from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
)
from vir.core.structures.nearest_neighbor.adaptive_buckets import get_adaptive_bucket_class
from vir.core.structures.nearest_neighbor.capacity import index_capacity, validate_capacity
from vir.core.structures.nearest_neighbor.color_grid import get_color_grid_class
from vir.core.structures.nearest_neighbor.color_index import MutableTreeConstructor
from vir.core.structures.nearest_neighbor.kd_tree_with_active_points import get_kd_tree_with_active_points_jitclass
from vir.core.structures.nearest_neighbor.kd_tree_with_labeled_points_aabb import (
    get_kd_tree_with_labeled_points_aabb_pruning_jitclass,
)
from vir.core.structures.nearest_neighbor.live_hierarchy import get_live_hierarchy_class


@cache
def get_tree_color_index_class(
    metric: float = 2.0,
    coordinate_type: StandardFloatType = np.float64,
    *,
    fixed: bool = False,
    count_type: StandardIntType = np.int32,
    maintain_tight_bounds: bool = True,
):
    """Bind a fixed-palette or tight mutable tree to the color-index operations."""
    max_count = index_capacity(count_type)
    if fixed:
        FixedTree = get_kd_tree_with_active_points_jitclass(count_type, coordinate_type, count_type)
        count_numba = from_dtype(count_type)

        @final
        @jitclass([('tree', instance_type(FixedTree)), ('rows', count_numba[:])])
        class FixedColorIndex:
            def __init__(self, palette: Matrix[StandardFloat], capacity: Integer) -> None:
                validate_capacity(capacity, max_count)
                self.tree = FixedTree(palette)
                self.rows: Vector[StandardInt] = np.full(capacity, -1, count_type)

            def __len__(self) -> int:
                return len(self.tree)

            def put(self, label: Integer, _point: Vector[StandardFloat], row: Integer) -> None:
                if row < 0:
                    raise ValueError('A fixed-palette insertion requires its input row.')
                self.rows[label] = row
                self.tree.activate(row, label)

            def remove(self, label: Integer) -> None:
                row = at1(self.rows, label)
                if row < 0:
                    raise KeyError('Label is inactive.')
                self.tree.deactivate(row)
                self.rows[label] = -1

            def nearest(self, point: Vector[StandardFloat]) -> tuple[Integer, Vector[StandardFloat]]:
                if metric == 2:
                    return self.tree.nearest(point)
                if metric == 1:
                    return self.tree.nearest_l1(point)
                if metric == np.inf:
                    return self.tree.nearest_linf(point)
                return self.tree.nearest_lp(point, metric)

        return FixedColorIndex

    # The older factory exposes an unannotated, dynamically generated Numba class.
    # This adapter states only the existing public methods used by color growth.
    Tree = cast(
        MutableTreeConstructor,
        cast(
            object,
            get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
                count_type, coordinate_type, count_type, maintain_tight_bounds=maintain_tight_bounds
            ),
        ),
    )

    @final
    @jitclass([('tree', instance_type(Tree))])
    class MutableColorIndex:
        def __init__(self, palette: Matrix[StandardFloat], capacity: Integer) -> None:
            validate_capacity(capacity, max_count)
            self.tree = Tree(capacity, 3, capacity)

        def __len__(self) -> int:
            return len(self.tree)

        def put(self, label: Integer, point: Vector[StandardFloat], _row: Integer) -> None:
            self.tree[label] = point

        def remove(self, label: Integer) -> None:
            self.tree.remove(label)

        def nearest(self, point: Vector[StandardFloat]) -> tuple[Integer, Vector[StandardFloat]]:
            if metric == 2:
                return self.tree.nearest(point)
            if metric == 1:
                return self.tree.nearest_l1(point)
            if metric == np.inf:
                return self.tree.nearest_linf(point)
            return self.tree.nearest_lp(point, metric)

    return MutableColorIndex


@cache
def get_guarded_color_index_class(
    metric: float = 2.0,
    coordinate_type: StandardFloatType = np.float64,
    *,
    count_type: StandardIntType = np.int32,
    grid_side: int = 128,
    fallback_side: int = 256,
    fallback: str = 'adaptive',
    phases: int = 4,
    image_offset_budget: int = 128,
    local_offset_guard: bool = False,
    point_budget: int = 512,
    fallback_divisor: int = 16,
    compact: bool = False,
    window_queries: int = 4096,
    grace_queries: int = 65536,
):
    Grid = get_color_grid_class(
        metric,
        grid_side,
        coordinate_type,
        count_type=count_type,
        phases=phases,
        guarded=True,
        image_offset_budget=image_offset_budget,
        local_offset_guard=local_offset_guard,
        point_budget=point_budget,
        fallback_divisor=fallback_divisor,
        merge_equal_points=compact,
        window_queries=window_queries,
        grace_queries=grace_queries,
    )
    fixed = fallback == 'fixed'
    max_capacity = index_capacity(count_type, hierarchy=fallback in ('adaptive', 'hierarchy'))
    if fallback == 'adaptive':
        Backup = get_adaptive_bucket_class(metric, fallback_side, coordinate_type, count_type=count_type)
    elif fallback == 'hierarchy':
        Backup = get_live_hierarchy_class(metric, coordinate_type, count_type=count_type)
    elif fallback in ('fixed', 'tight'):
        Backup = get_tree_color_index_class(metric, coordinate_type, fixed=fixed, count_type=count_type)
    else:
        raise ValueError('Unknown color-index fallback.')
    grid_type = instance_type(Grid, optional=True)
    backup_type = instance_type(Backup, optional=True)
    count_numba = from_dtype(count_type)
    coordinate_numba = from_dtype(coordinate_type)

    @final
    @jitclass(
        [
            ('grid', grid_type),
            ('backup', backup_type),
            ('palette', coordinate_numba[:, :]),
            ('capacity', nb.int64),
            ('rows', count_numba[:]),
            ('work', nb.int64[:]),
            ('switched_at', nb.int64),
            ('migrated', nb.int64),
        ]
    )
    class GuardedColorIndex:
        def __init__(self, palette: Matrix[StandardFloat], capacity: Integer) -> None:
            validate_capacity(capacity, max_capacity)
            initial = Grid(palette, capacity)
            self.grid = initial
            self.backup = None
            self.palette: Matrix[StandardFloat] = palette
            self.capacity: Integer = capacity
            self.rows = np.empty(capacity if fixed else 0, count_type)
            self.work: Vector[np.int64] = initial.stats
            self.switched_at = self.migrated = 0

        def __len__(self) -> int:
            initial = self.grid
            if initial is not None:
                return len(initial)
            backup = self.backup
            if backup is None:
                raise RuntimeError('No active index.')
            return len(backup)

        def put(self, label: Integer, point: Vector[StandardFloat], row: Integer):
            if fixed:
                if row < 0:
                    raise ValueError('A fixed-palette insertion requires its input row.')
                self.rows[label] = row
            initial = self.grid
            if initial is not None:
                initial[label] = point
            else:
                backup = self.backup
                if backup is None:
                    raise RuntimeError('No active index.')
                backup.put(label, point, row)

        def __setitem__(self, label: Integer, point: Vector[StandardFloat]):
            self.put(label, point, -1)

        def remove(self, label: Integer):
            initial = self.grid
            if initial is not None:
                initial.remove(label)
            else:
                backup = self.backup
                if backup is None:
                    raise RuntimeError('No active index.')
                backup.remove(label)

        def nearest(self, point: Vector[StandardFloat]):
            initial = self.grid
            if initial is not None:
                label, answer = initial.nearest(point)
                if label >= 0:
                    return (label, answer)
                backup = Backup(self.palette, self.capacity)
                for i in range(initial.num_active):
                    label = at1(initial.active_labels, i)
                    row = at1(self.rows, label) if fixed else -1
                    backup.put(label, initial.points[label, :], row)
                self.switched_at: Integer = at1(self.work, 0)
                self.migrated: Integer = len(initial)
                self.backup = backup
                self.grid = None
                return backup.nearest(point)
            backup = self.backup
            if backup is None:
                raise RuntimeError('No active index.')
            return backup.nearest(point)

    return GuardedColorIndex
