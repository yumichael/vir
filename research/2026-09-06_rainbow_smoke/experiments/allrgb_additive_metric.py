"""Give algorithm 2's metric grids the existing protected fixed-palette tree fallback."""

import inspect
import re
from functools import cache, partial
from pathlib import Path

import allrgb_audit as base
import grid_migration
import numpy as np
from adaptive_color_indexes import tie_pruning_class

VARIANT = re.compile(r'audit_spreadguard(\d+)')


@cache
def grid_class(metric, side=512, point_budget=512, window_queries=4096, grace_queries=65536):
    if metric not in (1, 2, np.inf):
        raise ValueError('Additive metric guards support L1, L2 and L-infinity.')
    source = inspect.getsource(grid_migration.migrating_grid_class)
    replacements = (
        ("Grid = factory('grid', 2.0, grid_side=grid_side)", "Grid = factory('grid', metric, grid_side=grid_side)"),
        ('Backup = adaptive_octree_class(fallback_side, 32)', 'Backup = Tree'),
        ("('capacity', nb.int64),", "('capacity', nb.int64),\n            ('label_rows', nb.int32[:]),"),
        (
            'self.capacity = max_labels',
            'self.capacity = max_labels\n            self.label_rows = np.empty(max_labels, np.int32)',
        ),
        (
            '        def __setitem__(self, label, point):',
            '''        def activate(self, row, label):
            self.label_rows[label] = row
            point = self.palette[row]''',
        ),
        ('                backup[label] = point', '                backup.activate(row, label)'),
        ('backup = Backup(self.palette, self.capacity)', 'backup = Backup(self.palette)'),
        ('backup[label] = initial.points[label]', 'backup.activate(self.label_rows[label], label)'),
    )
    for before, after in replacements:
        source = base.common.previous.replace(source, before, after)
    begin = source.index('        def remove(self, label):')
    source = source[:begin] + source[source.index('        def nearest(self, point):', begin) :]
    query = 'nearest_l1' if metric == 1 else 'nearest_linf' if metric == np.inf else 'nearest'
    source = source.replace('backup.nearest(point)', f'backup.{query}(point)')
    source = base.common.previous.replace(
        source,
        '    return MigratingGrid',
        '''        def nearest_l1(self, point):
            return self.nearest(point)

        def nearest_linf(self, point):
            return self.nearest(point)

    return MigratingGrid''',
    )
    factory = base.common.previous.compile_source(
        source,
        dict(
            vars(grid_migration),
            np=np,
            metric=metric,
            Tree=tie_pruning_class(True),
            counted_query=partial(base.counted_query, metric),
        ),
        f'audit_additive_metric_{metric}_{side}',
    )['migrating_grid_class']
    return factory(
        side, point_budget=point_budget, window_queries=window_queries, grace_queries=grace_queries, fallback_divisor=64
    )


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    match = VARIANT.fullmatch(variant)
    if match is None or algorithm != 2:
        raise ValueError('Use audit_spreadguardN for additive growth.')
    side, metric = int(match[1]), dict(parameters)['color_distance_metric']
    cls = grid_class(metric, side)
    module = base.common.MODULES[2]
    original_factory, original_grow = base.common.get_grid_class, module.make_grow
    source = base.common.previous.replace(
        inspect.getsource(original_grow),
        'placed[node] = colors[paint[node]]',
        'placed.activate(paint[node], node)',
    )
    module.make_grow = base.common.previous.compile_source(source, dict(vars(module)), 'audit_additive_activation')[
        'make_grow'
    ]
    base.common.get_grid_class = lambda *args, **kwargs: cls
    try:
        return base.context.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}', settings_json, False
        )
    finally:
        base.common.get_grid_class, module.make_grow = original_factory, original_grow


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes())}
