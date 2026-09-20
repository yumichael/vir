"""Add the frozen classic offset-cap candidate before prospective measurements begin."""

import argparse
import copy
import fcntl
import hashlib
import json
import os
import subprocess
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path

from run_runtime_adversaries import DEADLINE, DEFAULTS, PROJECT, RESULTS, write_json
from runtime_adversaries_validation import run_batch


def declare():
    import runtime_adversaries_r6 as r6

    original = json.loads((RESULTS / 'runtime_adversaries_r5_validation_cases.json').read_text())
    validation = copy.deepcopy(original)
    for case in validation:
        if case['a'] in (0, 1):
            case['variants'].insert(1, 'r6')
    write_json(RESULTS / 'runtime_adversaries_r6_validation_cases.json', validation)
    pilot = json.loads((RESULTS / 'runtime_adversaries_r5_pilot_cases.json').read_text())
    for case in pilot:
        case['id'] = case['id'].replace('r5_pilot_', 'r6_pilot_')
        case['variants'].insert(2, 'r6')
    write_json(RESULTS / 'runtime_adversaries_r6_pilot_cases.json', pilot)

    by_id = {
        case['id']: case for case in json.loads((RESULTS / 'runtime_adversaries_development_cases.json').read_text())
    }
    targeted = [
        by_id[name] | dict(id='offset_cap_' + name, variants=['r5', 'r6'], cap=300)
        for name in (
            'development_translated_volume_a0_a_q1',
            'development_needle_decoy_a0_a_q0',
            'development_bit_reversal_a0_a_q1',
        )
    ]
    controls = []
    for algorithm, nra in ((0, 'a'), (1, 'a'), (1, 'mn')):
        for space in (0, 1):
            for name, order in (('shuffle', '~'), ('hue', 'ok_h~'), ('chroma', 'ok_c~')):
                controls.append(
                    copy.deepcopy(DEFAULTS)
                    | dict(
                        id=f'offset_control_a{algorithm}_{nra}_q{space}_{name}',
                        a=algorithm,
                        q=space,
                        nra=nra,
                        x=557,
                        order=dict(kind='legacy', o=order),
                        variants=['r5', 'r6'],
                    )
                )
    write_json(RESULTS / 'runtime_adversaries_r6_development_cases.json', targeted + controls)
    shell = by_id['development_shell_then_core_a1_mn_q0']
    write_json(
        RESULTS / 'runtime_adversaries_shell_diagnostics_cases.json',
        [
            shell
            | dict(
                id='long_' + shell['id'],
                cap=600,
                instrument=True,
                variants=['adaptive_heap128_32', 'adaptive128_32', 'hierarchy'],
            )
        ],
    )
    paths = [
        Path(__file__),
        PROJECT / 'checks/test_runtime_adversaries_r6.py',
        PROJECT / 'checks/test_runtime_adversaries_r5.py',
        *[
            RESULTS / f'{name}_cases.json'
            for name in (
                'runtime_adversaries_r6_validation',
                'runtime_adversaries_r6_pilot',
                'runtime_adversaries_r6_development',
                'runtime_adversaries_shell_diagnostics',
            )
        ],
    ]
    root = r6.study.previous.ROOT
    sources = r6.hashes()
    write_json(
        RESULTS / 'runtime_adversaries_r6_declaration.json',
        dict(
            timestamp=datetime.now(UTC).isoformat(),
            rationale='Keep R5 selection; cap classic grid offset counts after the existing startup grace.',
            offset_budget='Existing point budget, separately applied to offsets after 65536 queries.',
            validation_inputs_unchanged=True,
            validation_measured_before_freeze=False,
            validation_cases=len(validation),
            validation_attempts=sum(len(case['variants']) for case in validation),
            source_sha256=sources,
            declaration_sha256={
                str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
            },
        ),
    )
    with tarfile.open(RESULTS / 'runtime_adversaries_r6_declaration.tar.gz', 'x:gz') as archive:
        for name in sorted(sources):
            archive.add(root / name, arcname=name)
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(root)))


def pipeline():
    print(json.dumps(dict(event='r6_pipeline_waiting_for_development_lock')), flush=True)
    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if time.time() >= DEADLINE:
            return
        tests = [
            str(PROJECT / 'checks' / name)
            for name in (
                'test_compacting_migration.py',
                'test_runtime_adversaries_r5.py',
                'test_runtime_adversaries_r6.py',
            )
        ]
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            subprocess.run(
                ['uv', 'run', 'poe', task, *tests, '-q', *flags],
                check=True,
                env=os.environ | dict(NUMBA_BOUNDSCHECK='1'),
                timeout=300,
            )
    batches = [
        ('compacting_grid_migration.py', 'compacting_migration_pilot', True),
        ('runtime_adversaries_r6.py', 'runtime_adversaries_r6_pilot', True),
        ('runtime_adversaries_progress.py', 'runtime_adversaries_progress_pilot', True),
        ('runtime_adversaries_r6.py', 'runtime_adversaries_r6_development', False),
        ('runtime_adversaries_r6.py', 'runtime_adversaries_r6_validation', False),
        ('lattice_runtime.py', 'lattice_runtime_validation', False),
        ('runtime_adversaries_r6.py', 'runtime_adversaries_shell_diagnostics', False),
        ('compacting_grid_migration.py', 'compacting_migration', False),
        ('runtime_adversaries_progress.py', 'runtime_adversaries_long_diagnostics', False),
    ]
    for worker, batch, pilot in batches:
        if time.time() >= DEADLINE:
            break
        run_batch(worker, batch, pilot=pilot)
    print(json.dumps(dict(event='r6_pipeline_finished', timestamp=datetime.now(UTC).isoformat())), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--pipeline', action='store_true')
    args = parser.parse_args()
    if args.declare:
        declare()
    if args.pipeline:
        pipeline()
