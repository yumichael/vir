"""Audit allrgb dispatch boundaries with explicit metric-grid and canvas comparisons.

Reuse the frozen growth/index implementations. The new grid candidate extends the existing work monitor and
query-position bounds to L1/L-infinity, with an existing exact tree as its one-time fallback.
"""

import inspect
import re
from functools import cache, partial
from pathlib import Path
from types import SimpleNamespace

import allrgb_phase_grid as phase
import grid_migration
import numpy as np
import selection_tail_carryover as base
from adaptive_color_indexes import hierarchy_class

study = base.base.study
previous = base.base.previous
common = base.base.common
context = base.base.context
GUARD = re.compile(r'audit_guard(\d+)_(hierarchy|tight)')


@cache
def metric_templates(phases, metric):
    if metric == 2:
        return phase.templates(phases)
    if metric not in (1, np.inf):
        raise ValueError('Metric templates support L1, L2 and L-infinity.')
    offsets = np.indices((2 * phase.RADIUS + 1,) * 3).reshape(3, -1).T - phase.RADIUS
    deltas = np.empty((phases**3, len(offsets), 3), dtype=np.int8)
    norms = np.empty((phases**3, len(offsets)), dtype=np.float64)
    for number, cell in enumerate(np.ndindex((phases,) * 3)):
        cell = np.asarray(cell)
        gap = np.maximum(0, np.maximum(offsets * phases - cell - 1, cell - (offsets + 1) * phases))
        lower = np.sum(gap, axis=1) if metric == 1 else np.max(gap, axis=1)
        center = np.sum((phases * (offsets + 0.5) - (cell + 0.5)) ** 2, axis=1)
        order = np.lexsort((center, lower))
        deltas[number] = offsets[order]
        norms[number] = lower[order] / phases
    return deltas, norms


@cache
def metric_query(metric, instrument=False, cell_boxes=True):
    source = common.previous.replace(
        inspect.getsource(phase.phase_query),
        "    if metric != 2:\n        raise ValueError('This prototype measures Euclidean search.')\n",
        '',
    )
    namespace = dict(vars(phase), templates=partial(metric_templates, metric=metric))
    factory = common.previous.compile_source(source, namespace, f'audit_phase_{metric}')['phase_query']
    return factory(4, metric, instrument, cell_boxes)


@cache
def counted_query(metric, point_budget, window_queries, grace_queries, offset_factor, fallback_divisor, cell_boxes):
    boxes = SimpleNamespace(**vars(phase.boxes))
    boxes.ORIGINAL_QUERY = lambda mode, metric, instrument: metric_query(metric, instrument, False)
    boxes.box_query = lambda mode, metric, instrument: metric_query(metric, instrument, True)
    source = common.previous.replace(
        inspect.getsource(grid_migration.counted_query), "('grid', 2.0, False)", "('grid', metric, False)"
    )
    source = common.previous.replace(
        source,
        '        if index.stats[12] + offsets > index.stats[13]:',
        '        if index.stats[1] + offsets > 128 * len(index.points):',
    )
    factory = common.previous.compile_source(
        source, dict(vars(grid_migration), boxes=boxes, metric=metric), f'audit_counted_{metric}'
    )['counted_query']
    return factory(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor, cell_boxes)


@cache
def metric_grid_class(
    metric, side=128, fallback='hierarchy', point_budget=512, window_queries=4096, grace_queries=65536
):
    if metric not in (1, 2, np.inf):
        raise ValueError('The grid supports L1, L2 and L-infinity.')
    source = inspect.getsource(grid_migration.migrating_grid_class)
    source = common.previous.replace(
        source, "factory('grid', 2.0, grid_side=grid_side)", "factory('grid', metric, grid_side=grid_side)"
    )
    source = common.previous.replace(source, 'Backup = adaptive_octree_class(fallback_side, 32)', 'Backup = Tree')
    if fallback == 'hierarchy':
        tree = hierarchy_class(metric)
    elif fallback == 'tight':
        tree = common.previous.aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
            np.int32, np.float64, np.int32, maintain_tight_bounds=True
        )
        source = common.previous.replace(
            source, 'backup = Backup(self.palette, self.capacity)', 'backup = Backup(self.capacity, 3, self.capacity)'
        )
        query = 'nearest_l1' if metric == 1 else 'nearest_linf' if metric == np.inf else 'nearest'
        source = source.replace('backup.nearest(point)', f'backup.{query}(point)')
    else:
        raise ValueError(fallback)
    source = common.previous.replace(
        source,
        '    return MigratingGrid',
        '''        def nearest_l1(self, point):
            return self.nearest(point)

        def nearest_linf(self, point):
            return self.nearest(point)

    return MigratingGrid''',
    )
    factory = common.previous.compile_source(
        source,
        dict(vars(grid_migration), Tree=tree, metric=metric, counted_query=partial(counted_query, metric)),
        f'audit_grid_{metric}_{fallback}',
    )['migrating_grid_class']
    return factory(side, side, point_budget, window_queries, grace_queries, fallback_divisor=16)


def proposed_variant(case):
    """Initial parameter-only candidate, frozen before the development screen."""
    if case['c'] != 'allrgb' or case['q'] not in (0, 1) or not 0 <= case['cj'] <= 1e-9:
        return 'selected'
    metric = float(case['cd'])
    if case['a'] in (0, 1) and metric in (1, np.inf):
        return 'audit_guard128_hierarchy'
    if case['a'] == 0 and metric not in (1, 2, np.inf):
        return 'tight'
    return 'selected'


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    case = context.CURRENT['case']
    if variant == 'audit_proposed':
        variant = proposed_variant(case)
        common.previous.emit(
            dict(event='resolved_selection', case_id=case['id'], variant='audit_proposed', resolved_variant=variant)
        )
    match = GUARD.fullmatch(variant)
    if match:
        metric = dict(parameters)['color_distance_metric']
        if algorithm not in (0, 1):
            raise ValueError('Metric guard comparison is for the classic algorithms.')
        cls = metric_grid_class(metric, int(match[1]), match[2], case.get('audit_point_budget', 512))
        original = common.get_grid_class
        common.get_grid_class = lambda *args, **kwargs: cls
        try:
            return context.guards.boxes.ORIGINAL_GROW.__wrapped__(
                algorithm, parameters, f'grid{match[1]}', settings_json, False
            )
        finally:
            common.get_grid_class = original
    if variant.startswith('canvas_'):
        if algorithm != 2:
            raise ValueError('Canvas-index comparisons require algorithm 2.')
        pixel_variant = variant.removeprefix('canvas_')
        original = base.ORIGINAL_PIXEL_FACTORY
        base.ORIGINAL_PIXEL_FACTORY = lambda requested, metric, instrument=False: original(
            pixel_variant, metric, instrument
        )
        try:
            return base.compiled_grow(algorithm, parameters, 'selected', settings_json, instrument)
        finally:
            base.ORIGINAL_PIXEL_FACTORY = original
    return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_allrgb_audit.py']
    return base.hashes() | {str(path.relative_to(previous.ROOT)): common.digest(path.read_bytes()) for path in paths}


def configure():
    base.base.configure()
    previous.compiled_grow = compiled_grow
    study.hashes = hashes


if __name__ == '__main__':
    configure()
    study.main(worker_script=Path(__file__))
