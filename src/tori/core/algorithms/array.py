import numpy as np
from numba import njit, prange

from tori.core.base.math import set_seed


@njit(parallel=True)
def walk_along(input, output, walk, step=0):
    assert input.shape == output.shape
    length = np.prod(np.asarray(input.shape[:2]))
    assert len(walk) == length
    input1 = input.reshape((length,) + input.shape[2:])
    output1 = output.reshape((length,) + output.shape[2:])
    for i in prange(length):
        output1[walk[i]] = input1[walk[(i - step) % length]]


@njit(parallel=True)
def set_walk(array, walk):
    length = np.prod(np.asarray(array.shape[:2]))
    assert len(walk) == length
    array1 = array.reshape((length,) + array.shape[2:])
    for i in prange(length):
        array1[walk[i]] = i


@njit(parallel=True)
def copy_colors_using_walk(colors_walk, canvas_shape, walk):
    m, n = canvas_shape
    p = m * n
    assert len(colors_walk) == p
    assert len(walk) == p
    output = np.empty((m, n) + colors_walk.shape[1:], dtype=colors_walk.dtype)
    image1 = output.reshape((p,) + colors_walk.shape[1:])
    for i in prange(p):
        image1[walk[i]] = colors_walk[i]
    return output


@njit(parallel=True)
def copy_colors_using_unflattened_walk(colors_walk, canvas_shape, walk):
    m, n = canvas_shape
    p = m * n
    output = np.empty((m, n) + colors_walk.shape[1:], dtype=colors_walk.dtype)
    for i in prange(p):
        output[walk[i][0], walk[i][1]] = colors_walk[i]
    return output


@njit(parallel=True)
def copy_colors_using_walk_length_mismatch(colors_walk, canvas_shape, walk):
    m, n = canvas_shape
    p = m * n
    output = np.empty((m, n) + colors_walk.shape[1:], dtype=colors_walk.dtype)
    image1 = output.reshape((p,) + colors_walk.shape[1:])
    for i in prange(p):
        image1[walk[int(i / p * len(walk))]] = colors_walk[int(i / p * len(colors_walk))]
    return output


@njit(parallel=True)
def copy_colors_using_unflattened_walk_length_mismatch(colors_walk, canvas_shape, walk):
    m, n = canvas_shape
    p = m * n
    output = np.empty((m, n) + colors_walk.shape[1:], dtype=colors_walk.dtype)
    for i in prange(p):
        coords = walk[int(i / p * len(walk))]
        output[coords[0], coords[1]] = colors_walk[int(i / p * len(colors_walk))]
    return output


@njit(parallel=True)
def make_grayscale_using_walk(canvas_shape, walk):
    m, n = canvas_shape
    p = m * n
    assert len(walk) == p
    output = np.empty((m, n), dtype=np.int64)
    image1 = output.reshape((p,))
    for i in prange(p):
        image1[walk[i]] = i
    return output


def generate_grayscale_from_cycle_walk(seed, canvas_shape, walk):
    set_seed(seed)
    shift = np.random.randint(len(walk))
    grayscale_walk = np.roll(walk, shift=shift, axis=0)
    if np.random.randint(2):
        grayscale_walk = grayscale_walk[::-1]
    return make_grayscale_using_walk(canvas_shape, grayscale_walk)


@njit
def flatten_indices(indices, grid, dtype):
    return np.asarray([grid.flatten_index(index) for index in indices], dtype=dtype)
