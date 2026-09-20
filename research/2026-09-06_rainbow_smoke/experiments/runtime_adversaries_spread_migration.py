"""Migrate an additive compacting grid to the existing protected fixed-palette spread tree."""

import inspect
from functools import cache
from pathlib import Path

import grid_migration
import runtime_adversaries_r6 as base
from adaptive_color_indexes import tie_pruning_class

study = base.study


@cache
def spread_grid_class(grid_side=256, point_budget=512, fallback_divisor=64):
    previous = study.previous.common.previous
    source = inspect.getsource(grid_migration.migrating_grid_class)
    replacements = (
        (
            "Grid = factory('grid', 2.0, grid_side=grid_side)",
            "Grid = factory('grid', 2.0, grid_side=grid_side, merge_equal_points=True)",
        ),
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
        source = previous.replace(source, before, after)
    # Algorithm 2 only activates fresh input rows. Its fixed-palette fallback has no mutable-label removal API.
    begin = source.index('        def remove(self, label):')
    source = source[:begin] + source[source.index('        def nearest(self, point):', begin) :]
    factory = previous.compile_source(
        source,
        dict(vars(grid_migration), Tree=tie_pruning_class(True), np=grid_migration.grids.np),
        'compacting_grid_spread_migration',
    )['migrating_grid_class']
    return factory(grid_side, point_budget=point_budget, fallback_divisor=fallback_divisor)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'spreadguard':
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if algorithm != 2 or dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('Spread migration currently supports additive Euclidean growth.')
    case = base.base.base.CURRENT['case']
    side = case.get('spread_guard_side', 256)
    budget = case.get('spread_guard_budget', 512)

    def factory(mode, metric, **settings):
        if mode != 'grid' or metric != 2 or not settings.get('merge_equal_points'):
            raise ValueError('Expected a compacting Euclidean grid.')
        return spread_grid_class(side, budget)

    common = study.previous.common
    module = common.MODULES[2]
    original_factory, original_grow = common.get_grid_class, module.make_grow
    source = common.previous.replace(
        inspect.getsource(original_grow),
        'placed[node] = colors[paint[node]]',
        'placed.activate(paint[node], node)',
    )
    module.make_grow = common.previous.compile_source(source, dict(vars(module)), 'spread_guard_activation')[
        'make_grow'
    ]
    common.get_grid_class = factory
    try:
        return base.base.base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}_unique', settings_json, False
        )
    finally:
        common.get_grid_class, module.make_grow = original_factory, original_grow


def storage(index):
    result = base.base.base.guards.storage(index)
    if hasattr(index, 'label_rows'):
        result['arrays']['label_rows'] = index.label_rows.nbytes
        result['array_bytes'] += index.label_rows.nbytes
    return result


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}


if __name__ == '__main__':
    base.configure()
    study.previous.compiled_grow = compiled_grow
    study.previous.storage = storage
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
