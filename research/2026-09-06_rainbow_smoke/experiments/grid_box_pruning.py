"""Reject occupied grid cells by their individual boxes before scanning their points.

Reuse the frozen grid's storage, updates and shell traversal. Points and queries must stay in the palette-fitted
cube, as they do in the measured growth loops. Conservative padding protects computed-distance ties and cell-edge
rounding. This is a separate candidate; it does not alter either frozen dispatcher or the ordinary grid.
"""

import inspect
from functools import cache
from pathlib import Path

import dispatch_refinement as study
import dispatch_refinement_policy_r2 as policy
import lattice_boundary_indexes as grids

ORIGINAL_QUERY = grids._make_query
ORIGINAL_GROW = study.previous.compiled_grow
ORIGINAL_HASHES = study.hashes


@cache
def box_query(mode, metric, instrument):
    if mode != 'grid':
        raise ValueError('Individual cell boxes apply to the general grid candidate.')
    source = inspect.getsource(ORIGINAL_QUERY)
    replace = study.previous.common.previous.replace
    source = replace(
        source,
        '            first_shell = -1',
        '''            q0 = point[0] - index.origin[0]
            q1 = point[1] - index.origin[1]
            q2 = point[2] - index.origin[2]
            padding = 1e-12 * (
                1.0 + side * width
                + max(abs(point[0]), abs(point[1]), abs(point[2]))
                + max(abs(index.origin[0]), abs(index.origin[1]), abs(index.origin[2]))
            )
            first_shell = -1''',
    )
    source = replace(
        source,
        '                bucket_count = 0',
        '''                if label != -1 and best != -1:
                    d0 = max(0.0, x * width - q0 - padding, q0 - (x + 1) * width - padding)
                    d1 = max(0.0, y * width - q1 - padding, q1 - (y + 1) * width - padding)
                    d2 = max(0.0, z * width - q2 - padding, q2 - (z + 1) * width - padding)
                    lower = d0 * d0 + d1 * d1 + d2 * d2 if metric == 2.0 else (
                        d0 + d1 + d2 if metric == 1.0 else max(d0, d1, d2)
                    )
                    if lower > best_distance:
                        continue
                bucket_count = 0''',
    )
    namespace = study.previous.common.previous.compile_source(source, dict(vars(grids)), 'grid_cell_boxes')
    return namespace['_make_query'](mode, metric, instrument)


@cache
def get_box_grid_class(mode, metric, **settings):
    if mode != 'grid':
        raise ValueError('Individual cell boxes apply to the general grid candidate.')
    original = grids._make_query
    grids._make_query = box_query
    try:
        # Bypass the ordinary factory's cache so both candidates can coexist in one process.
        return grids.get_grid_class.__wrapped__(mode, metric, **settings)
    finally:
        grids._make_query = original


@cache
def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.endswith('_box'):
        return ORIGINAL_GROW(algorithm, parameters, variant, settings_json, instrument)
    original = study.previous.common.get_grid_class
    study.previous.common.get_grid_class = get_box_grid_class
    try:
        return ORIGINAL_GROW.__wrapped__(algorithm, parameters, variant.removesuffix('_box'), settings_json, instrument)
    finally:
        study.previous.common.get_grid_class = original


def hashes():
    return ORIGINAL_HASHES() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (Path(__file__), Path(policy.__file__))
    }


if __name__ == '__main__':
    study.refined_selection = policy.select_index
    study.hashes = hashes
    study.previous.compiled_grow = compiled_grow
    study.main(worker_script=Path(__file__))
