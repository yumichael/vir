import time
from collections import Counter
from dataclasses import dataclass

import colour
import matplotlib as mpl
import numpy as np
from numba import njit

from tori.core.algorithms.array import flatten_indices
from tori.core.algorithms.spacefill import get_hilbert_walk, transform_hilbert_curve
from tori.core.base.math import invert_permutation
from tori.core.base.misc import set_seed
from tori.core.color.color_utilities import flatten_rgb, get_all_rgb_colors
from tori.core.color.colorspace import rgb_to_csl
from tori.core.structures.grid import create_connected_2d_grid, neighborhoods
from tori.framework.parameterization.param_alias_helper import (
    AliasedValue,
    AliasedValues,
    ParamAliasHelper,
)
from tori.systems.rainbow_smoke.rainbow_smoke import rainbow_smoke_internal_factory


@dataclass
class ColorTranslations:
    rgb_uint8 = None
    rgb = None
    hsv = None
    ctl = None
    xyz = None
    oklab = None
    oklch = None
    use = None


def get_color_reorder(color_order, *, colors: ColorTranslations, rng_color_shuffle, rng_gray_hues, hue_offset):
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
        original_colors_flattened = flatten_rgb(colors.rgb_uint8)
        space_filling_walk_flattened = flatten_rgb(space_filling_walk)
        space_filling_walk_indices = invert_permutation(space_filling_walk_flattened)
        space_filling_key = space_filling_walk_indices[original_colors_flattened]
        color_keys = [space_filling_key]
        if has_shuffle_secondary_key:
            color_keys.append(rng_color_shuffle.permutation(np.arange(len(colors.rgb))))
        color_reorder = np.lexsort(color_keys[::-1])
    elif color_order.startswith('ok_'):
        color_order = color_order[color_order.index('_') + 1 :]
        assert Counter(color_order) <= Counter('labLABlchLCH~')
        assert color_order not in ['h', 'H']
        if not colors.oklab:
            colors.xyz = colors.xyz or colour.sRGB_to_XYZ(colors.rgb)
            colors.oklab = colors.oklab or colour.XYZ_to_Oklab(colors.xyz)
        if any(ss in 'chCH' for ss in color_order):
            colors.oklch = colors.oklch or colour.Oklab_to_Oklch(colors.oklab)
            colors.oklch[..., 2] /= 360.0
            gray_flags = (colors.rgb[..., 0] == colors.rgb[..., 1]) & (colors.rgb[..., 1] == colors.rgb[..., 2])
            colors.oklch[..., 2][gray_flags] = rng_gray_hues.random(sum(gray_flags))
            colors.oklch[..., 2] -= hue_offset
            colors.oklch[..., 2] %= 1.0
        shuffled_order = rng_color_shuffle.permutation(np.arange(len(colors.rgb)))

        def get_sort_key(ss):
            if ss in 'labLAB':
                k = colors.oklab[..., 'lab'.index(ss.lower())]
            elif ss in 'lchLCH':
                k = colors.oklch[..., 'lch'.index(ss.lower())]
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
            colors.hsv = colors.hsv or mpl.colors.rgb_to_hsv(colors.rgb)
            gray_flags = (colors.rgb[..., 0] == colors.rgb[..., 1]) & (colors.rgb[..., 1] == colors.rgb[..., 2])
            colors.hsv[..., 0][gray_flags] = rng_gray_hues.random(sum(gray_flags))
            colors.hsv[..., 0] -= hue_offset
            colors.hsv[..., 0] %= 1.0
        if any(ss in 'ctlCTL' for ss in color_order):
            colors.ctl = colors.ctl or rgb_to_csl(colors.rgb)
        shuffled_order = rng_color_shuffle.permutation(np.arange(len(colors.rgb)))

        def get_sort_key(ss):
            if ss in 'rgbRGB':
                k = colors.rgb[..., 'rgb'.index(ss.lower())]
            elif ss in 'hsvHSV':
                k = colors.hsv[..., 'hsv'.index(ss.lower())]
            elif ss in 'ctlCTL':
                k = colors.ctl[..., 'ctl'.index(ss.lower())]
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
