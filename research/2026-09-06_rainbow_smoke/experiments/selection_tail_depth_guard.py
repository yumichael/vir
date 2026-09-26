"""Abandon the proposed KD fallback when an actual insertion path exceeds a fixed depth.

The existing rebuilt KD is fast on small clumps but can grow ordered insertion chains. After a completed
insertion crosses the allowance, move live labels once into the existing height-balanced AABB hierarchy.
This bounds the KD chain retained between operations, not nearest-neighbor work or total render time.
"""

import inspect
from functools import cache, partial
from pathlib import Path

import numba as nb
import numpy as np
import selection_tail_a0_rebuild as base
from adaptive_color_indexes import hierarchy_class
from grid_migration import timestamp
from numba.experimental import jitclass

randomized = base.base.randomized
common = randomized.common
ORIGINAL_RANDOM_FACTORY = randomized.random_equal_factory
ORIGINAL_RANDOM_GRID = randomized.random_equal_grid_class


@cache
def counted_factory():
    source = inspect.getsource(ORIGINAL_RANDOM_FACTORY())
    source = common.replace(
        source,
        "('sets_since_rebuild', count_type_numba),",
        "('sets_since_rebuild', count_type_numba),\n        ('maximum_insert_depth', count_type_numba),",
    )
    source = common.replace(
        source,
        '            self.capacity = max_size',
        '            self.maximum_insert_depth = 0\n            self.capacity = max_size',
    )
    source = common.replace(
        source,
        '            curr = self.root\n            while True:',
        '            curr = self.root\n            depth = 0\n            while True:\n                depth += 1',
    )
    source = common.replace(
        source,
        '\n        def remove(self, label: label_type):',
        '\n            self.maximum_insert_depth = max(self.maximum_insert_depth, depth)\n'
        '\n        def remove(self, label: label_type):',
    )
    return common.compile_source(source, vars(common.aabb), 'counted_insert_depth_kd')[
        'get_kd_tree_with_labeled_points_aabb_pruning_jitclass'
    ]


@cache
def guarded_factory(depth_limit=256):
    if depth_limit < 1:
        raise ValueError('The insertion-depth allowance must be positive.')

    @cache
    def factory(label_type, coordinate_type, count_type, *, maintain_tight_bounds=True):
        Tree = counted_factory()(label_type, coordinate_type, count_type, maintain_tight_bounds=maintain_tight_bounds)
        Backup = hierarchy_class(2.0)
        tree_type = nb.types.pyobject if nb.config.DISABLE_JIT else nb.optional(Tree.class_type.instance_type)
        backup_type = nb.types.pyobject if nb.config.DISABLE_JIT else nb.optional(Backup.class_type.instance_type)

        @jitclass(
            [
                ('primary', tree_type),
                ('backup', backup_type),
                ('capacity', nb.int64),
                ('queries', nb.int64),
                ('switched_at', nb.int64),
                ('migrated', nb.int64),
                ('maximum_insert_depth', nb.int64),
                ('migration_seconds', nb.float64),
            ]
        )
        class GuardedTree:
            def __init__(self, max_size, dim, max_labels):
                if dim != 3:
                    raise ValueError('This comparison supports three-dimensional colors.')
                self.primary = Tree(max_size, dim, max_labels)
                self.backup = None
                self.capacity = max_labels
                self.queries = self.switched_at = self.migrated = self.maximum_insert_depth = 0
                self.migration_seconds = 0.0

            def __len__(self):
                primary = self.primary
                if primary is not None:
                    return len(primary)
                backup = self.backup
                if backup is None:
                    raise RuntimeError('No active index.')
                return len(backup)

            def __setitem__(self, label, point):
                primary = self.primary
                if primary is not None:
                    primary[label] = point
                    self.maximum_insert_depth = primary.maximum_insert_depth
                    if self.maximum_insert_depth > depth_limit:
                        started = timestamp()
                        # The ordinary hierarchy uses only the palette's dimension, not its coordinates.
                        backup = Backup(np.empty((0, 3), np.float64), self.capacity)
                        for row in range(primary.next_free_idx):
                            if primary.tree_data[row, 3] == 1:
                                backup[primary.tree_labels[row]] = primary.points[row]
                        self.switched_at = self.queries
                        self.migrated = len(primary)
                        self.backup = backup
                        self.primary = None
                        self.migration_seconds = timestamp() - started
                else:
                    backup = self.backup
                    if backup is None:
                        raise RuntimeError('No active index.')
                    backup[label] = point

            def remove(self, label):
                primary = self.primary
                if primary is not None:
                    primary.remove(label)
                else:
                    backup = self.backup
                    if backup is None:
                        raise RuntimeError('No active index.')
                    backup.remove(label)

            def nearest(self, point):
                self.queries += 1
                primary = self.primary
                if primary is not None:
                    return primary.nearest(point)
                backup = self.backup
                if backup is None:
                    raise RuntimeError('No active index.')
                return backup.nearest(point)

        return GuardedTree

    return factory


@cache
def guarded_grid_class(depth_limit, *args, **kwargs):
    factory = common.compile_source(
        inspect.getsource(ORIGINAL_RANDOM_GRID),
        dict(vars(randomized), random_equal_factory=partial(guarded_factory, depth_limit)),
        f'depth_guard_grid_{depth_limit}',
    )['random_equal_grid_class']
    return factory(*args, **kwargs)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('depth_guard'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    depth_limit = int(variant.removeprefix('depth_guard') or '256')
    original_factory, original_grid = randomized.random_equal_factory, randomized.random_equal_grid_class
    randomized.random_equal_factory = partial(guarded_factory, depth_limit)
    randomized.random_equal_grid_class = partial(guarded_grid_class, depth_limit)
    try:
        return base.compiled_grow(algorithm, parameters, 'proposed', settings_json, instrument)
    finally:
        randomized.random_equal_factory, randomized.random_equal_grid_class = original_factory, original_grid


def storage(index):
    if hasattr(index, 'primary'):
        active = index.primary if index.primary is not None else index.backup
        result = base.base.storage(active)
        result['tree_guard'] = dict(
            switched=index.primary is None,
            query=int(index.switched_at),
            live_entries=int(index.migrated),
            maximum_insert_depth=int(index.maximum_insert_depth),
            seconds=float(index.migration_seconds),
        )
        return result
    result = base.base.storage(index)
    if hasattr(index, 'grid_work') and index.backup is not None and hasattr(index.backup, 'primary'):
        nested = storage(index.backup)
        result['arrays'].update(nested['arrays'])
        result['array_bytes'] = sum(result['arrays'].values())
        result['tree_guard'] = nested['tree_guard']
    return result


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_selection_tail_depth_guard.py']
    return base.hashes() | {
        str(path.relative_to(base.base.previous.ROOT)): base.base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.base.configure()
    base.base.previous.compiled_grow = compiled_grow
    base.base.previous.storage = storage
    base.base.study.hashes = hashes
    base.base.study.main(worker_script=Path(__file__))
