"""Run one benchmark worker at a time with memory limits, checkpoints, and a fixed deadline."""

import argparse
import fcntl
import gzip
import hashlib
import json
import os
import random
import select
import signal
import subprocess
import sys
import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryFile

import psutil

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]


def emit(stream, event):
    event = dict(timestamp=datetime.now(UTC).isoformat(), **event)
    stream.append(event)
    print(json.dumps(event), flush=True)


class Ledger:
    """Keep records in memory and publish complete snapshots."""

    def __init__(self, path):
        self.path = path
        self.content = path.read_text() if path.exists() else ''

    def append(self, event):
        self.content += json.dumps(event) + '\n'
        atomic_bytes(self.path, self.content.encode())


def atomic_bytes(path, value):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_bytes(value)
    temporary.replace(path)


def atomic_json(path, value):
    atomic_bytes(path, (json.dumps(value, indent=2) + '\n').encode())


def sources_match(sources):
    return all(
        (ROOT / path).is_file() and hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected
        for path, expected in sources.items()
    )


def completed_records(path):
    if not path.exists():
        return []
    events = [json.loads(line) for line in path.read_text().splitlines()]
    invalidated = {row['finished_at'] for row in events if row['event'] == 'job_invalidated'}
    return [row for row in events if row['event'] == 'job_finished' and row['timestamp'] not in invalidated]


def repeat_jobs(plan, records):
    by_case = defaultdict(list)
    for record in records:
        if record['status'] == 'completed' and record['job']['repeat'] == 0:
            by_case[record['job']['case_id']].append(record)
    result = []
    policy = plan['repeat_policy']
    for case_id in plan['core_case_ids']:
        ranked = sorted(by_case[case_id], key=lambda row: row['growth']['seconds'])
        if not ranked:
            continue
        for row in ranked[: policy['candidates']]:
            if row['growth']['seconds'] > policy['maximum_slowdown'] * ranked[0]['growth']['seconds']:
                continue
            for repeat in range(1, policy['observations']):
                job = dict(row['job'], repeat=repeat, phase='repeat')
                job['id'] = f'{case_id}__{job["variant"]}__r{repeat}'
                result.append(job)
    random.Random(76123).shuffle(result)
    return result


def run_job(job, *, plan, manifest, directory, deadline, lock_fd, status):
    raw_path = directory / f'{job["id"]}.jsonl.gz'
    stderr_path = directory / f'{job["id"]}.stderr.txt'
    # A killed supervisor may leave an unfinished file. Preserve it before a resumed attempt.
    for path in (raw_path, stderr_path):
        if path.exists():
            path.rename(path.with_name(f'{path.name}.interrupted_{time.time_ns()}'))
    environment = os.environ | {
        'NUMBA_NUM_THREADS': '1',
        'OMP_NUM_THREADS': '1',
        'OPENBLAS_NUM_THREADS': '1',
        'MKL_NUM_THREADS': '1',
        'VECLIB_MAXIMUM_THREADS': '1',
        'BLIS_NUM_THREADS': '1',
        'NUMBA_DISABLE_JIT': '0',
        'VIR_BENCH_DEADLINE': str(deadline),
        'VIR_BENCH_GROWTH_LIMIT': str(job['growth_limit_seconds']),
        'VIR_BENCH_SETUP_LIMIT': str(plan['setup_limit_seconds']),
    }
    command = [
        sys.executable,
        str(Path(__file__).with_name('full_resolution_worker.py')),
        str(manifest),
        '--only',
        job['case_id'],
        '--variants',
        job['variant'],
        '--repeats',
        '1',
    ]
    started = time.monotonic()
    phase, phase_started, peak_rss = 'setup', started, 0
    growth = prepared = None
    study_completed = False
    cutoff = None
    buffered = b''
    memory_limit = plan['memory_limit_gib'] * 1024**3
    with TemporaryFile() as errors, TemporaryFile() as raw:
        # The worker inherits the lock so an orphaned worker also prevents overlapping timing runs.
        process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=errors, cwd=ROOT, env=environment, pass_fds=(lock_fd,)
        )
        child = psutil.Process(process.pid)
        next_status = 0.0
        try:
            while True:
                ready, _, _ = select.select([process.stdout], [], [], 0.5)
                if ready:
                    chunk = os.read(process.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    raw.write(chunk)
                    buffered += chunk
                    while b'\n' in buffered:
                        line, buffered = buffered.split(b'\n', 1)
                        event = json.loads(line)
                        peak_rss = max(peak_rss, event.get('process_peak_rss_bytes', 0))
                        if event['event'] == 'prepared':
                            prepared = event
                        elif event['event'] == 'growth_started':
                            phase, phase_started = 'growth', time.monotonic()
                        elif event['event'] == 'growth':
                            growth = event
                            phase, phase_started = 'verification', time.monotonic()
                        elif event['event'] == 'study_completed':
                            study_completed = True
                try:
                    rss = child.memory_info().rss
                except psutil.NoSuchProcess:
                    rss = 0
                peak_rss = max(peak_rss, rss)
                if rss > memory_limit:
                    cutoff = 'memory_limit'
                elif time.time() >= deadline:
                    cutoff = 'deadline'
                if cutoff:
                    process.kill()
                    break
                if time.monotonic() >= next_status:
                    status.update(
                        current_job=job,
                        child_pid=process.pid,
                        phase=phase,
                        rss_bytes=rss,
                        phase_wall_seconds=time.monotonic() - phase_started,
                        updated_at=datetime.now(UTC).isoformat(),
                    )
                    atomic_json(directory / 'status.json', status)
                    next_status = time.monotonic() + 30
            process.wait(timeout=5)
        finally:
            if process.poll() is None:
                process.kill()
            raw.write(process.stdout.read())
            process.stdout.close()
            returncode = process.wait()
            raw.seek(0)
            errors.seek(0)
            atomic_bytes(raw_path, gzip.compress(raw.read(), mtime=0))
            atomic_bytes(stderr_path, errors.read())
    if cutoff is None and returncode == -signal.SIGALRM:
        cutoff = 'deadline' if time.time() >= deadline - 1 else f'{phase}_timeout'
    outcome = cutoff or ('completed' if returncode == 0 and study_completed and growth is not None else 'error')
    return dict(
        event='job_finished',
        job=job,
        status=outcome,
        returncode=returncode,
        wall_seconds=time.monotonic() - started,
        peak_rss_bytes=peak_rss,
        last_phase=phase,
        phase_wall_seconds=time.monotonic() - phase_started,
        prepared=prepared,
        growth=growth,
        raw=str(raw_path.relative_to(PROJECT)),
        stderr=str(stderr_path.relative_to(PROJECT)),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('output_dir', type=Path)
    parser.add_argument('--deadline', required=True, help='Absolute ISO timestamp, including timezone')
    parser.add_argument('--no-caffeinate', action='store_true')
    args = parser.parse_args()
    plan_path, directory = args.plan.resolve(), args.output_dir.resolve()
    deadline = datetime.fromisoformat(args.deadline).timestamp()
    directory.mkdir(parents=True, exist_ok=True)
    plan = json.loads(plan_path.read_text())
    manifest = plan_path.with_name(plan['cases_file'])
    ledger_path = directory / 'runs.jsonl'
    with (directory / 'run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not sources_match(plan['source_sha256']):
            raise RuntimeError('Measured sources changed; preserve provenance before resuming.')
        records = completed_records(ledger_path)
        ledger = Ledger(ledger_path)
        seen = {row['job']['id'] for row in records}
        status = dict(
            state='running',
            supervisor_pid=os.getpid(),
            deadline=args.deadline,
            plan=str(plan_path),
            completed=sum(row['status'] == 'completed' for row in records),
            attempted=len(records),
            queued_jobs=len(plan['jobs']),
            plan_sha256=hashlib.sha256(plan_path.read_bytes()).hexdigest(),
            manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
        )
        emit(ledger, dict(event='batch_started', **status))
        keep_awake = None
        if sys.platform == 'darwin' and not args.no_caffeinate:
            keep_awake = subprocess.Popen(['/usr/bin/caffeinate', '-i', '-w', str(os.getpid())])
        try:
            # Freeze the repeat selection once core comparisons have finished; resumes reuse it.
            repeat_path = directory / 'repeat_jobs.json'
            phases = plan.get(
                'phase_order', ['calibration', 'core', 'repeat', 'connectivity', 'diversity', 'probe', 'seed']
            )
            if len(phases) != len(set(phases)) or not {job['phase'] for job in plan['jobs']} <= set(phases):
                raise ValueError('Phase order must include each job phase exactly once.')
            for phase in phases:
                if phase == 'repeat':
                    if repeat_path.exists():
                        jobs = json.loads(repeat_path.read_text())
                    else:
                        jobs = repeat_jobs(plan, records)
                        atomic_json(repeat_path, jobs)
                else:
                    jobs = [job for job in plan['jobs'] if job['phase'] == phase]
                for job in jobs:
                    if job['id'] in seen:
                        continue
                    if time.time() >= deadline:
                        status['state'] = 'deadline'
                        break
                    if not sources_match(plan['source_sha256']):
                        raise RuntimeError('Measured sources changed during the batch.')
                    emit(ledger, dict(event='job_started', job=job))
                    record = run_job(
                        job,
                        plan=plan,
                        manifest=manifest,
                        directory=directory,
                        deadline=deadline,
                        lock_fd=lock.fileno(),
                        status=status,
                    )
                    emit(ledger, record)
                    records.append(record)
                    seen.add(job['id'])
                    status['attempted'] += 1
                    status['completed'] += record['status'] == 'completed'
                    if record['status'] == 'error':
                        raise RuntimeError(f'Worker failed: {job["id"]}; inspect its stderr log.')
                    if record['status'] == 'memory_limit':
                        raise RuntimeError('A worker exceeded the memory budget; investigate before resuming.')
                    # Compare independent workers immediately, including input hashes and supplied RNG state.
                    if record['status'] == 'completed':
                        for other in records[:-1]:
                            if other['job']['case_id'] != job['case_id'] or other['status'] != 'completed':
                                continue
                            for key in ('colors_sha256', 'starts_sha256', 'initial_rng_sha256'):
                                if record['prepared'][key] != other['prepared'][key]:
                                    raise RuntimeError(f'Input mismatch across workers: {key}')
                            for key in ('paint_sha256', 'rng_sha256'):
                                if record['growth'][key] != other['growth'][key]:
                                    raise RuntimeError(f'Output mismatch across workers: {key}')
                if status['state'] == 'deadline':
                    break
            else:
                status['state'] = 'completed'
        except BaseException as error:
            status.update(state='attention', error=str(error))
            raise
        finally:
            if keep_awake is not None:
                keep_awake.terminate()
                keep_awake.wait()
            status.update(current_job=None, child_pid=None, updated_at=datetime.now(UTC).isoformat())
            atomic_json(directory / 'status.json', status)
            emit(ledger, dict(event='batch_finished', **status))


if __name__ == '__main__':
    main()
