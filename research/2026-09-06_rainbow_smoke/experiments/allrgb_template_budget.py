"""Combine verified query-position templates with image-wide offset accounting.

Keep the original point-comparison windows and adaptive fallback. Query bounds and template construction are
unchanged from allrgb_phase_grid; replace only the density-sensitive local offset trigger.
"""

import inspect
import re
import time
from functools import cache, partial
from pathlib import Path
from types import SimpleNamespace

import allrgb_phase_grid as base
import grid_migration

study = base.study


@cache
def counted_query(
    offset_budget, point_budget, window_queries, grace_queries, offset_factor, fallback_divisor, cell_boxes
):
    boxes = SimpleNamespace(**vars(base.boxes))
    boxes.ORIGINAL_QUERY = lambda mode, metric, instrument: base.phase_query(4, metric, instrument, False)
    boxes.box_query = lambda mode, metric, instrument: base.phase_query(4, metric, instrument, True)
    previous = study.previous.common.previous
    source = previous.replace(
        inspect.getsource(grid_migration.counted_query),
        '        if index.stats[12] + offsets > index.stats[13]:',
        '        if index.stats[1] + offsets > image_offset_budget * len(index.points):',
    )
    factory = previous.compile_source(
        source,
        dict(vars(grid_migration), boxes=boxes, image_offset_budget=offset_budget),
        f'template_image_query_{offset_budget}',
    )['counted_query']
    return factory(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor, cell_boxes)


@cache
def grid_class(side, fallback, offset_budget, cell_boxes=True, point_budget=512):
    factory = study.previous.common.previous.compile_source(
        inspect.getsource(grid_migration.migrating_grid_class),
        dict(vars(grid_migration), counted_query=partial(counted_query, offset_budget)),
        f'template_image_grid_{offset_budget}',
    )['migrating_grid_class']
    return factory(side, fallback, point_budget, fallback_divisor=16, cell_boxes=cell_boxes)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('template4_'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    match = re.fullmatch(r'template4_grid(\d+)(_box)?_o(\d+)', variant)
    if match is None or algorithm not in (0, 1) or dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('Use template4_gridN[_box]_oB for classic Euclidean growth.')
    case = base.base.previous.base.base.base.CURRENT['case']
    side, allowance = int(match[1]), int(match[3])
    started = time.perf_counter()
    cls = grid_class(side, case.get('phase_fallback_side', 256 if case['q'] else 128), allowance, match[2] is not None)
    common = study.previous.common
    common.previous.emit(
        dict(
            event='phase_factory_prepared',
            case_id=case['id'],
            variant=variant,
            seconds=time.perf_counter() - started,
            shared_template_bytes=sum(array.nbytes for array in base.templates(4)),
        )
    )
    original = common.get_grid_class
    common.get_grid_class = lambda *args, **kwargs: cls
    try:
        return base.base.previous.base.base.base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}', settings_json, False
        )
    finally:
        common.get_grid_class = original


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}


if __name__ == '__main__':
    base.base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
