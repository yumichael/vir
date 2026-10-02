import numpy as np

from vir.core.base.numeric_types import Array


def diamond_transform[T: np.number](img: Array[T]):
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


def get_rectangle_perimeter_coordinates(m: int, n: int):
    top = np.stack([np.zeros(n, dtype=int), np.arange(n)], axis=1)
    right = np.stack([np.arange(1, m), np.full(m - 1, n - 1, dtype=int)], axis=1)
    bottom = (
        np.stack([np.full(n - 1, m - 1, dtype=int), np.arange(n - 2, -1, -1)], axis=1)
        if m > 1
        else np.empty((0, 2), dtype=int)
    )
    left = (
        np.stack([np.arange(m - 2, 0, -1), np.zeros(m - 2, dtype=int)], axis=1)
        if n > 1 and m > 1
        else np.empty((0, 2), dtype=int)
    )
    return np.concatenate([top, right, bottom, left], axis=0)
