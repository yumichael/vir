from collections.abc import Iterable
from functools import cache
from typing import cast, overload

import numpy as np

from vir.core.base.meta import validate_instance
from vir.core.base.misc import set_seed
from vir.core.base.numeric_types import Array, Matrix, StandardFloat, StandardInt, Vector
from vir.core.color.arrays import ColorArray
from vir.core.color.conversions import convert_colors
from vir.core.color.properties import ColorProperty, get_color_property
from vir.core.color.representations import ColorRepresentation


def format_image(image: Array[StandardFloat | StandardInt]):
    return np.clip(image * 256.0, 0, 255).astype(np.uint8)


def format_image_255(image: Array[StandardFloat]):
    return np.clip(np.round(image * 255.0), 0, 255).astype(np.uint8)


def format_image_with_cmap(image: Array[StandardFloat], cmap: str):
    import matplotlib.pyplot as plt

    if cmap == 'gray' and 1.0 not in image:
        return format_image(image)
    return format_image_255(plt.get_cmap(cmap)(image)[..., :3])


@overload
def flatten_rgb(rgb: Matrix[np.uint8 | np.uint64 | StandardInt]) -> Vector[np.int64]: ...


@overload
def flatten_rgb(rgb: Array[np.uint8 | np.uint64 | StandardInt]) -> Array[np.int64] | np.int64: ...


def flatten_rgb(rgb: Array[np.uint8 | np.uint64 | StandardInt]) -> Array[np.int64] | np.int64:
    rgb = rgb.astype(np.int64)
    # Indexing the final channel axis yields a scalar for a single RGB triple.
    return cast(Array[np.int64] | np.int64, rgb[..., 0] * (256 * 256) + rgb[..., 1] * 256 + rgb[..., 2])


@cache
def get_all_rgb_colors(color_bits: int) -> Matrix[np.int64]:
    colors_size = 1 << (color_bits * 3)
    all_rgb_grid = np.mgrid[0 : 2**color_bits, 0 : 2**color_bits, 0 : 2**color_bits]
    return cast(Matrix[np.int64], np.moveaxis(all_rgb_grid, 0, -1).reshape(colors_size, 3))


def sort_colors_generalized(
    colors: ColorArray, attributes_array: Matrix[StandardFloat | StandardInt], sort_indices: Iterable[int]
) -> ColorArray:
    sort_keys = [attributes_array[:, idx] for idx in reversed(list(sort_indices))]
    return ColorArray(colors.values[np.lexsort(sort_keys)], colors.representation)


def get_colorspace_cycle_color_walks(seed: int, rgb_colors: ColorArray, wraps: Iterable[int]) -> dict[str, ColorArray]:
    validate_instance(rgb_colors, ColorArray, "rgb_colors must be a ColorArray")
    if rgb_colors.representation is not ColorRepresentation.SRGB:
        raise ValueError("rgb_colors must use the sRGB representation")
    if rgb_colors.values.ndim != 2:
        raise ValueError("rgb_colors must contain a one-dimensional color walk")

    set_seed(seed)
    keys = np.random.random(len(rgb_colors.values))
    rgb_colors = ColorArray(rgb_colors.values[np.lexsort([keys])], rgb_colors.representation)
    is_gray = np.equal(get_color_property(rgb_colors, ColorProperty.SRGB_CHROMA), 0.0)
    output: dict[str, ColorArray] = {}
    oklch = convert_colors(rgb_colors, ColorRepresentation.OKLCH).values
    oklch[..., 2][is_gray] = np.random.random(np.count_nonzero(is_gray))
    for wrap in wraps:
        wrap_indices = np.random.randint(wrap, size=len(rgb_colors.values))
        oklch_wrapped = np.concatenate((oklch, wrap_indices[..., None]), axis=-1)
        output[f'okh{wrap if wrap > 1 else ""}'] = sort_colors_generalized(rgb_colors, oklch_wrapped, [3, 2])
    for key, walk in output.items():
        shift = np.random.randint(len(rgb_colors.values))
        output[key] = ColorArray(np.roll(walk.values, shift=shift, axis=0), walk.representation)
    return output


def create_full_colorspace_cycle_color_walks(wraps: Iterable[int]):
    arr = np.arange(256, dtype=np.uint8)
    R, G, B = np.meshgrid(arr, arr, arr, indexing='ij')
    rgb_flat = np.stack((R, G, B), axis=-1).reshape(-1, 3)
    rgb_norm = rgb_flat.astype(np.float64) / 255.0
    return get_colorspace_cycle_color_walks(
        seed=0,
        rgb_colors=ColorArray(rgb_norm, ColorRepresentation.SRGB),
        wraps=wraps,
    )
