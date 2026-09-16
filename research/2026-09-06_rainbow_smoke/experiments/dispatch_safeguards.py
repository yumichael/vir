"""Benchmark the work-triggered migration candidate using the existing serial study driver."""

import inspect
import re
from functools import cache
from pathlib import Path

import adaptive_bucket_index
import dispatch_safeguards_features
import grid_box_pruning as boxes
import grid_migration

study = boxes.study
ORIGINAL_STORAGE = study.previous.storage
ORIGINAL_FEATURES = study.features


def features(colors, sample_size=16384):
    return ORIGINAL_FEATURES(colors, sample_size) | {
        'compaction_support': dispatch_safeguards_features.compaction_support(colors, sample_size)
    }


@cache
def heap_adaptive_class(side=128, threshold=32, instrument=False):
    source = inspect.getsource(adaptive_bucket_index.adaptive_octree_class)
    source = study.previous.common.previous.replace(
        source, 'return factory(side, False, instrument)', 'return factory(side, True, instrument)'
    )
    factory = study.previous.common.previous.compile_source(
        source, dict(vars(adaptive_bucket_index)), 'heap_adaptive_factory'
    )['adaptive_octree_class']
    return factory(side, threshold, instrument)


@cache
def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant.startswith('adaptive_heap'):
        match = re.fullmatch(r'adaptive_heap(\d+)_(\d+)', variant)
        if match is None:
            raise ValueError('Heap adaptive variants require adaptive_heapN_T.')
        side, threshold = map(int, match.groups())
        original = study.previous.adaptive_octree_class
        study.previous.adaptive_octree_class = heap_adaptive_class
        try:
            return boxes.ORIGINAL_GROW.__wrapped__(
                algorithm, parameters, f'adaptive{side}_{threshold}', settings_json, instrument
            )
        finally:
            study.previous.adaptive_octree_class = original
    if not variant.startswith('guard'):
        return boxes.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    match = re.fullmatch(r'guard(\d+)_to(\d+)_p(\d+)(?:_f(\d+))?(_plain)?', variant)
    if match is None or dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('Migration variants require guardN_toM_pP, optional _fD/_plain, and Euclidean distance.')
    side, fallback, budget = map(int, match.groups()[:3])
    divisor = int(match[4]) if match[4] is not None else 1

    def factory(mode, metric, **settings):
        if mode != 'grid' or metric != 2 or settings.get('merge_equal_points'):
            raise ValueError('Migration currently uses an ordinary Euclidean grid.')
        return grid_migration.migrating_grid_class(
            side, fallback, budget, fallback_divisor=divisor, cell_boxes=match[5] is None
        )

    original = study.previous.common.get_grid_class
    study.previous.common.get_grid_class = factory
    try:
        return boxes.ORIGINAL_GROW.__wrapped__(algorithm, parameters, f'grid{side}', settings_json, False)
    finally:
        study.previous.common.get_grid_class = original


def storage(index):
    if not hasattr(index, 'grid_work'):
        return ORIGINAL_STORAGE(index)
    active = index.backup if index.grid is None else index.grid
    result = ORIGINAL_STORAGE(active)
    if index.grid is None:
        result['arrays']['retained_grid_counters'] = index.grid_work.nbytes
    result['array_bytes'] = sum(result['arrays'].values())
    result['borrowed_palette_bytes'] = index.palette.nbytes
    result['migration'] = dict(
        query=int(index.switched_at),
        live_entries=int(index.migrated),
        seconds=float(index.migration_seconds),
        cause={0: 'none', 1: 'points', 2: 'offsets'}[int(index.grid_work[14])],
        grid_queries=int(index.grid_work[0]),
        grid_offsets=int(index.grid_work[1]),
        grid_point_comparisons=int(index.grid_work[2]),
        grid_fallbacks=int(index.grid_work[3]),
        grid_fallback_comparisons=int(index.grid_work[4]),
    )
    return result


def hashes():
    return boxes.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (Path(__file__), Path(grid_migration.__file__), Path(dispatch_safeguards_features.__file__))
    }


if __name__ == '__main__':
    study.features = features
    study.refined_selection = boxes.policy.select_index
    study.hashes = hashes
    study.previous.compiled_grow = compiled_grow
    study.previous.storage = storage
    study.main(worker_script=Path(__file__))
