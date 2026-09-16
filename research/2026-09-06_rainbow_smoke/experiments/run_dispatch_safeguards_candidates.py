"""Check each candidate revision and run its declared comparisons serially."""

import argparse
import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path

from run_dispatch_safeguards import DEADLINE, PROJECT, RESULTS, emit


def stage(batch, cap, *, boundscheck=False, worker='dispatch_safeguards.py'):
    command = [
        sys.executable,
        str(PROJECT / 'experiments' / worker),
        str(RESULTS / f'dispatch_refinement_{batch}_cases.json'),
        '--output',
        str(RESULTS / f'dispatch_refinement_{batch}.jsonl'),
        '--cap',
        str(cap),
        '--deadline',
        str(DEADLINE),
        '--memory-gib',
        '16',
    ]
    emit('stage_started', batch=batch, command=command)
    code = subprocess.call(command, env=os.environ | dict(NUMBA_BOUNDSCHECK=str(int(boundscheck))))
    emit('stage_finished', batch=batch, returncode=code)
    if code:
        raise SystemExit(code)


def wait_for_initial():
    emit('candidate_pipeline_waiting_for_initial')
    while time.time() < DEADLINE:
        records = [
            json.loads(line) for line in (RESULTS / 'dispatch_safeguards_pipeline.jsonl').read_text().splitlines()
        ]
        if any(row['event'] == 'initial_pipeline_completed' for row in records):
            return
        if any(
            row.get('returncode', 0)
            for row in records
            if row['event'] in ('stage_finished', 'combined_candidate_checks')
        ):
            raise RuntimeError('The initial pipeline failed; review its evidence before continuing.')
        time.sleep(15)
    raise RuntimeError('Measurement deadline reached while waiting for the initial pipeline.')


def freeze(phase):
    paths = [
        Path(__file__),
        PROJECT / 'experiments/run_dispatch_safeguards.py',
        PROJECT / 'experiments/grid_migration.py',
        PROJECT / 'experiments/dispatch_safeguards.py',
        PROJECT / 'experiments/dispatch_safeguards_features.py',
        PROJECT / 'experiments/make_grid_migration_cases.py',
        PROJECT / 'checks/test_grid_migration.py',
    ]
    if phase == 'initial':
        batches = ('safeguards_migration', 'safeguards_migration_pilot', 'safeguards_tail', 'combined_compaction')
    elif phase == 'refinement':
        paths.extend([PROJECT / 'experiments/adaptive_root_bounds.py', PROJECT / 'checks/test_adaptive_root_bounds.py'])
        batches = (
            'safeguards_allowance',
            'safeguards_allowance_jitter',
            'safeguards_allowance_pilot',
            'safeguards_root_bounds',
            'safeguards_root_bounds_pilot',
            'safeguards_box_rechecks',
        )
    else:
        paths.extend([PROJECT / 'experiments/adaptive_root_bounds.py', PROJECT / 'checks/test_adaptive_root_bounds.py'])
        batches = (
            'safeguards_plain_pilot',
            'safeguards_plain_guard',
            'safeguards_guard_controls',
            'safeguards_jitter_tree',
            'safeguards_root_profile',
            'safeguards_validation_mixture_inputs',
        )
    paths.extend(RESULTS / f'dispatch_refinement_{batch}_cases.json' for batch in batches)
    stamp = datetime.now(UTC).strftime('%Y%m%dT%H%M%S%fZ')
    destination = RESULTS / f'dispatch_safeguards_candidates_{stamp}.tar.gz'
    with tarfile.open(destination, 'x:gz') as archive:
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(PROJECT.parents[1])))
    emit(
        'candidate_declarations_frozen',
        phase=phase,
        archive=destination.name,
        sha256={
            str(path.relative_to(PROJECT.parents[1])): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
    )


def check_candidates(phase):
    files = [PROJECT / 'checks/test_grid_migration.py']
    if phase == 'refinement':
        files.append(PROJECT / 'checks/test_adaptive_root_bounds.py')
    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            command = ['uv', 'run', 'poe', task, *map(str, files), '-q', *flags]
            code = subprocess.call(command, env=os.environ | dict(NUMBA_BOUNDSCHECK='1'), timeout=300)
            emit('migration_candidate_checks', phase=phase, task=task, returncode=code, command=command)
            if code:
                raise SystemExit(code)


def checked_pilot(batch, worker='dispatch_safeguards.py'):
    stage(batch, 20, boundscheck=True, worker=worker)
    records = [json.loads(line) for line in (RESULTS / f'dispatch_refinement_{batch}.jsonl').read_text().splitlines()]
    expected = sum(
        len(case['variants']) for case in json.loads((RESULTS / f'dispatch_refinement_{batch}_cases.json').read_text())
    )
    completed = sum(row['event'] == 'growth' for row in records)
    if completed != expected or any(
        row['event'] == 'attempt_finished' and row['status'] != 'completed' for row in records
    ):
        raise RuntimeError('Every declared candidate pilot must complete before full-size timing.')
    emit('migration_pilot_checked', batch=batch, completed_growths=completed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wait-for-initial', action='store_true')
    parser.add_argument('--phase', choices=('initial', 'refinement', 'diagnostics'), default='initial')
    args = parser.parse_args()
    if args.wait_for_initial:
        wait_for_initial()
    freeze(args.phase)
    check_candidates(args.phase)
    if args.phase == 'diagnostics':
        checked_pilot('safeguards_plain_pilot')
        stage('safeguards_plain_guard', 120)
        stage('safeguards_guard_controls', 120)
        stage('safeguards_jitter_tree', 300)
        stage('safeguards_root_profile', 600, worker='adaptive_root_bounds.py')
        emit('diagnostic_pipeline_completed', next_stage='Freeze R3 and the prospective candidate lists.')
        return
    if args.phase == 'refinement':
        checked_pilot('safeguards_allowance_pilot')
        checked_pilot('safeguards_root_bounds_pilot', 'adaptive_root_bounds.py')
        stage('safeguards_allowance', 120)
        stage('safeguards_allowance_jitter', 120)
        stage('safeguards_root_bounds', 120, worker='adaptive_root_bounds.py')
        stage('safeguards_box_rechecks', 90, worker='grid_box_pruning.py')
        emit('refinement_candidate_pipeline_completed', next_stage='Freeze R3 before held-out validation.')
        return
    checked_pilot('safeguards_migration_pilot')
    stage('safeguards_migration', 120)
    stage('combined_compaction', 120)
    stage('safeguards_tail', 300)
    emit('candidate_pipeline_completed', next_stage='Review the evidence and freeze R3 before held-out validation.')


if __name__ == '__main__':
    main()
