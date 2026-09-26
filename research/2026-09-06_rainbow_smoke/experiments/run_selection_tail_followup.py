"""Declare and run serial tail comparisons, retaining contemporaneous host-load observations."""

import argparse
import copy
import hashlib
import importlib
import json
import os
import random
import tarfile
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import psutil
from run_runtime_adversaries import DEFAULTS, RESULTS, write_json
from summarize_selection_tail_followup import manifest_matches_snapshot

PREFIX = 'selection_tail_followup'
NUMERICAL_CUTOFF = datetime(2026, 9, 25, 16, 10, tzinfo=ZoneInfo('America/Los_Angeles')).timestamp()
REPORT_DEADLINE = datetime(2026, 9, 25, 16, 40, tzinfo=ZoneInfo('America/Los_Angeles')).timestamp()


def load_cases(name):
    return json.loads((RESULTS / f'{name}_cases.json').read_text())


def make_case(name, **options):
    return copy.deepcopy(DEFAULTS) | dict(id=f'{PREFIX}_{name}', x=5701, cap=600, repeats=2) | options


def initial_cases():
    known = [
        case
        for case in load_cases('palette_dispatch_priority')
        if case['id']
        in {
            'known_tail_a1_mn_q0_toward_white',
            'known_tail_a1_mn_q1_away_blue',
            'known_tail_a1_mx_q0_toward_black',
        }
    ]
    controls = []
    for algorithm, space, representative, order in (
        (0, 0, 'a', '~'),
        (0, 1, 'a', 'ok_h~'),
        (1, 0, 'a', 'ok_h~'),
        (1, 1, 'mn', '~'),
        (2, 0, 'a', 'ok_h~'),
        (2, 1, 'a', '~'),
    ):
        other = (
            f'template4_grid{256 if space else 128}_box_o128'
            if algorithm < 2
            else ('lattice' if space == 0 else 'grid512_box')
        )
        controls.append(
            make_case(
                f'control_a{algorithm}_{representative}_q{space}',
                a=algorithm,
                q=space,
                nra=representative,
                order=dict(kind='legacy', o=order),
                variants=['selected', other],
                cap=240,
            )
        )
    tails, eight = [], []
    for case in known:
        space = case['q']
        variants = [
            'selected',
            f'template4_grid{256 if space else 128}_box_o128',
            f'adaptive{256 if space else 128}_32',
            f'octree{256 if space else 128}',
        ]
        row = copy.deepcopy(case) | dict(
            id=f'{PREFIX}_{case["id"]}',
            origin_case_id=case['id'],
            index_int=32,
            variants=variants,
            repeats=2,
            cap=900,
        )
        tails.append(row)
        eight.append(row | dict(id=row['id'] + '_eight', g='e', variants=variants[:-1], repeats=2))
    # Place contemporaneous easy controls between the older difficult inputs.
    reference = [item for pair in zip(controls[:3], tails, strict=True) for item in pair] + controls[3:]
    validation = {case['id']: case for case in load_cases('runtime_adversaries_validation_inputs')}
    clumps = []
    for algorithm, space, representative in ((0, 0, 'a'), (0, 1, 'a'), (1, 1, 'mx'), (2, 1, 'a')):
        origin = validation[f'validation_clump_decoy43_a{algorithm}_{representative}_q{space}']
        variants = (
            ['selected', 'random_equal_direct', 'tight']
            if algorithm < 2
            else ['selected', 'spread_tie', 'adaptive256_32']
        )
        if algorithm == 0:
            variants.append('image_budget_random_equal')
        clumps.append(
            copy.deepcopy(origin)
            | dict(
                id=f'{PREFIX}_{origin["id"]}',
                origin_case_id=origin['id'],
                variants=variants,
                repeats=2,
                cap=360,
            )
        )
    shells = []
    for origin in load_cases('runtime_adversaries_lifted_validation')[:3]:
        shells.append(
            copy.deepcopy(origin)
            | dict(
                id=f'{PREFIX}_{origin["id"]}',
                origin_case_id=origin['id'],
                variants=['selected', 'random_equal_direct', 'lifted_hierarchy'],
                cap=900,
                repeats=1,
            )
        )
    return dict(reference=reference, clumps=clumps, shells=shells, eight=eight)


def reserved_inputs():
    """Hold back new recipe parameters and families before inspecting this round's measurements."""
    from run_allrgb_strategy import hue

    rows = []
    for number, order in enumerate(
        (
            dict(kind='reference', point=[0.17, 0.83, 0.29], direction='toward'),
            dict(kind='reference', point=[1, 0, 1], direction='away'),
            hue(89, blocks=True, shuffled=True, phase=0.317),
            dict(kind='radial_modulo', point=[0.29, 0.61, 0.43], period=0.037),
        )
    ):
        for algorithm, representative in ((0, 'a'), (1, 'mn'), (1, 'mx'), (2, 'a')):
            rows.append(
                make_case(
                    f'reserved_order{number}_a{algorithm}_{representative}',
                    a=algorithm,
                    nra=representative,
                    q=(number + algorithm) % 2,
                    order=order,
                    x=7907,
                    variants=[],
                    cohort='reserved',
                )
            )
    geometries = [
        dict(geometry=dict(kind='torus', major=0.28, minor=0.014), order=dict(kind='shell_zipper', block=8191)),
        dict(
            geometry=dict(kind='sheets', count=13, crossed=True),
            order=dict(kind='projection', direction=[5, -11, 3], period=0.019),
        ),
        dict(
            phases=[
                dict(weight=0.19, geometry=dict(kind='uniform')),
                dict(weight=0.81, geometry=dict(kind='quantized', levels=7)),
            ],
            decoy=dict(kind='uniform'),
            decoy_prefixes=True,
        ),
        dict(
            geometry=dict(kind='clump', center=[0.37, 0.53, 0.61], width=3e-8),
            decoy=dict(kind='quantized', levels=53),
            decoy_prefixes=True,
        ),
    ]
    for number, fixture in enumerate(geometries):
        for algorithm, representative in ((0, 'a'), (1, 'a'), (1, 'mn'), (1, 'mx'), (2, 'a')):
            rows.append(
                make_case(
                    f'reserved_palette{number}_a{algorithm}_{representative}',
                    a=algorithm,
                    nra=representative,
                    q=(number + algorithm) % 2,
                    c='custom',
                    cj=0,
                    palette=dict(kind='uniform'),
                    prepared_fixture=fixture,
                    order=dict(kind='legacy', o=''),
                    x=7907,
                    variants=[],
                    cohort='reserved',
                )
            )
    random.Random(202609251).shuffle(rows)
    return rows


def declare():
    import selection_tail_followup as worker

    stages = initial_cases()
    paths = []
    for name, rows in stages.items():
        for row in rows:
            row['cohort'] = name
        pilot = [
            row | dict(id=row['id'] + '_pilot', shape=[16, 32], cap=30, repeats=1, phase_fallback_side=8)
            for row in rows
        ]
        for suffix, cases in ((name + '_pilot', pilot), (name, rows)):
            path = RESULTS / f'{PREFIX}_{suffix}_cases.json'
            if path.exists():
                raise FileExistsError(path)
            write_json(path, cases)
            paths.append(path)
    reserved = RESULTS / f'{PREFIX}_reserved_inputs_cases.json'
    write_json(reserved, reserved_inputs())
    paths.append(reserved)
    sources = worker.hashes()
    declaration = dict(
        timestamp=datetime.now(UTC).isoformat(),
        numerical_cutoff=NUMERICAL_CUTOFF,
        report_deadline=REPORT_DEADLINE,
        purpose='Close old allrgb min/max tails, compare existing general-palette fallbacks, then validate independently.',
        selection='Final allrgb rule; image-wide classic grid allowance; unconditional spread tie protection; protected spread fallback for selected compacting grids. No new feature thresholds.',
        execution='Serial isolated workers, one library thread, 16 GiB RSS guard, reverse candidate order on alternate repeats. Do not run tests alongside timing.',
        environment_caveat='User is concurrently syncing Google Drive and Backblaze. Record host CPU, load, memory, swap, and disk counters; retain per-process growth CPU versus wall time. Infer speedups from contemporary paired repeats rather than historical seconds.',
        validation='Reserved input recipes are frozen now, without candidate choices. Freeze a candidate policy before measuring them. Inputs used to change a policy become development evidence.',
        exclusions=['larger jitter', 'float32', 'production edits', 'Git state changes'],
        source_sha256=sources,
        manifest_sha256={
            str(path.relative_to(worker.previous.ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
        attempts={name: sum(len(row['variants']) * row['repeats'] for row in rows) for name, rows in stages.items()},
    )
    path = RESULTS / f'{PREFIX}_declaration.json'
    write_json(path, declaration)
    with tarfile.open(RESULTS / f'{PREFIX}_declaration.tar.gz', 'x:gz') as archive:
        for name in sorted(sources):
            archive.add(worker.previous.ROOT / name, arcname=name)
        for file in [*paths, path, Path(__file__)]:
            archive.add(file, arcname=str(file.relative_to(worker.previous.ROOT)))
    print(json.dumps(dict(event='declared', attempts=declaration['attempts'], reserved_inputs=36)), flush=True)


def observe_load(stop, output, controller_pid=None):
    with output.open('a') as stream:
        while not stop.is_set() and time.time() < NUMERICAL_CUTOFF:
            if controller_pid is not None and not psutil.pid_exists(controller_pid):
                return
            row = dict(timestamp=datetime.now(UTC).isoformat(), load=os.getloadavg())
            for name, getter in (
                ('cpu', psutil.cpu_times),
                ('memory', psutil.virtual_memory),
                ('swap', psutil.swap_memory),
                ('disk', psutil.disk_io_counters),
            ):
                try:
                    value = getter()
                    row[name] = None if value is None else value._asdict()
                except OSError as error:
                    row[name] = None
                    row[name + '_unavailable'] = repr(error)
            stream.write(json.dumps(row) + '\n')
            stream.flush()
            stop.wait(10)


def run(stages, worker_name='selection_tail_followup'):
    import runtime_adversaries_validation as runner

    worker = importlib.import_module(worker_name)
    root = Path(__file__).resolve().parents[3]

    declarations = set()
    for stage in stages:
        path = RESULTS / f'{PREFIX}_{stage}_declaration.json'
        declarations.add(path if path.exists() else RESULTS / f'{PREFIX}_declaration.json')
    for path in sorted(declarations):
        saved = json.loads(path.read_text())
        if worker.hashes() != saved['source_sha256']:
            raise RuntimeError('Declared numerical sources changed; retain this declaration and use a new one.')
        for name, digest in saved['manifest_sha256'].items():
            if not manifest_matches_snapshot(root / name, digest, path.with_suffix('.tar.gz')):
                raise RuntimeError(f'Declared input changed: {name}')
    runner.DEADLINE = NUMERICAL_CUTOFF
    stop = threading.Event()
    observer = threading.Thread(target=observe_load, args=(stop, RESULTS / f'{PREFIX}_host_load.jsonl'), daemon=True)
    observer.start()
    state = RESULTS / f'palette_dispatch_runtime/{PREFIX}_state.json'
    try:
        for stage in stages:
            for name, pilot in ((stage + '_pilot', True), (stage, False)):
                if time.time() >= NUMERICAL_CUTOFF:
                    return
                state.write_text(
                    json.dumps(dict(stage=name, timestamp=datetime.now(UTC).isoformat(), pid=os.getpid())) + '\n'
                )
                runner.run_batch(f'{worker_name}.py', f'{PREFIX}_{name}', pilot=pilot)
    finally:
        stop.set()
        observer.join(timeout=2)
        state.write_text(
            json.dumps(dict(stage='stopped', timestamp=datetime.now(UTC).isoformat(), pid=os.getpid())) + '\n'
        )


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declare', action='store_true')
    parser.add_argument(
        '--run',
        nargs='+',
        choices=[
            'reference',
            'clumps',
            'shells',
            'eight',
            'carryover',
            'carryover_supported',
            'carryover_lp',
            'repeatability',
            'a0_attacks',
            'rgb_palettes',
            'rgb_guard',
            'radial',
            'radial_profile',
            'depth_guard',
            'minmax_guard',
            'minmax_rgb',
            'seeded_adaptive',
            'seeded_profile',
            'ordered_kd',
            'reserved_validation',
            'metric_confirmation',
            'ordered_rgb',
            'reserved_confirmation',
            'metric_tail',
            'ordered_shell',
        ],
    )
    parser.add_argument(
        '--worker',
        default='selection_tail_followup',
        choices=[
            'selection_tail_followup',
            'selection_tail_a0_rebuild',
            'selection_tail_radial',
            'selection_tail_depth_guard',
            'selection_tail_minmax_guard',
            'selection_tail_seeded_adaptive',
            'selection_tail_ordered_kd',
            'selection_tail_carryover',
        ],
    )
    parser.add_argument(
        '--monitor', type=int, help='Observe an existing controller until it exits or reaches the cutoff.'
    )
    args = parser.parse_args()
    for variable in (
        'OMP_NUM_THREADS',
        'OPENBLAS_NUM_THREADS',
        'MKL_NUM_THREADS',
        'VECLIB_MAXIMUM_THREADS',
        'NUMBA_NUM_THREADS',
    ):
        os.environ[variable] = '1'
    if args.declare:
        declare()
    if args.run:
        run(args.run, args.worker)
    if args.monitor is not None:
        observe_load(threading.Event(), RESULTS / f'{PREFIX}_host_load.jsonl', args.monitor)
