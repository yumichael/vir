"""Finish declared resumed comparisons after the primary queue releases the numerical worker.

Each worker archives its declared source closure. This controller only schedules those frozen comparisons.
"""

import argparse
import fcntl
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import runtime_adversaries_validation as runner


def record(event, **details):
    row = dict(timestamp=datetime.now(UTC).isoformat(), event=event, **details)
    with (runner.RESULTS / 'runtime_adversaries_control.jsonl').open('a') as output:
        output.write(json.dumps(row) + '\n')
    print(json.dumps(row), flush=True)


def main(deadline):
    runner.DEADLINE = deadline
    record(
        'resumed_followups_waiting',
        deadline=deadline,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    )
    primary = runner.RESULTS / 'runtime_adversaries_image_budget_validation.jsonl'
    while time.time() < deadline:
        if primary.exists():
            with primary.open('rb') as source:
                source.seek(max(0, primary.stat().st_size - 4096))
                tail = source.read().splitlines(keepends=True)
            if tail and tail[-1].endswith(b'\n'):
                last = json.loads(tail[-1])
                if last['event'] == 'queue_completed':
                    break
                if last['event'] == 'attempt_finished' and last['status'] == 'error':
                    raise RuntimeError('Investigate the primary queue failure before dependent comparisons.')
        time.sleep(5)
    else:
        record('resumed_followups_unstarted_at_deadline')
        return
    with (runner.RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
    for batch, pilot in (
        ('runtime_adversaries_image_budget_rebuild_pilot', True),
        ('runtime_adversaries_image_budget_rebuild_development', False),
        ('runtime_adversaries_image_budget_rebuild_validation', False),
        ('runtime_adversaries_crowding_pilot', True),
        ('runtime_adversaries_crowding_full', False),
    ):
        if time.time() >= deadline:
            break
        record('resumed_followup_batch_started', batch=batch)
        runner.run_batch('runtime_adversaries_image_budget_rebuild.py', batch, pilot=pilot)
        if batch == 'runtime_adversaries_image_budget_rebuild_pilot':
            events = [json.loads(line) for line in (runner.RESULTS / f'{batch}.jsonl').read_text().splitlines()]
            migrated = [e for e in events if e['event'] == 'growth' and e['variant'] == 'image_budget_rebuild']
            if len(migrated) != 3 or not all(e['migration']['query'] > 0 for e in migrated):
                raise AssertionError('All three rebuilt-fallback pilots must exercise migration.')
    record('resumed_followups_finished')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deadline', type=float, required=True)
    main(parser.parse_args().deadline)
