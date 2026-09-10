"""Plan researched images first, followed by deliberately varied full-size artwork."""

import argparse
import copy
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def expected_backend(case):
    shuffled = case['order'].get('o') == '~' and case['order']['kind'] == 'legacy'
    a, q = case['a'], case['q']
    if a == 2:
        return 'lattice' if case['c'] == 'allrgb' and q == 0 else ('grid512' if case['c'] == 'allrgb' else 'balanced')
    if a == 0:
        return f'grid{(64 if shuffled else 128) * (2 if q else 1)}'
    if shuffled and (q == 0 or case['nra'] == 'a'):
        return f'grid{128 if q else 64}'
    return f'octree{256 if q else 128}'


def make_cases():
    summary = json.loads((PROJECT / 'results/full_resolution_summary.json').read_text())
    ranked = {}
    for row in summary['rows']:
        if row['observations']:
            ranked.setdefault(row['case']['id'], []).append(row)
    cases = []
    for name, rows in sorted(ranked.items()):
        rows.sort(key=lambda row: row['median_seconds'])
        case = copy.deepcopy(rows[0]['case'])
        case.update(
            collection='01_researched',
            starts_count=24,
            layout='random',
            variant=rows[0]['variant'],
            fallback_variants=[row['variant'] for row in rows[1:4]],
            original_case_id=name,
            prior_best_growth_seconds=rows[0]['median_seconds'],
            growth_limit=900,
            title=name,
        )
        cases.append(case)
    defaults = dict(
        c='allrgb',
        cd=2,
        cj=1e-9,
        g='f',
        x=0,
        fcp='inf',
        pd=2,
        nra='a',
        starts_count=24,
        layout='random',
        shape=[4096, 4096],
        index_int=32,
        growth_limit=600,
    )

    def add(name, collection, **values):
        case = defaults | values | {'id': name, 'collection': collection, 'title': values.get('title', name)}
        case['variant'] = expected_backend(case)
        case['fallback_variants'] = ['tight'] if case['a'] == 1 else ['balanced']
        cases.append(case)

    add(
        'a2_a_q0_rgb_chroma_down_historical',
        '01_researched',
        a=2,
        q=0,
        order=dict(id='rgb_chroma_down', kind='legacy', o='_`C~'),
        original_case_id='sand_circles/results/full_size.jsonl:descending_chroma',
        title='Sand circles · descending RGB chroma · earlier full-size study',
    )

    for original in list(cases):
        if original['a'] == 1 and original['nra'] == 'mn':
            case = copy.deepcopy(original)
            case.update(
                id=original['id'].replace('_mn_', '_mx_'),
                title='Maximum counterpart: ' + original['id'],
                nra='mx',
                collection='02_maximum_counterparts',
                growth_limit=600,
            )
            case['variant'] = expected_backend(case)
            case['fallback_variants'] = ['tight']
            cases.append(case)

    ramps = {
        'copper_verdigris': ['102b35', '247c78', 'a6c7ac', 'f2dfb3', 'bf744c', '46262c'],
        'aurora': ['111b3e', '38427d', '7061a0', '39a69d', '9bcc77', 'e9edc1'],
        'porcelain': ['101e4a', '2457a3', '619bc1', 'd7e2db', 'f3dfc5', 'd57264'],
        'ember_ice': ['111a38', '205b89', '55b8c5', 'e6e9ce', 'e9ac5b', 'bc4539'],
        'orchid': ['20142e', '5a245f', 'a33a89', 'd787b3', 'f0c5c1', 'f3d89b'],
        'lichen': ['202f35', '4c6253', '86955c', 'c1b46d', 'e8dca9', 'b86e48'],
        'ink_gold': ['0f1421', '263b57', '4b6170', 'a28b57', 'e0bd65', 'f3e8c3'],
        'rose_quartz': ['412e4b', '8c5f81', 'c894a4', 'eed0c3', 'c6d4ce', '709b9a'],
    }
    palettes = {name: dict(kind='ramp', stops=stops, width=0.12) for name, stops in ramps.items()}
    palettes |= {
        'electric_islands': dict(kind='hsv', hues=[[0.45, 0.56], [0.77, 0.94]], saturation=[0.58, 1], value=[0.12, 1]),
        'tangerine_lagoon': dict(
            kind='hsv', hues=[[0.015, 0.15], [0.43, 0.57]], saturation=[0.3, 0.94], value=[0.18, 1]
        ),
        'ultraviolet': dict(kind='hsv', hues=[[0.59, 0.89]], saturation=[0.15, 0.96], value=[0.09, 1]),
        'spectrum_ribbon': dict(kind='ribbon', hues=[[0, 1]], saturation=[0.55, 1], turns=3),
    }
    catalog = {o['id']: o for o in json.loads((PROJECT / 'results/hue_order_catalog.json').read_text())}
    creative_orders = [
        dict(id='spiral3', kind='spiral', turns=3),
        dict(id='lightness24', kind='lightness_bands', bands=24),
        catalog['oklab_b8_population_ascending_interleave_w0_b0'],
        catalog['corners_rankings_toward_binary'],
        catalog['shuffle'],
        dict(id='wave235', kind='waves', frequency=[2, 3, 5]),
    ]
    combinations = [
        (0, 'a', 0),
        (0, 'a', 1),
        (1, 'mn', 0),
        (1, 'mx', 0),
        (1, 'mn', 1),
        (1, 'mx', 1),
        (1, 'a', 1),
        (2, 'a', 1),
    ]
    # Interleave palettes so the early creative output already has a broad range of colors.
    for pass_number, (a, nra, q) in enumerate(combinations):
        for palette_number, (name, palette) in enumerate(palettes.items()):
            order = creative_orders[(pass_number + palette_number) % len(creative_orders)]
            add(
                f'{name}__a{a}_{nra}_q{q}__{order["id"]}',
                '03_custom_palettes',
                a=a,
                nra=nra,
                q=q,
                c=f'gallery:{name}',
                palette=palette,
                order=order,
                title=f'{name.replace("_", " ").title()} · a={a}, {nra}, q={q} · {order["id"]}',
            )

    extra_orders = (
        [
            dict(
                id=f'hsv_b{bands}_angle_interleave',
                kind='hue_bands',
                space='hsv',
                bands=bands,
                partition='angle',
                direction='ascending',
                schedule='interleave',
                shuffle_within=False,
                shuffle_bands=False,
            )
            for bands in (12, 24)
        ]
        + [
            dict(
                id=f'oklab_b{bands}_population_interleave',
                kind='hue_bands',
                space='oklab',
                bands=bands,
                partition='population',
                direction='descending',
                schedule='interleave',
                shuffle_within=False,
                shuffle_bands=True,
            )
            for bands in (12, 24)
        ]
        + [
            dict(id='spiral2', kind='spiral', turns=2),
            dict(id='spiral5', kind='spiral', turns=5),
            dict(id='wave235', kind='waves', frequency=[2, 3, 5]),
            dict(id='radial_ripples', kind='radial_modulo', point=[0.5, 0.5, 0.5], period=0.12),
            dict(id='lightness24', kind='lightness_bands', bands=24),
            dict(id='rgb_chroma_down', kind='legacy', o='_`C~'),
            catalog['oklab_chroma'],
        ]
    )
    for order in extra_orders:
        for a, nra, q in [*combinations, (2, 'a', 0)]:
            add(f'allrgb__a{a}_{nra}_q{q}__{order["id"]}', '04_allrgb_explorations', a=a, nra=nra, q=q, order=order)

    for distance in ('1', 'inf'):
        for order in (extra_orders[4], extra_orders[7]):
            add(
                f'allrgb__a2_q0__pd{distance}__{order["id"]}',
                '04_allrgb_explorations',
                a=2,
                q=0,
                pd=distance,
                order=order,
                title=f'Sand circles · pixel distance {distance} · {order["id"]}',
            )

    for i, layout in enumerate(('ring', 'two_rings', 'diagonal', 'constellation', 'four_islands')):
        for a, nra, q in ((0, 'a', 1), (1, 'mx', 1), (2, 'a', 0)):
            if a == 2:
                palette_name, palette_options = 'allrgb', {}
            else:
                palette_name = list(palettes)[i]
                palette_options = dict(c=f'gallery:{palette_name}', palette=palettes[palette_name])
            order = extra_orders[i]
            add(
                f'{palette_name}__a{a}_{nra}_q{q}__{layout}',
                '05_composed_starts',
                a=a,
                nra=nra,
                q=q,
                layout=layout,
                order=order,
                **palette_options,
            )

    mixtures = {
        'indigo_paper': dict(
            kind='mixture',
            centers=['faf3e2', '18345b', '718e99', 'd38663'],
            weights=[0.67, 0.19, 0.10, 0.04],
            width=0.055,
        ),
        'carbon_signals': dict(
            kind='mixture',
            centers=['111923', '36d7bf', 'e782b8', 'f0cd65'],
            weights=[0.66, 0.15, 0.12, 0.07],
            width=0.075,
        ),
        'cinnabar_paper': dict(
            kind='mixture',
            centers=['f5e6ce', 'b8392e', '332b31', 'da9e52'],
            weights=[0.68, 0.17, 0.10, 0.05],
            width=0.06,
        ),
        'moonstone': dict(
            kind='mixture',
            centers=['e2e5e6', '334e6a', '88bab8', 'd6a7b9'],
            weights=[0.60, 0.20, 0.13, 0.07],
            width=0.065,
        ),
    }
    for name, palette in mixtures.items():
        for a, nra, q, order in (
            (0, 'a', 1, catalog['oklab_chroma']),
            (0, 'a', 0, creative_orders[0]),
            (1, 'mn', 1, catalog['oklab_chroma_down']),
            (1, 'mx', 1, creative_orders[2]),
            (2, 'a', 0, catalog['oklab_chroma']),
        ):
            add(
                f'{name}__a{a}_{nra}_q{q}__{order["id"]}',
                '03_custom_palettes',
                a=a,
                nra=nra,
                q=q,
                c=f'gallery:{name}',
                palette=palette,
                order=order,
                growth_limit=360,
                title=f'{name.replace("_", " ").title()} · a={a}, {nra}, q={q} · {order["id"]}',
            )
            if a == 1:
                cases[-1]['variant'] = 'tight'
                cases[-1]['fallback_variants'] = ['octree256']
    for palette_name in ('allrgb', 'indigo_paper'):
        for power in ('0', '-inf'):
            for order in (catalog['oklab_hue'], extra_orders[4]):
                options = (
                    {}
                    if palette_name == 'allrgb'
                    else dict(c=f'gallery:{palette_name}', palette=mixtures[palette_name])
                )
                add(
                    f'{palette_name}__a0_q1__fcp{power}__{order["id"]}',
                    '04_allrgb_explorations' if palette_name == 'allrgb' else '03_custom_palettes',
                    a=0,
                    q=1,
                    fcp=power,
                    order=order,
                    growth_limit=360,
                    **options,
                )
                if palette_name == 'indigo_paper' and power == '-inf':
                    cases[-1]['variant'] = 'balanced'
                    cases[-1]['fallback_variants'] = ['tight']

    graphite = dict(kind='hsv', hues=[[0, 1]], saturation=[0, 0], value=[0.025, 0.98])
    for a, nra, order, power in (
        (0, 'a', creative_orders[1], 'inf'),
        (0, 'a', creative_orders[0], '0'),
        (1, 'mn', creative_orders[1], 'inf'),
        (1, 'mx', creative_orders[0], 'inf'),
        (1, 'a', creative_orders[4], 'inf'),
        (2, 'a', creative_orders[5], 'inf'),
    ):
        add(
            f'graphite__a{a}_{nra}_q0__{order["id"]}',
            '03_custom_palettes',
            a=a,
            nra=nra,
            q=0,
            fcp=power,
            c='gallery:graphite',
            palette=graphite,
            order=order,
            growth_limit=360,
            title=f'Graphite · a={a}, {nra} · {order["id"]}',
        )
        cases[-1]['variant'] = 'tight' if a == 1 else 'balanced'
        cases[-1]['fallback_variants'] = ['octree256'] if a == 1 else ['octree128']

    late_palettes = {
        'prussian_linen': dict(kind='ramp', stops=['081d35', 'eadcc0'], width=0),
        'vermilion_triangle': dict(kind='ramp', stops=['11141b', 'c33224', 'f3dfc4', '11141b'], width=0),
        'spectral_wire': dict(
            kind='ramp', stops=['ff0000', 'ffff00', '00ff00', '00ffff', '0000ff', 'ff00ff', 'ff0000'], width=0
        ),
        'poster_primary': dict(
            kind='mixture',
            centers=['102a8f', 'ed4029', 'f3d74f', 'f3eee2'],
            weights=[0.32, 0.27, 0.24, 0.17],
            width=0.01,
        ),
        'opal': dict(kind='hsv', hues=[[0, 1]], saturation=[0.02, 0.24], value=[0.82, 0.995]),
        'ultraviolet_citrus': dict(kind='ramp', stops=['2f145f', 'ec4f27', 'f1dd39', '8aba20', '223752'], width=0.015),
    }
    late_studies = [
        ('prussian_linen', 0, 'a', 0, creative_orders[1], 'random'),
        ('vermilion_triangle', 0, 'a', 1, creative_orders[0], 'random'),
        ('spectral_wire', 0, 'a', 1, extra_orders[0], 'random'),
        ('poster_primary', 0, 'a', 1, extra_orders[0] | {'shuffle_within': True}, 'random'),
        ('opal', 0, 'a', 1, extra_orders[2], 'random'),
        ('ultraviolet_citrus', 0, 'a', 1, creative_orders[5], 'random'),
        ('prussian_linen', 1, 'mx', 0, creative_orders[0], 'random'),
        ('vermilion_triangle', 1, 'mx', 1, extra_orders[0], 'random'),
        ('spectral_wire', 1, 'mn', 1, creative_orders[1], 'random'),
        ('poster_primary', 1, 'mx', 1, creative_orders[3], 'random'),
        ('opal', 1, 'mn', 1, creative_orders[0], 'random'),
        ('prussian_linen', 2, 'a', 0, creative_orders[5], 'random'),
        ('vermilion_triangle', 2, 'a', 1, creative_orders[5], 'random'),
        ('spectral_wire', 2, 'a', 1, extra_orders[1], 'ring'),
        ('poster_primary', 2, 'a', 1, extra_orders[4], 'random'),
        ('ultraviolet_citrus', 2, 'a', 1, extra_orders[5], 'random'),
    ]
    for name, a, nra, q, order, layout in late_studies:
        order = order.copy()
        if name == 'poster_primary' and a == 0:
            order['id'] = 'hsv_b12_angle_shuffled_interleave'
        add(
            f'{name}__a{a}_{nra}_q{q}__{order["id"]}__{layout}',
            '03_custom_palettes',
            a=a,
            nra=nra,
            q=q,
            c=f'gallery:{name}',
            palette=late_palettes[name],
            order=order,
            layout=layout,
            growth_limit=180,
            title=f'{name.replace("_", " ").title()} · a={a}, {nra}, q={q} · {order["id"]} · {layout}',
        )
        cases[-1]['variant'] = 'tight' if a == 1 else 'balanced'
        cases[-1]['fallback_variants'] = ['octree256'] if a == 1 else (['tight'] if a == 0 else [])
        if name == 'prussian_linen' and a == 1:
            cases[-1]['variant'], cases[-1]['fallback_variants'] = 'octree128', ['tight']

    quiet_palettes = {
        'cobalt_paper': dict(
            kind='mixture', centers=['f8f2e3', '154ba8', 'cc3e32'], weights=[0.94, 0.05, 0.01], width=0.018
        ),
        'night_filaments': dict(
            kind='mixture', centers=['0d111a', '5bcfc7', 'd490b0'], weights=[0.94, 0.045, 0.015], width=0.015
        ),
        'vermilion_lacquer': dict(
            kind='mixture', centers=['c12c28', '181923', 'f1e5cf'], weights=[0.93, 0.06, 0.01], width=0.02
        ),
    }
    accent_bands = dict(
        id='hsv_b12_angle_shuffled_interleave',
        kind='hue_bands',
        space='hsv',
        bands=12,
        partition='angle',
        direction='ascending',
        schedule='interleave',
        shuffle_within=True,
        shuffle_bands=False,
    )
    for a, nra, q, order in (
        (0, 'a', 1, catalog['shuffle']),
        (1, 'mn', 0, creative_orders[1]),
        (1, 'mx', 1, extra_orders[4]),
        (0, 'a', 1, accent_bands),
        (1, 'mx', 1, accent_bands),
    ):
        for name, palette in quiet_palettes.items():
            add(
                f'{name}__a{a}_{nra}_q{q}__{order["id"]}',
                '03_custom_palettes',
                a=a,
                nra=nra,
                q=q,
                c=f'gallery:{name}',
                palette=palette,
                order=order,
                growth_limit=240,
                title=f'{name.replace("_", " ").title()} · a={a}, {nra}, q={q} · {order["id"]}',
            )
            cases[-1]['variant'] = 'tight'
            cases[-1]['fallback_variants'] = ['balanced'] if a == 0 else [f'octree{256 if q else 128}']

    # Preserve the researched priority while bringing color-world additions before routine extensions.
    cases.sort(key=lambda case: case['collection'])
    composed = [case for case in cases if case['collection'] == '05_composed_starts']
    cases = [case for case in cases if case['collection'] != '05_composed_starts']
    first_custom = next(i for i, case in enumerate(cases) if case['collection'] == '03_custom_palettes')
    # Show one full palette pass and the deliberate layouts early in the creative queue.
    insertion = first_custom + len(palettes)
    cases[insertion:insertion] = composed
    quiet = [case for case in cases if case['c'].removeprefix('gallery:') in quiet_palettes]
    cases = [case for case in cases if case not in quiet]
    insertion = max(
        i + 1
        for i, case in enumerate(cases)
        if case['c'].removeprefix('gallery:') in palettes and (case['a'], case['nra'], case['q']) == (1, 'mx', 0)
    )
    cases[insertion:insertion] = quiet
    # Prioritize changes to growth geometry before further color-order sweeps.
    growth_choices = [
        case
        for case in cases
        if case['collection'] == '04_allrgb_explorations'
        and ((case['a'] == 2 and str(case['pd']) in ('1', 'inf')) or (case['a'] == 0 and case['fcp'] in ('0', '-inf')))
    ]
    cases = [case for case in cases if case not in growth_choices]
    insertion = next(
        i
        for i, case in enumerate(cases)
        if case['collection'] == '04_allrgb_explorations' and case['order']['id'] == 'lightness24'
    )
    cases[insertion:insertion] = growth_choices
    # Keep the remaining planned research orders available after the curated additions.
    for original in json.loads((PROJECT / 'results/full_resolution_cases.json').read_text()):
        if original['id'] not in ranked:
            add(
                'extended__' + original['id'],
                '06_extended_orders',
                **{k: v for k, v in original.items() if k not in ('id', 'starts_count', 'collection', 'title')},
            )
    assert len({case['id'] for case in cases}) == len(cases)
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    cases = make_cases()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(cases, indent=2) + '\n')
    print(
        json.dumps(
            {
                'cases': len(cases),
                'collections': {
                    name: sum(c['collection'] == name for c in cases)
                    for name in sorted({c['collection'] for c in cases})
                },
            }
        )
    )


if __name__ == '__main__':
    main()
