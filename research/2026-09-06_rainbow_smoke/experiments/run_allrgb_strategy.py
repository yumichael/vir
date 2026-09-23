"""Freeze allrgb-only inputs, then run capped serial comparisons with an explicit deadline.

Validation input recipes are declared before development; their candidate policy is frozen separately after
development. Source archives record research subjects and shared source dependencies, without dependency pins.
"""

import argparse
import copy
import hashlib
import json
import os
import random
import tarfile
import time
from datetime import UTC, datetime

from run_runtime_adversaries import DEFAULTS, RESULTS, write_json

PREFIX = 'allrgb_strategy'


def hue(bands=24, *, blocks=False, shuffled=False, space='oklab', phase=0.0):
    return dict(
        kind='hue_bands',
        space=space,
        bands=bands,
        phase=phase,
        partition='population' if bands % 2 else 'width',
        direction='ascending',
        shuffle_within=shuffled,
        shuffle_bands=True,
        schedule='blocks' if blocks else 'interleave',
    )


def corners(*, reverse=False):
    return dict(
        kind='corners',
        assignment='nearest',
        direction='toward' if reverse else 'away',
        corner_order='opposites',
        schedule='interleave',
    )


def guard(side, space, *, plain=False, budget=512):
    return f'image_guard{side}_to{256 if space else 128}_p{budget}_f16' + ('_plain' if plain else '')


def case(name, algorithm, space, *, cohort='development', **extra):
    return (
        copy.deepcopy(DEFAULTS)
        | dict(
            id=f'{PREFIX}_{cohort}_{name}_a{algorithm}_q{space}',
            family=name,
            cohort=cohort,
            a=algorithm,
            q=space,
            x=4201 if cohort == 'development' else 7919,
            cap=180,
        )
        | extra
    )


def development():
    rows = []
    orders = dict(
        shuffle=dict(kind='legacy', o='~'),
        hue=dict(kind='legacy', o='ok_h~'),
        chroma=dict(kind='legacy', o='ok_c~'),
        hue31=hue(31, phase=0.137),
        hue48_blocks=hue(48, blocks=True, shuffled=True, space='hsv', phase=0.213),
        corners=corners(),
    )
    for space in (0, 1):
        for name, order in orders.items():
            side = (128 if space else 64) * (1 if name == 'shuffle' else 2)
            other = side * 2 if name == 'shuffle' else side // 2
            rows.append(
                case(
                    name,
                    0,
                    space,
                    order=order,
                    variants=[
                        'incumbent',
                        f'grid{side}' + ('_box' if space else ''),
                        guard(other, space, plain=not space),
                        guard(side, space, plain=bool(space)),
                        f'adaptive{256 if space else 128}_32',
                    ],
                )
            )
        for representative in ('a', 'mn', 'mx'):
            for name in ('shuffle', 'hue', 'chroma', 'corners'):
                side = 128 if space else 64
                variants = [
                    'incumbent',
                    f'grid{side}_box',
                    guard(side * 2, space),
                    guard(side // 2, space),
                    f'adaptive{256 if space else 128}_32',
                ]
                if name == 'corners' or (name == 'shuffle' and representative == 'a'):
                    variants.append('tight' if representative == 'a' else 'hierarchy')
                rows.append(
                    case(
                        f'{name}_{representative}', 1, space, nra=representative, order=orders[name], variants=variants
                    )
                )
    return rows


def attacks():
    recipes = [
        ('complement1', dict(order=dict(kind='complement_blocks', block=1, pair_order='hue'))),
        ('complement4093', dict(order=dict(kind='complement_blocks', block=4093, pair_order='shuffle'))),
        (
            'complement65537',
            dict(order=dict(kind='complement_blocks', block=65537, pair_order='hue', reverse_partner=True)),
        ),
        ('checkerboard61', dict(prepared_fixture=dict(order=dict(kind='checkerboard', side=61)))),
        (
            'hollow_shifted',
            dict(prepared_fixture=dict(order=dict(kind='hollow', core_fraction=0.61, center=[0.23, 0.71, 0.37]))),
        ),
        (
            'late_projection',
            dict(
                prepared_fixture=dict(
                    order=dict(
                        kind='late', fraction=0.937, tail=dict(kind='projection', direction=[7, -3, 11], period=0.0137)
                    )
                )
            ),
        ),
        (
            'digital_camouflage',
            dict(
                prepared_fixture=dict(
                    order=dict(kind='digital', reverse_bits=True, gray=True, axes=[1, 0, 2]), camouflage=True
                )
            ),
        ),
        ('hue4093_blocks', dict(order=dict(kind='block_bands', key='hue', bands=97, block=4093, shuffle_bands=True))),
    ]
    rows = []
    for number, (name, options) in enumerate(recipes):
        for algorithm, space in ((0, number % 2), (1, 1 - number % 2)):
            side = (128 if space else 64) * (2 if algorithm == 0 else 1)
            variants = ['incumbent', f'grid{side}_box', f'adaptive{256 if space else 128}_32']
            if algorithm == 1:
                variants.append('hierarchy')
            if 'prepared_fixture' in options:
                options = options | dict(order=dict(kind='legacy', o=''))
            rows.append(
                case(
                    name,
                    algorithm,
                    space,
                    cohort='attacks',
                    nra=('a', 'mn', 'mx')[number % 3],
                    variants=variants,
                    **options,
                )
            )
    return rows


def carryover():
    rows = []
    for metric in (1, 'inf'):
        for algorithm, space, representative in ((0, 0, 'a'), (1, 1, 'mn'), (2, 0, 'a')):
            variants = ['incumbent', 'grid128_box', 'tight' if algorithm == 1 else 'spread_tie']
            if algorithm == 2:
                variants.append('lattice_expand8')
            rows.append(
                case(
                    f'cd{metric}',
                    algorithm,
                    space,
                    cohort='carryover',
                    cd=metric,
                    nra=representative,
                    order=hue(29, phase=0.281),
                    variants=variants,
                )
            )
    for jitter in (0, 0.01, 0.5):
        for algorithm, space in ((0, 1), (1, 0), (2, 0)):
            variants = ['incumbent', 'grid128_box', 'tight' if algorithm == 1 else 'spread_tie']
            if algorithm == 2 and jitter == 0:
                variants.append('lattice_expand8')
            rows.append(
                case(f'jitter{jitter}', algorithm, space, cohort='carryover', cj=jitter, nra='mx', variants=variants)
            )
    for algorithm, space, extra in (
        (0, 0, dict(g='e', fcp=0, layout='diagonal')),
        (0, 1, dict(g='f', fcp='-inf', layout='four_islands')),
        (1, 1, dict(g='e', nra='mx', layout='two_rings')),
        (2, 1, dict(g='e', pd=1, layout='ring')),
    ):
        rows.append(
            case(
                'neighborhood_starts',
                algorithm,
                space,
                cohort='carryover',
                order=hue(47, shuffled=True),
                variants=['incumbent', 'grid128_box', 'adaptive128_32'],
                **extra,
            )
        )
    # Carryover is a bounded screen. Full-size confirmation of an important exception uses a separate manifest.
    return [c | dict(shape=[1024, 2048], cap=90) for c in rows]


def validation_inputs():
    orders = [
        ('shuffle', dict(kind='legacy', o='~')),
        ('hsv_hue', dict(kind='legacy', o='_h~')),
        ('hue53', hue(53, phase=0.371)),
        ('hue72_blocks', hue(72, blocks=True, shuffled=True, phase=0.419)),
        ('chroma_blocks', dict(kind='block_bands', key='chroma', bands=29, block=193, shuffle_bands=True)),
        ('corners_inward', corners(reverse=True)),
        ('complement16381', dict(kind='complement_blocks', block=16381, pair_order='hue', reverse_partner=True)),
        ('spiral5', dict(kind='spiral', turns=5.7)),
    ]
    rows = []
    for i, (name, order) in enumerate(orders):
        for space in (0, 1):
            rows.append(case(name, 0, space, cohort='validation', order=order))
            rows.append(
                case(
                    f'{name}_{("a", "mn", "mx")[i % 3]}',
                    1,
                    space,
                    cohort='validation',
                    order=order,
                    nra=('a', 'mn', 'mx')[i % 3],
                )
            )
        if i in (0, 2, 5, 7):
            rows.append(case(name, 2, i % 2, cohort='validation', order=order))
    return rows


def declare():
    import allrgb_strategy as candidate

    batches = dict(
        development=development(), attacks=attacks(), carryover=carryover(), validation_inputs=validation_inputs()
    )
    rng = random.Random(20260921)
    for cases in batches.values():
        rng.shuffle(cases)
        for c in cases:
            if 'variants' in c:
                rng.shuffle(c['variants'])
            assert c['c'] == 'allrgb' and 'palette' not in c
            assert not {'geometry', 'phases', 'decoy'} & c.get('prepared_fixture', {}).keys()
    # Exercise all algorithm/metric combinations and the new order without timing a full palette first.
    selected = [batches['development'][0], batches['attacks'][0]]
    selected += [
        next(c for c in batches['development'] if c['a'] == 1 and c['nra'] == rep) for rep in ('a', 'mn', 'mx')
    ]
    selected += [
        next(c for c in batches['carryover'] if c['a'] == a and c['cd'] == metric)
        for a in (0, 1, 2)
        for metric in (1, 'inf')
    ]
    batches = dict(pilot=[c | dict(id='pilot_' + c['id'], shape=[16, 32], cap=30) for c in selected], **batches)
    paths = []
    for name, cases in batches.items():
        path = RESULTS / f'{PREFIX}_{name}_cases.json'
        write_json(path, cases)
        paths.append(path)
    source_hashes = candidate.hashes()
    root = candidate.study.previous.ROOT
    declaration = dict(
        timestamp=datetime.now(UTC).isoformat(),
        scope='Allrgb only; 24 starts; frozen existing candidates, complementary-block orders, serial workers.',
        questions=[
            'Grid sizes and monitoring cost for classic algorithms',
            'Premature or late migration on wild allrgb orders',
            'Carryover beyond Euclidean distance and tiny jitter',
        ],
        validation_inputs_unmeasured=True,
        validation_policy='Freeze after development in a new declaration before validation timing.',
        hypotheses=[
            'The guarded-grid family remains best for most classic cases.',
            'Moving representative method may warrant a different grid size.',
            'Complementary blocks and phases may expose late performance changes.',
        ],
        source_sha256=source_hashes,
        manifest_sha256={str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        attempts={name: sum(len(c.get('variants', [])) for c in cases) for name, cases in batches.items()},
    )
    write_json(RESULTS / f'{PREFIX}_declaration.json', declaration)
    with tarfile.open(RESULTS / f'{PREFIX}_declaration.tar.gz', 'x:gz') as archive:
        for name in sorted(source_hashes):
            archive.add(root / name, arcname=name)
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(root)))
    print(json.dumps(dict(event='allrgb_declared', attempts=declaration['attempts'])), flush=True)


def run(deadline, batches):
    import runtime_adversaries_validation as runner

    runner.DEADLINE = deadline
    for batch in batches:
        if time.time() >= deadline:
            break
        runner.run_batch('allrgb_strategy.py', f'{PREFIX}_{batch}', pilot=batch == 'pilot')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--run', nargs='+', choices=('pilot', 'development', 'attacks', 'carryover'))
    parser.add_argument('--deadline', type=float)
    args = parser.parse_args()
    for name in (
        'OMP_NUM_THREADS',
        'OPENBLAS_NUM_THREADS',
        'MKL_NUM_THREADS',
        'VECLIB_MAXIMUM_THREADS',
        'NUMBA_NUM_THREADS',
    ):
        os.environ[name] = '1'
    if args.declare:
        declare()
    if args.run:
        if args.deadline is None:
            parser.error('--run requires an explicit numerical cutoff timestamp')
        run(args.deadline, args.run)
