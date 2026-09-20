"""Test a whole-image offset allowance while retaining the original local work safeguards.

The R5 selector and adaptive fallback stay fixed. A monitored classic grid retires after at most
point_budget * label_capacity + 256 offset iterations, including startup. Unlike R6's separate per-window
offset ceiling, this permits a costly early phase when total work remains within the same average allowance.
"""

import inspect
from functools import cache
from pathlib import Path

import grid_migration
import runtime_adversaries_r6 as base

study = base.study


@cache
def image_budget_query(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor=1, cell_boxes=True):
    previous = study.previous.common.previous
    source = previous.replace(
        inspect.getsource(grid_migration.counted_query),
        '        if index.stats[12] + offsets > index.stats[13]:',
        '''        if index.stats[1] + offsets > point_budget * len(index.points):
            return 2
        if index.stats[12] + offsets > index.stats[13]:''',
    )
    factory = previous.compile_source(source, dict(vars(grid_migration)), 'image_offset_query_factory')['counted_query']
    return factory(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor, cell_boxes)


@cache
def image_budget_grid_class(
    grid_side=256,
    fallback_side=256,
    point_budget=512,
    window_queries=4096,
    grace_queries=65536,
    fallback_divisor=16,
    cell_boxes=True,
):
    factory = study.previous.common.previous.compile_source(
        inspect.getsource(grid_migration.migrating_grid_class),
        dict(vars(grid_migration), counted_query=image_budget_query),
        'image_offset_grid_factory',
    )['migrating_grid_class']
    return factory(
        grid_side,
        fallback_side,
        point_budget,
        window_queries,
        grace_queries,
        fallback_divisor=fallback_divisor,
        cell_boxes=cell_boxes,
    )


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'image_budget':
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    selected = base.base.CURRENT['selected']
    match = base.GUARD.fullmatch(selected) if algorithm in (0, 1) else None
    original = base.bounded_grid_class
    base.bounded_grid_class = image_budget_grid_class
    try:
        grow = base.compiled_grow(algorithm, parameters, 'r6', settings_json, instrument)
    finally:
        base.bounded_grid_class = original
    study.previous.common.previous.emit(
        dict(
            event='resolved_selection',
            case_id=base.base.base.CURRENT['case']['id'],
            variant=variant,
            resolved_variant=('image_offset_' if match is not None else '') + selected,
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
