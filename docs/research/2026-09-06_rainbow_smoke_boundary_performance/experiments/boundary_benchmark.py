"""Shared harness for Rainbow Smoke algorithms 0 and 1.

Capture actual Vir inputs and restore the growth generator before every run.
The source transformations affect temporary modules, not production files.
"""

import contextlib
import copy
import hashlib
import importlib
import io
import sys
import time
from pathlib import Path

import numpy as np

STUDY = Path(__file__).resolve().parents[1]
ROOT = STUDY.parents[2]
SAND_EXPERIMENTS = STUDY.parent / '2026-09-06_sand_circles_performance/experiments'
sys.path.insert(0, str(SAND_EXPERIMENTS))
sand = importlib.import_module('benchmark')
play = sand.play
ALGORITHMS = (
    'grow_by_best_neighbor_from_ordered_colors',
    'grow_by_best_neighborhood_representative_from_ordered_colors',
)
ORDERS = sand.ORDERS


def capture_inputs(
    shape,
    algorithm,
    order,
    *,
    q=0,
    cd=2.0,
    jitter=1e-9,
    connectivity='f',
    start='center',
    seed=0,
    fcp=np.inf,
    nra='arithmetic_mean',
):
    sand.verify_source()
    shape = tuple(shape)
    captured = {}

    def capture(**kwargs):
        captured['inputs'] = kwargs
        raise sand.InputsCaptured

    def capture_factory(**kwargs):
        captured['factory'] = kwargs
        return capture

    original = play.rainbow_smoke_internal_factory
    play.rainbow_smoke_internal_factory = capture_factory
    extra = dict(fcp=float(fcp)) if algorithm == 0 else dict(nra=nra)
    if start == 'center':
        extra['ss'] = [(shape[0] // 2, shape[1] // 2)]
    elif start.isdigit():
        extra['sn'] = int(start)
    else:
        extra['s'] = start
    started = time.perf_counter()
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            play.rainbow_smoke(
                z=shape,
                a=algorithm,
                o=order,
                q=q,
                cd=cd,
                cj=jitter,
                g=connectivity,
                x=seed,
                int=np.int64,
                float=np.float64,
                **extra,
            )
    except sand.InputsCaptured:
        pass
    finally:
        play.rainbow_smoke_internal_factory = original
    captured['prep_seconds'] = time.perf_counter() - started
    captured['rng_state'] = copy.deepcopy(captured['inputs']['rng'].bit_generator.state)
    return captured


def make_grow(algorithm, factory_parameters, index_factory, transform=None):
    sand.verify_source()
    source = sand.GROW_PATH.read_text()
    begin = source.index(f"        case '{ALGORITHMS[algorithm]}':")
    end = source.index('\n        case ', begin + 1)
    part = source[begin:end]
    name = 'boundary' if algorithm == 0 else 'frontier'
    part = part.replace('                return paint', f'                return paint, {name}')
    if transform is not None:
        part = transform(part)
    source = source[:begin] + part + source[end:]
    module = sand.module_from_source(f'boundary_a{algorithm}', source)
    module.get_nearest_neighbor_index_jitclass = index_factory
    return module.rainbow_smoke_internal_factory(**factory_parameters)


def run_grow(grow, case, baseline=None, baseline_rng=None):
    inputs = case['inputs']
    inputs['paint'][:] = -1
    inputs['rng'].bit_generator.state = copy.deepcopy(case['rng_state'])
    started = time.perf_counter()
    paint, index = grow(**inputs)
    elapsed = time.perf_counter() - started
    final_rng = copy.deepcopy(inputs['rng'].bit_generator.state)
    checks = sand.paint_checks(paint, baseline)
    checks['same_rng'] = baseline_rng is None or final_rng == baseline_rng
    sand.require_matching_paint(checks)
    return paint, index, final_rng, elapsed, checks


def source_hashes(paths):
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}
