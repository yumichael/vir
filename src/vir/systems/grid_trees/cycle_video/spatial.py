"""Area resampling on a rectangular pixel grid and its transpose."""

import numpy as np
from numba import njit

from vir.core.base.numeric_types import Array3D, Matrix, StandardFloat, at1, at2
from vir.systems.grid_trees.cycle_video.motion import Permutation

type Shape = tuple[int, int]
type RGB = Matrix[np.uint8 | StandardFloat]


def validate_resolution(source: Shape, target: Shape) -> None:
    if any(type(side) is not int or not 1 <= side <= full for side, full in zip(target, source, strict=True)):
        raise ValueError(f'Resolution {target} must fit inside {source} with positive integer dimensions.')


@njit(inline='always')
def _overlap(start: int, stop: int, pixel: int, scale: int) -> int:
    return min(stop, (pixel + 1) * scale) - max(start, pixel * scale)


@njit
def reduce_area(
    pixels: RGB,
    source: Shape,
    target: Shape,
    first: int,
    output: Matrix[np.float32],
    permutation: Permutation = None,
    difference: bool = False,
) -> None:
    """Reduce a contiguous tile of output cells directly from a gathered image."""
    height, width = source
    rows, cols = target
    area = float(height * width)
    for local in range(len(output)):
        row, col = divmod(first + local, cols)
        top, bottom = row * height, (row + 1) * height
        left, right = col * width, (col + 1) * width
        red = green = blue = 0.0
        for y in range(top // rows, (bottom - 1) // rows + 1):
            vertical = float(_overlap(top, bottom, y, rows))
            for x in range(left // cols, (right - 1) // cols + 1):
                weight = vertical * _overlap(left, right, x, cols)
                raster = y * width + x
                index = raster if permutation is None else int(at1(permutation, raster))
                r = float(at2(pixels, index, 0))
                g = float(at2(pixels, index, 1))
                b = float(at2(pixels, index, 2))
                if difference:
                    r -= float(at2(pixels, raster, 0))
                    g -= float(at2(pixels, raster, 1))
                    b -= float(at2(pixels, raster, 2))
                red += weight * r
                green += weight * g
                blue += weight * b
        output[local, 0] = red / area
        output[local, 1] = green / area
        output[local, 2] = blue / area


@njit
def add_area_adjoint(
    reduced: Matrix[np.float32],
    source: Shape,
    target: Shape,
    first: int,
    output: Matrix[np.float32],
    permutation: Permutation = None,
    difference: bool = False,
) -> None:
    """Accumulate the transpose of the corresponding tiled forward operator."""
    height, width = source
    rows, cols = target
    area = float(height * width)
    for local in range(len(reduced)):
        row, col = divmod(first + local, cols)
        top, bottom = row * height, (row + 1) * height
        left, right = col * width, (col + 1) * width
        for y in range(top // rows, (bottom - 1) // rows + 1):
            vertical = float(_overlap(top, bottom, y, rows))
            for x in range(left // cols, (right - 1) // cols + 1):
                weight = vertical * _overlap(left, right, x, cols) / area
                raster = y * width + x
                index = raster if permutation is None else int(at1(permutation, raster))
                if difference and index == raster:
                    continue
                for channel in range(3):
                    change = weight * float(at2(reduced, local, channel))
                    output[index, channel] += change
                    if difference:
                        output[raster, channel] -= change


def area_average(image: Array3D[np.uint8 | StandardFloat], resolution: Shape) -> Array3D[np.float32]:
    """Return exact box-overlap averages, including for noninteger scale factors."""
    shape = image.shape[:2]
    validate_resolution(shape, resolution)
    if resolution == shape:
        return image.astype(np.float32)
    rows, cols = resolution
    result = np.empty((rows, cols, 3), dtype=np.float32)
    reduce_area(image.reshape(-1, 3), shape, resolution, 0, result.reshape(-1, 3))
    return result


def area_adjoint(image: Array3D[np.float32], resolution: Shape) -> Array3D[np.float32]:
    """Apply the transpose of area_average from the reduced image to resolution."""
    validate_resolution(resolution, image.shape[:2])
    result = np.zeros((*resolution, 3), dtype=np.float32)
    add_area_adjoint(image.reshape(-1, 3), resolution, image.shape[:2], 0, result.reshape(-1, 3))
    return result
