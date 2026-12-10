from itertools import permutations, product

import numpy as np
from numba import njit

from vir.core.algorithms.spacefill import generate_moore_colors_walk, get_3d_moore_walk_free, get_hilbert_walk
from vir.core.base.math import is_power_of_two
from vir.core.base.numeric_types import Array3D, Matrix, Vector, at1, at2, at3
from vir.core.color.color_utilities import format_image


@njit
def _pixel_by_color(pixels: Matrix[np.uint8], bits: int) -> Array3D[np.int32]:
    side = 1 << bits
    scale = 256 // side
    lookup = np.full((side, side, side), -1, dtype=np.int32)
    for pixel in range(len(pixels)):
        r = int(at2(pixels, pixel, 0))
        g = int(at2(pixels, pixel, 1))
        b = int(at2(pixels, pixel, 2))
        if (r | g | b) & (scale - 1):
            raise ValueError('The reference must use the exact Vir RGB palette for its pixel count.')
        r, g, b = r // scale, g // scale, b // scale
        if at3(lookup, r, g, b) != -1:
            raise ValueError('Each palette color must appear exactly once in the reference image.')
        lookup[r, g, b] = pixel
    return lookup


@njit
def _pack_colors(colors: Matrix[np.int64], bits: int) -> Vector[np.int32]:
    packed = np.empty(len(colors), dtype=np.int32)
    for i in range(len(colors)):
        r, g, b = int(at2(colors, i, 0)), int(at2(colors, i, 1)), int(at2(colors, i, 2))
        packed[i] = (r << (2 * bits)) | (g << bits) | b
    return packed


@njit(inline='always')
def _pixel(lookup: Array3D[np.int32], color: int, bits: int) -> int:
    mask = (1 << bits) - 1
    return int(at3(lookup, color >> (2 * bits), (color >> bits) & mask, color & mask))


@njit
def _octant_gap(
    lookup: Array3D[np.int32],
    colors: Vector[np.int32],
    start: int,
    stop: int,
    bits: int,
    width: int,
) -> int:
    """Return the index after a missing edge, -1 for none, or -2 for multiple."""
    previous = _pixel(lookup, int(at1(colors, start - 1)), bits)
    gap = -1
    for i in range(start, stop):
        pixel = _pixel(lookup, int(at1(colors, i)), bits)
        row, col = divmod(pixel, width)
        previous_row, previous_col = divmod(previous, width)
        if abs(row - previous_row) + abs(col - previous_col) != 1:
            if gap >= 0:
                return -2
            gap = i
        previous = pixel
    return gap


@njit
def _assemble_walk(
    lookup: Array3D[np.int32],
    normal: Vector[np.int32],
    flipped: Vector[np.int32],
    flips: tuple[int, ...],
    bits: int,
    gap: int,
) -> Vector[np.int32]:
    count = len(normal)
    block_size = count // 8
    walk = np.empty(count, dtype=np.int32)
    for octant, flip in enumerate(flips):
        colors = flipped if flip else normal
        for i in range(octant * block_size, (octant + 1) * block_size):
            walk[i] = _pixel(lookup, int(at1(colors, i)), bits)

    if gap >= 0:
        # Start with the earlier raster endpoint of the open path.
        if at1(walk, gap) < at1(walk, gap - 1):
            return np.roll(walk, -gap)
        return np.roll(walk[::-1], gap)

    # Pick a deterministic start and direction for a cycle.
    start = int(walk.argmin())
    if at1(walk, (start + 1) % count) < at1(walk, start - 1):
        return np.roll(walk, -start)
    return np.roll(walk[::-1], start + 1)


def _matching_walks(
    lookup: Array3D[np.int32],
    octant_walks: tuple[Vector[np.int32], Vector[np.int32]],
    bits: int,
    width: int,
    max_gaps: int,
):
    block_size = len(octant_walks[0]) // 8
    alternatives: list[list[tuple[int, int]]] = []
    for octant in range(8):
        start = octant * block_size
        # Both variants of an octant have the same endpoints, so its incoming
        # edge can be checked independently of the previous octant's variant.
        options: list[tuple[int, int]] = []
        for flip, colors in enumerate(octant_walks[:1] if bits == 1 else octant_walks):
            gap = _octant_gap(lookup, colors, start, start + block_size, bits, width)
            if gap == -1 or (gap >= 0 and max_gaps == 1):
                options.append((flip, gap))
        if not options:
            return
        alternatives.append(options)

    for combination in product(*alternatives):
        gaps = [gap for _, gap in combination if gap >= 0]
        if len(gaps) <= max_gaps:
            flips = tuple(flip for flip, _ in combination)
            gap = gaps[0] if gaps else -1
            yield _assemble_walk(lookup, *octant_walks, flips, bits, gap), gap == -1


def reconstruct_moore_walk(
    pixels: Array3D[np.uint8], *, require_cycle: bool = False, moore_seed: int | None = None
) -> tuple[Vector[np.int32], bool]:
    """Recover the seeded color order or infer it from spatial adjacency."""
    height, width = pixels.shape[:2]
    count = height * width
    bits, remainder = divmod(count.bit_length() - 1, 3)
    if min(height, width) < 2 or not is_power_of_two(count) or remainder or not 1 <= bits <= 8:
        raise ValueError('The reference must have 2**(3 * bits) pixels for 1 to 8 RGB bits per channel.')
    lookup = _pixel_by_color(pixels.reshape(-1, 3), bits)
    if moore_seed is not None:
        colors = format_image(generate_moore_colors_walk(moore_seed, bits)) >> (8 - bits)
        return lookup[colors[:, 0], colors[:, 1], colors[:, 2]], True

    hilbert = get_hilbert_walk(bits - 1, 3)
    normal = _pack_colors(get_3d_moore_walk_free(3, bits, hilbert, np.zeros(8, dtype=np.bool_)), bits)
    flipped = _pack_colors(get_3d_moore_walk_free(3, bits, hilbert, np.ones(8, dtype=np.bool_)), bits)

    recovered: tuple[Vector[np.int32], bool] | None = None
    ambiguous = False
    max_gaps = 0 if require_cycle else 1
    for axes in permutations((0, 1, 2)):
        permuted = lookup.transpose(axes)
        for a, b, c in product((1, -1), repeat=3):
            for walk, closed in _matching_walks(permuted[::a, ::b, ::c], (normal, flipped), bits, width, max_gaps):
                if recovered is None or (closed and not recovered[1]):
                    recovered = walk, closed
                    ambiguous = False
                elif closed == recovered[1] and not np.array_equal(walk, recovered[0]):
                    if closed:
                        raise ValueError('The reference image fits multiple distinct Vir Moore cycles.')
                    ambiguous = True
    if ambiguous:
        raise ValueError('The reference image fits multiple distinct Vir Moore paths.')
    if recovered is None:
        traversal = 'cycle' if require_cycle else 'path'
        raise ValueError(f'The reference image does not trace a Vir Moore Hamiltonian {traversal} on its pixel grid.')
    return recovered
