"""Stop this development queue during setup after a reserved validation cutoff, preserving completed growths."""

import argparse
import json
import time
from datetime import UTC, datetime

import psutil
from run_runtime_adversaries import PROJECT, RESULTS


def record(**values):
    with (RESULTS / 'runtime_adversaries_control.jsonl').open('a') as output:
        output.write(json.dumps(dict(timestamp=datetime.now(UTC).isoformat(), **values)) + '\n')


def stop_after_setup_boundary(pid, cutoff):
    parent = psutil.Process(pid)
    worker = str(PROJECT / 'experiments/runtime_adversaries.py')
    ledger = RESULTS / 'runtime_adversaries_development_mixed.jsonl'
    command = parent.cmdline()
    if worker not in command or str(ledger) not in command or '--output' not in command:
        raise RuntimeError('The supplied PID is not the declared mixed development controller.')
    record(
        event='development_cutoff_reserved',
        parent_pid=pid,
        cutoff=cutoff,
        reason='Reserve completion time for prospective validation and all-candidate-cap diagnostics.',
    )
    while time.time() < cutoff:
        if not parent.is_running():
            return
        time.sleep(max(0, min(30, cutoff - time.time())))
    active, phase = None, None
    with ledger.open() as source:
        while parent.is_running():
            while True:
                position = source.tell()
                line = source.readline()
                if not line.endswith('\n'):
                    source.seek(position)
                    break
                row = json.loads(line)
                if row['event'] == 'attempt_started':
                    active, phase = row, 'setup'
                elif row['event'] == 'growth_started':
                    phase = 'growth'
                elif row['event'] == 'growth':
                    phase = 'verification'
                elif row['event'] == 'attempt_finished':
                    active, phase = None, None
            if active is not None and phase == 'setup':
                try:
                    children = parent.children()
                except psutil.NoSuchProcess:
                    return
                for child in children:
                    try:
                        child_command = child.cmdline()
                        if worker not in child_command or '--only' not in child_command:
                            continue
                        if child_command[child_command.index('--only') + 1] != active['case_id']:
                            continue
                        record(
                            event='intentional_interruption',
                            parent_pid=pid,
                            child_pid=child.pid,
                            case_id=active['case_id'],
                            variant=active['variant'],
                            phase_observed=phase,
                            reason='Scheduled setup interruption to reserve independent validation and diagnostics.',
                        )
                        child.terminate()
                        try:
                            parent.wait(timeout=20)
                            return
                        except psutil.TimeoutExpired:
                            record(event='development_stop_retry', parent_pid=pid)
                    except psutil.NoSuchProcess:
                        continue
            time.sleep(0.5)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--cutoff', type=float, required=True)
    args = parser.parse_args()
    stop_after_setup_boundary(args.pid, args.cutoff)
