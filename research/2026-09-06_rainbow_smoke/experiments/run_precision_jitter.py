"""Declare paired precision comparisons, then reuse the serial guarded research runner."""

import argparse
import copy
import json
import random
from datetime import datetime
from zoneinfo import ZoneInfo

import run_allrgb_audit as runner
from run_allrgb_strategy import corners, hue

PREFIX = 'precision_jitter'
runner.PREFIX = PREFIX
runner.CUTOFF = datetime(2026, 9, 27, 7, 0, tzinfo=ZoneInfo('America/Los_Angeles')).timestamp()
runner.REPORT_DEADLINE = datetime(2026, 9, 27, 7, 30, tzinfo=ZoneInfo('America/Los_Angeles')).timestamp()


def candidates(case):
    q, a, metric = case['q'], case['a'], float(case['cd'])
    if a < 2:
        if metric == 2:
            return ['audit_selected', f'template4_grid{256 if q else 128}_box_o128', f'adaptive{256 if q else 128}_32']
        if metric in (1, float('inf')):
            other = (
                'adaptive'
                if q and a == 1 and metric == float('inf') and case['nra'] in ('mn', 'mx', 'md', 'x')
                else 'tight'
            )
            return [
                'audit_selected',
                f'audit_guard{128 if q else 64}_{other}',
                f'audit_guard{256 if q else 128}_adaptive',
            ]
        return ['audit_selected', 'tight', 'rebuild']
    if q == 0:
        return ['audit_selected', 'grid128_box', 'grid512_box']
    return ['audit_selected', 'grid512_box', 'spread_tie']


def pair(row, number):
    precisions = ['float64', 'float32'] if number % 2 else ['float32', 'float64']
    return [copy.deepcopy(row) | dict(id=row['id'] + '_' + dtype, precision=dtype) for dtype in precisions]


def medium():
    rows = []
    for metric in (2, 1, 'inf'):
        for q in (0, 1):
            for a, nra in [(0, 'a'), *[(1, item) for item in runner.REPRESENTATIVES], (2, 'a')]:
                number = len(rows) // 2
                row = runner.case(
                    f'medium_cd{metric}_a{a}_{nra}_q{q}',
                    a=a,
                    q=q,
                    number=number,
                    nra=nra,
                    cd=metric,
                    x=39731,
                    g='e' if number % 4 == 1 else 'f',
                    cj=0 if number % 4 == 3 else 1e-9,
                    cap=180,
                    cohort='precision_medium',
                    policy_variants=dict(audit='audit_selected'),
                )
                row['variants'] = candidates(row)
                rows.extend(pair(row, number))
    return rows


def full():
    rows = []
    settings = []
    for q in (0, 1):
        for order in ('~', 'ok_h~', 'ok_c~'):
            settings.append(dict(a=0, q=q, order=dict(kind='legacy', o=order)))
        for nra, order in (('a', 'ok_h~'), ('mn', '~'), ('mx', 'ok_c~')):
            settings.append(dict(a=1, q=q, nra=nra, order=dict(kind='legacy', o=order)))
        for order in ('~', 'ok_h~'):
            settings.append(dict(a=2, q=q, order=dict(kind='legacy', o=order)))
    settings += [
        dict(a=0, q=0, cd='inf', order=corners()),
        dict(a=1, q=1, cd=1, nra='mn', order=dict(kind='reference', point=[1, 0, 0], direction='toward')),
        dict(a=1, q=1, cd='inf', nra='mx', order=dict(kind='legacy', o='ok_h~')),
        dict(a=1, q=1, cd=2, nra='mr', order=hue(53, shuffled=True, phase=0.217)),
        dict(a=2, q=0, cd='inf', order=hue(36, shuffled=True, phase=0.137)),
        dict(a=2, q=1, cd=1, order=dict(kind='legacy', o='~')),
    ]
    for number, extra in enumerate(settings):
        a, q = extra.pop('a'), extra.pop('q')
        row = runner.case(
            f'full_{number:02d}_a{a}_q{q}',
            a=a,
            q=q,
            number=number,
            shape=[4096, 4096],
            x=46867,
            cap=480,
            repeats=2,
            g='e' if number % 4 == 1 else 'f',
            cohort='precision_full',
            policy_variants=dict(audit='audit_selected'),
            **extra,
        )
        row['variants'] = candidates(row)[:2]
        rows.extend(pair(row, number))
    return rows


def declare():
    stages = {'medium': medium(), 'full': full()}
    for number, (stage, rows) in enumerate(stages.items()):
        # Preserve adjacent dtype pairs while varying input order independently of measured performance.
        pairs = [rows[i : i + 2] for i in range(0, len(rows), 2)]
        random.Random(92701 + number).shuffle(pairs)
        rows = [row for group in pairs for row in group]
        declaration = runner.freeze(stage, rows, worker_name='precision_jitter')
        print(json.dumps(declaration | dict(source_sha256='recorded', manifest_sha256='recorded')), flush=True)
    smoke = [
        row
        | dict(
            id=row['id'].replace('_medium_', '_smoke_'),
            shape=[64, 64],
            variants=['precision_brute', *row['variants']],
            cap=45,
        )
        for row in stages['medium']
        if row['precision'] == 'float32'
    ]
    print(
        json.dumps(
            runner.freeze('smoke', smoke, worker_name='precision_jitter')
            | dict(source_sha256='recorded', manifest_sha256='recorded')
        ),
        flush=True,
    )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--run', nargs='+')
    args = parser.parse_args()
    if args.check:
        runner.check_candidate('precision_jitter', 'test_precision_jitter.py', 'precision_source_checks')
    if args.declare:
        declare()
    if args.run:
        runner.run(args.run)
