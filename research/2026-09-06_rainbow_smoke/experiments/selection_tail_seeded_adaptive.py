"""Carry the octree's current best candidate into each promoted leaf's hierarchy query.

All promoted roots share the octree's point array. A valid incumbent may therefore belong to another root or
an unpromoted cell. The local search only has to improve its exact (distance, label) pair. Storage, mutations,
traversal order and palette selection stay unchanged; this adapter exposes explicit comparison variants.
"""

import inspect
import sys
from functools import cache
from pathlib import Path

import adaptive_bucket_index as adaptive
import adaptive_color_indexes as indexes
import selection_tail_followup as base

common = base.common.previous
FOREST_STATS = ('queries', 'boxes', 'leaves', 'inserts', 'removes', 'rotations', 'resizes', 'peak_active')


@cache
def seeded_hierarchy_class(metric=2.0, instrument=False):
    source = inspect.getsource(indexes.hierarchy_class)
    source = common.replace(
        source,
        '        def nearest(self, reference):',
        '''        def nearest(self, reference):
            return self.nearest_with_incumbent(reference, np.inf, np.int32(2147483647))

        def nearest_with_incumbent(self, reference, best, best_label):''',
    )
    source = common.replace(source, '            best, best_label = np.inf, np.int32(2147483647)\n', '')
    factory = common.compile_source(source, vars(indexes), 'seeded_leaf_hierarchy')['hierarchy_class']
    return factory(metric, instrument)


@cache
def seeded_adaptive_class(side=128, threshold=32, instrument=False):
    source = inspect.getsource(adaptive.adaptive_octree_class)
    source = common.replace(
        source,
        '                        candidate, _ = self.forest.nearest(point)',
        '''                        incumbent_label = np.int32(2147483647) if best == -1 else np.int32(best)
                        candidate, _ = self.forest.nearest_with_incumbent(point, best_distance, incumbent_label)''',
    )
    factory = common.compile_source(
        source, dict(vars(adaptive), hierarchy_class=seeded_hierarchy_class), 'seeded_adaptive_factory'
    )['adaptive_octree_class']
    return factory(side, threshold, instrument)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('seeded_adaptive'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    original = base.previous.adaptive_octree_class
    base.previous.adaptive_octree_class = seeded_adaptive_class
    try:
        return base.context.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, variant.removeprefix('seeded_'), settings_json, instrument
        )
    finally:
        base.previous.adaptive_octree_class = original


def storage(index):
    result = base.storage(index)
    if hasattr(index, 'forest'):
        result['forest_work'] = dict(zip(FOREST_STATS, map(int, index.forest.stats), strict=True))
    return result


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_selection_tail_seeded_adaptive.py']
    return base.hashes() | {
        str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.configure()
    if any(name.startswith(('adaptive', 'seeded_adaptive')) for name in sys.argv):
        base.common.GRID_STATS = base.common.OCTREE_STATS
    base.previous.compiled_grow = compiled_grow
    base.previous.storage = storage
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
