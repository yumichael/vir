"""Run the compacting-index pilot and remaining comparisons serially after the R1 source freeze ends."""

import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / 'results'
DEADLINE = 1789324200


def emit(event):
    record = dict(timestamp=datetime.now(UTC).isoformat()) | event
    with (RESULTS / 'dispatch_refinement_pipeline.jsonl').open('a') as output:
        output.write(json.dumps(record) + '\n')
    print(json.dumps(record), flush=True)


def main():
    emit(
        dict(event='final_pipeline_started', controller_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    )
    for batch, driver, cap in (
        ('compaction_pilot', 'dispatch_refinement.py', 30),
        ('compaction', 'dispatch_refinement.py', 180),
        ('followup', 'dispatch_refinement_r2.py', 180),
    ):
        if time.time() >= DEADLINE:
            emit(dict(event='final_pipeline_deadline', next_batch=batch))
            return
        manifest = RESULTS / f'dispatch_refinement_{batch}_cases.json'
        destination = RESULTS / f'dispatch_refinement_{batch}.jsonl'
        command = [
            sys.executable,
            str(PROJECT / 'experiments' / driver),
            str(manifest),
            '--output',
            str(destination),
            '--cap',
            str(cap),
            '--deadline',
            str(DEADLINE),
            '--memory-gib',
            '16',
        ]
        environment = os.environ | dict(
            NUMBA_DISABLE_JIT='0',
            NUMBA_BOUNDSCHECK='1' if batch == 'compaction_pilot' else '0',
            NUMBA_NUM_THREADS='1',
            OMP_NUM_THREADS='1',
            OPENBLAS_NUM_THREADS='1',
            VECLIB_MAXIMUM_THREADS='1',
        )
        emit(dict(event='final_stage_started', batch=batch, command=command))
        returncode = subprocess.call(command, env=environment)
        emit(dict(event='final_stage_finished', batch=batch, returncode=returncode))
        if returncode:
            raise SystemExit(returncode)
        if batch == 'compaction_pilot':
            records = [json.loads(line) for line in destination.read_text().splitlines()]
            attempts = [row for row in records if row['event'] == 'attempt_finished']
            expected = sum(len(case['variants']) * case.get('repeats', 1) for case in json.loads(manifest.read_text()))
            if len(attempts) != expected or any(row['status'] != 'completed' for row in attempts):
                raise RuntimeError('Every compacting-index pilot attempt must complete before benchmarking.')
    emit(dict(event='final_pipeline_completed'))


if __name__ == '__main__':
    main()
