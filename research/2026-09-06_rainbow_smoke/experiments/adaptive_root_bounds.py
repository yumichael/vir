"""Check a promoted cell's exact stored box before searching its local hierarchy."""

import inspect
import re
from functools import cache
from pathlib import Path

import adaptive_bucket_index
import dispatch_safeguards as guards
from implementations.nearest_neighbor.kd_tree_with_active_points import _METRIC_L2, _box_distance_measure

study = guards.study


@cache
def root_bound_class(side=128, threshold=32, instrument=False, best_first=False):
    source = inspect.getsource(adaptive_bucket_index.adaptive_octree_class)
    replace = study.previous.common.previous.replace
    source = replace(
        source,
        'def adaptive_octree_class(side=128, threshold=32, instrument=False):',
        'def adaptive_octree_class(side=128, threshold=32, instrument=False, best_first=False):',
    )
    source = replace(
        source,
        '        promotion_threshold=threshold,',
        '        promotion_threshold=threshold, point_box=point_box, metric_l2=metric_l2,',
    )
    source = replace(
        source,
        '''                        self.forest.root = self.roots[cell]
                        before = self.forest.stats[2]''',
        '''                        self.forest.root = self.roots[cell]
                        if best != -1:
                            root = self.forest.root
                            lower = point_box(point, self.forest.bounds[root], 3, metric_l2, 2.0)
                            if lower > best_distance or (lower == best_distance and self.forest.minimum_labels[root] >= best):
                                if instrument:
                                    self.stats[2] += 1
                                    self.stats[10] = max(self.stats[10], self.leaf_counts[cell])
                                continue
                        before = self.forest.stats[2]''',
    )
    source = replace(source, 'return factory(side, False, instrument)', 'return factory(side, best_first, instrument)')
    namespace = dict(vars(adaptive_bucket_index), point_box=_box_distance_measure, metric_l2=_METRIC_L2)
    factory = study.previous.common.previous.compile_source(source, namespace, 'adaptive_root_bounds_factory')[
        'adaptive_octree_class'
    ]
    return factory(side, threshold, instrument, best_first)


@cache
def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('adaptive_bound'):
        return guards.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    match = re.fullmatch(r'adaptive_bound(_heap)?(\d+)_(\d+)', variant)
    if match is None:
        raise ValueError('Use adaptive_boundN_T or adaptive_bound_heapN_T.')
    heap = bool(match[1])
    side, threshold = map(int, match.groups()[1:])

    def factory(side, threshold, instrument):
        return root_bound_class(side, threshold, instrument, heap)

    original = study.previous.adaptive_octree_class
    study.previous.adaptive_octree_class = factory
    try:
        return guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'adaptive{side}_{threshold}', settings_json, instrument
        )
    finally:
        study.previous.adaptive_octree_class = original


def hashes():
    path = Path(__file__)
    return guards.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
    }


if __name__ == '__main__':
    study.features = guards.features
    study.refined_selection = guards.boxes.policy.select_index
    study.hashes = hashes
    study.previous.compiled_grow = compiled_grow
    study.previous.storage = guards.storage
    study.main(worker_script=Path(__file__))
