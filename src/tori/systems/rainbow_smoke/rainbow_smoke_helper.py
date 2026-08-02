from collections import Counter
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from numba import njit
from numpy.typing import NDArray

from tori.core.algorithms.array import flatten_indices
from tori.core.algorithms.spacefill import get_hilbert_walk, transform_hilbert_curve
from tori.core.base.math import invert_permutation
from tori.core.color import (
    ColorArray,
    ColorProperty,
    ColorRepresentation,
    convert_colors,
    get_color_property,
)
from tori.core.color.color_utilities import flatten_rgb, format_image_255

LEGACY_COLOR_ORDER_PREFIXES = ('sf_', 'sf~_', 'ok_', '_')


@dataclass
class ColorTranslations:
    colors: ColorArray
    rgb_uint8: NDArray[np.uint8] | None = None
    _representations: dict[ColorRepresentation, ColorArray] = field(init=False, repr=False)
    _ctl: NDArray[np.floating[Any]] | None = field(default=None, init=False, repr=False)

    def __post_init__(self):
        if not isinstance(self.colors, ColorArray):
            raise TypeError("colors must be a ColorArray")
        srgb = (
            self.colors
            if self.colors.representation is ColorRepresentation.SRGB
            else convert_colors(self.colors, ColorRepresentation.SRGB)
        )
        if self.rgb_uint8 is None:
            self.rgb_uint8 = format_image_255(srgb.values)
        elif not isinstance(self.rgb_uint8, np.ndarray) or self.rgb_uint8.dtype != np.dtype(np.uint8):
            raise TypeError("rgb_uint8 must be a uint8 NumPy array")
        if self.rgb_uint8.shape != self.colors.values.shape:
            raise ValueError("rgb_uint8 and colors must have the same shape")
        self._representations = {
            self.colors.representation: self.colors,
            ColorRepresentation.SRGB: srgb,
        }

    @property
    def srgb(self) -> ColorArray:
        return self.get(ColorRepresentation.SRGB)

    def get(self, representation: ColorRepresentation) -> ColorArray:
        colors = self._representations.get(representation)
        if colors is None:
            colors = convert_colors(self.colors, representation)
            self._representations[representation] = colors
        return colors

    def get_ctl(self) -> NDArray[np.floating[Any]]:
        if self._ctl is None:
            hsl = self.get(ColorRepresentation.SRGB_HSL)
            self._ctl = np.empty_like(hsl.values)
            self._ctl[..., 0] = get_color_property(self.srgb, ColorProperty.SRGB_CHROMA)
            self._ctl[..., 1:] = hsl.values[..., 1:]
        return self._ctl


def is_legacy_color_order(color_order: str) -> bool:
    return color_order.startswith(LEGACY_COLOR_ORDER_PREFIXES)


def get_color_reorder(
    color_order, *, color_translations: ColorTranslations, rng_color_shuffle, rng_gray_hues, hue_offset
):
    rgb = color_translations.get(ColorRepresentation.SRGB)
    if color_order.startswith('sf_') or color_order.startswith('sf~_'):
        has_shuffle_secondary_key = color_order.startswith('sf~_')
        color_order = color_order[color_order.index('_') + 1 :]
        assert len(color_order) == 4 and color_order[2] == ';'
        start_color, end_color, _, orientation_str = color_order
        start_end = []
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
            start_end.append(corner)
        assert orientation_str in ('0', '1')
        canonical_hilbert_walk = get_hilbert_walk(bits=8, dims=3)
        space_filling_walk = transform_hilbert_curve(
            canonical_hilbert_walk, *start_end, orientation_bit=int(orientation_str)
        )
        original_colors_flattened = flatten_rgb(color_translations.rgb_uint8)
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
        if any(ss in 'chCH' for ss in color_order):
            oklch = color_translations.get(ColorRepresentation.OKLCH)
            gray_flags = get_color_property(rgb, ColorProperty.SRGB_CHROMA) == 0.0
            oklch.values[..., 2][gray_flags] = rng_gray_hues.random(sum(gray_flags))
            oklch.values[..., 2] -= hue_offset
            oklch.values[..., 2] %= 1.0
        shuffled_order = rng_color_shuffle.permutation(np.arange(len(rgb.values)))

        def get_sort_key(ss):
            if ss in 'labLAB':
                k = oklab.values[..., 'lab'.index(ss.lower())]
            elif ss in 'lchLCH':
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
        if any(ss in 'hsvHSV' for ss in color_order):
            hsv = color_translations.get(ColorRepresentation.SRGB_HSV)
            gray_flags = get_color_property(rgb, ColorProperty.SRGB_CHROMA) == 0.0
            hsv.values[..., 0][gray_flags] = rng_gray_hues.random(sum(gray_flags))
            hsv.values[..., 0] -= hue_offset
            hsv.values[..., 0] %= 1.0
        ctl = color_translations.get_ctl() if any(ss in 'ctlCTL' for ss in color_order) else None
        shuffled_order = rng_color_shuffle.permutation(np.arange(len(rgb.values)))

        def get_sort_key(ss):
            if ss in 'rgbRGB':
                k = rgb.values[..., 'rgb'.index(ss.lower())]
            elif ss in 'hsvHSV':
                k = hsv.values[..., 'hsv'.index(ss.lower())]
            elif ss in 'ctlCTL':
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
def remove_duplicates(array):
    seen = set()
    output = np.empty_like(array)
    write = 0
    for read in range(len(array)):
        value = array[read]
        if value not in seen:
            seen.add(value)
            output[write] = value
            write += 1
    return output[:write]


def get_canvas_placements(start, *, canvas, rng):
    border_prefixes = ('b_',)
    if any(start.startswith(p) for p in border_prefixes):
        start = start[start.index('_') + 1 :]
        shuffle_flag = False
        if '~' in start:
            assert start.rindex('~') == 0
            shuffle_flag = True
            start = start[1:]
        segments = []
        for segment_str in start:
            s_t = canvas.shape[1] if segment_str in 'tT' else None
            s_r = canvas.shape[0] if segment_str in 'rR' else None
            s_b = canvas.shape[1] if segment_str in 'bB' else None
            s_l = canvas.shape[0] if segment_str in 'lL' else None
            if segment_str in 'tT':
                zipped_indices = np.column_stack((np.full(s_t, 0), np.arange(s_t)))
            elif segment_str in 'rR':
                zipped_indices = np.column_stack((np.arange(s_r), np.full(s_r, canvas.shape[1] - 1)))
            elif segment_str in 'bB':
                zipped_indices = np.column_stack((np.full(s_b, canvas.shape[0] - 1), np.arange(s_b - 1, -1, -1)))
            elif segment_str in 'lL':
                zipped_indices = np.column_stack((np.arange(s_l - 1, -1, -1), np.full(s_l, 0)))
            if segment_str.isupper():
                zipped_indices = zipped_indices[::-1]
            segments.append(flatten_indices(zipped_indices, canvas, np.int64))
        long_segment = np.concatenate(segments)
        start_nodes = remove_duplicates(long_segment)
        if shuffle_flag:
            rng.shuffle(start_nodes)
        return start_nodes
    assert False, 'Start syntax not recognized'
