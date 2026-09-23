"""Query-position templates for exact coarse-grid search, evaluated only on allrgb growth.

Partition each query cell into P^3 subcells. A template orders nearby cells by the minimum distance between the
query subcell and each candidate cell. Quantization affects only conservative bounds, never stored coordinates
or measured distances. Reuse linked membership, tie rules, migration, and the growth implementations.
"""

import inspect
import re
import textwrap
import time
from functools import cache, partial
from pathlib import Path
from types import SimpleNamespace

import allrgb_strategy as base
import grid_box_pruning as boxes
import grid_migration
import lattice_boundary_indexes as grids
import numpy as np

study = base.study
RADIUS = 16


@cache
def templates(phases):
    if phases not in (2, 4):
        raise ValueError('This comparison declares two or four query subcells per axis.')
    offsets = np.indices((2 * RADIUS + 1,) * 3).reshape(3, -1).T - RADIUS
    deltas = np.empty((phases**3, len(offsets), 3), dtype=np.int8)
    norms = np.empty((phases**3, len(offsets)), dtype=np.float64)
    for number, phase in enumerate(np.ndindex((phases,) * 3)):
        phase = np.asarray(phase)
        gap = np.maximum(0, np.maximum(offsets * phases - phase - 1, phase - (offsets + 1) * phases))
        lower = np.sum(gap * gap, axis=1)
        center = np.sum((phases * (offsets + 0.5) - (phase + 0.5)) ** 2, axis=1)
        order = np.lexsort((center, lower))
        deltas[number] = offsets[order]
        norms[number] = np.sqrt(lower[order]) / phases
    return deltas, norms


@cache
def phase_query(phases, metric, instrument=False, cell_boxes=False):
    if metric != 2:
        raise ValueError('This prototype measures Euclidean search.')
    original = (boxes.box_query if cell_boxes else boxes.ORIGINAL_QUERY)('grid', metric, instrument)
    function = getattr(original, 'py_func', original)
    source = textwrap.dedent(inspect.getsource(function))
    start = source.index('        r = g = b = 0\n')
    end_marker = '        if metric == 2.0:\n            error = np.sqrt(error)\n'
    end = source.index(end_marker, start) + len(end_marker)
    source = (
        source[:start]
        + '''        r = g = b = phase = 0
        for d in range(3):
            relative = (point[d] - index.origin[d]) / width
            coordinate = min(side - 1, max(0, int(np.floor(relative))))
            part = min(phases - 1, max(0, int(np.floor((relative - coordinate) * phases))))
            phase = phase * phases + part
            if d == 0:
                r = coordinate
            elif d == 1:
                g = coordinate
            else:
                b = coordinate
        delta = offset_tables[phase]
        norms = norm_tables[phase]
        error = 8e-12 * (
            1.0 + side * width
            + max(abs(point[0]), abs(point[1]), abs(point[2]))
            + max(abs(index.origin[0]), abs(index.origin[1]), abs(index.origin[2]))
        )
'''
        + source[end:]
    )
    # Breaking the sorted local list does not certify cells outside the enumerated cube.
    source = study.previous.common.previous.replace(
        source,
        '''                if lower_measure(norms[k], width, error) > best_distance:
                    certified = True''',
        '''                if lower_measure(norms[k], width, error) > best_distance:
                    certified = lower_measure(beyond, width, error) > best_distance''',
    )
    offsets, norms = templates(phases)
    namespace = dict(function.__globals__) | inspect.getclosurevars(function).nonlocals
    namespace.update(
        offset_tables=offsets,
        norm_tables=norms,
        phases=phases,
        shells=np.arange(offsets.shape[1], dtype=np.int32),
        # Every cell outside [-R,R]^3 is at least R cell widths from the query cell.
        beyond=float(RADIUS),
    )
    return study.previous.common.previous.compile_source(
        source, namespace, f'phase_query_{phases}_{cell_boxes}_{instrument}'
    )['query']


@cache
def counted_query(
    phases, point_budget, window_queries, grace_queries, offset_factor, fallback_divisor=16, cell_boxes=True
):
    query_boxes = SimpleNamespace(**vars(boxes))
    query_boxes.ORIGINAL_QUERY = lambda mode, metric, instrument: phase_query(phases, metric, instrument, False)
    query_boxes.box_query = lambda mode, metric, instrument: phase_query(phases, metric, instrument, True)
    migration = SimpleNamespace(**(vars(grid_migration) | dict(boxes=query_boxes)))
    factory = study.previous.common.previous.compile_source(
        inspect.getsource(base.previous.image_budget_query),
        dict(vars(base.previous), grid_migration=migration),
        f'phase_counted_factory_{phases}',
    )['image_budget_query']
    return factory(point_budget, window_queries, grace_queries, offset_factor, fallback_divisor, cell_boxes)


@cache
def grid_class(phases, side, *, cell_boxes=False, guarded=False, fallback=128, point_budget=512, instrument=False):
    compile_source = study.previous.common.previous.compile_source
    if guarded:
        factory = compile_source(
            inspect.getsource(grid_migration.migrating_grid_class),
            dict(vars(grid_migration), counted_query=partial(counted_query, phases)),
            f'phase_guard_factory_{phases}',
        )['migrating_grid_class']
        return factory(side, fallback, point_budget, fallback_divisor=16, cell_boxes=cell_boxes)
    query = phase_query(phases, 2.0, instrument, cell_boxes)
    factory = compile_source(
        inspect.getsource(grids.get_grid_class),
        dict(vars(grids), _make_query=lambda *_: query),
        f'phase_grid_factory_{phases}',
    )['get_grid_class']
    return factory('grid', 2.0, grid_side=side, instrument=instrument)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('phase'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    match = re.fullmatch(r'phase([24])_grid(\d+)(_box)?(_guard)?', variant)
    if match is None or algorithm not in (0, 1) or dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('Use phaseP_gridN[_box][_guard] for classic Euclidean growth.')
    case = base.previous.base.base.base.CURRENT['case']
    phases, side = map(int, match.groups()[:2])
    started = time.perf_counter()
    cls = grid_class(
        phases,
        side,
        cell_boxes=match[3] is not None,
        guarded=match[4] is not None,
        fallback=case.get('phase_fallback_side', 256 if case['q'] else 128),
        instrument=instrument,
    )
    common = study.previous.common
    common.previous.emit(
        dict(
            event='phase_factory_prepared',
            case_id=case['id'],
            variant=variant,
            seconds=time.perf_counter() - started,
            shared_template_bytes=sum(array.nbytes for array in templates(phases)),
        )
    )
    original = common.get_grid_class
    common.get_grid_class = lambda *args, **kwargs: cls
    try:
        return base.previous.base.base.base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}', settings_json, instrument and match[4] is None
        )
    finally:
        common.get_grid_class = original


def hashes():
    return base.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (
            Path(__file__),
            Path(__file__).with_name('run_allrgb_phase_grid.py'),
            Path(__file__).parents[1] / 'checks/test_allrgb_phase_grid.py',
        )
    }


if __name__ == '__main__':
    base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
