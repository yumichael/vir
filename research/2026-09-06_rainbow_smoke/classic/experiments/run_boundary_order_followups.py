"""Run the smaller cross-checks serially, after the main large-image comparison finishes."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / 'results'
ROOT = HERE.parents[3]
JOBS = [
    ('orders_tree_widths', 'compare_boundary_tree_widths.py', 'orders_tree_width_cases.json', []),
    ('orders_palette_verification', 'compare_boundary_orders.py', 'orders_palette_cases.json', ['--shape', '16', '32']),
    ('orders_palettes_32k', 'compare_boundary_orders.py', 'orders_palette_cases.json', []),
    ('orders_crosschecks_512', 'compare_boundary_orders.py', 'orders_crosscheck_cases.json', []),
    ('orders_extra_2m', 'compare_boundary_orders.py', 'orders_extra_2m_cases.json', []),
    (
        'orders_grid_profiles_512',
        'compare_boundary_orders.py',
        'orders_512_cases.json',
        [
            '--instrument',
            '--repeats',
            '1',
            '--variants',
            'grid16',
            'grid32',
            'grid64',
            'lattice',
            '--only',
            'a0_q0_shuffle',
            'a0_q0_chroma_blocks',
            'a1_a_q1_ok_hue_up',
            'a1_mn_q0_ok_hue_up',
            'a1_mn_q1_ok_hue_down',
        ],
    ),
    (
        'orders_grid_profiles_2m',
        'compare_boundary_orders.py',
        'orders_grid_profile_cases.json',
        ['--instrument'],
    ),
    (
        'orders_tree_profiles_2m',
        'profile_boundary_orders.py',
        'orders_2m_cases.json',
        [
            '--shape',
            '1024',
            '2048',
            '--only',
            'a0_q0_shuffle',
            'a0_q0_ok_hue_up',
        ],
    ),
    ('orders_border_grid_512', 'compare_boundary_orders.py', 'orders_border_grid_cases.json', []),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--only', nargs='+', choices=[job[0] for job in JOBS])
    parser.add_argument('--output-dir', type=Path, default=RESULTS)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, script, manifest, options in JOBS:
        if args.only and name not in args.only:
            continue
        environment = dict(os.environ)
        environment.pop('NUMBA_BOUNDSCHECK', None)
        if 'verification' in name:
            environment['NUMBA_BOUNDSCHECK'] = '1'
        print(f'Starting {name}', flush=True)
        with (args.output_dir / f'{name}.jsonl').open('w') as output:
            subprocess.run(
                [sys.executable, str(HERE / script), str(RESULTS / manifest), *options],
                stdout=output,
                cwd=ROOT,
                env=environment,
                check=True,
            )
        print(f'Completed {name}', flush=True)


if __name__ == '__main__':
    main()
