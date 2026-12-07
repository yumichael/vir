from collections.abc import Callable
from functools import cache
from typing import cast

import numpy as np
from numba import njit, prange

from vir.core.algorithms._vendor.hilbert.decode import (
    decode as _decode,  # pyright: ignore[reportUnknownVariableType] -- Vendored code has no annotations; narrow its public contract below.
)
from vir.core.base.math import is_power_of_two
from vir.core.base.misc import set_seed
from vir.core.base.numeric_types import Matrix, RealSequence, StandardInt, Vector, at1
from vir.core.structures.grid import Grid2D

# The vendored decoder is unannotated; its public contract returns one row per index.
decode = cast(
    Callable[[Vector[StandardInt], int, int], Matrix[np.uint64]],
    _decode,
)


@njit(inline='always')
def rot(s: int, x: int, y: int, rx: int, ry: int):
    if ry == 0:
        if rx == 1:
            x = s - 1 - x
            y = s - 1 - y
        # Swap x and y
        x, y = y, x
    return x, y


@njit(inline='always')
def hilbert_index_to_xy(n: int, d: int):
    """
    Convert a Hilbert curve index 'd' to (x,y) coordinates in an n x n grid.
    n must be a power of 2.
    The Hilbert curve here is assumed to start at (0,0) and end at (n-1,0).
    """
    x = 0
    y = 0
    s = 1
    while s < n:
        rx = (d // 2) & 1
        ry = (d ^ rx) & 1
        x, y = rot(s, x, y, rx, ry)
        x += s * rx
        y += s * ry
        d //= 4
        s *= 2
    return (x, y)


@njit(inline='always')
def is_adjacent(a: tuple[int, int], b: tuple[int, int]):
    """
    Two cells (a and b) are adjacent if their Manhattan distance is 1.
    """
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1


@njit
def create_2d_moore_curve_walk(n: int):
    if not is_power_of_two(n):
        raise ValueError("n must be a power of 2")
    m = n // 2
    total = m * m
    # Generate Hilbert curve ordering for an m x m grid.
    hilbert_order = [hilbert_index_to_xy(m, d) for d in range(total)]

    # For quadrants A and C, flip the Hilbert curve along the vertical axis.
    A_order = [(x, m - 1 - y) for (x, y) in hilbert_order]  # Top-left (A)
    B_order = [(x, y + m) for (x, y) in hilbert_order]  # Top-right (B)
    C_order = [(x + m, m - 1 - y) for (x, y) in hilbert_order]  # Bottom-left (C)
    D_order = [(x + m, y + m) for (x, y) in hilbert_order]  # Bottom-right (D)

    # Construct the Moore curve ordering.
    # We take A and C in forward order and D and B in reverse order.
    final_order = A_order + C_order + D_order[::-1] + B_order[::-1]
    return final_order


@njit
def create_2d_moore_curve_grid(n: int):
    """
    Creates a Grid (using your Grid class) for an n x n grid (n = 2**k)
    whose underlying graph is a Hamiltonian cycle corresponding to a Moore curve.

    The construction is as follows:

    1. Let m = n // 2 and generate the Hilbert curve ordering (of m*m cells)
       for an m x m grid. (Recall that this Hilbert curve starts at (0,0) and ends at (m-1,0).)

    2. Partition the n x n grid into quadrants:
         A | B
         -----
         C | D

    3. Place the Hilbert curve in quadrants B and D (with appropriate offsets):
         • B_order = [ (x, y + m) for (x, y) in H ]
         • D_order = [ (x + m, y + m) for (x, y) in H ]

    4. For quadrants A and C, flip the Hilbert curve along the vertical axis and offset:
         • A_order = [ (x, m - 1 - y) for (x, y) in H ]
         • C_order = [ (x + m, m - 1 - y) for (x, y) in H ]

    5. Stitch the four orderings into one continuous cycle by using:
         final_order = A_order + C_order + reversed(D_order) + reversed(B_order)

       This yields the extra connections:
         - The end of A connects to the start of C.
         - The end of C connects to the end (when reversed, i.e. second element) of D.
         - The start of D (when reversed) connects to the end (when reversed) of B.
         - The cycle closure (last of reversed(B) back to the start of A) connects the first endpoints of A and B.

    6. Finally, for each consecutive pair in final_order (wrapping around) we add a bidirectional connection.
    """
    final_order = create_2d_moore_curve_walk(n)
    grid = Grid2D((n, n), 2)
    order_len = len(final_order)
    for i in range(order_len):
        a = final_order[i]
        b = final_order[(i + 1) % order_len]  # wrap-around to form a cycle
        if not is_adjacent(a, b):
            raise ValueError(f"Cells {a} and {b} are not adjacent; check construction!")
        if not grid.is_connected(a, b):
            grid.add_bidirectional_connection(a, b)
    return grid


@njit(parallel=True)
def get_3d_moore_walk(dims: int, bits: int, hilbert_walk: Matrix[np.uint64]):
    assert dims == 3
    full_side = 1 << bits
    full = full_side**dims
    side = full_side // 2
    part = full // 8
    assert hilbert_walk.shape == (part, dims)
    moore_walk: Matrix[np.int64] = np.empty((full, dims), dtype=np.int64)
    for i in prange(part):
        row: Vector[np.uint64] = hilbert_walk[i, :]
        z, y, x = row
        j = i
        moore_walk[j] = np.asarray((side - 1 - x, y, z))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part
        moore_walk[j] = np.asarray((side - 1 - x, z, y + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 2
        moore_walk[j] = np.asarray((side - 1 - x, z + side, y + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 3
        moore_walk[j] = np.asarray((side - 1 - x, side - 1 - y + side, side - 1 - z))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 4
        moore_walk[j] = np.asarray((x + side, side - 1 - y + side, z))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 5
        moore_walk[j] = np.asarray((x + side, side - 1 - z + side, y + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 6
        moore_walk[j] = np.asarray((x + side, side - 1 - z, y + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 7
        moore_walk[j] = np.asarray((x + side, y, side - 1 - z))
    return moore_walk


@njit(parallel=True)
def get_3d_moore_walk_free(dims: int, bits: int, hilbert_walk: Matrix[np.uint64], hilbert_flips: Vector[np.bool_]):
    assert dims == 3
    full_side = 1 << bits
    full = full_side**dims
    side = full_side // 2
    part = full // 8
    assert hilbert_walk.shape == (part, dims)
    assert hilbert_flips.shape == (8,)
    moore_walk: Matrix[np.int64] = np.empty((full, dims), dtype=np.int64)
    for i in prange(part):
        row: Vector[np.uint64] = hilbert_walk[i, :]
        z, y, x = row
        j = i
        if not hilbert_flips[0]:
            moore_walk[j] = np.asarray((side - 1 - x, y, z))
        else:
            moore_walk[j] = np.asarray((side - 1 - y, x, z))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part
        if not hilbert_flips[1]:
            moore_walk[j] = np.asarray((side - 1 - x, z, y + side))
        else:
            moore_walk[j] = np.asarray((side - 1 - y, z, x + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 2
        if not hilbert_flips[2]:
            moore_walk[j] = np.asarray((side - 1 - x, z + side, y + side))
        else:
            moore_walk[j] = np.asarray((side - 1 - y, z + side, x + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 3
        if not hilbert_flips[3]:
            moore_walk[j] = np.asarray((side - 1 - x, side - 1 - y + side, side - 1 - z))
        else:
            moore_walk[j] = np.asarray((side - 1 - y, side - 1 - x + side, side - 1 - z))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 4
        if not hilbert_flips[4]:
            moore_walk[j] = np.asarray((x + side, side - 1 - y + side, z))
        else:
            moore_walk[j] = np.asarray((y + side, side - 1 - x + side, z))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 5
        if not hilbert_flips[5]:
            moore_walk[j] = np.asarray((x + side, side - 1 - z + side, y + side))
        else:
            moore_walk[j] = np.asarray((y + side, side - 1 - z + side, x + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 6
        if not hilbert_flips[6]:
            moore_walk[j] = np.asarray((x + side, side - 1 - z, y + side))
        else:
            moore_walk[j] = np.asarray((y + side, side - 1 - z, x + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 7
        if not hilbert_flips[7]:
            moore_walk[j] = np.asarray((x + side, y, side - 1 - z))
        else:
            moore_walk[j] = np.asarray((y + side, x, side - 1 - z))
    return moore_walk


@njit(parallel=True)
def get_3d_corner_walk_free(dims: int, bits: int, hilbert_walk: Matrix[np.uint64], hilbert_flips: Vector[np.bool_]):
    assert dims == 3
    full_side = 1 << bits
    full = full_side**dims
    side = full_side // 2
    part = full // 8
    assert hilbert_walk.shape == (part, dims)
    assert hilbert_flips.shape == (8,)
    corner_walk: Matrix[np.int64] = np.empty((full, dims), dtype=np.int64)
    for i in prange(part):
        row: Vector[np.uint64] = hilbert_walk[i, :]
        z, y, x = row
        j = i
        if not hilbert_flips[0]:
            corner_walk[j] = np.asarray((x, z, y))
        else:
            corner_walk[j] = np.asarray((y, z, x))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part
        if not hilbert_flips[1]:
            corner_walk[j] = np.asarray((z, x + side, y))
        else:
            corner_walk[j] = np.asarray((z, y + side, x))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 2
        if not hilbert_flips[2]:
            corner_walk[j] = np.asarray((x + side, y + side, z))
        else:
            corner_walk[j] = np.asarray((y + side, x + side, z))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 3
        if not hilbert_flips[3]:
            corner_walk[j] = np.asarray((z + side, side - 1 - x, side - 1 - y))
        else:
            corner_walk[j] = np.asarray((z + side, side - 1 - y, side - 1 - x))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 4
        if not hilbert_flips[4]:
            corner_walk[j] = np.asarray((side - 1 - z + side, side - 1 - x, y + side))
        else:
            corner_walk[j] = np.asarray((side - 1 - z + side, side - 1 - y, x + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 5
        if not hilbert_flips[5]:
            corner_walk[j] = np.asarray((side - 1 - x, side - 1 - y, z + side))
        else:
            corner_walk[j] = np.asarray((side - 1 - y, side - 1 - x, z + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 6
        if not hilbert_flips[6]:
            corner_walk[j] = np.asarray((side - 1 - x, z + side, side - 1 - y + side))
        else:
            corner_walk[j] = np.asarray((side - 1 - y, z + side, side - 1 - x + side))
    for i in prange(part):
        row = hilbert_walk[i, :]
        z, y, x = row
        j = i + part * 7
        if not hilbert_flips[7]:
            corner_walk[j] = np.asarray((z + side, side - 1 - x + side, side - 1 - y + side))
        else:
            corner_walk[j] = np.asarray((z + side, side - 1 - y + side, side - 1 - x + side))
    return corner_walk


def check_3d_moore_walk_correctness(bits: int = 2):
    dims = 3
    hilbert_walk = get_hilbert_walk(bits - 1, dims)
    moore_walk = get_3d_moore_walk(dims, bits, hilbert_walk)
    n = len(moore_walk)
    assert len({tuple(item) for item in moore_walk}) == n
    for i in range(len(moore_walk)):
        a = moore_walk[i, :]
        b = moore_walk[(i + 1) % n, :]
        assert np.abs(a - b).sum() == 1


def check_3d_moore_walk_free_correctness(bits: int = 2):
    dims = 3
    hilbert_walk = get_hilbert_walk(bits - 1, dims)
    for field in range(2**8):
        flips = np.array([bool((field >> i) & 1) for i in range(8)], dtype=np.bool_)
        moore_walk = get_3d_moore_walk_free(dims, bits, hilbert_walk, flips)
        n = len(moore_walk)
        assert len({tuple(item) for item in moore_walk}) == n
        for i in range(len(moore_walk)):
            a = moore_walk[i, :]
            b = moore_walk[(i + 1) % n, :]
            assert np.abs(a - b).sum() == 1, f"Failed for flips {flips.astype(np.int64)} at index {i}: {a}, {b}"


def check_3d_corner_walk_free_correctness(bits: int = 2):
    dims = 3
    hilbert_walk = get_hilbert_walk(bits - 1, dims)
    for field in range(2**8):
        flips = np.array([bool((field >> i) & 1) for i in range(8)], dtype=np.bool_)
        corner_walk = get_3d_corner_walk_free(dims, bits, hilbert_walk, flips)
        n = len(corner_walk)
        assert len({tuple(item) for item in corner_walk}) == n, f"Failed for flips {flips.astype(np.int64)}"
        assert np.array_equal(corner_walk[0, :], np.full(dims, 0)), f"Failed for flips {flips.astype(np.int64)}"
        assert np.array_equal(corner_walk[-1, :], np.full(dims, (1 << bits) - 1)), (
            f"Failed for flips {flips.astype(np.int64)}"
        )
        for i in range(len(corner_walk) - 1):
            a = corner_walk[i, :]
            b = corner_walk[i + 1, :]
            assert np.abs(a - b).sum() == 1, f"Failed for flips {flips.astype(np.int64)} at index {i}: {a}, {b}"


@njit(parallel=True)
def randomly_flip_colors(colors: Matrix[StandardInt | np.uint64], color_value_limit: int) -> None:
    assert colors.shape[-1] == 3
    assert color_value_limit > 0
    if np.random.randint(2):
        colors[:, 0] = color_value_limit - 1 - colors[:, 0]
    if np.random.randint(2):
        colors[:, 1] = color_value_limit - 1 - colors[:, 1]
    if np.random.randint(2):
        colors[:, 2] = color_value_limit - 1 - colors[:, 2]


@cache
def get_hilbert_walk(bits: int, dims: int) -> Matrix[np.uint64]:
    if bits == 0:
        return np.zeros((1, dims), dtype=np.uint64)
    return decode(np.arange(1 << (bits * dims)), dims, bits)


def get_hilbert_walk_1_bit_lower(bits: int, dims: int):
    return get_hilbert_walk(bits - 1, dims)


def generate_moore_colors_walk(seed: int, bits: int) -> Matrix[np.float64]:
    set_seed(seed)
    dims = 3
    hilbert_walk = get_hilbert_walk_1_bit_lower(bits, dims)
    hilbert_flips = np.random.randint(2, size=(8,), dtype=np.bool_)
    colors_walk = get_3d_moore_walk_free(dims=dims, bits=bits, hilbert_walk=hilbert_walk, hilbert_flips=hilbert_flips)
    randomly_flip_colors(colors_walk, 1 << bits)
    permutation = np.random.permutation(3)
    colors_walk = colors_walk[:, permutation]
    n = len(colors_walk)
    shift = np.random.randint(n)
    colors_walk = np.roll(colors_walk, shift=shift, axis=0)
    if np.random.randint(2):
        colors_walk = colors_walk[::-1]
    return colors_walk.copy() / (1 << bits)


def generate_corner_colors_walk(seed: int, bits: int) -> Matrix[np.float64]:
    set_seed(seed)
    dims = 3
    hilbert_walk = get_hilbert_walk_1_bit_lower(bits, dims)
    hilbert_flips = np.random.randint(2, size=(8,), dtype=np.bool_)
    colors_walk = get_3d_corner_walk_free(dims=dims, bits=bits, hilbert_walk=hilbert_walk, hilbert_flips=hilbert_flips)
    permutation = np.random.permutation(3)
    colors_walk = colors_walk[:, permutation]
    return colors_walk.copy() / (1 << bits)


def make_2d_color_gradient(
    canvas_shape: tuple[int, int],
    start_color0: RealSequence,
    end_color0: RealSequence,
    start_color1: RealSequence,
    end_color1: RealSequence,
):
    m, n = canvas_shape
    color_width = len(start_color0)
    assert color_width == len(end_color0) == len(start_color1) == len(end_color1) == 3
    color_dtype = type(at1(start_color0, 0))
    assert color_dtype == type(end_color0[0]) == type(start_color1[0]) == type(end_color1[0])  # noqa: E721
    gradient = np.zeros((m, n, color_width), dtype=color_dtype)
    for i in range(color_width):
        gradient[:, :, i] = (
            np.linspace(start_color0[i], end_color0[i], n)[np.newaxis, :]
            + np.linspace(start_color1[i], end_color1[i], m)[:, np.newaxis]
        )
    return gradient


def make_2d_color_gradient_moore_walk(
    n: int, start_color0: RealSequence, end_color0: RealSequence, start_color1: RealSequence, end_color1: RealSequence
):
    assert is_power_of_two(n), "n must be a power of 2"
    canvas_shape = (n, n)
    moore_walk = np.asarray(create_2d_moore_curve_walk(n))
    gradient = make_2d_color_gradient(canvas_shape, start_color0, end_color0, start_color1, end_color1)
    colors_walk = gradient[moore_walk[:, 0], moore_walk[:, 1]]
    return colors_walk


def edge_axis_from_corners(
    start_corner: RealSequence | Vector[np.uint64], end_corner: RealSequence | Vector[np.uint64]
):
    start = np.asarray(start_corner)
    end = np.asarray(end_corner)
    diffs = np.abs(start - end)
    return int(np.argmax(diffs))


def orientation_bit_from_corners(start_corner: RealSequence | Vector[np.uint64], edge_axis: int, max_coord: int):
    start = np.asarray(start_corner)
    # Count inversions on the two non-edge axes
    mask = np.not_equal(np.arange(3), edge_axis)
    return int(np.count_nonzero(np.equal(start[mask], max_coord)) & 1)


def transform_hilbert_curve(
    hilbert: Matrix[np.uint64],  # (N,3) canonical curve
    start_corner: RealSequence | Vector[np.uint64],  # (sx,sy,sz) ∈ {0,max_coord}
    end_corner: RealSequence | Vector[np.uint64] | None = None,  # optional, adjacent to start
    edge_axis: int | None = None,  # optional override
    orientation_bit: int | None = None,
):
    """
    Returns a transformed Hilbert curve with arbitrary start corner,
    adjacent end corner, and correct orientation.

    All operations are vectorized NumPy ops.

    Example usage:

    hilbert: canonical (N,3) numpy array

    start_corner = (255, 0, 255)
    end_corner   = (255, 255, 255)

    curve = transform_hilbert_curve(
        hilbert,
        start_corner=start_corner,
        end_corner=end_corner,
    )

    curve[0]  == start_corner
    curve[-1] == end_corner
    """

    h = hilbert

    max_coord = int(h.max())

    start_corner = np.asarray(start_corner, dtype=h.dtype)

    # ---- Determine edge axis if not supplied
    if edge_axis is None:
        if end_corner is None:
            raise ValueError("Must supply end_corner or edge_axis")
        edge_axis = edge_axis_from_corners(start_corner, end_corner)

    # ---- Determine orientation bit if not supplied
    if orientation_bit is None:
        orientation_bit = orientation_bit_from_corners(start_corner, edge_axis, max_coord)

    # ---- 1. Axis inversion so start_corner maps to (0,0,0)
    invert_mask = np.equal(start_corner, max_coord)
    if np.any(invert_mask):
        h = h.copy()
        h[:, invert_mask] = max_coord - h[:, invert_mask]

    # ---- 2. Axis permutation
    # We need to construct a gather index array 'perm' such that:
    # h_new[:, i] = h_old[:, perm[i]]

    perm = np.zeros(3, dtype=int)

    # The canonical main flow is along axis 0.
    # We want this flow to end up on 'edge_axis'.
    perm[edge_axis] = 0

    # Handle the remaining axes (canonical axes 1 and 2)
    remaining = [i for i in range(3) if i != edge_axis]

    if orientation_bit == 0:
        perm[remaining[0]] = 1
        perm[remaining[1]] = 2
    else:
        # Swap the source axes for the remaining dimensions
        perm[remaining[0]] = 2
        perm[remaining[1]] = 1

    h = h[:, perm]

    return h
