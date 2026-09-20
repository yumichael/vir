"""Apply the existing query-work migration guard to the additive duplicate-compacting grid.

In algorithm 2, the immediately preceding query visits every representative in the insertion bucket. Its work
therefore also bounds the subsequent exact-compaction scan, up to the 24 seed insertions. Migration needs only
the minimum-label representative at each existing exact coordinate; future labels remain fresh and additive.
"""

import inspect
import json
import re
from functools import cache
from math import prod
from pathlib import Path

import grid_migration
import runtime_adversaries as base
from run_runtime_adversaries import DEFAULTS, RESULTS, write_json

study = base.study


@cache
def compacting_migration_class(grid_side=256, fallback_side=128, point_budget=512, fallback_divisor=64):
    source = inspect.getsource(grid_migration.migrating_grid_class)
    source = study.previous.common.previous.replace(
        source,
        "    Grid = factory('grid', 2.0, grid_side=grid_side)",
        "    Grid = factory('grid', 2.0, grid_side=grid_side, merge_equal_points=True)",
    )
    factory = study.previous.common.previous.compile_source(
        source,
        dict(vars(grid_migration)),
        f'compacting_migration_{grid_side}_{fallback_side}_{point_budget}_{fallback_divisor}',
    )['migrating_grid_class']
    return factory(grid_side, fallback_side, point_budget, fallback_divisor=fallback_divisor)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant == 'guarded_compaction':
        selected = base.CURRENT['selected']
        selected_grid = re.fullmatch(r'grid(\d+)_unique_box', selected)
        if selected_grid is None:
            return base.compiled_grow(algorithm, parameters, 'r4', settings_json, instrument)
        case = base.CURRENT['case']
        fallback = 256 if case['q'] and prod(case['shape']) >= 4096**2 else 128
        variant = f'compactguard{selected_grid[1]}_to{fallback}_p512_f64'
        study.previous.common.previous.emit(
            dict(event='resolved_selection', case_id=case['id'], variant='guarded_compaction', resolved_variant=variant)
        )
    match = re.fullmatch(r'compactguard(\d+)_to(\d+)_p(\d+)_f(\d+)', variant)
    if match is None:
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if algorithm != 2 or dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('The compacting migration candidate currently supports additive Euclidean growth.')
    side, fallback, budget, divisor = map(int, match.groups())

    def factory(mode, metric, **settings):
        if mode != 'grid' or metric != 2 or not settings.get('merge_equal_points'):
            raise ValueError('Expected a compacting Euclidean grid.')
        return compacting_migration_class(side, fallback, budget, divisor)

    original = study.previous.common.get_grid_class
    study.previous.common.get_grid_class = factory
    try:
        return base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm,
            parameters,
            f'grid{side}_unique',
            settings_json,
            False,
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


def declare():
    inputs = json.loads((RESULTS / 'runtime_adversaries_development_cases.json').read_text())
    families = ('clump_decoy17', 'quantized_exact', 'quantized_near', 'needle_decoy')
    cases = []
    for source in inputs:
        if source['a'] != 2 or source['family'] not in families:
            continue
        fallback = 256 if source['q'] else 128
        case = source | dict(
            id='compact_migration_' + source['id'],
            cap=180,
            variants=[
                'r4',
                f'compactguard256_to{fallback}_p512_f64',
                f'compactguard512_to{fallback}_p512_f64',
                f'adaptive{fallback}_32',
            ],
        )
        cases.append(case)
    for side in (17, 65):
        for space in (0, 1):
            for name, order in (('shuffle', '~'), ('hue', 'ok_h~'), ('chroma', 'ok_c~')):
                cases.append(
                    DEFAULTS
                    | dict(
                        id=f'compact_control_levels{side}_q{space}_{name}',
                        a=2,
                        q=space,
                        c='custom',
                        cj=0,
                        x=557,
                        palette=dict(kind='quantized', side=side),
                        order=dict(kind='legacy', o=order),
                        variants=['r4', 'guarded_compaction'],
                    )
                )
    pilot = [
        case
        | dict(id='pilot_' + case['id'], shape=[16, 32], cap=30, variants=['spread_tie', 'compactguard8_to8_p0_f64'])
        for case in cases
    ]
    write_json(RESULTS / 'compacting_migration_cases.json', cases)
    write_json(RESULTS / 'compacting_migration_pilot_cases.json', pilot)


if __name__ == '__main__':
    import sys

    if '--declare' in sys.argv:
        declare()
    else:
        configure()
        study.main(worker_script=Path(__file__))
