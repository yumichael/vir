"""R6 experiment: cap classic algorithms' grid offset work after the existing startup grace period.

R5 chooses the backend. For its monitored classic grids, use the existing point budget as a separate offset budget
after startup, even if the current live population is sparse. The adaptive fallback and all output rules stay
the same. This bounds abandoned grid work, not the subsequent fallback's runtime.
"""

import inspect
import re
from functools import cache
from pathlib import Path

import grid_migration
import runtime_adversaries_r5 as base

study = base.study
GUARD = re.compile(r'guard(\d+)_to(\d+)_p(\d+)_f(\d+)(_plain)?')


@cache
def bounded_query(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor=1, cell_boxes=True):
    source = inspect.getsource(grid_migration.counted_query)
    source = study.previous.common.previous.replace(
        source,
        '        if index.stats[12] + offsets > index.stats[13]:',
        '''        allowance = index.stats[13]
        if index.stats[0] > grace_queries:
            allowance = min(allowance, point_budget * window_queries)
        if index.stats[12] + offsets > allowance:''',
    )
    factory = study.previous.common.previous.compile_source(
        source, dict(vars(grid_migration)), 'bounded_offset_query_factory'
    )['counted_query']
    return factory(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor, cell_boxes)


@cache
def bounded_grid_class(
    grid_side=256,
    fallback_side=256,
    point_budget=512,
    window_queries=4096,
    grace_queries=65536,
    fallback_divisor=16,
    cell_boxes=True,
):
    source = inspect.getsource(grid_migration.migrating_grid_class)
    namespace = dict(vars(grid_migration), counted_query=bounded_query)
    factory = study.previous.common.previous.compile_source(source, namespace, 'bounded_offset_grid_factory')[
        'migrating_grid_class'
    ]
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
    if variant != 'r6':
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    selected = base.CURRENT['selected']
    match = GUARD.fullmatch(selected) if algorithm in (0, 1) else None
    study.previous.common.previous.emit(
        dict(
            event='resolved_selection',
            case_id=base.base.CURRENT['case']['id'],
            variant='r6',
            resolved_variant=('offsetbounded_' if match is not None else '') + selected,
        )
    )
    if match is None:
        return base.compiled_grow(algorithm, parameters, selected, settings_json, instrument)
    side, fallback, budget, divisor = map(int, match.groups()[:4])

    def factory(mode, metric, **settings):
        if mode != 'grid' or metric != 2 or settings.get('merge_equal_points'):
            raise ValueError('Expected the selected monitored Euclidean grid.')
        return bounded_grid_class(side, fallback, budget, fallback_divisor=divisor, cell_boxes=match[5] is None)

    original = study.previous.common.get_grid_class
    study.previous.common.get_grid_class = factory
    try:
        return base.base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}', settings_json, False
        )
    finally:
        study.previous.common.get_grid_class = original


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}


def configure():
    base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes


if __name__ == '__main__':
    configure()
    study.main(worker_script=Path(__file__))
