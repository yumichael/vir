from collections import Counter
from typing import cast

import numpy as np
from numba import njit

from vir.core.algorithms.array import flatten_indices
from vir.core.algorithms.spacefill import get_hilbert_walk, transform_hilbert_curve
from vir.core.base.math import invert_permutation
from vir.core.base.numeric_types import Matrix, StandardInt, Vector, at1
from vir.core.color import (
    ColorProperty,
    ColorRepresentation,
    ColorTranslations,
    get_color_property,
)
from vir.core.color.color_utilities import flatten_rgb
from vir.core.structures.grid.grid import GridState

LEGACY_COLOR_ORDER_PREFIXES = ('sf_', 'sf~_', 'ok_', '_')


def is_legacy_color_order(color_order: str) -> bool:
    return color_order.startswith(LEGACY_COLOR_ORDER_PREFIXES) or color_order == '~'


def _get_legacy_ctl(color_translations: ColorTranslations):
    hsl = color_translations.get(ColorRepresentation.SRGB_HSL)
    ctl = np.empty_like(hsl.values)
    ctl[..., 0] = get_color_property(color_translations.srgb, ColorProperty.SRGB_CHROMA)
    ctl[..., 1:] = hsl.values[..., 1:]
    return ctl


def get_color_reorder(
    color_order: str,
    *,
    color_translations: ColorTranslations,
    rng_color_shuffle: np.random.Generator,
    rng_gray_hues: np.random.Generator,
    hue_offset: float,
):
    rgb = color_translations.get(ColorRepresentation.SRGB)
    if rgb.values.ndim != 2:
        raise ValueError("color ordering requires a palette with shape (color_count, 3)")
    if color_order == '~':
        color_order = '_~'
    if color_order.startswith('sf_') or color_order.startswith('sf~_'):
        has_shuffle_secondary_key = color_order.startswith('sf~_')
        color_order = color_order[color_order.index('_') + 1 :]
        assert len(color_order) == 4 and color_order[2] == ';'
        start_color, end_color, _, orientation_str = color_order
        start_end: list[tuple[int, int, int]] = []
        max_coordinate = 255
        for corner_color in start_color, end_color:
            match corner_color:
                case 'r':
                    corner = (max_coordinate, 0, 0)
                case 'g':
                    corner = (0, max_coordinate, 0)
                case 'b':
                    corner = (0, 0, max_coordinate)
                case 'c':
                    corner = (0, max_coordinate, max_coordinate)
                case 'm':
                    corner = (max_coordinate, 0, max_coordinate)
                case 'y':
                    corner = (max_coordinate, max_coordinate, 0)
                case 'k':
                    corner = (0, 0, 0)
                case 'w':
                    corner = (max_coordinate, max_coordinate, max_coordinate)
                case _:
                    raise ValueError(f'Unknown corner color: {corner_color}')
            start_end.append(corner)
        assert orientation_str in ('0', '1')
        canonical_hilbert_walk = get_hilbert_walk(bits=8, dims=3)
        space_filling_walk = transform_hilbert_curve(
            canonical_hilbert_walk, start_end[0], start_end[1], orientation_bit=int(orientation_str)
        )
        assert color_translations.rgb_uint8 is not None
        # ColorTranslations validates uint8 storage and the same shape as the palette above.
        original_colors_flattened = flatten_rgb(cast(Matrix[np.uint8], color_translations.rgb_uint8))
        space_filling_walk_flattened = flatten_rgb(space_filling_walk)
        space_filling_walk_indices = invert_permutation(space_filling_walk_flattened)
        space_filling_key = space_filling_walk_indices[original_colors_flattened]
        color_keys = [space_filling_key]
        if has_shuffle_secondary_key:
            color_keys.append(rng_color_shuffle.permutation(np.arange(len(rgb.values))))
        color_reorder = np.lexsort(color_keys[::-1])
    elif color_order.startswith('ok_'):
        color_order = color_order[color_order.index('_') + 1 :]
        assert Counter(color_order) <= Counter('labLABlchLCH~')
        assert color_order not in ['h', 'H']
        oklab = color_translations.get(ColorRepresentation.OKLAB)
        oklch = None
        if any(ss in 'chCH' for ss in color_order):
            oklch = color_translations.get(ColorRepresentation.OKLCH)
            gray_flags = np.equal(get_color_property(rgb, ColorProperty.SRGB_CHROMA), 0.0)
            oklch.values[..., 2][gray_flags] = rng_gray_hues.random(np.count_nonzero(gray_flags))
            oklch.values[..., 2] -= hue_offset
            oklch.values[..., 2] %= 1.0
        shuffled_order = rng_color_shuffle.permutation(np.arange(len(rgb.values)))

        def get_sort_key(ss: str):
            if ss in 'labLAB':
                k = oklab.values[..., 'lab'.index(ss.lower())]
            elif ss in 'lchLCH':
                assert oklch is not None
                k = oklch.values[..., 'lch'.index(ss.lower())]
            elif ss == '~':
                return shuffled_order
            else:
                assert False
            return k * -1 if ss.isupper() else k

        color_reorder = np.lexsort([get_sort_key(ss) for ss in color_order[::-1]])
    elif color_order.startswith('_'):
        color_order = color_order[color_order.index('_') + 1 :]
        assert Counter(color_order) <= Counter('rgbRGBhsvHSVctlCTL~')
        if len(color_order) < 3:
            assert color_order[-1] == '~'
        hsv = None
        if any(ss in 'hsvHSV' for ss in color_order):
            hsv = color_translations.get(ColorRepresentation.SRGB_HSV)
            gray_flags = np.equal(get_color_property(rgb, ColorProperty.SRGB_CHROMA), 0.0)
            hsv.values[..., 0][gray_flags] = rng_gray_hues.random(np.count_nonzero(gray_flags))
            hsv.values[..., 0] -= hue_offset
            hsv.values[..., 0] %= 1.0
        ctl = _get_legacy_ctl(color_translations) if any(ss in 'ctlCTL' for ss in color_order) else None
        shuffled_order = rng_color_shuffle.permutation(np.arange(len(rgb.values)))

        def get_sort_key(ss: str):
            if ss in 'rgbRGB':
                k = rgb.values[..., 'rgb'.index(ss.lower())]
            elif ss in 'hsvHSV':
                assert hsv is not None
                k = hsv.values[..., 'hsv'.index(ss.lower())]
            elif ss in 'ctlCTL':
                assert ctl is not None
                k = ctl[..., 'ctl'.index(ss.lower())]
            elif ss == '~':
                return shuffled_order
            else:
                assert False
            return k * -1 if ss.isupper() else k

        color_reorder = np.lexsort([get_sort_key(ss) for ss in color_order[::-1]])
    else:
        assert False, 'Please append _ to color order if using RGB/HSV values'
    return color_reorder


@njit
def remove_duplicates[T: StandardInt](array: Vector[T]) -> Vector[T]:
    seen: set[T] = set()
    output = np.empty_like(array)
    write = 0
    for read in range(len(array)):
        value = at1(array, read)
        if value not in seen:
            seen.add(value)
            output[write] = value
            write += 1
    return output[:write]


def get_canvas_placements(start: str, *, canvas: GridState, rng: np.random.Generator):
    border_prefixes = ('b_',)
    if any(start.startswith(p) for p in border_prefixes):
        start = start[start.index('_') + 1 :]
        shuffle_flag = False
        if '~' in start:
            assert start.rindex('~') == 0
            shuffle_flag = True
            start = start[1:]
        segments: list[Vector[StandardInt]] = []
        for segment_str in start:
            s_t = canvas.shape[1]
            s_r = canvas.shape[0]
            s_b = canvas.shape[1]
            s_l = canvas.shape[0]
            if segment_str in 'tT':
                zipped_indices = np.column_stack((np.full(s_t, 0), np.arange(s_t)))
            elif segment_str in 'rR':
                zipped_indices = np.column_stack((np.arange(s_r), np.full(s_r, canvas.shape[1] - 1)))
            elif segment_str in 'bB':
                zipped_indices = np.column_stack((np.full(s_b, canvas.shape[0] - 1), np.arange(s_b - 1, -1, -1)))
            elif segment_str in 'lL':
                zipped_indices = np.column_stack((np.arange(s_l - 1, -1, -1), np.full(s_l, 0)))
            else:
                raise ValueError(f'Unknown border segment: {segment_str}')
            if segment_str.isupper():
                zipped_indices = zipped_indices[::-1]
            segments.append(flatten_indices(zipped_indices, canvas, np.int64))
        long_segment = np.concatenate(segments)
        start_nodes = remove_duplicates(long_segment)
        if shuffle_flag:
            rng.shuffle(start_nodes)
        return start_nodes
    assert False, 'Start syntax not recognized'
