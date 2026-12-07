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

from vir.systems.grid_trees.cycle_video import CycleTreeSpec, VideoSettings, prepare_cycle_image, save_cycle_video

# %% [markdown]
# ## Choose the image and cycle
#
# - **Generate all-RGB.** Leave `image = None` and set `tree_shape` and `seed`. Each pixel dimension is twice its tree dimension. Set `tree_shape=(2048, 2048)` to use all $2^{24}$ RGB colors at 4096x4096.
# - **Use an existing image.** Set `image` to a path, a Pillow image, or a NumPy array.
# - **Choose the animation cycle.** Set `use_moore = True` for a standard Moore curve on a square image with a power-of-two side of at least 2. Set it to `False` for the grid-tree cycle on an image with even dimensions. With an existing image, you can omit `tree_shape` to infer it for the grid-tree cycle. For a generated image, keep `tree_specs` in either mode to preserve its color arrangement.
#
# Arrays can be grayscale, RGB, or RGBA with integer values in `[0, 255]` or floating-point values in `[0, 1]`. Video input uses 8-bit RGB and discards alpha.

# %%
size = 2048
handdrawn_squares_params = CycleTreeSpec(
    name="Hand-drawn squares",
    tree_shape=(size, size),
    p=np.inf,
    starts_count=100,
    previous_count=5,
    # cloudy=1.0,
    cloudy0=0.67,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=0,
)

# %%
# OG lollipops
size = 2048
og_lollipops_params = CycleTreeSpec(
    name="OG lollipops",
    tree_shape=(size, size),
    p=2.0,
    starts_count=100,
    previous_count=10,
    cloudy=0.2,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=173,
)

# %%
image = None  # e.g. Path('~/Pictures/source.png') or an existing image array
tree_specs = handdrawn_squares_params
use_moore = False

# %%
cycle_image = prepare_cycle_image(image, tree_specs=tree_specs, use_moore=use_moore)
view(cycle_image.pixels)

# %% [markdown]
# ## Encode
#
# Use `hevc` with `.mp4` or `.mov` for Apple-compatible HEVC. The image must be at least 16 pixels on each side. Pixel formats are `yuv420p` and `yuv420p10le`. Quality is CRF from 0 to 51, with a default of 18.
#
# Use `prores4444` with `.mov`. Pixel formats are `yuv444p10le` and `yuva444p10le`. Leave quality unset for profile defaults, or set qscale from 1 to 31. Lower values give higher quality for both encoders.
#
# The encode cell reports FFmpeg's encoded frame count. The output path appears when the file is ready.
#
# The easing exponent is `6` for the backup notebook's acceleration and deceleration, or `1` for linear sampling. The last-to-first transition finishes the traversal. Use a new output filename for each encode.

# %%
ffmpeg = 'ffmpeg'
settings = VideoSettings(
    fps=60,
    frame_count=1024,
    codec='hevc',
    pixel_format=None,
    quality=None,
    easing_exponent=1,
)
base_name = tree_specs.get('name', 'cycle_video') if tree_specs else 'cycle_video'
file_name = base_name + (' (Moore)' if use_moore else '') + (f' ease={settings.easing_exponent}')
output = Path(f'~/gdrive/archive/art/vir output/hamiltonian_cycle/{file_name}.mp4')

# %%
save_cycle_video(cycle_image, output, settings, ffmpeg=ffmpeg, show_progress=True)
