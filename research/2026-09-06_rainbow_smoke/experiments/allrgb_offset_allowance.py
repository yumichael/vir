"""Compare an image-wide offset allowance with the incumbent density-sensitive local allowance.

Retain the point-comparison windows, full-scan grace period, exact retry, and adaptive fallback. Replace only the
offset trigger with a cumulative allowance proportional to image capacity. No order names enter this decision.
"""

import inspect
import re
from functools import cache
from pathlib import Path

import allrgb_strategy as base
import grid_migration

study = base.study


@cache
def grid_class(side, fallback, offset_budget, cell_boxes=True):
    previous = study.previous.common.previous
    source = previous.replace(
        inspect.getsource(grid_migration.counted_query),
        '        if index.stats[12] + offsets > index.stats[13]:',
        '        if index.stats[1] + offsets > image_offset_budget * len(index.points):',
    )
    query_factory = previous.compile_source(
        source, dict(vars(grid_migration), image_offset_budget=offset_budget), f'image_only_query_{offset_budget}'
    )['counted_query']
    factory = previous.compile_source(
        inspect.getsource(grid_migration.migrating_grid_class),
        dict(vars(grid_migration), counted_query=query_factory),
        f'image_only_grid_{offset_budget}',
    )['migrating_grid_class']
    return factory(side, fallback, 512, fallback_divisor=16, cell_boxes=cell_boxes)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('imageonly_'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    match = re.fullmatch(r'imageonly_guard(\d+)_to(\d+)_o(\d+)(_plain)?', variant)
    if match is None or algorithm not in (0, 1) or dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('Use imageonly_guardN_toM_oB[_plain] for classic Euclidean growth.')
    side, fallback, allowance = map(int, match.groups()[:3])
    cls = grid_class(side, fallback, allowance, match[4] is None)
    common = study.previous.common
    original = common.get_grid_class
    common.get_grid_class = lambda *args, **kwargs: cls
    try:
        return base.previous.base.base.base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}', settings_json, False
        )
    finally:
        common.get_grid_class = original


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}


if __name__ == '__main__':
    base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
