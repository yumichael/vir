from functools import cache

import numpy as np

from vir.core.base.misc import set_seed
from vir.core.color.arrays import ColorArray
from vir.core.color.conversions import convert_colors
from vir.core.color.properties import ColorProperty, get_color_property
from vir.core.color.representations import ColorRepresentation


def format_image(image):
    return np.clip(image * 256.0, 0, 255).astype(np.uint8)


def format_image_255(image):
    return np.clip(np.round(image * 255.0), 0, 255).astype(np.uint8)


def format_image_with_cmap(image, cmap):
    import matplotlib.pyplot as plt

    if cmap == 'gray' and 1.0 not in image:
        return format_image(image)
    return format_image_255(plt.get_cmap(cmap)(image)[..., :3])


def flatten_rgb(rgb):
    rgb = rgb.astype(np.int64)
    return rgb[..., 0] * (256 * 256) + rgb[..., 1] * 256 + rgb[..., 2]


@cache
def get_all_rgb_colors(color_bits):
    colors_size = 2 ** (color_bits * 3)
    all_rgb_grid = np.mgrid[0 : 2**color_bits, 0 : 2**color_bits, 0 : 2**color_bits]
    return np.moveaxis(all_rgb_grid, 0, -1).reshape(colors_size, 3)


def sort_colors_generalized(colors: ColorArray, attributes_array, sort_indices) -> ColorArray:
    sort_keys = [attributes_array[:, idx] for idx in reversed(list(sort_indices))]
    return ColorArray(colors.values[np.lexsort(sort_keys)], colors.representation)


def get_colorspace_cycle_color_walks(seed, rgb_colors: ColorArray, wraps) -> dict[str, ColorArray]:
    if not isinstance(rgb_colors, ColorArray):
        raise TypeError("rgb_colors must be a ColorArray")
    if rgb_colors.representation is not ColorRepresentation.SRGB:
        raise ValueError("rgb_colors must use the sRGB representation")
    if rgb_colors.values.ndim != 2:
        raise ValueError("rgb_colors must contain a one-dimensional color walk")

    set_seed(seed)
    keys = np.random.random(len(rgb_colors.values))
    rgb_colors = ColorArray(rgb_colors.values[np.lexsort([keys])], rgb_colors.representation)
    is_gray = get_color_property(rgb_colors, ColorProperty.SRGB_CHROMA) == 0.0
    output: dict[str, ColorArray] = {}
    oklch = convert_colors(rgb_colors, ColorRepresentation.OKLCH).values
    oklch[..., 2][is_gray] = np.random.random(sum(is_gray))
    for wrap in wraps:
        wrap_indices = np.random.randint(wrap, size=len(rgb_colors.values))
        oklch_wrapped = np.concatenate((oklch, wrap_indices[..., None]), axis=-1)
        output[f'okh{wrap if wrap > 1 else ""}'] = sort_colors_generalized(rgb_colors, oklch_wrapped, [3, 2])
    for key, walk in output.items():
        shift = np.random.randint(len(rgb_colors.values))
        output[key] = ColorArray(np.roll(walk.values, shift=shift, axis=0), walk.representation)
    return output


def create_full_colorspace_cycle_color_walks(wraps):
    arr = np.arange(256, dtype=np.uint8)
    R, G, B = np.meshgrid(arr, arr, arr, indexing='ij')
    rgb_flat = np.stack((R, G, B), axis=-1).reshape(-1, 3)
    rgb_norm = rgb_flat.astype(np.float64) / 255.0
    return get_colorspace_cycle_color_walks(
        seed=0,
        rgb_colors=ColorArray(rgb_norm, ColorRepresentation.SRGB),
        wraps=wraps,
    )
