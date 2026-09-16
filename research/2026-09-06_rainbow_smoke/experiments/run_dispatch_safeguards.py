"""Run the declared correctness pilot and broad box comparisons serially."""

import fcntl
import hashlib
import json
import os
import subprocess
import sys
import tarfile
from datetime import UTC, datetime
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / 'results'
DEADLINE = 1789513200  # September 15, 2026, 16:00 Pacific; report by 16:30.


def emit(event, **fields):
    record = dict(timestamp=datetime.now(UTC).isoformat(), event=event) | fields
    with (RESULTS / 'dispatch_safeguards_pipeline.jsonl').open('a') as output:
        output.write(json.dumps(record) + '\n')
    print(json.dumps(record), flush=True)


def stage(batch, cap, *, boundscheck=False):
    command = [
        sys.executable,
        str(PROJECT / 'experiments/grid_box_pruning.py'),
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


def main():
    declarations = [
        PROJECT / 'experiments/make_dispatch_safeguards_cases.py',
        Path(__file__),
        PROJECT / 'checks/test_candidates.py',
        *(
            RESULTS / f'dispatch_refinement_{name}_cases.json'
            for name in ('box_coverage', 'combined_compaction', 'safeguards_validation_inputs', 'safeguards_pilot')
        ),
    ]
    hashes = {
        str(path.relative_to(PROJECT.parents[1])): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in declarations
    }
    with tarfile.open(RESULTS / 'dispatch_safeguards_declaration.tar.gz', 'x:gz') as archive:
        for path in declarations:
            archive.add(path, arcname=str(path.relative_to(PROJECT.parents[1])))
    emit('declarations_frozen', sha256=hashes, measurement_deadline=DEADLINE, report_deadline=1789515000)
    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            command = [
                'uv',
                'run',
                'poe',
                task,
                str(PROJECT / 'checks/test_candidates.py'),
                '-q',
                '-k',
                'grid8_box or grid8_unique',
                *flags,
            ]
            code = subprocess.call(command, env=os.environ | dict(NUMBA_BOUNDSCHECK='1'), timeout=180)
            emit('combined_candidate_checks', task=task, returncode=code, command=command)
            if code:
                raise SystemExit(code)
    stage('safeguards_pilot', 20, boundscheck=True)
    records = [
        json.loads(line) for line in (RESULTS / 'dispatch_refinement_safeguards_pilot.jsonl').read_text().splitlines()
    ]
    expected = sum(
        len(case['variants'])
        for case in json.loads((RESULTS / 'dispatch_refinement_safeguards_pilot_cases.json').read_text())
    )
    completed = sum(row['event'] == 'growth' for row in records)
    if completed != expected or any(
        row['event'] == 'attempt_finished' and row['status'] != 'completed' for row in records
    ):
        raise RuntimeError('Every declared pilot comparison must complete before full-size timing.')
    emit('pilot_checked', completed_growths=completed)
    stage('box_coverage', 90)
    emit(
        'initial_pipeline_completed',
        next_stage='Review box results and the migration prototype before combined compaction.',
    )


if __name__ == '__main__':
    main()
