"""Declare broad index comparisons and untouched validation inputs for dispatch safeguards."""

import copy
import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / 'results'
DEFAULTS = dict(
    c='allrgb',
    cd=2,
    g='f',
    x=83,
    cj=1e-9,
    fcp='inf',
    pd=2,
    nra='a',
    starts_count=24,
    repeats=1,
    shape=[4096, 4096],
    index_int=32,
    cap=90,
)
SHUFFLE = dict(kind='legacy', o='~')
ORDERS = dict(
    shuffle=SHUFFLE,
    hue=dict(kind='legacy', o='ok_h~'),
    chroma=dict(kind='legacy', o='ok_c~'),
    hue_stride=dict(
        kind='hue_bands',
        space='oklab',
        bands=24,
        partition='population',
        schedule='interleave',
        direction='ascending',
        shuffle_bands=False,
        shuffle_within=False,
    ),
    hue_shuffled=dict(
        kind='hue_bands',
        space='oklab',
        bands=48,
        partition='angle',
        schedule='interleave',
        direction='descending',
        shuffle_bands=True,
        shuffle_within=True,
    ),
    hue_blocks=dict(kind='block_bands', key='hue', bands=24, block=1024, shuffle_bands=True),
    corners=dict(kind='corners', assignment='nearest', direction='away', corner_order='binary', schedule='interleave'),
)


def coverage():
    cases = []
    for name, order in ORDERS.items():
        for space in (0, 1):
            configurations = [(0, 'a')]
            if name in ('shuffle', 'hue', 'hue_shuffled', 'hue_blocks'):
                configurations.append((1, 'a'))
            if (name, space) in (('shuffle', 0), ('hue_blocks', 1)):
                configurations.append((1, 'mn'))
            if (name, space) in (('shuffle', 1), ('corners', 0)):
                configurations.append((1, 'mx'))
            if name in ('shuffle', 'hue', 'hue_shuffled', 'corners'):
                configurations.append((2, 'a'))
            for algorithm, nra in configurations:
                side = (64 if space == 0 else 128) * (2 if algorithm == 0 and name != 'shuffle' else 1)
                if algorithm == 2:
                    side = 512
                variants = [f'grid{side}', f'grid{side}_box']
                if algorithm == 1:
                    variants.append(f'adaptive{256 if space else 128}_32')
                elif algorithm == 2:
                    variants.append('lattice' if space == 0 else 'spread')
                cases.append(
                    DEFAULTS
                    | dict(
                        id=f'coverage_a{algorithm}_{nra}_q{space}_{name}',
                        a=algorithm,
                        nra=nra,
                        q=space,
                        order=copy.deepcopy(order),
                        variants=variants,
                    )
                )
    for algorithm, space in ((0, 1), (1, 0)):
        source = next(
            c for c in cases if c['a'] == algorithm and c['q'] == space and c['nra'] == 'a' and c['order'] == SHUFFLE
        )
        cases.append(copy.deepcopy(source) | dict(id=source['id'] + '_eight', g='e'))
    previous = json.loads((RESULTS / 'dispatch_refinement_followup_cases.json').read_text())
    wanted = ('power_10', 'sheet_volume', 'broad_hsv_hue', 'broad_hsv_chroma', 'core_0.06_shuffle', 'core_0.06_last')
    selected = [
        c
        for c in previous
        if c['a'] == 0 and c.get('cohort') == 'new_parameters' and any(word in c['id'] for word in wanted)
    ]
    selected += [
        c
        for c in previous
        if c['a'] == 2
        and c.get('cohort') == 'new_parameters'
        and any(word in c['id'] for word in ('power_42', 'sheet_volume'))
    ]
    for source in selected:
        side = 256 if source['a'] == 0 else 512
        fallback = 'adaptive256_32' if source['a'] == 0 else 'spread'
        case = copy.deepcopy(source)
        case.update(
            id='coverage_' + source['id'],
            origin_case_id=source['id'],
            cohort='known_mechanism',
            cap=90,
            variants=[f'grid{side}', f'grid{side}_box', fallback],
        )
        cases.append(case)
    return cases


def compaction():
    cases = []
    for space, levels in ((0, (2, 17, 33, 49, 65, 97)), (1, (17, 33, 49))):
        for side in levels:
            for ordering in ('shuffle', 'blocks'):
                cases.append(
                    DEFAULTS
                    | dict(
                        id=f'compact_q{space}_levels{side}_{ordering}',
                        a=2,
                        q=space,
                        c='custom',
                        cj=0,
                        cap=120,
                        palette=dict(kind='quantized', side=side),
                        order=copy.deepcopy(SHUFFLE)
                        if ordering == 'shuffle'
                        else dict(kind='axis', point=[0.19, 0.43, 0.81]),
                        variants=[
                            'grid256_unique_box',
                            'grid512_unique_box',
                            'grid256_unique',
                            'grid512_box',
                            'spread_tie',
                            f'adaptive{256 if space else 128}_32',
                        ],
                    )
                )
    for jitter in (1e-14, 1e-8):
        source = next(c for c in cases if c['id'] == 'compact_q0_levels33_shuffle')
        cases.append(copy.deepcopy(source) | dict(id=f'compact_q0_levels33_jitter{jitter:g}', cj=jitter))
    previous = json.loads((RESULTS / 'dispatch_refinement_compaction_cases.json').read_text())
    for source in previous:
        if source['shape'] != [4096, 4096] or source['id'] in ('compaction_full_quantized33_blocks',):
            continue
        case = copy.deepcopy(source)
        case.update(
            id='combined_' + source['id'],
            origin_case_id=source['id'],
            cap=150,
            variants=['grid512_unique_box', 'grid512_unique', 'grid512_box', 'spread_tie'],
        )
        cases.append(case)
    return cases


def validation_inputs():
    """Declare new parameters now; candidate lists and the rule are frozen before their timings."""
    cases = []
    for space, levels in ((0, 25), (0, 41), (0, 57), (0, 81), (1, 25), (1, 41)):
        for order_name in ('shuffle', 'blocks'):
            cases.append(
                DEFAULTS
                | dict(
                    id=f'heldout_a2_q{space}_levels{levels}_{order_name}',
                    a=2,
                    q=space,
                    c='custom',
                    cj=0,
                    x=131,
                    palette=dict(kind='quantized', side=levels),
                    order=copy.deepcopy(SHUFFLE)
                    if order_name == 'shuffle'
                    else dict(kind='axis', point=[0.13, 0.51, 0.89]),
                )
            )
    for i, order in enumerate(
        (
            SHUFFLE,
            dict(kind='legacy', o='ok_h~'),
            dict(kind='block_bands', key='hue', bands=37, block=509, shuffle_bands=True),
            dict(
                kind='hue_bands',
                space='oklab',
                bands=18,
                partition='angle',
                schedule='interleave',
                direction='ascending',
                shuffle_bands=True,
                shuffle_within=False,
            ),
        )
    ):
        for algorithm, nra, space in ((0, 'a', 0), (0, 'a', 1), (1, 'mn', i % 2), (2, 'a', 1)):
            cases.append(
                DEFAULTS
                | dict(
                    id=f'heldout_a{algorithm}_{nra}_q{space}_allrgb_order{i}',
                    a=algorithm,
                    nra=nra,
                    q=space,
                    x=131,
                    order=copy.deepcopy(order),
                )
            )
    for power in (7, 29):
        for algorithm in (0, 2):
            cases.append(
                DEFAULTS
                | dict(
                    id=f'heldout_a{algorithm}_q1_power{power}',
                    a=algorithm,
                    q=1,
                    x=131,
                    c='custom',
                    palette=dict(kind='power_volume', power=[1, 1, power]),
                    order=dict(kind='legacy', o='ok_c~'),
                )
            )
    for fraction in (0.035, 0.13):
        for algorithm, nra in ((0, 'a'), (1, 'a'), (1, 'mx'), (2, 'a')):
            cases.append(
                DEFAULTS
                | dict(
                    id=f'heldout_a{algorithm}_{nra}_q1_core{fraction}',
                    a=algorithm,
                    nra=nra,
                    q=1,
                    x=131,
                    c='custom',
                    cj=0,
                    palette=dict(kind='shell_core', core_fraction=fraction, core_width=0, width=1e-12),
                    order=copy.deepcopy(SHUFFLE),
                )
            )
    return cases


def main():
    for name, cases in (
        ('box_coverage', coverage()),
        ('combined_compaction', compaction()),
        ('safeguards_validation_inputs', validation_inputs()),
    ):
        path = RESULTS / f'dispatch_refinement_{name}_cases.json'
        with path.open('x') as output:
            output.write(json.dumps(cases, indent=2) + '\n')
        print(name, len(cases), 'cases', sum(len(c.get('variants', [])) for c in cases), 'declared candidate attempts')


if __name__ == '__main__':
    main()
