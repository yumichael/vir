"""Write the explicit hue/reference order catalog and the exhaustive small comparison matrix."""

import itertools
import json
from pathlib import Path

BAND_COUNTS = (2, 3, 4, 6, 8, 12, 16, 32)


def orders():
    catalog = [dict(id='shuffle', kind='legacy', o='~')]
    catalog += [
        dict(id=name, kind='legacy', o=o)
        for name, o in (
            ('hsv_hue', '_h~'),
            ('oklab_hue', 'ok_h~'),
            ('oklab_chroma', 'ok_c'),
            ('oklab_chroma_down', 'ok_`C'),
        )
    ]
    for space, bands, partition, direction, scheduling, within, band_order in itertools.product(
        ('hsv', 'oklab'),
        BAND_COUNTS,
        ('population', 'angle'),
        ('ascending', 'descending'),
        ('concat', 'interleave'),
        (False, True),
        (False, True),
    ):
        name = f'{space}_b{bands}_{partition}_{direction}_{scheduling}_w{int(within)}_b{int(band_order)}'
        catalog.append(
            dict(
                id=name,
                kind='hue_bands',
                space=space,
                bands=bands,
                partition=partition,
                direction=direction,
                schedule=scheduling,
                shuffle_within=within,
                shuffle_bands=band_order,
            )
        )
    for space, bands, direction in itertools.product(('hsv', 'oklab'), BAND_COUNTS, ('ascending', 'descending')):
        catalog.append(
            dict(
                id=f'{space}_stride{bands}_{direction}',
                kind='hue_stride',
                space=space,
                bands=bands,
                direction=direction,
            )
        )
    points = {f'corner{i}': [(i >> 2) & 1, (i >> 1) & 1, i & 1] for i in range(8)}
    points |= {'center': [0.5, 0.5, 0.5], 'interior': [0.2, 0.35, 0.75]}
    for name, point in points.items():
        for direction in ('away', 'toward'):
            catalog.append(dict(id=f'{name}_{direction}', kind='reference', point=point, direction=direction))
    for assignment, direction, order in itertools.product(
        ('nearest', 'rankings'), ('away', 'toward'), ('binary', 'gray', 'opposites', 'shuffle')
    ):
        catalog.append(
            dict(
                id=f'corners_{assignment}_{direction}_{order}',
                kind='corners',
                assignment=assignment,
                direction=direction,
                corner_order=order,
                schedule='interleave',
            )
        )
    for direction, order in itertools.product(('away', 'toward'), ('binary', 'shuffle')):
        catalog.append(
            dict(
                id=f'corners_concat_{direction}_{order}',
                kind='corners',
                assignment='nearest',
                direction=direction,
                corner_order=order,
                schedule='concat',
            )
        )
    return catalog


def configurations(order_catalog, shape=(64, 64), repeats=1):
    for order in order_catalog:
        for q, (a, nra) in itertools.product((0, 1), ((0, 'a'), (1, 'a'), (1, 'mn'), (2, 'a'))):
            yield dict(
                id=f'a{a}_{nra}_q{q}_{order["id"]}', a=a, nra=nra, q=q, order=order, shape=list(shape), repeats=repeats
            )


def main():
    results = Path(__file__).resolve().parents[1] / 'results'
    catalog = orders()
    selected = {
        'shuffle',
        'hsv_b8_population_ascending_interleave_w0_b0',
        'oklab_b16_angle_descending_interleave_w1_b1',
        'oklab_stride32_descending',
        'corner0_toward',
        'interior_away',
        'corners_nearest_toward_opposites',
        'corners_rankings_away_binary',
    }
    verify = list(configurations([o for o in catalog if o['id'] in selected], (16, 32)))
    for case in verify:
        case['variants'] = ['baseline', 'tight', 'grid32', 'grid128', 'grid256', 'octree32', 'octree128', 'heap64']
        if case['a'] != 1:
            case['variants'].insert(2, 'balanced')
        if case['q'] == 0 and (case['a'] != 1 or case['nra'] == 'mn'):
            case['variants'].append('lattice')
    files = {
        'hue_order_catalog.json': catalog,
        'hue_screen_cases.json': list(configurations(catalog)),
        'hue_verification_cases.json': verify,
    }
    for name, value in files.items():
        (results / name).write_text(json.dumps(value, indent=2) + '\n')
    print(
        json.dumps(
            dict(orders=len(catalog), screen_cases=len(files['hue_screen_cases.json']), verification_cases=len(verify))
        )
    )


if __name__ == '__main__':
    main()
