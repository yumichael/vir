"""Reproducible gallery palettes, orders, and starts layered over the research harness."""

import contextlib
import copy
import io
import time

import numpy as np
from color_order_inputs import PLAY, base_order, previous, transform_order

from vir.core.color import ColorArray, ColorRepresentation, convert_colors
from vir.systems.iris import ColorDomain


def palette_values(length, specification, seed):
    """Sample a volume around color ramps, HSV regions, or an oscillating color ribbon."""
    rng = np.random.default_rng(64189 + seed)
    output = np.empty((length, 3), dtype=np.float64)
    kind = specification['kind']
    for begin in range(0, length, 262144):
        end = min(length, begin + 262144)
        count = end - begin
        u = rng.random((count, 3))
        if kind == 'ramp':
            stops = np.array([[int(s[i : i + 2], 16) / 255 for i in (0, 2, 4)] for s in specification['stops']])
            t = u[:, 0] * (len(stops) - 1)
            segment = np.minimum(t.astype(np.int64), len(stops) - 2)
            fraction = (t - segment)[:, None]
            values = stops[segment] * (1 - fraction) + stops[segment + 1] * fraction
            width = specification.get('width', 0.10)
            values = values * (1 - width) + rng.random((count, 3)) * width
        elif kind == 'mixture':
            centers = np.array([[int(s[i : i + 2], 16) / 255 for i in (0, 2, 4)] for s in specification['centers']])
            weights = np.array(specification['weights'], dtype=np.float64)
            weights /= weights.sum()
            which = rng.choice(len(centers), count, p=weights)
            width = specification.get('width', 0.05)
            values = centers[which] * (1 - width) + u * width
        elif kind in ('hsv', 'ribbon'):
            ranges = np.array(specification['hues'])
            which = rng.integers(0, len(ranges), count)
            hue = (ranges[which, 0] + u[:, 0] * (ranges[which, 1] - ranges[which, 0])) % 1
            saturation = specification.get('saturation', [0.35, 1.0])
            value = specification.get('value', [0.12, 1.0])
            hsv = np.column_stack(
                (hue, saturation[0] + np.diff(saturation)[0] * u[:, 1], value[0] + np.diff(value)[0] * u[:, 2])
            )
            if kind == 'ribbon':
                hsv[:, 2] = np.clip(
                    0.55 + 0.33 * np.sin(2 * np.pi * specification.get('turns', 3) * hue) + 0.2 * (u[:, 2] - 0.5),
                    0.08,
                    1,
                )
            values = convert_colors(ColorArray(hsv, ColorRepresentation.SRGB_HSV), ColorRepresentation.SRGB).values
        elif kind == 'uniform':
            values = u
        elif kind == 'thin':
            values = u
            values[:, 2] = 0.5
        elif kind == 'clusters':
            values = u * 0.01 + rng.integers(0, 2, (count, 3)) * 0.85
        elif kind == 'constant':
            values = np.full((count, 3), 0.5)
        else:
            raise ValueError(f'Unknown palette: {kind}')
        output[begin:end] = values
    return output


def gallery_order(indices, translations, spec, seed):
    if spec['kind'] not in ('spiral', 'waves', 'radial_modulo', 'lightness_bands'):
        return transform_order(indices, translations, spec, seed)
    if spec['kind'] in ('spiral', 'lightness_bands'):
        lch = translations.get(ColorRepresentation.OKLCH).values
        lightness, hue = lch[:, 0], np.nan_to_num(lch[:, 2])
        if spec['kind'] == 'spiral':
            key = (hue + spec.get('turns', 3) * lightness) % 1.0
            return indices[np.argsort(key[indices], kind='stable')]
        ordered = indices[np.argsort(lightness[indices], kind='stable')]
        from color_order_inputs import schedule

        groups = np.array_split(ordered, spec.get('bands', 24))
        return schedule(groups, np.arange(len(groups)), True)
    rgb = translations.get(ColorRepresentation.SRGB).values
    if spec['kind'] == 'waves':
        frequency = np.array(spec.get('frequency', [2, 3, 5]))
        key = np.zeros(len(rgb))
        for d in range(3):
            key += np.sin(2 * np.pi * (rgb[:, d] * frequency[d] + d / 3))
    else:
        key = np.sqrt(np.sum((rgb - spec.get('point', [0.5, 0.5, 0.5])) ** 2, axis=1)) % spec.get('period', 0.12)
    return indices[np.argsort(key[indices], kind='stable')]


def start_coordinates(shape, layout):
    """Keep 24 starts for deliberate arrangements as well as the default random case."""
    h, w = shape
    if layout == 'ring':
        angle = np.arange(24) * (2 * np.pi / 24)
        values = np.column_stack((0.5 + 0.31 * np.sin(angle), 0.5 + 0.31 * np.cos(angle)))
    elif layout == 'two_rings':
        angle = np.arange(12) * (2 * np.pi / 12)
        values = np.concatenate(
            [np.column_stack((0.5 + radius * np.sin(angle), 0.5 + radius * np.cos(angle))) for radius in (0.17, 0.37)]
        )
    elif layout == 'diagonal':
        t = np.linspace(0.08, 0.92, 24)
        values = np.column_stack((t, t))
    elif layout == 'constellation':
        t = np.arange(24)
        angle = t * np.pi * (3 - np.sqrt(5))
        radius = 0.43 * np.sqrt((t + 0.5) / 24)
        values = np.column_stack((0.5 + radius * np.sin(angle), 0.5 + radius * np.cos(angle)))
    elif layout == 'four_islands':
        angle = np.arange(6) * (2 * np.pi / 6)
        values = np.concatenate(
            [
                np.column_stack((y + 0.06 * np.sin(angle), x + 0.06 * np.cos(angle)))
                for y, x in ((0.25, 0.25), (0.25, 0.75), (0.75, 0.75), (0.75, 0.25))
            ]
        )
    else:
        raise ValueError(layout)
    return [tuple(map(int, row)) for row in np.rint(values * np.array([h - 1, w - 1]))]


def capture(case, *, warm=False):
    shape = [8, 8] if warm else case['shape']
    spec = dict(kind='legacy', o='~') if warm else case['order']
    saved = {}

    def capture_grow(**kwargs):
        saved['inputs'] = kwargs
        raise previous.InputsCaptured

    def factory(**kwargs):
        saved['factory'] = kwargs
        return capture_grow

    original_factory, original_reorder, original_generator = (
        PLAY.rainbow_smoke_internal_factory,
        PLAY.get_color_reorder,
        PLAY.compile_generator,
    )

    def reorder(*args, **kwargs):
        indices = gallery_order(original_reorder(*args, **kwargs), kwargs['color_translations'], spec, case['x'])
        if not np.array_equal(np.sort(indices), np.arange(len(indices))):
            raise AssertionError('Order must use each palette row exactly once.')
        saved['ordered_rgb'] = kwargs['color_translations'].rgb_uint8[indices].copy()
        return indices

    class Generator:
        def generate(self, length, *, rng_key):
            values = palette_values(length, case['palette'], rng_key)
            return ColorDomain.to_vector_array(ColorArray(values, ColorRepresentation.SRGB))

    extra = {}
    if case['a'] == 0:
        extra['fcp'] = float(case.get('fcp', 'inf'))
    elif case['a'] == 1:
        extra['nra'] = case.get('nra', 'a')
    else:
        extra['pd'] = float(case.get('pd', 2))
    if warm or case.get('layout', 'random') == 'random':
        extra['sn'] = 24
    else:
        extra['ss'] = start_coordinates(shape, case['layout'])
    PLAY.rainbow_smoke_internal_factory, PLAY.get_color_reorder = factory, reorder
    if 'palette' in case and not warm:
        PLAY.compile_generator = lambda *args, **kwargs: Generator()
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            PLAY.rainbow_smoke(
                z=tuple(shape),
                a=case['a'],
                c='allrgb' if warm else case['c'],
                o=base_order(spec)
                if spec['kind'] in ('legacy', 'hue_bands', 'hue_stride', 'reference', 'corners')
                else '~',
                q=case['q'],
                cd=2.0,
                cj=case['cj'],
                g=case['g'],
                x=case['x'],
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
    if len(saved['inputs']['starts']) != 24 or len(np.unique(saved['inputs']['starts'])) != 24:
        raise AssertionError('Expected 24 distinct starting pixels.')
    return saved
