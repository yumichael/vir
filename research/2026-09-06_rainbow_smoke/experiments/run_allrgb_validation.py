"""Freeze and measure the allrgb proposal on the untouched reserved inputs."""

import argparse
import copy
import fcntl
import hashlib
import json
import os
import random
import subprocess
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path

from run_runtime_adversaries import PROJECT, RESULTS, write_json


def check():
    import allrgb_selected_strategy as candidate

    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            result = subprocess.run(
                ['uv', 'run', 'poe', task, str(PROJECT / 'checks/test_allrgb_selection.py'), '-q', *flags],
                capture_output=True,
                text=True,
                timeout=300,
            )
            event = dict(
                timestamp=datetime.now(UTC).isoformat(),
                event='selection_checks',
                mode=task,
                returncode=result.returncode,
                output=result.stdout + result.stderr,
                source_sha256=candidate.hashes(),
            )
            with (RESULTS / 'allrgb_strategy_selection_checks.jsonl').open('a') as output:
                output.write(json.dumps(event) + '\n')
            print(json.dumps(event | dict(source_sha256='recorded in check ledger')), flush=True)
            result.check_returncode()


def declare():
    import allrgb_selected_strategy as candidate

    sources = candidate.hashes()
    prior = json.loads((RESULTS / 'allrgb_strategy_combined_declaration.json').read_text())
    if any(sources.get(name) != digest for name, digest in prior['source_sha256'].items()):
        raise RuntimeError('The inherited numerical source changed since the combined comparison.')
    checks = [
        json.loads(line) for line in (RESULTS / 'allrgb_strategy_selection_checks.jsonl').read_text().splitlines()
    ]
    if {row['mode'] for row in checks if row['returncode'] == 0 and row['source_sha256'] == sources} != {
        'test',
        'test-jit',
    }:
        raise RuntimeError('Check the current selection source in both modes before declaration.')
    combined = [json.loads(line) for line in (RESULTS / 'allrgb_strategy_combined.jsonl').read_text().splitlines()]
    if not any(row['event'] == 'queue_completed' for row in combined):
        raise RuntimeError('Finish the declared development interaction comparison first.')
    inputs_path = RESULTS / 'allrgb_strategy_validation_inputs_cases.json'
    initial = json.loads((RESULTS / 'allrgb_strategy_declaration.json').read_text())
    input_name = str(inputs_path.relative_to(candidate.study.previous.ROOT))
    if hashlib.sha256(inputs_path.read_bytes()).hexdigest() != initial['manifest_sha256'][input_name]:
        raise RuntimeError('The reserved inputs changed since their original declaration.')
    original = json.loads(inputs_path.read_text())
    validation = copy.deepcopy(original)
    rng = random.Random(2026092207)
    for case in validation:
        side, fallback = (128, 256) if case['q'] else (64, 128)
        case['repeats'] = 3 if case['order'] == dict(kind='legacy', o='~') else 2
        variants = ['incumbent', 'proposed']
        if case['a'] in (0, 1):
            variants += [f'template4_grid{2 * side}_box_o128', f'adaptive{fallback}_32']
            variants += [f'template4_grid{side}_o128' if case['a'] == 0 else f'phase4_grid{side}_box_guard']
        else:
            variants += ['grid128', 'spread_tie'] if case['q'] == 0 else ['grid256', 'adaptive256_32']
        rng.shuffle(variants)
        case['variants'] = variants
    rng.shuffle(validation)
    by_id = {case['id']: case for case in original}
    for case in validation:
        unchanged = {key: value for key, value in case.items() if key != 'variants'}
        unchanged['repeats'] = by_id[case['id']]['repeats']
        if unchanged != by_id[case['id']]:
            raise RuntimeError('Validation input fields changed while assigning comparisons.')
    development = json.loads((RESULTS / 'allrgb_strategy_development_cases.json').read_text())
    seed_case = next(case for case in development if case['a'] == 0 and case['q'] == 0 and case['family'] == 'shuffle')
    pilot = []
    for algorithm in (0, 1):
        for space in (0, 1):
            for aggregation in ('a',) if algorithm == 0 else ('a', 'mn', 'mx'):
                pilot.append(
                    seed_case
                    | dict(
                        id=f'selection_pilot_a{algorithm}_q{space}_{aggregation}',
                        a=algorithm,
                        q=space,
                        nra=aggregation,
                        variants=['incumbent', 'proposed', 'spread_tie' if algorithm == 0 else 'tight'],
                    )
                )
    for metric in (1, 2, 'inf'):
        for jitter in (0, 1e-9):
            pilot.append(
                seed_case
                | dict(
                    id=f'selection_pilot_a2_q0_cd{metric}_cj{jitter}',
                    a=2,
                    cd=metric,
                    cj=jitter,
                    variants=['incumbent', 'proposed', 'spread_tie'],
                )
            )
    pilot.append(
        seed_case | dict(id='selection_pilot_a2_q1', a=2, q=1, variants=['incumbent', 'proposed', 'adaptive256_32'])
    )
    pilot = [
        case | dict(cohort='selection_pilot', shape=[16, 32], repeats=1, cap=30, phase_fallback_side=8)
        for case in pilot
    ]
    root = candidate.study.previous.ROOT
    paths = []
    for name, cases in (('selection_pilot', pilot), ('validation', validation)):
        path = RESULTS / f'allrgb_strategy_{name}_cases.json'
        write_json(path, cases)
        paths.append(path)
    declaration = dict(
        timestamp=datetime.now(UTC).isoformat(),
        proposal='Allrgb cd2 classics with zero or tiny jitter use boxed Grid64 RGB / Grid128 Oklab, four query subcells per axis, a 128*N global-only offset allowance, and the existing point safeguards with Adaptive128 / Adaptive256 backup. Eligible RGB a2 uses the existing expanding lattice for cd1/cd2/cdinf and zero or tiny jitter. Other settings retain the incumbent.',
        rationale='Development supports coarse boxed templates and removing the premature local-offset trigger. The smaller global allowance retains a bound on abandoned offset work without an observed development regression requiring the larger allowance. Boxed classic queries throughout avoid an additional specialization for literal shuffle.',
        known_tradeoff='The Oklab a0 checkerboard development attack favors a finer grid by about 65%; ordinary Oklab hue and corners lose less than 9% with the coarse boxed choice. No order-specific exception is added.',
        validation='The 36 reserved inputs keep all input fields unchanged. Only candidate lists and repeat counts are assigned. This is the first measurement of these inputs. Reverse candidate order on alternate repeats; use three repeats for literal shuffle and two otherwise. A future policy change cannot be scored as prospective validation on this same set.',
        comparison_pool='Incumbent and proposed for every input. Classics also compare the finer boxed global-allowance grid and the standalone adaptive fallback. Algorithm 0 additionally compares the plain coarse grid; algorithm 1 additionally compares the local-offset guard with coarse templates. Algorithm 2 adds an ordinary grid and a tree/adaptive candidate.',
        limitations='Fixed measured candidate pools do not establish global optimality. Growth caps are censored. Grid retirement bounds only abandoned grid offset work; the adaptive fallback has no useful universal wall-time guarantee.',
        input_source_sha256={str(inputs_path.relative_to(root)): hashlib.sha256(inputs_path.read_bytes()).hexdigest()},
        input_rows_unchanged=True,
        source_sha256=sources,
        manifest_sha256={str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths},
        attempts=dict(
            pilot=sum(len(case['variants']) for case in pilot),
            validation=sum(len(case['variants']) * case['repeats'] for case in validation),
        ),
        resolved_choices={case['id']: candidate.select_index(case) for case in validation},
        shuffle_seed=2026092207,
    )
    write_json(RESULTS / 'allrgb_strategy_validation_declaration.json', declaration)
    with tarfile.open(RESULTS / 'allrgb_strategy_validation_declaration.tar.gz', 'x:gz') as archive:
        for name in sorted(sources):
            archive.add(root / name, arcname=name)
        for path in [inputs_path, *paths, Path(__file__)]:
            if str(path.relative_to(root)) not in sources:
                archive.add(path, arcname=str(path.relative_to(root)))
    print(json.dumps(dict(event='validation_declared', attempts=declaration['attempts'])), flush=True)


def run(deadline):
    import runtime_adversaries_validation as runner

    runner.DEADLINE = deadline
    state = RESULTS / 'palette_dispatch_runtime/allrgb_validation_state.json'
    for name in ('selection_pilot', 'validation'):
        if time.time() >= deadline:
            break
        state.write_text(json.dumps(dict(stage=name, timestamp=datetime.now(UTC).isoformat(), pid=os.getpid())) + '\n')
        runner.run_batch('allrgb_selected_strategy.py', f'allrgb_strategy_{name}', pilot=name == 'selection_pilot')
    state.write_text(json.dumps(dict(stage='stopped', timestamp=datetime.now(UTC).isoformat(), pid=os.getpid())) + '\n')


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
