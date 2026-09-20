"""Compare existing trees behind the same monitored algorithm-0 grid, independently of palette dispatch.

The primary proposal uses the already implemented periodic KD rebuild. Adaptive buckets and the unrebalanced
tight KD tree are controls. This does not change the frozen R5/R6/R7 policies or introduce a geometry threshold.
"""

import inspect
from functools import cache, partial
from pathlib import Path

import grid_migration
import numpy as np
import runtime_adversaries_r6 as base

study = base.study
ORIGINAL_GRID_CLASS = base.bounded_grid_class
KINDS = ('adaptive', 'tight', 'rebuild')


@cache
def tree_grid_class(
    grid_side=256,
    fallback_side=256,
    point_budget=512,
    window_queries=4096,
    grace_queries=65536,
    fallback_divisor=16,
    cell_boxes=True,
    *,
    kind='rebuild',
):
    if kind == 'adaptive':
        return ORIGINAL_GRID_CLASS(
            grid_side, fallback_side, point_budget, window_queries, grace_queries, fallback_divisor, cell_boxes
        )
    previous = study.previous.common.previous
    factory = (
        previous.adaptive_tree_factory()
        if kind == 'rebuild'
        else previous.aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass
    )
    tree = factory(np.int32, np.float64, np.int32, maintain_tight_bounds=True)
    source = inspect.getsource(grid_migration.migrating_grid_class)
    source = previous.replace(source, 'Backup = adaptive_octree_class(fallback_side, 32)', 'Backup = Tree')
    source = previous.replace(
        source, 'backup = Backup(self.palette, self.capacity)', 'backup = Backup(self.capacity, 3, self.capacity)'
    )
    namespace = dict(vars(grid_migration), Tree=tree, counted_query=base.bounded_query)
    modified = previous.compile_source(source, namespace, f'monitored_grid_{kind}_fallback')['migrating_grid_class']
    return modified(
        grid_side,
        fallback_side,
        point_budget,
        window_queries,
        grace_queries,
        fallback_divisor=fallback_divisor,
        cell_boxes=cell_boxes,
    )


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('fallback_'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    kind = variant.removeprefix('fallback_')
    if kind not in KINDS or algorithm != 0:
        raise ValueError('This fallback comparison supports algorithm 0 and the three declared tree controls.')
    case = base.base.base.CURRENT['case']
    side = case.get('fallback_grid_side', 256 if case['q'] else 128)
    budget = case.get('fallback_point_budget', 512)
    plain = '_plain' if case.get('fallback_plain_grid', False) else ''
    selected = f'guard{side}_to{side}_p{budget}_f16{plain}'
    original_selected = base.base.CURRENT['selected']
    original_factory = base.bounded_grid_class
    base.base.CURRENT['selected'] = selected
    base.bounded_grid_class = partial(tree_grid_class, kind=kind)
    try:
        grow = base.compiled_grow(algorithm, parameters, 'r6', settings_json, instrument)
    finally:
        base.base.CURRENT['selected'] = original_selected
        base.bounded_grid_class = original_factory
    study.previous.common.previous.emit(
        dict(
            event='resolved_selection',
            case_id=case['id'],
            variant=variant,
            resolved_variant=f'offsetbounded_{selected}_fallback_{kind}',
        )
    )
    return grow


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}


if __name__ == '__main__':
    base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
