"""Declare and run the resumed whole-image offset-budget comparison with an explicit deadline."""

import argparse
import copy
import fcntl
import hashlib
import json
import os
import random
import subprocess
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path

from run_runtime_adversaries import DEFAULTS, PROJECT, RESULTS, write_json

PREFIX = 'runtime_adversaries_image_budget'
VARIANTS = ['r5', 'r6', 'image_budget']


def manifests():
    existing = json.loads((RESULTS / 'runtime_adversaries_r6_validation_cases.json').read_text())
    development = []
    for family, q in (('hollow_offset', 0), ('crossed_sheets', 1), ('translated_quantized', 1)):
        case = next(c for c in existing if c['family'] == family and c['a'] == 0 and c['q'] == q)
        development.append(case | dict(id='image_budget_revisit_' + case['id'], variants=VARIANTS, cap=120))

    def case(name, q, **extra):
        return (
            copy.deepcopy(DEFAULTS)
            | dict(
                id='image_budget_fresh_' + name,
                family=name,
                cohort='image_budget_validation',
                a=0,
                q=q,
                x=2027,
                variants=VARIANTS,
            )
            | extra
        )

    def prepared(name, q, fixture, *, allrgb=False, **extra):
        return case(
            name,
            q,
            c='allrgb' if allrgb else 'custom',
            cj=1e-9 if allrgb else 0,
            order=dict(kind='legacy', o=''),
            prepared_fixture=fixture,
            **({} if allrgb else dict(palette=dict(kind='uniform'))),
            **extra,
        )

    validation = [
        case('shuffle', 0),
        case(
            'hue23_interleave',
            0,
            order=dict(
                kind='hue_bands',
                space='oklab',
                bands=23,
                phase=0.173,
                partition='population',
                direction='descending',
                shuffle_within=False,
                shuffle_bands=True,
                schedule='interleave',
            ),
        ),
        case(
            'hue37_blocks',
            1,
            order=dict(
                kind='hue_bands',
                space='oklab',
                bands=37,
                phase=0.283,
                partition='width',
                direction='ascending',
                shuffle_within=True,
                shuffle_bands=True,
                schedule='blocks',
            ),
        ),
        prepared(
            'camouflage_hollow',
            0,
            dict(order=dict(kind='hollow', core_fraction=0.43, center=[0.71, 0.13, 0.59]), camouflage=True),
            allrgb=True,
        ),
        prepared(
            'late_inward',
            0,
            dict(
                order=dict(
                    kind='late', fraction=0.91, tail=dict(kind='radius', reverse=True, center=[0.31, 0.67, 0.19])
                )
            ),
            allrgb=True,
        ),
        prepared(
            'translated_volume',
            1,
            dict(geometry=dict(kind='uniform', offset=[1e10, -1e10, 1e10]), order=dict(kind='shuffle')),
        ),
        prepared(
            'crossed_sheets',
            1,
            dict(
                geometry=dict(kind='sheets', count=5, width=1e-7, crossed=True),
                order=dict(kind='hollow', core_fraction=0.24),
            ),
        ),
        prepared(
            'late_clump',
            0,
            dict(
                phases=[
                    dict(weight=0.93, geometry=dict(kind='uniform')),
                    dict(weight=0.07, geometry=dict(kind='clump', center=[1.7, -0.3, 0.6], width=1e-8)),
                ]
            ),
        ),
        prepared(
            'early_clump',
            0,
            dict(
                phases=[
                    dict(weight=0.07, geometry=dict(kind='clump', center=[1.7, -0.3, 0.6], width=1e-8)),
                    dict(weight=0.93, geometry=dict(kind='uniform')),
                ]
            ),
        ),
        prepared(
            'quantized_decoy',
            0,
            dict(geometry=dict(kind='quantized', levels=47, width=3e-12), decoy=dict(kind='uniform')),
        ),
        case('a1_mean_hue', 0, a=1, nra='a', order=dict(kind='legacy', o='ok_h~')),
        case('a1_min_chroma', 1, a=1, nra='mn', order=dict(kind='legacy', o='ok_c~')),
    ]
    # Interleave distinct families before measurement, with independently shuffled within-case candidate order.
    rng = random.Random(20260919)
    rng.shuffle(validation)
    for c in development + validation:
        c['variants'] = list(VARIANTS)
        rng.shuffle(c['variants'])
    pilot = [
        c | dict(id='pilot_' + c['id'], shape=[16, 32], cap=30)
        for c in (development[0], development[2], validation[0], validation[-1])
    ]
    return dict(pilot=pilot, development=development, validation=validation)


def declare():
    import runtime_adversaries_image_budget as candidate

    declaration_path = RESULTS / f'{PREFIX}_declaration.json'
    if declaration_path.exists():
        raise FileExistsError('Retain the existing declaration; do not overwrite a frozen comparison.')
    paths = []
    batches = manifests()
    for name, cases in batches.items():
        path = RESULTS / f'{PREFIX}_{name}_cases.json'
        write_json(path, cases)
        paths.append(path)
    subprocess.run(['scripts/run-prettier', '--write', *map(str, paths)], check=True)
    paths += [Path(__file__), PROJECT / 'checks/test_image_offset_budget.py']
    root = candidate.study.previous.ROOT
    source_hashes = candidate.hashes()
    declaration = dict(
        timestamp=datetime.now(UTC).isoformat(),
        proposal='Retain R5 selection and original local safeguards; cap cumulative grid offsets at point_budget * label_capacity, including startup.',
        inherited_budget=512,
        full_size_offset_limit=512 * 4096**2 + 256,
        scope='Classic monitored grids only; no changes to palette selection, point budget, adaptive fallback, or ties.',
        hypothesis='A whole-image allowance can retain fast grids after an expensive early phase, but may retire persistent sparse work later than R6.',
        limitations='This bounds abandoned offset iterations, not point work, migration, fallback work, or wall time.',
        validation_seed=2027,
        validation_measured_before_freeze=False,
        thresholds_tuned_after_validation=False,
        attempts={name: sum(len(c['variants']) for c in cases) for name, cases in batches.items()},
        source_sha256=source_hashes,
        manifest_sha256={str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
    )
    write_json(declaration_path, declaration)
    with tarfile.open(RESULTS / f'{PREFIX}_declaration.tar.gz', 'x:gz') as archive:
        for name in sorted(source_hashes):
            archive.add(root / name, arcname=name)
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(root)))
    print(json.dumps(dict(event='image_budget_declared', attempts=declaration['attempts'])), flush=True)


def run(deadline):
    import runtime_adversaries_validation as runner

    runner.DEADLINE = deadline
    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            result = subprocess.run(
                ['uv', 'run', 'poe', task, str(PROJECT / 'checks/test_image_offset_budget.py'), '-q', *flags],
                capture_output=True,
                text=True,
                env=os.environ | dict(NUMBA_BOUNDSCHECK='1'),
                timeout=300,
            )
            row = dict(
                timestamp=datetime.now(UTC).isoformat(),
                event='image_budget_direct_checks',
                mode=task,
                returncode=result.returncode,
                output=result.stdout + result.stderr,
            )
            with (RESULTS / 'runtime_adversaries_control.jsonl').open('a') as output:
                output.write(json.dumps(row) + '\n')
            print(json.dumps(row), flush=True)
            result.check_returncode()
    for batch in ('pilot', 'development', 'validation'):
        if time.time() >= deadline:
            break
        runner.run_batch('runtime_adversaries_image_budget.py', f'{PREFIX}_{batch}', pilot=batch == 'pilot')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--deadline', type=float)
    args = parser.parse_args()
    for variable in (
        'OMP_NUM_THREADS',
        'OPENBLAS_NUM_THREADS',
        'MKL_NUM_THREADS',
        'VECLIB_MAXIMUM_THREADS',
        'NUMBA_NUM_THREADS',
    ):
        os.environ[variable] = '1'
    if args.declare:
        declare()
    if args.run:
        if args.deadline is None:
            parser.error('--run requires an explicit numerical cutoff timestamp')
        run(args.deadline)
