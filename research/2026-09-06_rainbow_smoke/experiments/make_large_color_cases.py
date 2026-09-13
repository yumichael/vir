"""Write large confirmations, bounded expensive probes, and separate diagnostic profiles."""

import json
from pathlib import Path

from make_color_order_cases import configurations, orders

COMMON = {
    'shuffle',
    'oklab_hue',
    'hsv_b8_population_ascending_interleave_w0_b0',
    'oklab_b8_angle_descending_interleave_w1_b1',
    'corners_nearest_away_binary',
    'corners_rankings_toward_binary',
}
CLASSIC_ONE = COMMON - {'hsv_b8_population_ascending_interleave_w0_b0', 'corners_nearest_away_binary'}


def main():
    root = Path(__file__).resolve().parents[1] / 'results'
    large, bounded, profiles, seeds = [], [], [], []
    for case in configurations(orders(), (1024, 2048), repeats=3):
        algorithm, q, name = case['a'], case['q'], case['order']['id']
        if name not in (CLASSIC_ONE if algorithm == 1 else COMMON):
            continue
        if algorithm == 0:
            variants = ['balanced', 'baseline', 'grid32', 'grid64', 'grid128', 'octree64']
        elif algorithm == 1:
            variants = ['tight'] + (['grid16'] if q == 0 else [])
            variants += ['grid32', 'grid64', 'octree32', 'octree64']
            if name == 'oklab_hue':
                variants += ['octree128', 'heap64']
        else:
            variants = ['balanced', 'grid32', 'grid64', 'grid128', 'grid256', 'octree64']
        if q == 0 and algorithm != 1:
            variants += ['lattice']
        large.append(dict(case, variants=variants))
        reference = 'tight' if algorithm == 1 else 'balanced'
        targets = []
        if algorithm == 0 and name in ('shuffle', 'oklab_hue'):
            targets.append('grid256')
        if algorithm == 1 and name in ('oklab_hue', 'corners_rankings_toward_binary'):
            targets.append('grid128')
            if name == 'oklab_hue':
                targets.append('grid256')
            if case['nra'] == 'mn' and q == 0:
                targets.append('lattice')
        for target in targets:
            bounded.append(dict(case, id=f'{case["id"]}__{target}', repeats=1, variants=[reference, target]))
        if (
            name == 'oklab_hue'
            or (algorithm == 0 and name == 'shuffle')
            or (algorithm == 2 and name == 'corners_rankings_toward_binary')
        ):
            profile_variants = [reference, 'grid32', 'grid64', 'grid128', 'octree32', 'octree64', 'heap64']
            if algorithm == 0 and q == 0 and name == 'shuffle':
                profile_variants.append('grid256')
            profiles.append(dict(case, shape=[512, 512], repeats=1, variants=profile_variants))
        if name == 'oklab_b8_angle_descending_interleave_w1_b1':
            for seed in (1, 2):
                seed_variants = [reference, 'grid32', 'grid64', 'grid128', 'octree64']
                if q == 0 and algorithm != 1:
                    seed_variants.append('lattice')
                seeds.append(
                    dict(
                        case,
                        id=f'{case["id"]}__seed{seed}',
                        shape=[512, 512],
                        repeats=1,
                        x=seed,
                        variants=seed_variants,
                    )
                )
    for filename, cases in (
        ('hue_large_cases.json', large),
        ('hue_bounded_cases.json', bounded),
        ('hue_profile_cases.json', profiles),
        ('hue_seed_cases.json', seeds),
    ):
        (root / filename).write_text(json.dumps(cases, indent=2) + '\n')
        print(
            json.dumps(
                dict(
                    file=filename,
                    cases=len(cases),
                    growth_runs=sum(case['repeats'] * len(case['variants']) for case in cases),
                )
            )
        )


if __name__ == '__main__':
    main()
