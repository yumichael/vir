"""Explicit hue-band and RGB-reference order probes, independent of the future Iris DSL."""

import contextlib
import copy
import importlib
import io
import sys
import time
from pathlib import Path

import numpy as np
from numba import njit

from vir.core.color import ColorArray, ColorRepresentation

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parents[1]
sys.path.insert(0, str(PROJECT / 'classic/experiments'))
previous = importlib.import_module('compare_boundary_lattice')
PLAY = previous.PLAY
ColorDomain = importlib.import_module('implementations.iris').ColorDomain


@njit
def interleave(flat, offsets, order):
    output = np.empty(len(flat), dtype=np.int64)
    used = np.zeros(len(offsets) - 1, dtype=np.int64)
    position = 0
    while position < len(flat):
        for group in order:
            if offsets[group] + used[group] < offsets[group + 1]:
                output[position] = flat[offsets[group] + used[group]]
                used[group] += 1
                position += 1
    return output


@njit
def interleave_rankings(rankings, order):
    output = np.empty(rankings.shape[1], dtype=np.int64)
    used = np.zeros(len(output), dtype=np.bool_)
    cursors = np.zeros(len(rankings), dtype=np.int64)
    position = 0
    while position < len(output):
        for group in order:
            while cursors[group] < len(output) and used[rankings[group, cursors[group]]]:
                cursors[group] += 1
            if cursors[group] < len(output):
                label = rankings[group, cursors[group]]
                used[label] = True
                output[position] = label
                position += 1
    return output


def schedule(groups, order, round_robin):
    if not round_robin:
        return np.concatenate([groups[group] for group in order])
    offsets = np.concatenate(([0], np.cumsum([len(group) for group in groups])))
    return interleave(np.concatenate(groups), offsets, order)


def transform_order(indices, translations, spec, seed):
    kind = spec['kind']
    if kind == 'legacy':
        return indices
    within_rng = np.random.default_rng(91731 + seed)
    band_rng = np.random.default_rng(21937 + seed)
    if kind in ('hue_bands', 'hue_stride'):
        rep = ColorRepresentation.OKLCH if spec['space'] == 'oklab' else ColorRepresentation.SRGB_HSV
        column = 2 if spec['space'] == 'oklab' else 0
        hue = translations.get(rep).values[:, column]
        hue = (hue + spec.get('phase', 0.0)) % 1.0
        ordered = indices[np.argsort(hue[indices], kind='stable')]
        bands = spec['bands']
        if kind == 'hue_stride':
            if spec['direction'] == 'descending':
                ordered = ordered[::-1]
            return np.concatenate([ordered[offset::bands] for offset in range(bands)])
        if spec['partition'] == 'population':
            groups = [group.copy() for group in np.array_split(ordered, bands)]
        else:
            assignment = np.minimum(bands - 1, (hue * bands).astype(np.int64))
            groups = [ordered[assignment[ordered] == band].copy() for band in range(bands)]
        order = np.arange(bands)
        if spec['direction'] == 'descending':
            groups = [group[::-1].copy() for group in groups]
            order = order[::-1].copy()
        if spec['shuffle_within']:
            for group in groups:
                within_rng.shuffle(group)
        if spec['shuffle_bands']:
            band_rng.shuffle(order)
        return schedule(groups, order, spec['schedule'] == 'interleave')
    rgb = translations.get(ColorRepresentation.SRGB).values
    if kind == 'reference':
        distance = np.sum((rgb - spec['point']) ** 2, axis=1)
        sign = 1 if spec['direction'] == 'away' else -1
        return indices[np.argsort(sign * distance[indices], kind='stable')]
    if kind == 'corners':
        corners = np.array([[(i >> 2) & 1, (i >> 1) & 1, i & 1] for i in range(8)], dtype=float)
        distances = np.sum((corners[:, None, :] - rgb[None, :, :]) ** 2, axis=2)
        sign = 1 if spec['direction'] == 'away' else -1
        order = np.arange(8)
        if spec['corner_order'] == 'gray':
            order = np.array([0, 1, 3, 2, 6, 7, 5, 4])
        elif spec['corner_order'] == 'opposites':
            order = np.array([0, 7, 1, 6, 2, 5, 3, 4])
        elif spec['corner_order'] == 'shuffle':
            band_rng.shuffle(order)
        if spec['assignment'] == 'rankings':
            rankings = np.array(
                [indices[np.argsort(sign * distance[indices], kind='stable')] for distance in distances]
            )
            return interleave_rankings(rankings, order)
        assignment = np.argmin(distances, axis=0)
        groups = []
        for corner in range(8):
            group = indices[assignment[indices] == corner]
            groups.append(group[np.argsort(sign * distances[corner, group], kind='stable')])
        return schedule(groups, order, spec['schedule'] == 'interleave')
    raise ValueError(f'Unknown research order: {kind}')


def base_order(spec):
    if spec['kind'] == 'legacy':
        return spec['o']
    if spec['kind'] in ('hue_bands', 'hue_stride'):
        return 'ok_h~' if spec['space'] == 'oklab' else '_h~'
    return '~'


def capture(case, *, warm=False):
    shape = [8, 8] if warm else case['shape']
    spec = dict(kind='legacy', o='~') if warm else case['order']
    saved = {}

    def grow(**kwargs):
        saved['inputs'] = kwargs
        raise previous.InputsCaptured

    def factory(**kwargs):
        saved['factory'] = kwargs
        return grow

    original_factory, original_reorder, original_generator = (
        PLAY.rainbow_smoke_internal_factory,
        PLAY.get_color_reorder,
        PLAY.compile_generator,
    )

    def reorder(*args, **kwargs):
        indices = original_reorder(*args, **kwargs)
        result = transform_order(indices, kwargs['color_translations'], spec, case['x'])
        if not np.array_equal(np.sort(result), np.arange(len(result))):
            raise AssertionError('Every order must use every input color exactly once.')
        return result

    class ResearchGenerator:
        def generate(self, length, *, rng_key):
            rng = np.random.default_rng(64189 + rng_key)
            values = rng.random((length, 3))
            kind = case['c'].removeprefix('research:')
            if kind == 'thin':
                values[:, 2] = 0.5
            elif kind == 'clusters':
                values = values * 0.01 + rng.integers(0, 2, (length, 3)) * 0.85
            elif kind == 'constant':
                values[:] = 0.5
            elif kind != 'uniform':
                raise ValueError('Unknown research palette.')
            return ColorDomain.to_vector_array(ColorArray(values, ColorRepresentation.SRGB))

    extra = {}
    if case['a'] == 0:
        extra['fcp'] = float(case['fcp'])
    elif case['a'] == 1:
        extra['nra'] = case['nra']
    else:
        extra['pd'] = float(case['pd'])
    PLAY.rainbow_smoke_internal_factory = factory
    PLAY.get_color_reorder = reorder
    if case['c'].startswith('research:') and not warm:
        PLAY.compile_generator = lambda *args, **kwargs: ResearchGenerator()
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            PLAY.rainbow_smoke(
                z=tuple(shape),
                a=case['a'],
                c='allrgb' if warm else case['c'],
                o=base_order(spec),
                q=case['q'],
                cd=2.0,
                cj=case['cj'],
                g=case['g'],
                x=case['x'],
                sn=25,
                int=np.int64,
                float=np.float64,
                **extra,
            )
    except previous.InputsCaptured:
        pass
    finally:
        PLAY.rainbow_smoke_internal_factory, PLAY.get_color_reorder, PLAY.compile_generator = (
            original_factory,
            original_reorder,
            original_generator,
        )
    saved['prep_seconds'] = time.perf_counter() - started
    saved['rng_state'] = copy.deepcopy(saved['inputs']['rng'].bit_generator.state)
    if len(saved['inputs']['starts']) != 25 or len(np.unique(saved['inputs']['starts'])) != 25:
        raise AssertionError('Expected 25 distinct random starting pixels.')
    return saved
