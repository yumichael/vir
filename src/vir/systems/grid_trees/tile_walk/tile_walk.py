from collections.abc import Sequence
from typing import TYPE_CHECKING, cast

import numpy as np
from numba import njit

from vir.core.base.jit import typed_list
from vir.core.base.math import prod_njit
from vir.core.base.meta import null_njit
from vir.core.base.numeric_types import Array3D, Integer, Matrix, StandardInt, at1
from vir.core.structures.queue import get_array_queue_with_min_0d_items_jitclass

QueueWithMin0 = get_array_queue_with_min_0d_items_jitclass(np.int64)


def njitify_list(a: object) -> object:
    if isinstance(a, list):
        return typed_list(njitify_list(b) for b in cast(list[object], a))
    else:
        return a


@njit
def make_mosaic_walk_helper(
    grid_walk: Matrix[StandardInt], tile_shapes: Sequence[Sequence[tuple[int, int]]], is_circular: bool
):
    assert list(tile_shapes[-1]) == [(1, 1)]
    grid_size = len(grid_walk)
    tile_map = np.zeros((grid_size, 2, 2), dtype=np.int64)
    tile_check = np.zeros(grid_size, dtype=np.bool_)
    for tile_shape_set in tile_shapes:
        tile_size = prod_njit(tile_shape_set[0])
        for tile_shape in tile_shape_set:
            assert isinstance(tile_shape, tuple)
            assert len(tile_shape) == 2
            assert prod_njit(tile_shape) == tile_size

        window_0_min = QueueWithMin0(tile_size)
        window_0_max = QueueWithMin0(tile_size)
        window_1_min = QueueWithMin0(tile_size)
        window_1_max = QueueWithMin0(tile_size)

        def clear():
            window_0_min.clear()  # noqa: B023
            window_0_max.clear()  # noqa: B023
            window_1_min.clear()  # noqa: B023
            window_1_max.clear()  # noqa: B023

        def enqueue(i: int) -> None:
            debug('enqueue', i, at1(tile_check, i))
            if tile_check[i]:
                clear()
                return
            cell = grid_walk[i, :]
            window_0_min.enqueue(at1(cell, 0))  # noqa: B023
            window_0_max.enqueue(-at1(cell, 0))  # noqa: B023
            window_1_min.enqueue(at1(cell, 1))  # noqa: B023
            window_1_max.enqueue(-at1(cell, 1))  # noqa: B023

        def dequeue():
            _ = window_0_min.dequeue()  # noqa: B023
            _ = window_0_max.dequeue()  # noqa: B023
            _ = window_1_min.dequeue()  # noqa: B023
            _ = window_1_max.dequeue()  # noqa: B023

        def get():
            return (
                window_0_min.get_min(),  # noqa: B023
                -window_0_max.get_min(),  # noqa: B023
                window_1_min.get_min(),  # noqa: B023
                -window_1_max.get_min(),  # noqa: B023
            )

        def len_():
            return len(window_0_min)  # noqa: B023

        if is_circular:
            for i in range(-tile_size, 0):
                enqueue(i)
        for i in range(grid_size):
            debug(i, len_())
            if len_() == tile_size:
                dequeue()
            enqueue(i)
            if len_() == tile_size:
                debug('hello', i)
                _0_min, _0_max, _1_min, _1_max = get()
                window_shape = _0_max - _0_min + 1, _1_max - _1_min + 1
                debug('window_shape', window_shape)
                debug('window', _0_min, _0_max, _1_min, _1_max)
                for tile_shape in tile_shape_set:
                    if window_shape == tile_shape:
                        for j in range(i, i - tile_size, -1):
                            tile_map[j, 0] = _0_min, _1_min
                            tile_map[j, 1] = _0_max + 1, _1_max + 1
                            tile_check[j] = True
                        clear()
                        break
            debug(i, tile_check)
    # TODO make it more efficient when the tile_shape is just (1, 1)

    return tile_map


def make_mosaic_walk(grid_walk: Matrix[StandardInt], tile_shapes: list[list[tuple[int, int]]], is_circular: bool):
    return make_mosaic_walk_helper(
        grid_walk, cast(Sequence[Sequence[tuple[int, int]]], njitify_list(tile_shapes)), is_circular
    )


@njit
def remove_consecutive_duplicates(arr: Array3D[StandardInt]):
    """
    Removes consecutive duplicate (2, 2) sub-arrays from a (n, 2, 2) array,
    performing the filtering operation in-place (destructive) on the input array.

    The function overwrites the initial elements of the input array with the
    unique sequence and returns a view (slice) of the original array containing
    only the result.

    Parameters:
    arr (numpy.ndarray): The input array of shape (n, 2, 2). This array will be modified.

    Returns:
    numpy.ndarray: A view (slice) of the original array with consecutive duplicates removed.
    """
    n = arr.shape[0]

    # Handle trivial cases (0 or 1 elements)
    if n <= 1:
        return arr

    # The first element (arr[0]) is always the start of the unique sequence.
    # write_idx tracks the index where the next unique element will be stored.
    write_idx = 1

    # Step 1: Remove non-cyclic consecutive duplicates in-place.
    # Iterate from the second element (read_idx = 1) of the input array.
    for read_idx in range(1, n):
        # Compare arr[read_idx] (current element to check) with arr[write_idx - 1]
        # (the last confirmed unique element stored in the front of the array).
        is_equal = np.array_equal(arr[read_idx, :], arr[write_idx - 1, :])

        if not is_equal:
            # Found a new unique consecutive element. Copy it forward.
            # This overwrites any duplicate elements that were previously stored at arr[write_idx].
            arr[write_idx] = arr[read_idx]
            write_idx += 1

    # At this point, arr[:write_idx] holds the non-cyclic unique elements.

    # Step 2: Handle the cyclic duplicate check.
    m = write_idx
    if m > 1:
        # Check if the first stored element (arr[0]) and the last stored element
        # (arr[m - 1]) are the same.
        is_cyclic_duplicate = np.array_equal(arr[0, :], arr[m - 1, :])

        if is_cyclic_duplicate:
            # If true, the last stored element is a redundant duplicate in the cycle.
            final_size = m - 1
        else:
            final_size = m
    else:
        # m <= 1 (all original elements were identical)
        final_size = m

    # Step 3: Return a slice (view) of the original array containing the result.
    return arr[:final_size]


def make_all_rectangles(max_side_length: int):
    rectangles: dict[int, list[tuple[int, int]]] = {}
    for height in range(1, max_side_length + 1):
        for width in range(1, max_side_length + 1):
            rectangles.setdefault(height * width, []).append((height, width))
    return [rectangles for _size, rectangles in sorted(rectangles.items(), reverse=True)]


def make_all_squares_then_rectangles(max_side_length: int):
    rectangles: dict[tuple[bool, int], list[tuple[int, int]]] = {}
    for height in range(1, max_side_length + 1):
        for width in range(1, max_side_length + 1):
            if height == 1 == width:
                continue
            is_square = height == width
            rectangles.setdefault((is_square, height * width), []).append((height, width))
    return [rectangles for _key, rectangles in sorted(rectangles.items(), reverse=True)] + [[(1, 1)]]


@njit
def generate_spiral_coordinates(
    rect_bounds: tuple[tuple[int, int], tuple[int, int]] | Matrix[StandardInt],
    start_corner: int,
    clockwise: bool,
    out: Matrix[StandardInt],
):
    if TYPE_CHECKING:
        r0, c0 = cast(tuple[Integer, Integer], tuple(rect_bounds[0]))
        rb, cb = cast(tuple[Integer, Integer], tuple(rect_bounds[1]))
    else:
        r0, c0 = rect_bounds[0]
        rb, cb = rect_bounds[1]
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


debug = null_njit
