"""Late-hole allrgb attacks and exact expanding-lattice comparisons through the frozen growth runner."""

import argparse
import copy
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import runtime_adversaries as base
from expanding_rgb_lattice import STAT_NAMES, lattice_class
from run_runtime_adversaries import DEADLINE, DEFAULTS, PROJECT, RESULTS, write_json

study = base.study
STATE = {}


def hole_order(colors, spec, seed):
    """Paint outside disjoint balls, then their centers, then their remaining contents."""
    side = round(len(colors) ** (1 / 3))
    step = 256 // side
    cells = np.rint(colors * (255 / step)).astype(np.int32)
    radius = max(1, round(spec.get('radius', 16) * side / 256))
    period = max(2 * radius + 1, round(spec.get('period', 33) * side / 256))
    offset = radius
    last = (side - 1 - offset) // period
    center = np.clip(np.rint((cells - offset) / period), 0, last).astype(np.int32) * period + offset
    delta = np.abs(cells - center)
    metric = spec.get('metric', 2)
    distances = (
        np.sum(delta * delta, axis=1)
        if metric == 2
        else (np.sum(delta, axis=1) if metric == 1 else np.max(delta, axis=1))
    )
    limit = radius * radius if metric == 2 else radius
    outside = np.flatnonzero(distances > limit)
    centers = np.flatnonzero(distances == 0)
    inside = np.flatnonzero((distances > 0) & (distances <= limit))
    rng = np.random.default_rng(seed + 4789)
    for part in (outside, centers, inside):
        rng.shuffle(part)
    return np.concatenate((outside, centers, inside)), dict(
        outside=len(outside),
        centers=len(centers),
        inside=len(inside),
        radius=radius,
        period=period,
    )


def capture(case, *, warm=False):
    captured = base.capture(case, warm=warm)
    if not warm and 'lattice_holes' in case:
        if case['c'] != 'allrgb' or case['q'] != 0:
            raise ValueError('This attack targets the RGB lattice directly.')
        started = time.perf_counter()
        order, details = hole_order(captured['inputs']['colors'], case['lattice_holes'], case['x'])
        captured['inputs']['colors'] = np.ascontiguousarray(captured['inputs']['colors'][order])
        captured['ordered_rgb'] = captured['ordered_rgb'][order]
        captured['prep_seconds'] += time.perf_counter() - started
        study.previous.common.previous.emit(dict(event='lattice_attack_prepared', case_id=case['id'], **details))
    return captured


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    match = re.fullmatch(r'lattice_(expand(\d+)|scan)(_counted)?', variant)
    if match is None:
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if algorithm != 2:
        raise ValueError('This lattice comparison uses append-only algorithm 2.')
    divisor = int(match[2]) if match[2] else 8
    counted = match[3] is not None
    settings = study.previous.common.settings_for(base.CURRENT['case'], 'lattice')

    def factory(count_type, coordinate_type, label_type, *, distance_metric):
        return lattice_class(
            count_type,
            coordinate_type,
            label_type,
            distance_metric=distance_metric,
            scan_divisor=divisor,
            instrument=counted,
            expand=match[1] != 'scan',
        )

    original = study.previous.common.get_rgb_lattice_jitclass
    study.previous.common.get_rgb_lattice_jitclass = factory
    try:
        return base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm,
            parameters,
            'lattice',
            json.dumps(settings, sort_keys=True),
            False,
        )
    finally:
        study.previous.common.get_rgb_lattice_jitclass = original


def hashes():
    return base.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (Path(__file__), Path(__file__).with_name('expanding_rgb_lattice.py'))
    }


def configure():
    base.configure()
    study.previous.gallery_inputs.capture = capture
    study.previous.compiled_grow = compiled_grow
    study.previous.common.GRID_STATS = STAT_NAMES
    study.hashes = hashes


def declare():
    cases = []
    for radius, period in ((16, 33), (24, 49), (32, 65)):
        case = copy.deepcopy(DEFAULTS)
        case.update(
            id=f'lattice_holes_r{radius}_p{period}',
            a=2,
            q=0,
            x=557,
            prepared_fixture={},
            order=dict(kind='legacy', o=''),
            lattice_holes=dict(radius=radius, period=period),
            cap=300,
            variants=['lattice', 'lattice_expand8'],
        )
        if radius == 16:
            case['variants'] += ['lattice_expand1', 'lattice_expand64']
        cases.append(case)
    for name, order in (('shuffle', '~'), ('hue', 'ok_h~'), ('chroma', 'ok_c~')):
        case = copy.deepcopy(DEFAULTS)
        case.update(
            id='lattice_control_' + name,
            a=2,
            q=0,
            x=557,
            order=dict(kind='legacy', o=order),
            variants=['lattice', 'lattice_expand8'],
            repeats=2,
        )
        cases.append(case)
    pilot = [
        copy.deepcopy(cases[0])
        | dict(id='lattice_holes_pilot', shape=[128, 256], cap=30, variants=['lattice', 'lattice_expand8']),
    ]
    profiles = [
        copy.deepcopy(case)
        | dict(
            id='profile_' + case['id'],
            instrument=True,
            repeats=1,
            variants=['lattice_scan_counted', 'lattice_expand8_counted'],
        )
        for case in (cases[0], cases[3])
    ]
    for batch, values in (('pilot', pilot), ('comparisons', cases), ('profiles', profiles)):
        write_json(RESULTS / f'lattice_runtime_{batch}_cases.json', values)


def run_batch(batch, *, pilot=False):
    manifest = RESULTS / f'lattice_runtime_{batch}_cases.json'
    output = RESULTS / f'lattice_runtime_{batch}.jsonl'
    command = [
        sys.executable,
        str(Path(__file__)),
        str(manifest),
        '--output',
        str(output),
        '--deadline',
        str(DEADLINE),
        '--memory-gib',
        '16',
    ]
    subprocess.run(command, check=True, env=os.environ | dict(NUMBA_BOUNDSCHECK='1' if pilot else '0'))
    if pilot:
        rows = [json.loads(line) for line in output.read_text().splitlines()]
        expected = sum(len(case['variants']) for case in json.loads(manifest.read_text()))
        finished = [row for row in rows if row['event'] == 'attempt_finished']
        if len(finished) != expected or any(row['status'] != 'completed' for row in finished):
            raise RuntimeError('The lattice pilot must complete and match before full-size measurement.')


def pipeline():
    print(json.dumps(dict(event='lattice_pipeline_waiting_for_numerical_lock')), flush=True)
    with (RESULTS / 'palette_dispatch_runtime/run.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if time.time() >= DEADLINE:
            return
        for task, flags in (('test', []), ('test-jit', ['--jit'])):
            command = ['uv', 'run', 'poe', task, str(PROJECT / 'checks/test_expanding_rgb_lattice.py'), '-q', *flags]
            subprocess.run(command, check=True, env=os.environ | dict(NUMBA_BOUNDSCHECK='1'), timeout=300)
    run_batch('pilot', pilot=True)
    run_batch('comparisons')
    run_batch('profiles')


if __name__ == '__main__':
    if '--pipeline' in sys.argv or '--declare' in sys.argv:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('--pipeline', action='store_true')
        parser.add_argument('--declare', action='store_true')
        args = parser.parse_args()
        if args.declare:
            declare()
        if args.pipeline:
            pipeline()
    else:
        configure()
        study.main(worker_script=Path(__file__))
