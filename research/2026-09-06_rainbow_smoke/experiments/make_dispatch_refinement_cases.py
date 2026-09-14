"""Declare development and independent validation recipes before fitting the next dispatch policy."""

import argparse
import copy
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / 'results'
DEFAULTS = dict(c='custom', cd=2, g='f', x=19, cj=1e-9, fcp='inf', pd=2, nra='a', starts_count=24, repeats=1)
SHUFFLE = dict(kind='legacy', o='~')


def recipes(validation=False):
    cases = []

    def add(name, palette, order, **extra):
        cases.append(dict(recipe=name, palette=palette, order=order, **extra))

    fractions = (0.004, 0.07, 0.27, 0.76, 0.96, 0.998) if validation else (0.001, 0.03, 0.1, 0.5, 0.9, 0.999)
    for i, fraction in enumerate(fractions):
        for order_name, order in (
            ('shuffle', SHUFFLE),
            ('radial', dict(kind='axis', point=[0.5, 0.5, 0.5], reverse=bool(i % 2))),
        ):
            add(
                f'shell_core_{fraction}_{order_name}',
                dict(kind='shell_core', core_fraction=fraction, core_width=0, width=1e-12),
                order,
                cj=0,
            )
    for fraction in (0.08, 0.65, 0.985) if validation else (0.02, 0.4, 0.97):
        add(
            f'volume_duplicates_{fraction}',
            dict(
                kind='components', parts=[dict(kind='uniform'), dict(kind='constant')], weights=[1 - fraction, fraction]
            ),
            dict(kind='block_bands', key='hue', bands=24, block=37 if validation else 128, shuffle_bands=True),
            cj=0,
        )
    for width, fraction in (
        ((3e-5, 0.00003), (0.008, 0.007), (0.08, 0.08))
        if validation
        else ((1e-6, 0.00001), (0.002, 0.001), (0.04, 0.03))
    ):
        add(
            f'outliers_{width}_{fraction}',
            dict(kind='outliers', width=width, fraction=fraction),
            dict(
                kind='phases',
                key='axis',
                phases=[dict(key='hue'), dict(key='shuffle', weight=3), dict(key='axis', reverse=True)],
            ),
        )
    for powers in ([1, 1, 18], [9, 18, 27]) if validation else ([1, 1, 32], [24, 24, 24]):
        add(f'power_{powers[-1]}', dict(kind='power_volume', power=powers), dict(kind='legacy', o='ok_c~'))
    add(
        'sheet_volume',
        dict(
            kind='components',
            parts=[dict(kind='sheet', tilted=True, width=1e-9), dict(kind='uniform')],
            weights=[0.93 if validation else 0.99, 0.07 if validation else 0.01],
        ),
        dict(kind='axis', axis=0),
    )
    add(
        'line_shell',
        dict(
            kind='components',
            parts=[dict(kind='line', width=1e-8), dict(kind='shell', width=1e-9)],
            weights=[0.65 if validation else 0.85, 0.35 if validation else 0.15],
        ),
        dict(
            kind='block_bands',
            key='chroma',
            bands=17 if validation else 24,
            block=257 if validation else 64,
            shuffle_bands=True,
        ),
    )
    add(
        'skew_clumps',
        dict(
            kind='clumps',
            centers=13 if validation else 8,
            centers_seed=5 if validation else 0,
            skew=1.7 if validation else 2.3,
            width=0.017 if validation else 0.003,
        ),
        dict(kind='legacy', o='ok_h~'),
    )
    add(
        'broad_hsv',
        dict(
            kind='hsv',
            hues=[[0, 1]],
            saturation=[0.18 if validation else 0.3, 1],
            value=[0.06 if validation else 0.15, 1],
        ),
        SHUFFLE,
    )
    add(
        'warm_ramp',
        dict(
            kind='ramp',
            stops=['0c2852', 'af2337', 'eebe46'] if validation else ['101e3c', 'e45826', 'ffd27f'],
            width=0.24 if validation else 0.18,
        ),
        dict(kind='legacy', o='ok_h~'),
    )
    add(
        'ribbon',
        dict(kind='ribbon', hues=[[0, 1]], turns=11 if validation else 7, saturation=[0.6, 1], value=[0.1, 1]),
        dict(kind='legacy', o='ok_c~'),
    )
    for block in (11, 257, 8192) if validation else (4, 128, 4096):
        add(
            f'allrgb_hue_blocks_{block}',
            None,
            dict(
                kind='block_bands',
                key='hue',
                bands=31 if validation else 24,
                block=block,
                shuffle_bands=block > 100,
                shuffle_within=block > 1000,
            ),
            c='allrgb',
        )
    add(
        'allrgb_order_phases',
        None,
        dict(
            kind='phases',
            partition='position',
            phases=[
                dict(key='shuffle', weight=3 if validation else 1),
                dict(key='hue', weight=1 if validation else 3),
                dict(key='chroma', reverse=True),
                dict(key='radius'),
            ],
        ),
        c='allrgb',
    )
    add('allrgb_spiral', None, dict(kind='spiral', turns=5 if validation else 3), c='allrgb')
    add('allrgb_shuffle', None, SHUFFLE, c='allrgb')
    return cases


def variants(case):
    full = case['shape'] == [4096, 4096]
    side = 256 if full and case['q'] else 128
    adaptive = f'adaptive{side}_32'
    if case['a'] == 0:
        grid = 128 if case['q'] or full else 64
        grids = [f'grid{grid}', f'grid{grid * 2}']
        if case['q'] == 0 and case['c'] == 'allrgb' and case['order'] == SHUFFLE:
            grids.insert(0, 'grid64')
        return list(dict.fromkeys([*grids, 'tight', 'spread', 'spread_tie', adaptive]))
    if case['a'] == 1:
        grid = 128 if case['q'] else 64
        return [f'grid{grid}', f'grid{grid * 2}', 'tight', adaptive, f'octree{side}']
    result = ['grid256', 'grid512', 'spread', 'spread_tie', adaptive]
    if case['c'] == 'allrgb' and case['q'] == 0 and case['cj'] == 1e-9:
        result.insert(0, 'lattice')
    return result


def build(validation=False):
    result = []
    for i, recipe in enumerate(recipes(validation)):
        # Emphasize a=0; balance means/minima/maxima across the additional a=1 configurations.
        algorithms = [(0, 'a')]
        if i % 2 == 0:
            algorithms.append((2, 'a'))
        if i % 3 == 0:
            algorithms.append((1, ('a', 'mn', 'mx')[(i // 3) % 3]))
        for algorithm, nra in algorithms:
            # Paired spaces on development; the independent full-size cohort uses a different alternating space.
            spaces = (0, 1) if not validation else ((i + algorithm + 1) % 2,)
            for space in spaces:
                case = (
                    DEFAULTS
                    | copy.deepcopy(recipe)
                    | dict(
                        id=f'{"validation" if validation else "development"}_a{algorithm}_{nra}_q{space}_{recipe["recipe"]}',
                        a=algorithm,
                        nra=nra,
                        q=space,
                        shape=[4096, 4096] if validation else [1024, 2048],
                        x=43 if validation else 19,
                        cap=180 if validation else 45,
                    )
                )
                if case['palette'] is None:
                    del case['palette']
                case['variants'] = variants(case)
                result.append(case)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-directory', type=Path, default=RESULTS)
    args = parser.parse_args()
    development, validation = build(), build(True)
    pilot = []
    # The small pilot covers every recipe and each algorithm, including all new order/palette constructs.
    for case in development:
        if case['q'] == 0:
            small = copy.deepcopy(case)
            small.update(id=case['id'].replace('development_', 'pilot_'), shape=[8, 8], cap=15)
            small['variants'] = ['tight', 'grid8', 'adaptive8_2']
            if case['a'] != 1:
                small['variants'].append('spread_tie')
            pilot.append(small)
    for name, cases in (('pilot', pilot), ('development', development), ('validation', validation)):
        path = args.output_directory / f'dispatch_refinement_{name}_cases.json'
        if path.exists():
            raise FileExistsError(f'Keep existing manifests; use another output directory: {path}')
        path.write_text(json.dumps(cases, indent=2) + '\n')
        print(f'{name}: {len(cases)} configurations, {sum(len(c["variants"]) for c in cases)} attempts')


if __name__ == '__main__':
    main()
