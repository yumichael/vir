import matplotlib.pyplot as plt
import numpy as np
from numba import njit, prange

from tori.core.base import is_power_of_two, set_seed
from tori.core.algorithms import (
    copy_colors_using_walk,
    generate_grayscale_from_cycle_walk,
    set_walk,
)
from tori.core.color import (
    format_image,
    format_image_255,
    format_image_with_cmap,
    flatten_rgb,
    get_all_rgb_colors,
    sort_colors_generalized,
    get_colorspace_cycle_color_walks,
    create_full_colorspace_cycle_color_walks,
    rgb_to_csl,
    sawtooth,
)
from tori.io.file import get_param_string, get_param_string_new, get_float_alias, clean_param_string
from tori.io.notebook import view
from tori.framework.search import iterate_over_param_combinations, iterate_over_param_combinations_simple


def show_random_colormap(A, seed=None):
    A = np.asarray(A)
    values = np.unique(A)
    rng = np.random.default_rng(seed)
    colors = rng.random((len(values), 3))
    lut = {v: colors[i] for i, v in enumerate(values)}
    h, w = A.shape
    img = np.zeros((h, w, 3), dtype=float)
    for v, color in lut.items():
        img[A == v] = color
    view(img)


def diamond_transform(img):
    img = np.asarray(img)
    H, W = img.shape
    diff_h = np.abs(img[:, :-1] - img[:, 1:])
    diff_v = np.abs(img[:-1, :] - img[1:, :])
    rows_h, cols_h = np.indices((H, W - 1))
    rows_v, cols_v = np.indices((H - 1, W))
    offset = H - 1
    u_h = rows_h + cols_h
    v_h = cols_h - rows_h + offset
    u_v = rows_v + cols_v
    v_v = cols_v - rows_v + offset - 1
    out_size = H + W - 2
    if out_size <= 0:
        return np.zeros((0, 0), dtype=img.dtype)
    canvas = np.zeros((out_size, out_size), dtype=img.dtype)
    valid_h = (u_h < out_size) & (v_h < out_size) & (v_h >= 0)
    canvas[u_h[valid_h], v_h[valid_h]] = diff_h[valid_h]
    valid_v = (u_v < out_size) & (v_v < out_size) & (v_v >= 0)
    canvas[u_v[valid_v], v_v[valid_v]] = diff_v[valid_v]
    return canvas


def get_rectangle_perimeter_coordinates(m, n):
    top = np.stack([np.zeros(n, dtype=int), np.arange(n)], axis=1)
    right = np.stack([np.arange(1, m), np.full(m - 1, n - 1, dtype=int)], axis=1)
    bottom = (
        np.stack([np.full(n - 1, m - 1, dtype=int), np.arange(n - 2, -1, -1)], axis=1)
        if m > 1
        else np.empty((0, 2), dtype=int)
    )
    left = (
        np.stack([np.arange(m - 2, 0, -1), np.zeros(m - 2, dtype=int)], axis=1)
        if n > 1
        else np.empty((0, 2), dtype=int)
    )
    return np.concatenate([top, right, bottom, left], axis=0)


@njit
def generate_spiral_coordinates(rect_bounds, start_corner, clockwise, out):
    ((r0, c0), (rb, cb)) = rect_bounds
    min_r, max_r, min_c, max_c = r0, rb - 1, c0, cb - 1
    rows, cols = rb - r0, cb - c0
    total_points = rows * cols
    result = out
    idx = 0
    phase = 0
    if clockwise:
        phase = start_corner
        while idx < total_points and min_r <= max_r and min_c <= max_c:
            if phase == 0:
                for c in range(min_c, max_c + 1):
                    if idx >= total_points:
                        break
                    result[idx, 0] = min_r
                    result[idx, 1] = c
                    idx += 1
                min_r += 1
            elif phase == 1:
                for r in range(min_r, max_r + 1):
                    if idx >= total_points:
                        break
                    result[idx, 0] = r
                    result[idx, 1] = max_c
                    idx += 1
                max_c -= 1
            elif phase == 2:
                for c in range(max_c, min_c - 1, -1):
                    if idx >= total_points:
                        break
                    result[idx, 0] = max_r
                    result[idx, 1] = c
                    idx += 1
                max_r -= 1
            elif phase == 3:
                for r in range(max_r, min_r - 1, -1):
                    if idx >= total_points:
                        break
                    result[idx, 0] = r
                    result[idx, 1] = min_c
                    idx += 1
                min_c += 1
            phase = (phase + 1) % 4
    else:
        phase = [0, 3, 2, 1][start_corner]
        while idx < total_points and min_r <= max_r and min_c <= max_c:
            if phase == 0:
                for r in range(min_r, max_r + 1):
                    if idx >= total_points:
                        break
                    result[idx, 0] = r
                    result[idx, 1] = min_c
                    idx += 1
                min_c += 1
            elif phase == 1:
                for c in range(min_c, max_c + 1):
                    if idx >= total_points:
                        break
                    result[idx, 0] = max_r
                    result[idx, 1] = c
                    idx += 1
                max_r -= 1
            elif phase == 2:
                for r in range(max_r, min_r - 1, -1):
                    if idx >= total_points:
                        break
                    result[idx, 0] = r
                    result[idx, 1] = max_c
                    idx += 1
                max_c -= 1
            elif phase == 3:
                for c in range(max_c, min_c - 1, -1):
                    if idx >= total_points:
                        break
                    result[idx, 0] = min_r
                    result[idx, 1] = c
                    idx += 1
                min_r += 1
            phase = (phase + 1) % 4
    return result
