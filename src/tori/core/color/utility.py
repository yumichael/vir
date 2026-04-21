from functools import cache

import matplotlib.pyplot as plt
import numpy as np

import colour

from tori.core.base.math import sawtooth, set_seed


def format_image(image):
    return np.clip(image * 256.0, 0, 255).astype(np.uint8)


def format_image_255(image):
    return np.clip(np.round(image * 255.0), 0, 255).astype(np.uint8)


def format_image_with_cmap(image, cmap):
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


def sort_colors_generalized(rgb_array, attributes_array, sort_indices):
    sort_keys = [attributes_array[:, idx] for idx in reversed(list(sort_indices))]
    return rgb_array[np.lexsort(sort_keys)]


def get_colorspace_cycle_color_walks(seed, rgb_colors, wraps):
    """rgb_colors should be (N,3) or (N,4) float in [0,1]."""
    assert len(rgb_colors.shape) == 2
    assert rgb_colors.shape[1] in (3, 4)
    set_seed(seed)
    keys = np.random.random(len(rgb_colors))
    rgb_colors = rgb_colors[np.lexsort([keys])]
    is_gray = (
        (rgb_colors[..., 0] == rgb_colors[..., 1]) &
        (rgb_colors[..., 1] == rgb_colors[..., 2])
    )
    output = {}
    xyz = colour.sRGB_to_XYZ(rgb_colors)
    oklab = colour.XYZ_to_Oklab(xyz)
    oklch = colour.Oklab_to_Oklch(oklab)
    oklch[..., 2][is_gray] = np.random.rand(256) * 360.0
    for wrap in wraps:
        wrap_indices = np.random.randint(wrap, size=len(rgb_colors))
        oklch_wrapped = np.concatenate((oklch, wrap_indices[..., None]), axis=-1)
        output[f'okh{wrap if wrap > 1 else ""}'] = sort_colors_generalized(
            rgb_colors, oklch_wrapped, [3, 2]
        )
    for key, walk in output.items():
        shift = np.random.randint(len(rgb_colors))
        output[key] = np.roll(walk, shift=shift, axis=0)
    return output


def create_full_colorspace_cycle_color_walks(wraps):
    arr = np.arange(256, dtype=np.uint8)
    R, G, B = np.meshgrid(arr, arr, arr, indexing='ij')
    rgb_flat = np.stack((R, G, B), axis=-1).reshape(-1, 3)
    rgb_norm = rgb_flat.astype(np.float64) / 255.0
    return get_colorspace_cycle_color_walks(seed=0, rgb_colors=rgb_norm, wraps=wraps)


def upscale_image(image_path, scale_factor, output_path):
    from PIL import Image
    with Image.open(image_path) as img:
        w, h = img.size
        upscaled = img.resize((w * scale_factor, h * scale_factor), Image.NEAREST)
        upscaled.save(output_path)
