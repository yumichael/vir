"""Retain the medium cohort at 512 square and add representative resolution sweeps."""

import argparse
import json
from pathlib import Path

from summarize_color_orders import load_runs

GRID256_ORDERS = {
    'shuffle',
    'hsv_hue',
    'oklab_hue',
    'hsv_b8_population_ascending_interleave_w0_b0',
    'oklab_b8_angle_descending_interleave_w1_b1',
    'corners_nearest_away_binary',
    'corners_rankings_toward_binary',
}
OCTREE_SWEEP_ORDERS = {
    'shuffle',
    'oklab_hue',
    'oklab_b8_population_ascending_interleave_w1_b0',
    'corners_rankings_toward_binary',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('medium', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    _, rows = load_runs(args.medium)
    cases = []
    for row in rows:
        case = dict(row['case'], shape=[512, 512], repeats=1)
        name = case['order']['id']
        variants = list(case['variants'])
        if name not in GRID256_ORDERS:
            variants.remove('grid256')
        if case['q'] == 0 and case['a'] != 2:
            variants.insert(variants.index('grid32'), 'grid16')
        if name in OCTREE_SWEEP_ORDERS:
            variants += ['octree32', 'octree128', 'heap32', 'heap128']
        if name in {'shuffle', 'oklab_hue'}:
            variants += ['octree256', 'heap256']
        case['variants'] = variants
        case['resolution_selection'] = (
            'Grid128 and the core candidates cover the entire cohort. Grid256 and additional octree '
            'depths cover prespecified order families; no large-size elimination is inferred from small palettes.'
        )
        cases.append(case)
    args.output.write_text(json.dumps(cases, indent=2) + '\n')
    print(json.dumps(dict(cases=len(cases), growth_runs=sum(len(case['variants']) for case in cases))))


if __name__ == '__main__':
    main()
