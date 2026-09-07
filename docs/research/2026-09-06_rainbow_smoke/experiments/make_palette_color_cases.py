"""Add small synthetic-palette controls, including sand circles and new order families."""

import itertools
import json
from pathlib import Path

from make_color_order_cases import orders


def main():
    catalog = {order['id']: order for order in orders()}
    cases = []
    for palette, q, (algorithm, nra) in itertools.product(
        ('uniform', 'thin', 'clusters', 'constant'),
        (0, 1),
        ((0, 'a'), (1, 'a'), (1, 'mn'), (2, 'a')),
    ):
        if algorithm == 1 and palette not in ('thin', 'clusters'):
            continue
        names = (
            ['shuffle']
            if palette == 'constant'
            else [
                'shuffle',
                'hsv_b8_population_ascending_interleave_w0_b0',
                'corners_rankings_toward_binary',
            ]
        )
        for name in names:
            variants = ['tight'] if algorithm == 1 else ['balanced']
            if algorithm == 0:
                variants += ['baseline', 'tight']
            variants += ['grid32', 'grid64', 'grid128', 'octree64', 'heap64']
            cases.append(
                dict(
                    id=f'palette_{palette}_a{algorithm}_{nra}_q{q}_{name}',
                    a=algorithm,
                    nra=nra,
                    q=q,
                    c=f'research:{palette}',
                    order=catalog[name],
                    shape=[128, 256],
                    repeats=1,
                    variants=variants,
                )
            )
    path = Path(__file__).resolve().parents[1] / 'results/hue_palette_cases.json'
    path.write_text(json.dumps(cases, indent=2) + '\n')
    print(json.dumps(dict(cases=len(cases), growth_runs=sum(len(case['variants']) for case in cases))))


if __name__ == '__main__':
    main()
