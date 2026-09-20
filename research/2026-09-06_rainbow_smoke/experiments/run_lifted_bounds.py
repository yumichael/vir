"""Run declared lifted-bound comparisons between existing serial research batches."""

import argparse
import fcntl
import hashlib
import json
import os
import signal
import subprocess
import time
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path

import psutil
from runtime_adversaries_validation import DEADLINE, PROJECT, RESULTS, run_batch


def record(event, **details):
    row = dict(timestamp=datetime.now(UTC).isoformat(), event=event, **details)
    with (RESULTS / 'runtime_adversaries_control.jsonl').open('a') as output:
        output.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def matching_scheduler(pid):
    try:
        command = psutil.Process(pid).cmdline()
    except psutil.NoSuchProcess:
        return False
    return bool(command and command[-1].endswith('/runtime_adversaries_followups_schedule.py'))


def main(pid, pilot_batch, after_batch, batches):
    source_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    record(
        'lifted_study_waiting',
        followup_pid=pid,
        pilot_batch=pilot_batch,
        after_batch=after_batch,
        batches=batches,
        source_sha256=source_hash,
    )
    trigger = RESULTS / f'{after_batch}.jsonl'
    while time.time() < DEADLINE:
        if trigger.exists():
            rows = [json.loads(s) for s in trigger.read_text().splitlines(keepends=True) if s.endswith('\n')]
            if any(r['event'] == 'attempt_started' for r in rows):
                break
        time.sleep(10)
    else:
        record('lifted_study_unstarted_at_deadline')
        return
    paused = matching_scheduler(pid)
    if paused:
        # Pause only the stdlib orchestrator. Its existing benchmark subprocess keeps running to completion.
        os.kill(pid, signal.SIGSTOP)
        record('followup_scheduler_paused_for_lifted_study', pid=pid)
    try:
        with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
            while time.time() < DEADLINE:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    time.sleep(2)
            else:
                return
            for task, flags in () if batches is not None else (('test', []), ('test-jit', ['--jit'])):
                remaining = DEADLINE - time.time()
                if remaining <= 0:
                    return
                result = subprocess.run(
                    ['uv', 'run', 'poe', task, str(PROJECT / 'checks/test_lifted_bounds.py'), '-q', *flags],
                    capture_output=True,
                    text=True,
                    env=os.environ | dict(NUMBA_BOUNDSCHECK='1'),
                    timeout=min(300, remaining),
                )
                record(
                    'lifted_direct_checks',
                    mode=task,
                    returncode=result.returncode,
                    output=result.stdout + result.stderr,
                )
                result.check_returncode()
        for batch in batches or (
            pilot_batch,
            'runtime_adversaries_lifted_development',
            'runtime_adversaries_lifted_validation',
        ):
            if time.time() >= DEADLINE:
                break
            run_batch(
                'runtime_adversaries_lifted_bounds.py',
                batch,
                pilot=batch == pilot_batch,
            )
    finally:
        # An interrupted controller must release its numerical children before resuming the other queue.
        children = psutil.Process().children(recursive=True)
        for child in children:
            with suppress(psutil.NoSuchProcess):
                child.terminate()
        _, remaining = psutil.wait_procs(children, timeout=5)
        for child in remaining:
            with suppress(psutil.NoSuchProcess):
                child.kill()
        psutil.wait_procs(remaining, timeout=5)
        if paused and matching_scheduler(pid):
            os.kill(pid, signal.SIGCONT)
            record('followup_scheduler_resumed_after_lifted_study', pid=pid)
        record('lifted_study_controller_finished')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--followup-pid', type=int, required=True)
    parser.add_argument('--pilot-batch', default='runtime_adversaries_lifted_pilot')
    parser.add_argument('--after-batch', default='runtime_adversaries_shell_completion')
    parser.add_argument(
        '--batches', nargs='+', help='Run these declared batches, reusing already completed direct checks.'
    )
    args = parser.parse_args()
    for variable in (
        'OMP_NUM_THREADS',
        'OPENBLAS_NUM_THREADS',
        'MKL_NUM_THREADS',
        'VECLIB_MAXIMUM_THREADS',
        'NUMBA_NUM_THREADS',
    ):
        os.environ[variable] = '1'

    def interrupted(signum, frame):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    main(args.followup_pid, args.pilot_batch, args.after_batch, args.batches)
