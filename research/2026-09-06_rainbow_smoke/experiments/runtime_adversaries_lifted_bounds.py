"""Add a conservative squared-radius bound to the existing live AABB hierarchy.

The anchor is the prepared palette's box center. Nodes also retain the minimum squared distance to that anchor.
Combine it with the spatial box to lower-bound the expanded squared-distance formula. The ordinary point measure
and label ordering stay unchanged. The additional bound is disabled outside a checked float64 coordinate range.
"""

import inspect
import sys
from functools import cache
from pathlib import Path

import adaptive_color_indexes as indexes
import numpy as np
import runtime_adversaries_r6 as base
from numba import njit

study = base.study
STATS = ('queries', 'boxes', 'leaves', 'inserts', 'removes', 'rotations', 'resizes', 'peak_active')


@njit
def palette_anchor(colors):
    anchor = np.empty(3, np.float64)
    for d in range(3):
        low, high = np.inf, -np.inf
        for row in range(len(colors)):
            value = colors[row, d]
            if not (-2.0 <= value <= 2.0):
                return np.full(3, np.nan)
            low, high = min(low, value), max(high, value)
        anchor[d] = (low + high) * 0.5
    return anchor


@njit(inline='always')
def radius_squared(point, anchor):
    value = 0.0
    for d in range(3):
        if not (-2.0 <= point[d] <= 2.0 and -2.0 <= anchor[d] <= 2.0):
            return -1.0
        delta = point[d] - anchor[d]
        value += delta * delta
    return value


@njit(inline='always')
def lifted_box_distance(bounds, node, reference, anchor):
    ordinary = 0.0
    supported = bounds[node, 3, 0] >= 0.0
    for d in range(3):
        gap = max(bounds[node, d, 0] - reference[d], reference[d] - bounds[node, d, 1], 0.0)
        ordinary += gap * gap
        supported = supported and -2.0 <= reference[d] <= 2.0
    if not supported:
        return ordinary
    lifted = bounds[node, 3, 0]
    for d in range(3):
        delta = reference[d] - anchor[d]
        endpoint = bounds[node, d, 1] if delta >= 0.0 else bounds[node, d, 0]
        lifted += delta * delta - 2.0 * delta * (endpoint - anchor[d])
    # All participating coordinates and the anchor are in [-2, 2]. Intermediate magnitudes are below 256;
    # 1e-10 exceeds a conservative float64 rounding allowance for this formula and the original point measure.
    return max(ordinary, lifted - 1e-10)


@cache
def lifted_hierarchy_class(instrument=False):
    source = inspect.getsource(indexes.hierarchy_class)
    begin = source.index("    @njit(inline='always')")
    source = (
        source[:begin] + '    box_distance = lifted_box_distance\n\n' + source[source.index('    spec = [', begin) :]
    )
    replace = study.previous.common.previous.replace
    source = replace(
        source, "('points', nb.float64[:, :]),", "('points', nb.float64[:, :]),\n        ('anchor', nb.float64[:]),"
    )
    source = replace(
        source,
        '            self.points = np.empty((capacity, 3), np.float64)',
        '            self.points = np.empty((capacity, 3), np.float64)\n            self.anchor = palette_anchor(colors)',
    )
    assert source.count('(size, 3, 2)') == 2
    source = source.replace('(size, 3, 2)', '(size, 4, 2)')
    source = replace(
        source,
        '''            self.minimum_labels[node] = min(self.minimum_labels[left], self.minimum_labels[right])
            for d in range(3):''',
        '''            self.minimum_labels[node] = min(self.minimum_labels[left], self.minimum_labels[right])
            for d in range(4):''',
    )
    source = replace(
        source,
        '''                self.bounds[leaf, d, 0] = self.bounds[leaf, d, 1] = point[d]
            if self.root == -1:''',
        '''                self.bounds[leaf, d, 0] = self.bounds[leaf, d, 1] = point[d]
            self.bounds[leaf, 3, 0] = self.bounds[leaf, 3, 1] = radius_squared(point, self.anchor)
            if self.root == -1:''',
    )
    for child in ('left', 'right'):
        source = replace(
            source,
            f'box_distance(self.bounds, {child}, reference)',
            f'box_distance(self.bounds, {child}, reference, self.anchor)',
        )
    namespace = dict(
        vars(indexes),
        palette_anchor=palette_anchor,
        radius_squared=radius_squared,
        lifted_box_distance=lifted_box_distance,
    )
    factory = study.previous.common.previous.compile_source(source, namespace, 'lifted_live_hierarchy')[
        'hierarchy_class'
    ]
    return factory(2.0, instrument)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'lifted_hierarchy':
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('The lifted bound is currently Euclidean only.')
    original = study.previous.hierarchy_class
    study.previous.hierarchy_class = lambda metric, instrument: lifted_hierarchy_class(instrument)
    try:
        return base.base.base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, 'hierarchy', settings_json, instrument
        )
    finally:
        study.previous.hierarchy_class = original


def storage(index):
    result = base.base.base.guards.storage(index)
    if hasattr(index, 'anchor'):
        result['arrays']['anchor'] = index.anchor.nbytes
        result['array_bytes'] += index.anchor.nbytes
        result['lifted_anchor'] = index.anchor.tolist()
    return result


def hashes():
    path = Path(__file__)
    return base.hashes() | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}


if __name__ == '__main__':
    base.configure()
    if 'lifted_hierarchy' in sys.argv:
        study.previous.common.GRID_STATS = STATS
    study.previous.compiled_grow = compiled_grow
    study.previous.storage = storage
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
