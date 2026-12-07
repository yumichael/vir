# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
#   kernelspec:
#     display_name: vir (3.15.x)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Hamiltonian cycle video
#
# Shift every pixel forward along a single cycle through the image. Run the preparation cell to preview the starting image, then run the encode cell to save one traversal at the original resolution.
#
# FFmpeg with `libx265` and `prores_ks` is required. Set `ffmpeg` to its executable path if it is outside the notebook kernel's PATH.

# %%
from vir.studio import *

from vir.systems.grid_trees.cycle_video import VideoSettings, prepare_cycle_image, save_cycle_video

# %% [markdown]
# ## Choose the image and cycle
#
# - **Generate all-RGB.** Leave `image = None` and set `tree_shape` and `seed`. Each pixel dimension is twice its tree dimension. Set `tree_shape=(2048, 2048)` to use all $2^{24}$ RGB colors at 4096x4096.
# - **Use an image with a grid tree.** Set `image` to a path, a Pillow image, or a NumPy array. Specify `tree_specs`, omitting `tree_shape` to infer it. Both image dimensions must be even. You can add settings such as `p='radial'` using the same tree parameters as the grid-trees play notebook. The default priority is radial.
# - **Use an image with a standard Moore curve.** Set `tree_specs = None`. Supply a square image whose side is a power of two and at least 2.
#
# Arrays can be grayscale, RGB, or RGBA with integer values in `[0, 255]` or floating-point values in `[0, 1]`. Video input uses 8-bit RGB and discards alpha.

# %%
image = None  # e.g. Path('~/Pictures/source.png') or an existing image array
tree_specs = dict(tree_shape=(64, 128), seed=1, p='radial')

# %%
cycle_image = prepare_cycle_image(image, tree_specs=tree_specs)
view(cycle_image.pixels)

# %% [markdown]
# ## Encode
#
# Use `hevc` with `.mp4` or `.mov` for Apple-compatible HEVC. The image must be at least 16 pixels on each side. Pixel formats are `yuv420p` and `yuv420p10le`. Quality is CRF from 0 to 51, with a default of 18.
#
# Use `prores4444` with `.mov`. Pixel formats are `yuv444p10le` and `yuva444p10le`. Leave quality unset for profile defaults, or set qscale from 1 to 31. Lower values give higher quality for both encoders.
#
# The easing exponent is `6` for the backup notebook's acceleration and deceleration, or `1` for linear sampling. The last-to-first transition finishes the traversal. Use a new output filename for each encode.

# %%
output = Path('~/gdrive/archive/art/vir output/hamiltonian_cycle/all_rgb.mp4')
ffmpeg = 'ffmpeg'
settings = VideoSettings(
    fps=60,
    frame_count=480,
    codec='hevc',
    pixel_format=None,
    quality=None,
    easing_exponent=6,
)

# %%
save_cycle_video(cycle_image, output, settings, ffmpeg=ffmpeg)
