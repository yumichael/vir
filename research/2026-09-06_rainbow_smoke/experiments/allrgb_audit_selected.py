"""Integrate the allrgb audit's parameter-only rule before independent validation."""

import inspect
import time
from pathlib import Path

import allrgb_audit as base
import allrgb_audit_preparation as preparation
import allrgb_metric_adaptive as metrics
import allrgb_pixel_l3_growth as pixel_l3


def select_index(case):
    if case['c'] != 'allrgb' or case['q'] not in (0, 1) or not 0 <= case['cj'] <= 1e-9:
        return 'selected'
    metric = float(case['cd'])
    if case['a'] in (0, 1):
        if metric == 2:
            return f'template4_grid{128 if case["q"] else 64}_box_o128'
        if metric in (1, float('inf')):
            if case['a'] == 1 and case['q'] == 1 and metric == float('inf') and case['nra'] in ('mn', 'mx', 'md', 'x'):
                return 'audit_guard128_tight'
            return f'audit_guard{128 if case["q"] else 64}_adaptive'
        return 'tight' if case['a'] == 0 else 'selected'
    if case['a'] == 2 and metric in (1, 2, float('inf')):
        if case['q'] == 0:
            return 'lattice_expand8'
        if metric == 2:
            return 'guard512_to256_p512_f64'
        return 'audit_spreadguard512'
    return 'selected'


def uses_integer_l3(case):
    return case['a'] == 2 and float(case['pd']) == 3 and max(case['shape']) <= 4096


def capture_factory():
    original = preparation.capture_factory()
    source = base.common.previous.replace(
        inspect.getsource(original),
        "    shape = [8, 8] if warm else case['shape']",
        "    shape = [16, 32] if warm else case['shape']",
    )
    return base.common.previous.compile_source(source, dict(original.__globals__), 'allrgb_selected_capture')['capture']


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    case = base.context.CURRENT['case']
    requested = variant
    canvas_tree = variant == 'audit_canvas_tree'
    integer_l3 = variant in ('audit_selected', 'audit_canvas_tree') and uses_integer_l3(case)
    if canvas_tree and (
        algorithm != 2 or (dict(parameters)['pixel_distance_metric'] not in (1, 2, float('inf')) and not integer_l3)
    ):
        raise ValueError('The canvas-only comparison requires a supported integer canvas metric.')
    if variant in ('audit_selected', 'audit_canvas_tree'):
        variant = select_index(case)
        base.common.previous.emit(
            dict(event='resolved_selection', case_id=case['id'], variant=requested, resolved_variant=variant)
        )
    started = time.perf_counter()
    original = base.previous.pixel_factory
    original_canvas = base.base.ORIGINAL_PIXEL_FACTORY
    if integer_l3:
        factory = pixel_l3.pixel_factory(0 if canvas_tree else 32)
        base.base.ORIGINAL_PIXEL_FACTORY = lambda requested, metric, instrument=False: factory
    elif canvas_tree:
        base.base.ORIGINAL_PIXEL_FACTORY = lambda requested, metric, instrument=False: original_canvas(
            'hybrid8', metric, instrument
        )
    base.previous.pixel_factory = base.base.pixel_factory
    try:
        return metrics.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    finally:
        base.previous.pixel_factory = original
        base.base.ORIGINAL_PIXEL_FACTORY = original_canvas
        base.common.previous.emit(
            dict(
                event='complete_factory_prepared',
                case_id=case['id'],
                variant=requested,
                resolved_variant=variant,
                seconds=time.perf_counter() - started,
            )
        )


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_allrgb_audit_selected.py']
    return (
        preparation.hashes()
        | metrics.hashes()
        | pixel_l3.hashes()
        | {str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes()) for path in paths}
    )


if __name__ == '__main__':
    base.configure()
    base.context.ORIGINAL_CAPTURE = capture_factory()
    base.previous.compiled_grow = compiled_grow
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
