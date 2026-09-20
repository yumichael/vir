"""Declare disjoint adversarial development/validation inputs and run serial capped batches."""

import argparse
import copy
import hashlib
import json
import os
import subprocess
import sys
import tarfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / 'results'
PACIFIC = ZoneInfo('America/Los_Angeles')
DEADLINE = datetime(2026, 9, 18, 15, 30, tzinfo=PACIFIC).timestamp()
DEVELOPMENT_DEADLINE = datetime(2026, 9, 18, 7, 30, tzinfo=PACIFIC).timestamp()
DEFAULTS = dict(
    c='allrgb',
    cd=2,
    g='f',
    x=353,
    cj=1e-9,
    fcp='inf',
    pd=2,
    nra='a',
    starts_count=24,
    repeats=1,
    shape=[4096, 4096],
    index_int=32,
    cap=120,
    order=dict(kind='legacy', o='~'),
)


def recipes(validation=False):
    """Validation withholds toroidal and crossed-sheet families as well as new traversal parameters."""
    if validation:
        return [
            ('digital_rotated', True, dict(order=dict(kind='digital', gray=True, reverse_bits=True, axes=[2, 0, 1]))),
            ('checkerboard29', True, dict(order=dict(kind='checkerboard', side=29))),
            ('hollow_offset', True, dict(order=dict(kind='hollow', core_fraction=0.37, center=[0.19, 0.41, 0.73]))),
            (
                'late_chirped',
                True,
                dict(
                    order=dict(
                        kind='late', fraction=0.83, tail=dict(kind='projection', direction=[2, -5, 7], period=0.073)
                    )
                ),
            ),
            (
                'camouflage_digital',
                True,
                dict(order=dict(kind='digital', reverse_bits=True, axes=[1, 2, 0]), camouflage=True),
            ),
            ('torus_radial', False, dict(geometry=dict(kind='torus'), order=dict(kind='radius', reverse=True))),
            (
                'torus_thin',
                False,
                dict(geometry=dict(kind='torus', minor=0.00003), order=dict(kind='projection', direction=[2, 1, -3])),
            ),
            (
                'crossed_sheets',
                False,
                dict(
                    geometry=dict(kind='sheets', count=11, crossed=True), order=dict(kind='hollow', core_fraction=0.13)
                ),
            ),
            (
                'crossed_decoy',
                False,
                dict(geometry=dict(kind='sheets', count=3, crossed=True, width=1e-15), decoy=dict(kind='uniform')),
            ),
            (
                'translated_quantized',
                False,
                dict(
                    geometry=dict(kind='quantized', levels=43, width=1e-9, offset=[1e8, -1e8, 1e8]),
                    order=dict(kind='shuffle'),
                ),
            ),
            (
                'late_torus',
                False,
                dict(
                    phases=[
                        dict(weight=0.71, geometry=dict(kind='uniform')),
                        dict(weight=0.29, geometry=dict(kind='torus', minor=0.001)),
                    ]
                ),
            ),
            (
                'clump_decoy43',
                False,
                dict(
                    geometry=dict(kind='clump', center=[0.61, 0.29, 0.81], width=3e-11),
                    decoy=dict(kind='quantized', levels=43),
                ),
            ),
        ]
    return [
        ('shuffle_control', True, {}),
        ('morton', True, dict(order=dict(kind='digital'))),
        ('bit_reversal', True, dict(order=dict(kind='digital', reverse_bits=True))),
        ('gray_bits', True, dict(order=dict(kind='digital', gray=True))),
        ('checkerboard16', True, dict(order=dict(kind='checkerboard', side=16))),
        ('checkerboard63', True, dict(order=dict(kind='checkerboard', side=63))),
        ('hollow_quarter', True, dict(order=dict(kind='hollow', core_fraction=0.25))),
        ('hollow_small', True, dict(order=dict(kind='hollow', core_fraction=0.02))),
        ('radial_inward', True, dict(order=dict(kind='radius', reverse=True))),
        ('shell_zipper', True, dict(order=dict(kind='shell_zipper', block=4096))),
        (
            'late_projection',
            True,
            dict(order=dict(kind='late', fraction=0.73, tail=dict(kind='projection', period=0.031))),
        ),
        ('camouflage_hollow', True, dict(order=dict(kind='hollow', core_fraction=0.4), camouflage=True)),
        ('needle', False, dict(geometry=dict(kind='needle', width=1e-12), order=dict(kind='shuffle'))),
        ('cantor', False, dict(geometry=dict(kind='cantor'), order=dict(kind='shuffle'))),
        ('sheets17', False, dict(geometry=dict(kind='sheets', count=17), order=dict(kind='radius'))),
        ('near_shells', False, dict(geometry=dict(kind='shells'), order=dict(kind='radius', reverse=True))),
        (
            'shell_then_core',
            False,
            dict(
                phases=[
                    dict(weight=0.7, geometry=dict(kind='shells', radii=[0.4])),
                    dict(weight=0.3, geometry=dict(kind='clump', center=[0.5, 0.5, 0.5], width=0.002)),
                ]
            ),
        ),
        (
            'core_then_shell',
            False,
            dict(
                phases=[
                    dict(weight=0.3, geometry=dict(kind='clump', center=[0.5, 0.5, 0.5], width=0.002)),
                    dict(weight=0.7, geometry=dict(kind='shells', radii=[0.4])),
                ]
            ),
        ),
        (
            'quantized_near',
            False,
            dict(geometry=dict(kind='quantized', levels=31, width=1e-14), order=dict(kind='hollow', core_fraction=0.2)),
        ),
        ('quantized_exact', False, dict(geometry=dict(kind='quantized', levels=31), order=dict(kind='shuffle'))),
        ('needle_decoy', False, dict(geometry=dict(kind='needle', width=1e-12), decoy=dict(kind='uniform'))),
        ('clump_decoy17', False, dict(geometry=dict(kind='clump'), decoy=dict(kind='quantized', levels=17))),
        ('sheets_decoy', False, dict(geometry=dict(kind='sheets', count=2, width=1e-15), decoy=dict(kind='uniform'))),
        (
            'late_clump',
            False,
            dict(
                phases=[
                    dict(weight=0.83, geometry=dict(kind='uniform')),
                    dict(weight=0.17, geometry=dict(kind='clump')),
                ]
            ),
        ),
        (
            'repeated_changes',
            False,
            dict(
                phases=[dict(weight=1, geometry=dict(kind=kind)) for kind in ('uniform', 'needle', 'uniform', 'clump')]
            ),
        ),
        (
            'translated_volume',
            False,
            dict(geometry=dict(kind='uniform', offset=[1e12, -1e12, 1e12]), order=dict(kind='shuffle')),
        ),
        ('scaled_volume', False, dict(geometry=dict(kind='uniform', scale=1e100), order=dict(kind='shuffle'))),
        ('narrow_volume', False, dict(geometry=dict(kind='uniform', scale=1e-100), order=dict(kind='shuffle'))),
    ]


def candidates(case, *, pilot=False):
    q, algorithm = case['q'], case['a']
    adaptive_side = 8 if pilot else 256 if q else 128
    adaptive = f'adaptive{adaptive_side}_32'
    side = 8 if pilot else (128 if q else 64) * (2 if algorithm == 0 else 1)
    if algorithm == 2 and not pilot:
        side = 512
    guard = f'guard{side}_to{adaptive_side}_p512_f{64 if algorithm == 2 else 16}'
    if pilot:
        return ['r4', 'tight' if algorithm == 1 else 'spread_tie']
    if algorithm == 0:
        return ['r4', f'grid{side}_box', adaptive, 'spread_tie', 'tight']
    if algorithm == 1:
        return ['r4', adaptive, guard, 'tight', 'hierarchy']
    return ['r4', adaptive, 'spread_tie', guard, 'grid512_unique_box']


def cases(validation=False):
    result = []
    for number, (name, allrgb, fixture) in enumerate(recipes(validation)):
        # Algorithm 0 gets both spaces for every recipe. Rotate the other algorithms' spaces and methods.
        configurations = [
            (0, 0, 'a'),
            (0, 1, 'a'),
            (1, number % 2, ('a', 'mn', 'mx')[number % 3]),
            (2, number % 2, 'a'),
        ]
        for algorithm, space, nra in configurations:
            case = copy.deepcopy(DEFAULTS)
            case.update(
                id=f'{"validation" if validation else "development"}_{name}_a{algorithm}_{nra}_q{space}',
                family=name,
                cohort='validation' if validation else 'development',
                a=algorithm,
                q=space,
                nra=nra,
                x=991 if validation else 353,
                c='allrgb' if allrgb else 'custom',
            )
            if not allrgb:
                case['palette'] = dict(kind='uniform')
                case['cj'] = 0
            if fixture:
                case['prepared_fixture'] = copy.deepcopy(fixture)
                # A prepared permutation must not accidentally receive the literal-shuffle special case.
                case['order'] = dict(kind='legacy', o='')
            case['variants'] = candidates(case)
            result.append(case)
    return result


def manifest_path(batch):
    return RESULTS / f'runtime_adversaries_{batch}_cases.json'


def write_json(path, value):
    with path.open('x') as output:
        output.write(json.dumps(value, indent=2) + '\n')
    subprocess.run([str(PROJECT.parents[1] / 'scripts/run-prettier'), '--write', str(path)], check=True)


def declare():
    development, validation = cases(), cases(True)
    pilot = []
    # Every new recipe has a correctness pilot. Rotate algorithms while covering all growth modes.
    for number, recipe in enumerate(recipes()):
        source = next(case for case in development if case['family'] == recipe[0] and case['a'] == number % 3)
        pilot.append(
            source | dict(id='pilot_' + source['id'], shape=[16, 32], cap=30, variants=candidates(source, pilot=True))
        )
    for batch, values in (('development', development), ('validation_inputs', validation), ('pilot', pilot)):
        write_json(manifest_path(batch), values)
    paths = [
        Path(__file__),
        PROJECT / 'experiments/runtime_adversaries.py',
        PROJECT / 'experiments/runtime_adversaries_inputs.py',
    ]
    paths.extend(manifest_path(batch) for batch in ('development', 'validation_inputs', 'pilot'))
    with tarfile.open(RESULTS / 'runtime_adversaries_declaration.tar.gz', 'x:gz') as archive:
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(PROJECT.parents[1])))
    write_json(
        RESULTS / 'runtime_adversaries_declaration.json',
        dict(
            created=datetime.now(PACIFIC).isoformat(),
            deadline=DEADLINE,
            development_deadline=DEVELOPMENT_DEADLINE,
            development_cases=len(development),
            validation_cases=len(validation),
            pilot_cases=len(pilot),
            sources={
                str(path.relative_to(PROJECT.parents[1])): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in paths
            },
        ),
    )


def stage(batch, *, pilot=False, deadline=DEADLINE, output_batch=None):
    output = RESULTS / f'runtime_adversaries_{output_batch or batch}.jsonl'
    command = [
        sys.executable,
        str(PROJECT / 'experiments/runtime_adversaries.py'),
        str(manifest_path(batch)),
        '--output',
        str(output),
        '--cap',
        '120',
        '--deadline',
        str(deadline),
        '--memory-gib',
        '16',
    ]
    subprocess.run(command, check=True, env=os.environ | dict(NUMBA_BOUNDSCHECK='1' if pilot else '0'))
    if pilot:
        rows = [json.loads(line) for line in output.read_text().splitlines()]
        expected = sum(len(case['variants']) for case in json.loads(manifest_path(batch).read_text()))
        finished = [row for row in rows if row['event'] == 'attempt_finished']
        if len(finished) != expected or any(row['status'] != 'completed' for row in finished):
            raise RuntimeError('Every pilot must complete and match before the full-size batch.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=('declare', 'development', 'pilot'))
    args = parser.parse_args()
    if args.phase == 'declare':
        declare()
    else:
        stage('pilot', pilot=True, output_batch='pilot_prepared')
        if args.phase == 'development':
            stage('development', deadline=DEVELOPMENT_DEADLINE)


if __name__ == '__main__':
    main()
