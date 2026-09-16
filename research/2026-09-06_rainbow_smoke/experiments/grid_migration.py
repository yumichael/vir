"""One-time, work-triggered migration from a box-pruned grid to adaptive buckets.

The query may return a private -1 sentinel when its operation allowance is exhausted. Only the wrapper exposes
nearest(): it migrates every live label and retries that query exactly. Counters use local registers inside loops.
Exhaustive fallback comparisons have a startup grace period; local crowding has none. Offset allowance scales with
cell count per live point, so naturally sparse startup does not immediately reject every grid.
"""

import inspect
import textwrap
from functools import cache
from time import perf_counter

import grid_box_pruning as boxes
import lattice_boundary_indexes as grids
import numba as nb
from adaptive_bucket_index import adaptive_octree_class
from numba import njit
from numba.experimental import jitclass

EXTRA_STATS = ('window_local', 'window_fallback', 'window_offsets', 'offset_allowance', 'abort_reason')


@njit
def timestamp():
    with nb.objmode(value='float64'):
        value = perf_counter()
    return value


@cache
def counted_query(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor=1, cell_boxes=True):
    base = (boxes.box_query if cell_boxes else boxes.ORIGINAL_QUERY)('grid', 2.0, False)
    function = getattr(base, 'py_func', base)
    source = textwrap.dedent(inspect.getsource(function))
    replace = boxes.study.previous.common.previous.replace
    namespace = dict(function.__globals__) | inspect.getclosurevars(function).nonlocals

    @njit(inline='always')
    def reason(index, local, fallback, offsets):
        charged = index.stats[10] + local
        if index.stats[0] > grace_queries:
            charged += (index.stats[11] + fallback) // fallback_divisor
        if charged > point_budget * window_queries:
            return 1
        if index.stats[12] + offsets > index.stats[13]:
            return 2
        return 0

    @njit(inline='always')
    def record(index, local, fallback, offsets, fallback_groups, cause):
        index.stats[1] += offsets
        index.stats[2] += local + fallback
        index.stats[3] += fallback_groups
        index.stats[4] += fallback
        index.stats[10] += local
        index.stats[11] += fallback
        index.stats[12] += offsets
        index.stats[14] = cause

    source = replace(
        source,
        '    best = -1',
        '''    if index.stats[0] % window_queries == 0:
        index.stats[10] = 0
        index.stats[11] = 0
        index.stats[12] = 0
        index.stats[13] = window_queries * (128 + offset_factor * index.sides[0] ** 3 // max(1, index.num_active))
    index.stats[0] += 1
    local = fallback = offsets = fallback_groups = 0
    best = -1''',
    )
    source = replace(
        source,
        '            x, y, z = r + delta[k, 0], g + delta[k, 1], b + delta[k, 2]',
        '''            offsets += 1
            if offsets & 255 == 0:
                cause = reason(index, local, fallback, offsets)
                if cause:
                    record(index, local, fallback, offsets, fallback_groups, cause)
                    return -1, point
            x, y, z = r + delta[k, 0], g + delta[k, 1], b + delta[k, 2]''',
    )
    for context, counter in (
        ('                first_shell = shells[k]\n', 'local'),
        ('                if index.groups[label] != group:\n                    continue\n', 'fallback'),
    ):
        anchor = context + '                distance = measure(index.points, label, point)'
        replacement = anchor + f'\n                {counter} += 1'
        replacement += '\n                if (local + fallback) & 255 == 0:'
        replacement += '\n                    cause = reason(index, local, fallback, offsets)'
        replacement += '\n                    if cause:'
        replacement += '\n                        record(index, local, fallback, offsets, fallback_groups, cause)'
        replacement += '\n                        return -1, point'
        source = replace(source, anchor, replacement)
    source = replace(
        source,
        '\n            for i in range(index.num_active):',
        '\n            fallback_groups += 1\n            for i in range(index.num_active):',
    )
    source = replace(
        source,
        '    return best, index.points[best]',
        '''    cause = reason(index, local, fallback, offsets)
    record(index, local, fallback, offsets, fallback_groups, cause)
    if cause:
        return -1, point
    return best, index.points[best]''',
    )
    namespace.update(reason=reason, record=record, window_queries=window_queries, offset_factor=offset_factor)
    return boxes.study.previous.common.previous.compile_source(
        source,
        namespace,
        f'grid_work_query_{point_budget}_{window_queries}_{grace_queries}_{offset_factor}_{fallback_divisor}_{cell_boxes}',
    )['query']


@cache
def migrating_grid_class(
    grid_side=256,
    fallback_side=256,
    point_budget=128,
    window_queries=4096,
    grace_queries=65536,
    offset_factor=8,
    fallback_divisor=1,
    cell_boxes=True,
):
    if point_budget < 0 or window_queries < 1 or grace_queries < 0 or offset_factor < 1 or fallback_divisor < 1:
        raise ValueError('Invalid migration budget.')
    query = counted_query(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor, cell_boxes)
    namespace = dict(vars(grids), STAT_NAMES=grids.STAT_NAMES + EXTRA_STATS, _make_query=lambda *_: query)
    factory = boxes.study.previous.common.previous.compile_source(
        inspect.getsource(grids.get_grid_class),
        namespace,
        f'counted_grid_{grid_side}_{point_budget}_{window_queries}_{grace_queries}_{offset_factor}_{fallback_divisor}_{cell_boxes}',
    )['get_grid_class']
    Grid = factory('grid', 2.0, grid_side=grid_side)
    Backup = adaptive_octree_class(fallback_side, 32)
    grid_type = nb.types.pyobject if nb.config.DISABLE_JIT else nb.optional(Grid.class_type.instance_type)
    backup_type = nb.types.pyobject if nb.config.DISABLE_JIT else nb.optional(Backup.class_type.instance_type)

    @jitclass(
        [
            ('grid', grid_type),
            ('backup', backup_type),
            ('palette', nb.float64[:, :]),
            ('capacity', nb.int64),
            ('grid_work', nb.int64[:]),
            ('switched_at', nb.int64),
            ('migrated', nb.int64),
            ('migration_seconds', nb.float64),
        ]
    )
    class MigratingGrid:
        def __init__(self, palette, max_labels):
            initial = Grid(palette, max_labels)
            self.grid = initial
            self.backup = None
            self.palette = palette  # Borrow the existing input; do not copy its coordinates.
            self.capacity = max_labels
            self.grid_work = initial.stats
            self.switched_at = 0
            self.migrated = 0
            self.migration_seconds = 0.0

        def __len__(self):
            initial = self.grid
            if initial is not None:
                return len(initial)
            backup = self.backup
            if backup is None:
                raise RuntimeError('No active index.')
            return len(backup)

        def __setitem__(self, label, point):
            initial = self.grid
            if initial is not None:
                initial[label] = point
            else:
                backup = self.backup
                if backup is None:
                    raise RuntimeError('No active index.')
                backup[label] = point

        def remove(self, label):
            initial = self.grid
            if initial is not None:
                initial.remove(label)
            else:
                backup = self.backup
                if backup is None:
                    raise RuntimeError('No active index.')
                backup.remove(label)

        def nearest(self, point):
            initial = self.grid
            if initial is not None:
                label, answer = initial.nearest(point)
                if label >= 0:
                    return label, answer
                started = timestamp()
                backup = Backup(self.palette, self.capacity)
                for i in range(initial.num_active):
                    label = initial.active_labels[i]
                    backup[label] = initial.points[label]
                self.migration_seconds = timestamp() - started
                self.switched_at = self.grid_work[0]
                self.migrated = len(initial)
                self.backup = backup
                self.grid = None
                return backup.nearest(point)
            backup = self.backup
            if backup is None:
                raise RuntimeError('No active index.')
            return backup.nearest(point)

    return MigratingGrid
