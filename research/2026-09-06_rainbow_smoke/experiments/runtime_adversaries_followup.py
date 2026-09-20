"""Run lattice fallback checks/comparisons, then resume development with mixed family coverage."""

import argparse
import json
import os
import random
import subprocess
import sys

from run_runtime_adversaries import DEVELOPMENT_DEADLINE, PROJECT, RESULTS, write_json


def declare():
    original = json.loads((RESULTS / 'runtime_adversaries_development_cases.json').read_text())
    rows = [json.loads(line) for line in (RESULTS / 'runtime_adversaries_development.jsonl').read_text().splitlines()]
    completed = {
        (row['case_id'], row['variant'])
        for row in rows
        if row['event'] == 'attempt_finished' and row['status'] == 'completed'
    }
    pending = [
        case | dict(variants=[v for v in case['variants'] if (case['id'], v) not in completed]) for case in original
    ]
    pending = [case for case in pending if case['variants']]
    random.Random(20260917).shuffle(pending)
    priority = [
        'development_clump_decoy17_a2_a_q1',
        'development_needle_decoy_a0_a_q0',
        'development_shell_then_core_a1_mn_q0',
        'development_translated_volume_a0_a_q1',
        'development_quantized_near_a2_a_q0',
        'development_bit_reversal_a0_a_q1',
    ]
    first = {name: i for i, name in enumerate(priority)}
    pending.sort(key=lambda case: first.get(case['id'], len(first)))
    assert all(name in {case['id'] for case in pending} for name in priority)
    write_json(RESULTS / 'runtime_adversaries_development_mixed_cases.json', pending)
    write_json(
        RESULTS / 'runtime_adversaries_schedule.json',
        dict(
            reason='Interleave families and growth modes after the initial controls; test sampling failures early.',
            shuffle_seed=20260917,
            priority=priority,
            omitted_completed_attempts=sorted(completed),
            remaining_cases=len(pending),
            remaining_attempts=sum(len(case['variants']) for case in pending),
            validation_inputs_changed=False,
        ),
    )


def pipeline():
    subprocess.run([sys.executable, str(PROJECT / 'experiments/lattice_runtime.py'), '--pipeline'], check=True)
    command = [
        sys.executable,
        str(PROJECT / 'experiments/runtime_adversaries.py'),
        str(RESULTS / 'runtime_adversaries_development_mixed_cases.json'),
        '--output',
        str(RESULTS / 'runtime_adversaries_development_mixed.jsonl'),
        '--deadline',
        str(DEVELOPMENT_DEADLINE),
        '--memory-gib',
        '16',
    ]
    subprocess.run(command, check=True, env=os.environ | dict(NUMBA_BOUNDSCHECK='0'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--pipeline', action='store_true')
    args = parser.parse_args()
    if args.declare:
        declare()
    if args.pipeline:
        pipeline()
