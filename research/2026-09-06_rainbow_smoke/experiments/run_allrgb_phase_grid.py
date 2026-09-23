"""Check, freeze, and measure query-position grid templates after the initial allrgb pipeline."""

import argparse
import fcntl
import hashlib
import json
import os
import random
import subprocess
import tarfile
import time
from datetime import UTC, datetime

from run_runtime_adversaries import PROJECT, RESULTS, write_json


def check():
    import allrgb_phase_grid as candidate

    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            result = subprocess.run(
                ['uv', 'run', 'poe', task, str(PROJECT / 'checks/test_allrgb_phase_grid.py'), '-q', *flags],
                capture_output=True,
                text=True,
                timeout=600,
                env=os.environ | dict(NUMBA_BOUNDSCHECK='1'),
            )
            event = dict(
                timestamp=datetime.now(UTC).isoformat(),
                event='phase_checks',
                mode=task,
                returncode=result.returncode,
                output=result.stdout + result.stderr,
                source_sha256=candidate.hashes(),
            )
            with (RESULTS / 'allrgb_strategy_phase_checks.jsonl').open('a') as output:
                output.write(json.dumps(event) + '\n')
            print(json.dumps(event | dict(source_sha256='recorded in check ledger')), flush=True)
            result.check_returncode()


def declare():
    import allrgb_phase_grid as candidate

    sources = candidate.hashes()
    checks = RESULTS / 'allrgb_strategy_phase_checks.jsonl'
    verified = {
        row['mode']
        for line in checks.read_text().splitlines()
        if (row := json.loads(line))['returncode'] == 0 and row['source_sha256'] == sources
    }
    if verified != {'test', 'test-jit'}:
        raise RuntimeError('Run both current-source oracle modes before freezing performance comparisons.')
    development = json.loads((RESULTS / 'allrgb_strategy_development_cases.json').read_text())
    selected = [
        c
        for c in development
        if (c['a'] == 0 and c['family'] in ('shuffle', 'hue31', 'corners'))
        or (c['a'] == 1 and c['family'] in ('shuffle_a', 'shuffle_mn', 'hue_mx', 'corners_mn'))
    ]
    cases = []
    for c in selected:
        side = (128 if c['q'] else 64) * (2 if c['a'] == 0 and c['family'] != 'shuffle' else 1)
        box = '_box' if c['q'] or c['a'] == 1 else ''
        variants = ['incumbent', f'phase2_grid{side}{box}_guard', f'phase4_grid{side}{box}_guard']
        if c['a'] == 0:
            variants.append(f'phase2_grid{side}{"" if box else "_box"}_guard')
        cases.append(c | dict(id=c['id'].replace('_development_', '_phase_'), cohort='phase', variants=variants))
    rng = random.Random(2026092203)
    rng.shuffle(cases)
    for c in cases:
        rng.shuffle(c['variants'])
    pilot = [c | dict(id='pilot_' + c['id'], shape=[16, 32], cap=30, phase_fallback_side=8) for c in cases[:2]]
    pilot += [
        next(c for c in cases if c['a'] == 1 and c['q'] == q)
        | dict(
            id=f'phase_pilot_a1_q{q}',
            shape=[16, 32],
            cap=30,
            phase_fallback_side=8,
            variants=['incumbent', 'phase2_grid8_box_guard', 'phase4_grid8_box_guard', 'phase2_grid8'],
        )
        for q in (0, 1)
    ]
    paths = []
    for name, rows in (('phase_pilot', pilot), ('phase', cases)):
        path = RESULTS / f'allrgb_strategy_{name}_cases.json'
        write_json(path, rows)
        paths.append(path)
    root = candidate.study.previous.ROOT
    declaration = dict(
        timestamp=datetime.now(UTC).isoformat(),
        proposal='Sort local cells by precomputed minimum distance from the query subcell, preserving actual coordinates and distances.',
        hypothesis='Tighter ordering can cut empty-cell probes and premature full scans, with table construction and first-call costs reported separately.',
        correctness='Queries and stored points remain inside the palette-fitted cube. Bounds use whole query subcells, conservative roundoff padding, and an independent lower bound on every cell outside the enumerated cube. Strict pruning preserves distance ties.',
        source_sha256=sources,
        manifest_sha256={str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
        attempts=dict(pilot=sum(len(c['variants']) for c in pilot), comparisons=sum(len(c['variants']) for c in cases)),
        scope='Exploratory classic allrgb development, not prospective validation; no new selection thresholds.',
    )
    write_json(RESULTS / 'allrgb_strategy_phase_declaration.json', declaration)
    with tarfile.open(RESULTS / 'allrgb_strategy_phase_declaration.tar.gz', 'x:gz') as archive:
        for name in sorted(sources):
            archive.add(root / name, arcname=name)
        for path in paths:
            archive.add(path, arcname=str(path.relative_to(root)))
    print(json.dumps(dict(event='phase_comparison_declared', attempts=declaration['attempts'])), flush=True)


def run(deadline):
    import runtime_adversaries_validation as runner

    runner.DEADLINE = deadline
    for name in ('phase_pilot', 'phase'):
        if time.time() >= deadline:
            break
        runner.run_batch('allrgb_phase_grid.py', f'allrgb_strategy_{name}', pilot=name == 'phase_pilot')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--declare', action='store_true')
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--deadline', type=float)
    args = parser.parse_args()
    for name in (
        'OMP_NUM_THREADS',
        'OPENBLAS_NUM_THREADS',
        'MKL_NUM_THREADS',
        'VECLIB_MAXIMUM_THREADS',
        'NUMBA_NUM_THREADS',
    ):
        os.environ[name] = '1'
    if args.check:
        check()
    if args.declare:
        declare()
    if args.run:
        if args.deadline is None:
            parser.error('--run requires an explicit numerical cutoff timestamp')
        run(args.deadline)
