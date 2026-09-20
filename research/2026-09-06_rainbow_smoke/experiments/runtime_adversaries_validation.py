"""Freeze prospective R5 comparisons and run them serially after the development queue releases its lock."""

import argparse
import copy
import fcntl
import hashlib
import json
import os
import random
import subprocess
import sys
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path

from run_runtime_adversaries import DEADLINE, DEFAULTS, PROJECT, RESULTS, write_json


def declare():
    import runtime_adversaries_r5 as r5

    inputs_path = RESULTS / 'runtime_adversaries_validation_inputs_cases.json'
    validation = json.loads(inputs_path.read_text())
    for case in validation:
        case['variants'] = ['r5' if variant == 'r4' else variant for variant in case['variants']]
        if case['a'] == 2:
            case['variants'].insert(0, 'r4')
    random.Random(20260918).shuffle(validation)
    write_json(RESULTS / 'runtime_adversaries_r5_validation_cases.json', validation)

    development = json.loads((RESULTS / 'runtime_adversaries_development_cases.json').read_text())
    ids = [
        'development_shuffle_control_a0_a_q0',
        'development_shuffle_control_a0_a_q1',
        'development_shuffle_control_a1_a_q0',
        'development_morton_a1_mn_q1',
        'development_bit_reversal_a1_mx_q0',
        'development_shuffle_control_a2_a_q0',
        'development_clump_decoy17_a2_a_q1',
        next(case['id'] for case in development if case['family'] == 'quantized_exact' and case['a'] == 2),
    ]
    by_id = {case['id']: case for case in development}
    pilot = [
        by_id[name]
        | dict(
            id='r5_pilot_' + name,
            shape=[16, 32],
            cap=30,
            variants=['r4', 'r5', 'tight' if by_id[name]['a'] == 1 else 'spread_tie'],
        )
        for name in ids
    ]
    write_json(RESULTS / 'runtime_adversaries_r5_pilot_cases.json', pilot)

    lattice = []
    for metric in (2, 1, 'inf'):
        for radius, period in ((19, 41), (47, 103)):
            lattice.append(
                copy.deepcopy(DEFAULTS)
                | dict(
                    id=f'lattice_validation_cd{metric}_r{radius}_p{period}',
                    a=2,
                    q=0,
                    x=991,
                    cd=metric,
                    prepared_fixture={},
                    order=dict(kind='legacy', o=''),
                    lattice_holes=dict(metric=metric, radius=radius, period=period),
                    variants=['lattice', 'lattice_expand8'],
                    cap=300,
                )
            )
    write_json(RESULTS / 'lattice_runtime_validation_cases.json', lattice)

    clump = by_id['development_clump_decoy17_a2_a_q1']
    diagnoses = [
        clump
        | dict(
            id='long_' + clump['id'],
            cap=600,
            variants=['spread', 'spread_tie', 'adaptive256_32', 'compactguard256_to256_p512_f64', 'r4'],
        )
    ]
    write_json(RESULTS / 'runtime_adversaries_long_diagnostics_cases.json', diagnoses)
    write_json(
        RESULTS / 'runtime_adversaries_progress_pilot_cases.json',
        [diagnoses[0] | dict(id='progress_pilot_clump', shape=[16, 32], cap=30, variants=['r4', 'r5', 'spread_tie'])],
    )
    paths = [
        inputs_path,
        *[
            RESULTS / f'{name}_cases.json'
            for name in (
                'runtime_adversaries_r5_validation',
                'runtime_adversaries_r5_pilot',
                'lattice_runtime_validation',
                'runtime_adversaries_long_diagnostics',
                'runtime_adversaries_progress_pilot',
            )
        ],
        Path(__file__),
        Path(__file__).with_name('runtime_adversaries_progress.py'),
    ]
    root = r5.study.previous.ROOT
    source_hashes = r5.hashes()
    declaration = dict(
        timestamp=datetime.now(UTC).isoformat(),
        proposal='R5 retains R4 selection and adds expanding lattice fallback and monitored compaction.',
        selection_thresholds_changed=False,
        validation_input_rows_unchanged=True,
        validation_cases=len(validation),
        validation_attempts=sum(len(case['variants']) for case in validation),
        shuffle_seed=20260918,
        source_sha256=source_hashes,
        declaration_sha256={
            str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
    )
    write_json(RESULTS / 'runtime_adversaries_r5_declaration.json', declaration)
    with tarfile.open(RESULTS / 'runtime_adversaries_r5_declaration.tar.gz', 'x:gz') as archive:
        for name in sorted(source_hashes):
            archive.add(root / name, arcname=name)
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(root)))


def run_batch(worker, batch, *, pilot=False):
    manifest, output = RESULTS / f'{batch}_cases.json', RESULTS / f'{batch}.jsonl'
    command = [
        sys.executable,
        str(PROJECT / 'experiments' / worker),
        str(manifest),
        '--output',
        str(output),
        '--deadline',
        str(DEADLINE),
        '--memory-gib',
        '16',
    ]
    subprocess.run(command, check=True, env=os.environ | dict(NUMBA_BOUNDSCHECK='1' if pilot else '0'))
    if pilot:
        rows = [json.loads(line) for line in output.read_text().splitlines()]
        expected = sum(len(case['variants']) * case.get('repeats', 1) for case in json.loads(manifest.read_text()))
        finished = [row for row in rows if row['event'] == 'attempt_finished']
        if len(finished) != expected or any(row['status'] != 'completed' for row in finished):
            raise RuntimeError(f'{batch} must complete and match before full-size measurement.')


def pipeline():
    print(json.dumps(dict(event='r5_pipeline_waiting_for_development_lock')), flush=True)
    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if time.time() >= DEADLINE:
            return
        tests = [
            str(PROJECT / 'checks' / name)
            for name in (
                'test_compacting_migration.py',
                'test_runtime_adversaries_r5.py',
            )
        ]
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            command = ['uv', 'run', 'poe', task, *tests, '-q', *flags]
            subprocess.run(command, check=True, env=os.environ | dict(NUMBA_BOUNDSCHECK='1'), timeout=300)
    batches = [
        ('compacting_grid_migration.py', 'compacting_migration_pilot', True),
        ('runtime_adversaries_r5.py', 'runtime_adversaries_r5_pilot', True),
        ('runtime_adversaries_progress.py', 'runtime_adversaries_progress_pilot', True),
        ('runtime_adversaries_r5.py', 'runtime_adversaries_r5_validation', False),
        ('lattice_runtime.py', 'lattice_runtime_validation', False),
        ('compacting_grid_migration.py', 'compacting_migration', False),
        ('runtime_adversaries_progress.py', 'runtime_adversaries_long_diagnostics', False),
    ]
    for worker, batch, pilot in batches:
        if time.time() >= DEADLINE:
            break
        run_batch(worker, batch, pilot=pilot)
    print(json.dumps(dict(event='r5_pipeline_finished', timestamp=datetime.now(UTC).isoformat())), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--pipeline', action='store_true')
    args = parser.parse_args()
    if args.declare:
        declare()
    if args.pipeline:
        pipeline()
