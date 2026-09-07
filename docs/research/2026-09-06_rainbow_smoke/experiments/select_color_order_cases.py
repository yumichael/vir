"""Choose larger confirmations using explicit family coverage and measured small-screen outliers."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from make_color_order_cases import configurations, orders
from summarize_color_orders import configuration, load_runs, unique_inputs


def fixed_orders(algorithm):
    names = ['shuffle', 'hsv_hue', 'oklab_hue']
    for space in ('hsv', 'oklab'):
        names += [
            f'{space}_b8_population_ascending_interleave_w0_b0',
            f'{space}_b8_population_ascending_interleave_w1_b0',
            f'{space}_b8_population_ascending_interleave_w0_b1',
            f'{space}_b8_angle_descending_interleave_w1_b1',
        ]
        if algorithm != 1:
            names += [
                f'{space}_b3_angle_ascending_interleave_w0_b0',
                f'{space}_b32_population_ascending_interleave_w0_b0',
                f'{space}_stride8_ascending',
            ]
    names += ['corners_nearest_away_binary', 'corners_rankings_toward_binary']
    if algorithm != 1:
        names += [
            'corners_nearest_toward_opposites',
            'corners_rankings_away_binary',
            'corner0_away',
            'corner7_toward',
            'center_away',
            'interior_toward',
        ]
    return names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('screen', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--shape', nargs=2, type=int, default=[128, 256])
    args = parser.parse_args()
    _, rows = load_runs(args.screen)
    inputs = unique_inputs(rows)
    groups = defaultdict(list)
    for row in inputs:
        groups[configuration(row['case'])].append(row)
    picked = {}
    reasons = defaultdict(list)

    def add(case, why):
        key = case['id']
        picked[key] = dict(case, shape=args.shape, repeats=1)
        reasons[key].append(why)

    for case in configurations(orders(), args.shape):
        if case['order']['id'] in fixed_orders(case['a']):
            add(case, 'Prespecified order-family coverage')
    for group in groups.values():
        # Include the most severe failure of each candidate, even if another
        # configuration already demonstrates its typical behavior.
        variants = sorted({variant for row in group for variant in row['seconds']})
        for variant in variants:
            worst = max(group, key=lambda row: row['seconds'].get(variant, 0) / min(row['seconds'].values()))
            add(worst['case'], f'Largest small-screen slowdown for {variant}')
        slowest = max(group, key=lambda row: min(row['seconds'].values()))
        add(slowest['case'], 'Slowest workload even with its fastest measured candidate')
    cases = []
    for key, case in picked.items():
        # Let the timing harness supply defaults unless this case came from
        # an expanded raw record with an explicit equivalent candidate list.
        case.pop('variants', None)
        case['selection_reasons'] = reasons[key]
        cases.append(case)
    cases.sort(key=lambda case: (case['a'], case['nra'], case['q'], case['order']['id']))
    args.output.write_text(json.dumps(cases, indent=2) + '\n')
    print(
        json.dumps(
            dict(
                cases=len(cases),
                shape=args.shape,
                by_algorithm={str(a): sum(case['a'] == a for case in cases) for a in range(3)},
            )
        )
    )


if __name__ == '__main__':
    main()
