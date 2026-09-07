"""Run the follow-up's selected correctness checks and comparisons serially."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / 'results'


def jobs():
    yield (
        'lattice_common_512',
        ['--variants', 'baseline', 'tight', 'adaptive', 'balanced', 'lattice', 'grid8', 'grid16', 'grid32'],
    )
    for metric in ('1', 'inf'):
        yield (
            f'lattice_a0_cd{metric}_512',
            [
                '--algorithms',
                '0',
                '--cd',
                metric,
                '--orders',
                '~',
                '_h~',
                '--variants',
                'baseline',
                'tight',
                'balanced',
                'lattice',
                'grid16',
                'grid32',
            ],
        )
    yield (
        'lattice_a0_hue_512',
        [
            '--algorithms',
            '0',
            '--cd',
            'inf',
            '--fcp=-inf',
            '--start',
            'b_~trbl',
            '--orders',
            '~',
            'ok_h~',
            '--variants',
            'baseline',
            'tight',
            'adaptive',
            'balanced',
            'lattice',
            'grid16',
            'grid32',
        ],
    )
    yield (
        'lattice_a0_oklab_512',
        [
            '--algorithms',
            '0',
            '--q',
            '1',
            '--orders',
            '~',
            'ok_a',
            '--variants',
            'baseline',
            'tight',
            'balanced',
            'grid8',
            'grid16',
            'grid32',
        ],
    )
    yield (
        'lattice_a1_knight_512',
        [
            '--algorithms',
            '1',
            '--q',
            '1',
            '--connectivity',
            'k',
            '--orders',
            '~',
            'ok_a',
            'ok_b',
            '--variants',
            'baseline',
            'tight',
            'adaptive',
            'grid16',
            'grid32',
            'grid64',
        ],
    )
    for representative in (
        'coordinate_median',
        'coordinate_minimum',
        'coordinate_maximum',
        'midrange',
        'random_member',
    ):
        yield (
            f'lattice_a1_{representative}_512',
            [
                '--algorithms',
                '1',
                '--nra',
                representative,
                '--orders',
                '~',
                '_h~',
                '--variants',
                'baseline',
                'tight',
                'lattice',
                'grid16',
                'grid32',
            ],
        )
    for metric in ('1', 'inf'):
        yield (
            f'lattice_a1_cd{metric}_512',
            [
                '--algorithms',
                '1',
                '--cd',
                metric,
                '--orders',
                '~',
                'ok_a',
                '--variants',
                'baseline',
                'tight',
                'lattice',
                'grid8',
                'grid16',
                'grid32',
            ],
        )
    yield (
        'lattice_large_jitter_512',
        [
            '--jitter',
            '0.2',
            '--orders',
            '~',
            'ok_a',
            '--variants',
            'baseline',
            'tight',
            'lattice',
            'grid8',
            'grid16',
            'grid32',
        ],
    )
    yield (
        'lattice_a0_common_2m',
        [
            '--shape',
            '1024',
            '2048',
            '--algorithms',
            '0',
            '--orders',
            '~',
            '_h~',
            '--variants',
            'baseline',
            'tight',
            'balanced',
            'lattice',
            'grid16',
            'grid32',
        ],
    )
    yield (
        'lattice_a1_mean_2m',
        [
            '--shape',
            '1024',
            '2048',
            '--algorithms',
            '1',
            '--orders',
            '~',
            '_h~',
            'ok_a',
            '--variants',
            'tight',
            'lattice',
            'grid16',
            'grid32',
            'grid64',
        ],
    )
    yield (
        'lattice_a1_knight_2m',
        [
            '--shape',
            '1024',
            '2048',
            '--algorithms',
            '1',
            '--q',
            '1',
            '--connectivity',
            'k',
            '--orders',
            'ok_a',
            '--variants',
            'tight',
            'grid32',
        ],
    )
    yield (
        'lattice_a1_member_2m',
        [
            '--shape',
            '1024',
            '2048',
            '--algorithms',
            '1',
            '--nra',
            'random_member',
            '--orders',
            '~',
            '_h~',
            '--variants',
            'baseline',
            'tight',
            'lattice',
            'grid16',
            'grid32',
        ],
    )
    yield (
        'lattice_profiles_common_512',
        [
            '--orders',
            '~',
            '_h~',
            'ok_a',
            '--variants',
            'lattice',
            'grid16',
            'grid32',
            '--instrument',
            '--repeats',
            '1',
        ],
    )
    yield (
        'lattice_profiles_knight_512',
        [
            '--algorithms',
            '1',
            '--q',
            '1',
            '--connectivity',
            'k',
            '--orders',
            'ok_a',
            '--variants',
            'grid16',
            'grid32',
            'grid64',
            '--instrument',
            '--repeats',
            '1',
        ],
    )

    yield (
        'lattice_a0_hue_2m',
        [
            '--shape',
            '1024',
            '2048',
            '--algorithms',
            '0',
            '--cd',
            'inf',
            '--fcp=-inf',
            '--start',
            'b_~trbl',
            '--orders',
            'ok_h~',
            '--variants',
            'tight',
            'adaptive',
            'balanced',
            'lattice',
            'grid16',
            'grid32',
            '--repeats',
            '1',
        ],
    )
    yield (
        'lattice_profiles_a0_hue_512',
        [
            '--algorithms',
            '0',
            '--cd',
            'inf',
            '--fcp=-inf',
            '--start',
            'b_~trbl',
            '--orders',
            'ok_h~',
            '--variants',
            'lattice',
            'grid16',
            'grid32',
            '--instrument',
            '--repeats',
            '1',
        ],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--only', nargs='+')
    parser.add_argument('--skip', nargs='+', default=[])
    parser.add_argument('--output-dir', type=Path, default=RESULTS)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ)
    environment.pop('NUMBA_BOUNDSCHECK', None)
    if args.verify:
        print('Starting lattice verification', flush=True)
        with (args.output_dir / 'lattice_verification.jsonl').open('w') as output:
            subprocess.run(
                [sys.executable, str(HERE / 'verify_boundary_lattice.py')],
                check=True,
                stdout=output,
                env={**environment, 'NUMBA_BOUNDSCHECK': '1'},
            )
    for name, options in jobs():
        if name in args.skip or (args.only is not None and name not in args.only):
            continue
        print(f'Starting {name}', flush=True)
        with (args.output_dir / f'{name}.jsonl').open('w') as output:
            subprocess.run(
                [
                    sys.executable,
                    str(HERE / 'compare_boundary_lattice.py'),
                    '--shape',
                    '512',
                    '512',
                    '--repeats',
                    '3',
                    *options,
                ],
                check=True,
                stdout=output,
                env=environment,
            )
        print(f'Completed {name}', flush=True)


if __name__ == '__main__':
    main()
