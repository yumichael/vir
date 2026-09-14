"""Run the small correctness pilot, control-array feature harvest, and development queue serially."""

import contextlib
import fcntl
import json
import os
import subprocess
import sys
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryFile

import dispatch_refinement as study
import psutil

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / 'results'
DEADLINE = 1789324200  # September 13, 2026, 11:30 Pacific; analysis ends at noon.


def emit(event):
    record = dict(timestamp=datetime.now(UTC).isoformat()) | event
    with (RESULTS / 'dispatch_refinement_pipeline.jsonl').open('a') as output:
        output.write(json.dumps(record) + '\n')
    print(json.dumps(record), flush=True)


def measured_process(command, output_path, environment, lock_fd):
    """Use the worker's phase alarms and enforce serial process memory/deadline limits."""
    emit(dict(event='stage_started', command=command, output=str(output_path)))
    with output_path.open('x') as output, TemporaryFile() as errors:
        child = subprocess.Popen(command, stdout=output, stderr=errors, env=environment, pass_fds=(lock_fd,))
        process, peak, cutoff = psutil.Process(child.pid), 0, None
        try:
            while child.poll() is None:
                with contextlib.suppress(psutil.NoSuchProcess):
                    peak = max(peak, process.memory_info().rss)
                if peak > 16 * 1024**3 or time.time() >= DEADLINE:
                    cutoff = 'memory_limit' if peak > 16 * 1024**3 else 'deadline'
                    child.kill()
                    break
                time.sleep(0.25)
        finally:
            if child.poll() is None:
                child.kill()
            returncode = child.wait()
        errors.seek(0)
        error = errors.read().decode(errors='replace')
    emit(
        dict(
            event='stage_finished',
            output=str(output_path),
            returncode=returncode,
            peak_rss_bytes=peak,
            cutoff=cutoff,
            error=error or None,
        )
    )
    if returncode or cutoff:
        raise RuntimeError(f'Stage failed: {output_path.name}: {cutoff or error[-2000:]}')


def main():
    environment = os.environ | dict(
        NUMBA_DISABLE_JIT='0',
        NUMBA_NUM_THREADS='1',
        OMP_NUM_THREADS='1',
        OPENBLAS_NUM_THREADS='1',
        VECLIB_MAXIMUM_THREADS='1',
        VIR_BENCH_DEADLINE=str(DEADLINE),
        VIR_BENCH_SETUP_LIMIT='300',
        VIR_BENCH_GROWTH_LIMIT='30',
    )
    worker = str(PROJECT / 'experiments/dispatch_refinement.py')
    lock_path = RESULTS / 'palette_dispatch_runtime/run.lock'
    with lock_path.open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        controls = [
            json.loads(line) for line in (RESULTS / 'dispatch_refinement_controls.jsonl').read_text().splitlines()
        ]
        if not any(row['event'] == 'queue_completed' for row in controls):
            raise RuntimeError('Resolve the incomplete controls queue before starting development.')
        sources = study.hashes() | {
            str(Path(__file__).relative_to(study.previous.ROOT)): study.previous.common.digest(
                Path(__file__).read_bytes()
            )
        }
        with tarfile.open(RESULTS / 'dispatch_refinement_pipeline_sources.tar.gz', 'w:gz') as archive:
            for name in sorted(sources):
                archive.add(study.previous.ROOT / name, arcname=name)
        emit(dict(event='pipeline_sources', source_sha256=sources, deadline=DEADLINE))
        measured_process(
            [sys.executable, worker, str(RESULTS / 'dispatch_refinement_pilot_cases.json')],
            RESULTS / 'dispatch_refinement_pilot.jsonl',
            environment | dict(NUMBA_BOUNDSCHECK='1'),
            lock.fileno(),
        )
        measured_process(
            [sys.executable, worker, str(RESULTS / 'dispatch_refinement_controls_cases.json'), '--inputs-only'],
            RESULTS / 'dispatch_refinement_control_features.jsonl',
            environment,
            lock.fileno(),
        )
    command = [
        sys.executable,
        worker,
        str(RESULTS / 'dispatch_refinement_development_cases.json'),
        '--output',
        str(RESULTS / 'dispatch_refinement_development.jsonl'),
        '--cap',
        '45',
        '--deadline',
        str(DEADLINE),
        '--memory-gib',
        '16',
    ]
    emit(dict(event='development_started', command=command))
    returncode = subprocess.call(command, env=environment)
    emit(dict(event='development_finished', returncode=returncode))
    if returncode:
        raise SystemExit(returncode)


if __name__ == '__main__':
    main()
