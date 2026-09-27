"""Declare jitter and smaller carryover controls after the primary precision comparison."""

import argparse
import copy
import json
import math

import allrgb_audit_selected as selected
import run_precision_jitter as primary

runner = primary.runner


def lattice_eligible(case):
    side = round(math.prod(case['shape']) ** (1 / 3))
    spacing = (256 // side) / 255
    single = case['precision'] == 'float32'
    coordinate_margin = (0.5 * 2**-23 if single else 0) + 8 * 2**-52
    distance_margin = 8 * 2**-23 if single else 64 * 2**-52
    perturbation = case['cj'] + 2 * coordinate_margin
    metric = float(case['cd'])
    bound, gap = (
        (12 * perturbation + 6 * perturbation**2, spacing**2)
        if metric == 2
        else (6 * perturbation, spacing)
        if metric == 1
        else (2 * perturbation, spacing)
    )
    return bound < gap - distance_margin


def extension(case):
    if case['a'] < 2:
        return selected.select_index(case | dict(cj=0))
    if case['q'] == 0 and lattice_eligible(case):
        return 'lattice_expand8'
    return 'guard512_to256_p512_f64' if float(case['cd']) == 2 else 'audit_spreadguard512'


def jitter_medium():
    rows = []
    configurations = [
        (0, 0, 'a'),
        (0, 1, 'a'),
        (1, 0, 'a'),
        (1, 1, 'mn'),
        (1, 1, 'mx'),
        (1, 1, 'a'),
        (2, 0, 'a'),
        (2, 1, 'a'),
    ]
    for jitter in (1e-7, 1.2e-6, 1e-4, 0.01, 0.1, 1.0):
        for a, q, nra in configurations:
            number = len(rows)
            row = runner.case(
                f'jitter_medium_j{jitter}_a{a}_{nra}_q{q}',
                a=a,
                q=q,
                nra=nra,
                number=number,
                cj=jitter,
                x=51287,
                cap=180,
                g='e' if number % 4 == 1 else 'f',
                cohort='jitter_medium',
            )
            # Most jitter coverage is double precision. These two slices check interactions with float32.
            for dtype in ('float64', 'float32') if jitter in (1e-4, 0.1) else ('float64',):
                case = copy.deepcopy(row) | dict(id=row['id'] + '_' + dtype, precision=dtype)
                proposed = extension(case)
                comparison = f'grid{128 if q else 64}_box' if a < 2 else 'grid512_box'
                case.update(
                    variants=list(dict.fromkeys(['audit_selected', proposed, comparison])),
                    policy_variants=dict(previous='audit_selected', extended=proposed),
                )
                rows.append(case)
    for metric in (1, 'inf'):
        for a, q, nra in ((0, 0, 'a'), (0, 1, 'a'), (1, 1, 'mx'), (2, 0, 'a'), (2, 1, 'a')):
            row = runner.case(
                f'jitter_metric_cd{metric}_a{a}_{nra}_q{q}',
                a=a,
                q=q,
                nra=nra,
                number=len(rows),
                cd=metric,
                cj=0.01,
                x=51287,
                cap=180,
                precision='float64',
                cohort='jitter_metric',
            )
            row['id'] += '_float64'
            proposed = extension(row)
            row.update(
                variants=['audit_selected', proposed],
                policy_variants=dict(previous='audit_selected', extended=proposed),
            )
            rows.append(row)
    return rows


def jitter_full():
    rows = []
    for number, (a, q, nra, jitter, metric) in enumerate(
        [
            (0, 0, 'a', 0.01, 2),
            (0, 1, 'a', 0.1, 2),
            (1, 0, 'a', 1.0, 2),
            (1, 1, 'mn', 0.01, 2),
            (1, 1, 'mx', 0.1, 2),
            (2, 0, 'a', 1e-7, 2),
            (2, 0, 'a', 1.2e-6, 2),
            (2, 0, 'a', 0.01, 2),
            (2, 1, 'a', 0.1, 2),
            (0, 0, 'a', 0.01, 'inf'),
            (1, 1, 'mx', 0.01, 'inf'),
            (2, 0, 'a', 0.01, 1),
        ]
    ):
        row = runner.case(
            f'jitter_full_{number:02d}_a{a}_{nra}_q{q}',
            a=a,
            q=q,
            nra=nra,
            number=number,
            cd=metric,
            cj=jitter,
            x=59387,
            shape=[4096, 4096],
            cap=480,
            repeats=2,
            g='e' if number % 4 == 1 else 'f',
            cohort='jitter_full',
        )
        for case in primary.pair(row, number):
            proposed = extension(case)
            other = (
                f'template4_grid{256 if q else 128}_box_o128'
                if a < 2 and metric == 2
                else 'grid512_box'
                if a == 2
                else f'audit_guard{256 if q else 128}_adaptive'
            )
            case.update(variants=list(dict.fromkeys([proposed, other])), policy_variants=dict(extended=proposed))
            rows.append(case)
    return rows


def carryover():
    settings = [
        dict(a=0, q=0, g='k', fcp=0),
        dict(a=0, q=1, g='t', fcp='-inf', cd=3),
        dict(a=1, q=0, g='c', nra='mn'),
        dict(a=1, q=1, g='k32', nra='mx', cd='inf'),
        dict(a=2, q=0, g='k54', pd='inf', cd='inf'),
        dict(a=2, q=1, g='e', pd=3),
        dict(a=0, q=1, audit_hue_offset=0.371, audit_starts_count=1),
        dict(a=1, q=0, nra='x', audit_starts_count=96),
    ]
    for a in (0, 1, 2):
        settings.append(
            dict(
                a=a,
                q=a % 2,
                prepared_fixture=dict(order=dict(kind='digital', gray=True, reverse_bits=True, axes=[2, 0, 1])),
            )
        )
        settings.append(dict(a=a, q=1 - a % 2, prepared_fixture=dict(order=dict(kind='shell_zipper', block=8192))))
    rows = []
    for number, extra in enumerate(settings):
        a, q = extra.pop('a'), extra.pop('q')
        row = runner.case(
            f'carry_{number:02d}_a{a}_q{q}',
            a=a,
            q=q,
            number=number,
            x=61441,
            cap=180,
            cohort='precision_carryover',
            **extra,
        )
        row['variants'] = primary.candidates(row)[:2] if row['cd'] in (1, 2, 'inf') else ['audit_selected', 'rebuild']
        if number == 5:
            row['variants'] = ['audit_selected', 'audit_canvas_tree']
        rows.extend(primary.pair(row, number))
    return rows


def palettes():
    rows = []
    for number, spec in enumerate(
        [
            dict(kind='uniform'),
            dict(kind='shell'),
            dict(kind='line', width=1e-6),
            dict(kind='clumps', width=1e-6, centers=8),
            dict(kind='quantized', side=8),
            dict(kind='constant'),
        ]
    ):
        for a in (0, 1, 2):
            q = (a + number) % 2
            row = runner.case(
                f'palette_{number:02d}_a{a}_q{q}',
                a=a,
                q=q,
                number=number,
                c='research_palette',
                palette=spec,
                x=63031,
                nra='mn' if number % 2 else 'a',
                cap=180,
                cohort='precision_palettes',
            )
            row['variants'] = ['audit_selected', 'adaptive128_32' if a == 1 else 'spread_tie']
            rows.extend(primary.pair(row, number))
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', nargs='+', choices=['jitter_medium', 'jitter_full', 'carryover', 'palettes'])
    parser.add_argument('--run', nargs='+')
    args = parser.parse_args()
    for stage in args.declare or []:
        result = runner.freeze(stage, globals()[stage](), worker_name='precision_jitter')
        print(json.dumps(result | dict(source_sha256='recorded', manifest_sha256='recorded')), flush=True)
    if args.run:
        runner.run(args.run)
