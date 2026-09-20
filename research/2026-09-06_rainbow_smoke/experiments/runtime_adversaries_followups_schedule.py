"""Run the separately declared follow-ups after the current serial pipeline's final batch finishes."""

import fcntl
import hashlib
import json
import os
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

from runtime_adversaries_validation import DEADLINE, PROJECT, RESULTS, run_batch

WAIT_FOR = 'runtime_adversaries_long_diagnostics'
BATCHES = [
    ('runtime_adversaries_shell_progress.py', 'runtime_adversaries_shell_progress_pilot', True),
    ('runtime_adversaries_shell_progress.py', 'runtime_adversaries_shell_progress', False),
    ('runtime_adversaries_tree_fallback.py', 'runtime_adversaries_tree_fallback_pilot', True),
    ('runtime_adversaries_tree_fallback.py', 'runtime_adversaries_tree_fallback_development', False),
    ('runtime_adversaries_tree_fallback.py', 'runtime_adversaries_tree_fallback_validation', False),
    ('runtime_adversaries_tree_fallback.py', 'runtime_adversaries_migration_overhead', False),
    ('runtime_adversaries_r6.py', 'runtime_adversaries_coarse_probes', False),
    ('runtime_adversaries_r6.py', 'runtime_adversaries_shell_completion_pilot', True),
    ('runtime_adversaries_r6.py', 'runtime_adversaries_shell_completion', False),
    ('runtime_adversaries_r6.py', 'runtime_adversaries_float_pilot', True),
    ('runtime_adversaries_r6.py', 'runtime_adversaries_float', False),
    ('runtime_adversaries_spread_migration.py', 'runtime_adversaries_spread_migration_pilot', True),
    ('runtime_adversaries_spread_migration.py', 'runtime_adversaries_spread_migration_development', False),
    ('runtime_adversaries_spread_migration.py', 'runtime_adversaries_spread_migration_validation', False),
    ('runtime_adversaries.py', 'runtime_adversaries_development_mixed', False),
]


def rows(batch):
    path = RESULTS / f'{batch}.jsonl'
    if not path.exists():
        return []
    text = path.read_text()
    # The active worker can be partway through appending its last event.
    return [json.loads(line) for line in text.splitlines(keepends=True) if line.endswith('\n')]


def record(event, **details):
    row = dict(timestamp=datetime.now(UTC).isoformat(), event=event, **details)
    with (RESULTS / 'runtime_adversaries_control.jsonl').open('a') as stream:
        stream.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def wait_for_pipeline():
    cases = json.loads((RESULTS / f'{WAIT_FOR}_cases.json').read_text())
    expected = {
        (case['id'], variant, repeat)
        for case in cases
        for variant in case['variants']
        for repeat in range(case.get('repeats', 1))
    }
    while time.time() < DEADLINE:
        finished = {
            (row['case_id'], row['variant'], row['repeat']): row['status']
            for row in rows(WAIT_FOR)
            if row['event'] == 'attempt_finished'
        }
        if expected <= finished.keys():
            if any(finished[key] not in ('completed', 'growth_timeout') for key in expected):
                raise RuntimeError('The preceding diagnostics need inspection before starting another queue.')
            return True
        time.sleep(30)
    return False


def check_migrations(batch):
    growths = [row for row in rows(batch) if row['event'] == 'growth']
    if len(growths) != 9 or any(row.get('migration', {}).get('query', 0) <= 0 for row in growths):
        raise RuntimeError('All nine fallback pilot growths must actually migrate.')


def check_extreme_ties(batch):
    cases = {case['id']: case for case in json.loads((RESULTS / f'{batch}_cases.json').read_text())}
    signatures = {}
    for row in rows(batch):
        if row['event'] == 'growth':
            shape = tuple(cases[row['case_id']]['shape'])
            signatures.setdefault(shape, set()).add((row['paint_sha256'], row['rng_sha256']))
    if any(len(values) != 1 for values in signatures.values()):
        raise RuntimeError('Extreme-scale computed-distance ties produced different growth sequences.')
    record('extreme_tie_identity_check', batch=batch, shapes=list(signatures))


def spread_checks():
    check = str(PROJECT / 'checks/test_spread_migration.py')
    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            remaining = DEADLINE - time.time()
            if remaining <= 0:
                return
            result = subprocess.run(
                ['uv', 'run', 'poe', task, check, '-q', *flags],
                capture_output=True,
                text=True,
                env=os.environ | dict(NUMBA_BOUNDSCHECK='1'),
                timeout=min(300, remaining),
            )
            record(
                'spread_migration_direct_checks',
                mode=task,
                returncode=result.returncode,
                output=result.stdout + result.stderr,
            )
            result.check_returncode()


def main():
    for name in (
        'OMP_NUM_THREADS',
        'OPENBLAS_NUM_THREADS',
        'MKL_NUM_THREADS',
        'VECLIB_MAXIMUM_THREADS',
        'BLIS_NUM_THREADS',
        'NUMBA_NUM_THREADS',
    ):
        os.environ[name] = '1'
    os.environ['NUMBA_DISABLE_JIT'] = '0'
    record(
        'additional_followups_waiting',
        wait_for=WAIT_FOR,
        deadline=DEADLINE,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        batches=BATCHES,
    )
    if wait_for_pipeline():
        record('additional_followups_started')
        spread_checks()
        for worker, batch, pilot in BATCHES:
            if time.time() >= DEADLINE:
                break
            run_batch(worker, batch, pilot=pilot)
            if batch == 'runtime_adversaries_tree_fallback_pilot':
                check_migrations(batch)
            if batch in ('runtime_adversaries_float_pilot', 'runtime_adversaries_float'):
                check_extreme_ties(batch)
            if batch == 'runtime_adversaries_spread_migration_pilot':
                growths = [r for r in rows(batch) if r['event'] == 'growth' and r['variant'] == 'spreadguard']
                if len(growths) != 3 or any(r.get('migration', {}).get('query', 0) <= 0 for r in growths):
                    raise RuntimeError('Every spread-fallback pilot must actually migrate.')
    record('additional_followups_finished')


if __name__ == '__main__':
    main()
