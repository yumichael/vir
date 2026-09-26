"""Extend the established adaptive bucket fallback to L1 and L-infinity for the allrgb audit."""

import inspect
import re
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import adaptive_bucket_index as adaptive
import allrgb_additive_metric as additive
import allrgb_audit as base
import numpy as np

GUARDED = re.compile(r'audit_guard(\d+)_adaptive')
DIRECT = re.compile(r'audit_adaptive(\d+)')


@cache
def adaptive_class(metric, side=128, threshold=32):
    if metric not in (1, 2, np.inf):
        raise ValueError('Adaptive metric buckets support L1, L2 and L-infinity.')
    compile_source, replace = base.common.previous.compile_source, base.common.previous.replace
    source = inspect.getsource(adaptive.bucket_octree.get_octree_class)
    source = replace(
        source,
        '                            measure += diff * diff',
        '                            measure = accumulate(measure, diff)',
    )
    source = replace(
        source,
        '                        bound = max(0.0, dx - 1e-12) ** 2 + max(0.0, dy - 1e-12) ** 2 + max(0.0, dz - 1e-12) ** 2',
        '''                        bound = accumulate(0.0, max(0.0, dx - 1e-12))
                        bound = accumulate(bound, max(0.0, dy - 1e-12))
                        bound = accumulate(bound, max(0.0, dz - 1e-12))''',
    )
    source = replace(
        source,
        '    return BucketOctree',
        '''        def nearest_l1(self, point):
            return self.nearest(point)

        def nearest_linf(self, point):
            return self.nearest(point)

    return BucketOctree''',
    )

    @adaptive.nb.njit(inline='always')
    def accumulate(value, delta):
        gap = abs(delta)
        if metric == 2:
            return value + gap * gap
        if metric == 1:
            return value + gap
        return max(value, gap)

    factory = compile_source(
        source, dict(vars(adaptive.bucket_octree), accumulate=accumulate), f'audit_octree_metric_{metric}'
    )['get_octree_class']
    buckets = SimpleNamespace(**vars(adaptive.bucket_octree))
    buckets.get_octree_class = factory
    source = replace(
        inspect.getsource(adaptive.adaptive_octree_class),
        '                            measure += diff * diff',
        '                            measure = accumulate(measure, diff)',
    )
    factory = compile_source(
        source,
        dict(
            vars(adaptive),
            bucket_octree=buckets,
            hierarchy_class=lambda _metric, instrument: base.hierarchy_class(metric, instrument),
            accumulate=accumulate,
        ),
        f'audit_adaptive_metric_{metric}',
    )['adaptive_octree_class']
    # The adaptive factory copies the bucket module's globals when compiling the class.
    buckets.accumulate = accumulate
    return factory(side, threshold)


@cache
def guarded_class(metric, side=128, fallback_side=128, point_budget=512, window_queries=4096, grace_queries=65536):
    factory = base.common.previous.compile_source(
        inspect.getsource(base.metric_grid_class),
        dict(vars(base), hierarchy_class=lambda metric: adaptive_class(metric, fallback_side)),
        f'audit_metric_adaptive_guard_{metric}_{side}_{fallback_side}',
    )['metric_grid_class']
    return factory(metric, side, 'hierarchy', point_budget, window_queries, grace_queries)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if additive.VARIANT.fullmatch(variant):
        return additive.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    guarded, direct = GUARDED.fullmatch(variant), DIRECT.fullmatch(variant)
    if not guarded and not direct:
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    metric = dict(parameters)['color_distance_metric']
    case = base.context.CURRENT['case']
    if algorithm not in (0, 1):
        raise ValueError('This comparison covers the classic algorithms.')
    if guarded:
        side = int(guarded[1])
        cls = guarded_class(metric, side, 256 if case['q'] else 128)
    else:
        side = int(direct[1])
        cls = adaptive_class(metric, side)
    original = base.common.get_grid_class
    base.common.get_grid_class = lambda *args, **kwargs: cls
    try:
        return base.context.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}', settings_json, False
        )
    finally:
        base.common.get_grid_class = original


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_allrgb_metric_adaptive.py']
    return additive.hashes() | {
        str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.configure()
    base.previous.compiled_grow = compiled_grow
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
