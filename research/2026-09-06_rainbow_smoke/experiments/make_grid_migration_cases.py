"""Declare monitoring overhead and escape comparisons before executing the migration candidate."""

import copy
import json
import re
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / 'results'


def read(batch):
    return {case['id']: case for case in json.loads((RESULTS / f'dispatch_refinement_{batch}_cases.json').read_text())}


def main():
    cases = []

    def add(source, side, *, origin_batch, budgets=None):
        case = copy.deepcopy(source)
        fallback = 256 if case['q'] else 128
        budgets = budgets or ([512] if case['a'] == 2 else [128])
        case.update(
            id='migration_' + source['id'],
            origin_case_id=source['id'],
            origin_batch=origin_batch,
            cohort='migration_training',
            cap=120,
            variants=[
                f'grid{side}_box',
                *(f'guard{side}_to{fallback}_p{budget}' for budget in budgets),
                f'adaptive{fallback}_32',
            ],
            repeats=1,
        )
        cases.append(case)

    coverage = read('box_coverage')
    for name in (
        'coverage_a0_a_q0_shuffle',
        'coverage_a0_a_q1_shuffle',
        'coverage_a0_a_q1_hue_shuffled',
        'coverage_a0_a_q0_hue_blocks',
        'coverage_a0_a_q1_chroma',
        'coverage_a1_a_q0_shuffle',
        'coverage_a1_a_q1_shuffle',
        'coverage_a1_mn_q0_shuffle',
        'coverage_a2_a_q0_shuffle',
        'coverage_a2_a_q1_shuffle',
        'coverage_a2_a_q1_hue_shuffled',
    ):
        source = coverage[name]
        side = int(source['variants'][0][4:])
        add(source, side, origin_batch='box_coverage')

    followup = read('followup')
    for name in (
        'followup_new_a0_q1_power_10',
        'followup_new_a0_q1_sheet_volume_30',
        'followup_new_a0_q1_shell_core_0.06_last',
        'followup_new_a2_q1_power_42',
        'followup_new_a2_q0_quantized_33_shuffle',
    ):
        source = followup[name]
        add(
            source,
            512 if source['a'] == 2 else 256,
            origin_batch='followup',
            budgets=[128, 512] if 'power_' in name else None,
        )

    previous = read('validation')
    for name, side in (
        ('validation_a0_a_q0_allrgb_order_phases', 128),
        ('validation_a0_a_q1_outliers_0.008_0.007', 256),
        ('validation_a1_mx_q1_outliers_3e-05_3e-05', 128),
        ('validation_a1_a_q0_power_18', 64),
        ('validation_a2_a_q1_outliers_0.008_0.007', 512),
    ):
        add(previous[name], side, origin_batch='validation')
    compact = read('combined_compaction')
    add(compact['compact_q0_levels33_jitter1e-08'], 512, origin_batch='combined_compaction')

    tail = list(read('safeguards_tail').values())
    pilot = []
    for source in cases + tail:
        case = copy.deepcopy(source)
        variants = []
        for variant in case['variants']:
            if variant.startswith('guard'):
                variant = 'guard8_to8_p0'  # Force a migration in these small growths.
            elif variant.startswith('adaptive_heap'):
                variant = 'adaptive_heap8_2'
            elif variant.startswith('adaptive'):
                variant = 'adaptive8_2'
            else:
                variant = re.sub(r'grid\d+', 'grid8', variant)
            if variant not in variants:
                variants.append(variant)
        case.update(id='pilot_' + source['id'], shape=[8, 8], starts_count=4, cap=20, variants=variants)
        pilot.append(case)
    # Exercise actual full-size index parameters before timing full-size paints.
    for algorithm, nra, side, fallback in ((0, 'a', 256, 256), (1, 'mn', 128, 256), (2, 'a', 512, 128)):
        source = next(case for case in cases if case['a'] == algorithm and case['nra'] == nra)
        pilot.append(
            copy.deepcopy(source)
            | dict(
                id=f'pilot_actual_grid_a{algorithm}',
                shape=[8, 8],
                starts_count=4,
                cap=20,
                variants=[f'grid{side}_box', f'guard{side}_to{fallback}_p0', f'adaptive_heap{fallback}_32'],
            )
        )
    for batch, declared in (('safeguards_migration', cases), ('safeguards_migration_pilot', pilot)):
        with (RESULTS / f'dispatch_refinement_{batch}_cases.json').open('x') as output:
            output.write(json.dumps(declared, indent=2) + '\n')
        print(batch, len(declared), 'cases', sum(len(case['variants']) for case in declared), 'attempts')


if __name__ == '__main__':
    main()
