"""Combine the existing lifted bound with distance to the node's radial interval.

The old hierarchy already maintains minimum and maximum squared radius. Reverse triangle inequality supplies
another lower bound when the query radius is outside that interval, without additional index storage. Keep the
old bound and its conservative float64 domain; selection itself is unchanged.
"""

import inspect
import sys
from functools import cache
from pathlib import Path

import numpy as np
import selection_tail_a0_rebuild as base
from numba import njit

lifted = base.base.lifted
ORIGINAL_DISTANCE = lifted.lifted_box_distance
ORIGINAL_FACTORY = lifted.lifted_hierarchy_class


@njit(inline='always')
def radial_interval_distance(bounds, node, reference, anchor):
    ordinary = ORIGINAL_DISTANCE(bounds, node, reference, anchor)
    low, high = bounds[node, 3, 0], bounds[node, 3, 1]
    query_radius = lifted.radius_squared(reference, anchor)
    if low < 0.0 or query_radius < 0.0:
        return ordinary
    if query_radius < low:
        radius = low
    elif query_radius > high:
        radius = high
    else:
        return ordinary
    radial = radius + query_radius - 2.0 * np.sqrt(radius * query_radius)
    # With coordinates and anchor in [-2, 2], squared radii are at most 48. The same 1e-10 allowance
    # covers radius accumulation, product/sqrt rounding, cancellation, and the original point measure.
    return max(ordinary, radial - 1e-10)


@cache
def radial_hierarchy_class(instrument=False):
    factory = base.base.common.previous.compile_source(
        inspect.getsource(ORIGINAL_FACTORY),
        dict(vars(lifted), lifted_box_distance=radial_interval_distance),
        'radial_interval_hierarchy_factory',
    )['lifted_hierarchy_class']
    return factory(instrument)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'radial_hierarchy':
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('The radial interval bound is Euclidean only.')
    previous = lifted.study.previous
    original = previous.hierarchy_class
    previous.hierarchy_class = lambda metric, instrument: radial_hierarchy_class(instrument)
    try:
        return base.base.context.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, 'hierarchy', settings_json, instrument
        )
    finally:
        previous.hierarchy_class = original


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_selection_tail_radial.py']
    return base.hashes() | {
        str(path.relative_to(base.base.previous.ROOT)): base.base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.base.configure()
    if any(name in sys.argv for name in ('radial_hierarchy', 'lifted_hierarchy')):
        base.base.common.GRID_STATS = lifted.STATS
    base.base.previous.compiled_grow = compiled_grow
    base.base.study.hashes = hashes
    base.base.study.main(worker_script=Path(__file__))
