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

from vir.systems.grid_trees.cycle_video import (
    CyclePathSpec,
    CycleSpec,
    CycleTreeSpec,
    VideoSettings,
    prepare_cycle_image,
    save_cycle_video,
)

# %% [markdown]
# ## Choose the image and cycle
#
# - **Generate all-RGB.** Leave `image = None` and set `tree_shape` and `seed`. Each pixel dimension is twice its tree dimension. Set `tree_shape=(2048, 2048)` to use all $2^{24}$ RGB colors at 4096x4096.
# - **Use an existing image.** Set `image` to a path, a Pillow image, or a NumPy array and set `image_name` to the name you want in the filename.
# - **Recover a traversal from an all-RGB reference.** Set `image = None` and `tree_specs = Path("reference.png")` to animate the reference along its own recovered traversal. You can also assign a Pillow image or NumPy array directly to `tree_specs`. Use `CyclePathSpec(name="My traversal", path=Path("reference.png"), require_cycle=True)` to name a file reference and require a closed cycle. The reference must preserve the exact Vir 3-D Moore RGB palette in a lossless image. You can supply a different starting `image` of the same dimensions. For an open path, pixel shifts wrap from one endpoint to the other.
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
    seed=5,
)

# %%
size = 2048
cyclone_params = CycleTreeSpec(
    name="Cyclone",
    tree_shape=(size, size),
    seed=137,
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=2,
    cloudy=1.0,
    force_grow=10.0,
    spiral_factor=10.0,
)

# %%
size = 2048
cyclone2_params = CycleTreeSpec(
    name="Cyclone2",
    tree_shape=(size, size),
    seed=137,
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=2,
    cloudy=1.0,
    force_grow=0.0,
    spiral_factor=10.0,
)

# %%
size = 2048
vortex01_params = CycleTreeSpec(
    name="Vortex 0.1",
    tree_shape=(size, size),
    seed=137,
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=20,
    cloudy=0.5,
    force_grow=0.0,
    spiral_factor=0.1,
)

# %%
size = 2048
vortex04_params = CycleTreeSpec(
    name="Vortex 0.4",
    tree_shape=(size, size),
    seed=137,
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=20,
    cloudy=0.5,
    force_grow=0.0,
    spiral_factor=0.4,
)

# %%
magic_spiral_params = CyclePathSpec(
    name="Magic Spiral",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/copies of the best/radial/4096x4096 @cycle_moore(seed=0137,select_priority=-1,invert_distance_diffs=False,p='radial',starts_count=1,previous_count=2,cloudy=1.0,force_grow=10.0,spiral_factor=10.0).png"
    ),
    require_cycle=True,
)

# %%
magic_spiral_2_params = CyclePathSpec(
    name="Magic Spiral 2",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/copies of the best/radial/s0237 @cycle_moore(seed=0237,select_priority=-1,invert_distance_diffs=False,p='radial',starts_count=25,previous_count=10,cloudy=10.0,force_grow=10.0,radial_spiral=10.0,original_start=True,initial_behavior='average').png"
    ),
    require_cycle=True,
)

# %%
image = """~/gdrive/archive/art/ai generated/Gemini_Generated_Image_4r4qbq4r4qbq4r4q.2.png"""  # e.g. Path('~/Pictures/source.png') or an existing image array
image_name = "Bismuth"
tree_specs = magic_spiral_2_params  # or Path("reference.png") with image = None
use_moore = False

# %%
cycle_image = prepare_cycle_image(image, tree_specs=tree_specs, use_moore=use_moore)
view(cycle_image.pixels)
plt.title("Video starting image")

# Place the Moore RGB color walk on the same spatial cycle used by the video.
pixel_count = len(cycle_image.walk)
color_bits = min(8, ((pixel_count - 1).bit_length() + 2) // 3)


def preview_color_seed(specs: CycleSpec | None) -> int:
    return specs.get("seed", 0) if isinstance(specs, dict) else 0


color_seed = preview_color_seed(tree_specs)
moore_colors = format_image(generate_moore_colors_walk(color_seed, color_bits))
if len(moore_colors) != pixel_count:
    moore_colors = moore_colors[np.arange(pixel_count, dtype=np.int64) * len(moore_colors) // pixel_count]
view(copy_colors_using_walk(moore_colors, cycle_image.pixels.shape[:2], cycle_image.walk))
plt.title("Cycle Moore RGB")
del moore_colors

# %% [markdown]
# ## Encode
#
# Use `hevc` with `.mp4` or `.mov` for Apple-compatible HEVC. The image must be at least 16 pixels on each side. Pixel formats are `yuv420p` and `yuv420p10le`. Quality is CRF from 0 to 51, with a default of 18.
#
# Use `prores4444` with `.mov`. Pixel formats are `yuv444p10le` and `yuva444p10le`. Leave quality unset for profile defaults, or set qscale from 1 to 31. Lower values give higher quality for both encoders.
#
# Output names join `image_name` and the cycle label with ` | ` when both are supplied. The cycle label is the tree name, the reference name or file stem, or `(Moore)` for the standard spatial curve. Set `image_name` for Moore even if you generate the starting image from tree specs.
#
# The encode cell reports FFmpeg's encoded frame count. The output path appears when the file is ready.
#
# The easing exponent is `6` for the backup notebook's acceleration and deceleration, or `1` for linear sampling. The last-to-first transition finishes the traversal. Use a new output filename for each encode.

# %%
ffmpeg = "ffmpeg"
settings = VideoSettings(
    fps=60,
    frame_count=512,
    codec="hevc",
    pixel_format=None,
    quality=None,
    easing_exponent=6,
)


def video_filename(
    *,
    image: object,
    image_name: str | None,
    tree_specs: CycleSpec | None,
    use_moore: bool,
    settings: VideoSettings,
) -> str:
    standard_moore = use_moore and (tree_specs is None or (isinstance(tree_specs, dict) and "path" not in tree_specs))
    if (image is not None or standard_moore) and not image_name:
        raise ValueError("Set image_name when supplying an image or using a Moore curve.")

    cycle_name = None
    if standard_moore:
        cycle_name = "(Moore)"
    elif isinstance(tree_specs, (str, Path)):
        cycle_name = Path(tree_specs).stem
    elif isinstance(tree_specs, dict):
        cycle_name = tree_specs.get("name")
    stem = " | ".join(part for part in (image_name, cycle_name) if part) or "cycle_video"
    extension = ".mov" if settings.codec == "prores4444" else ".mp4"
    return f"{stem} ease={settings.easing_exponent} fps={settings.fps} fc={settings.frame_count}{extension}"


file_name = video_filename(
    image=image,
    image_name=image_name,
    tree_specs=tree_specs,
    use_moore=use_moore,
    settings=settings,
)
output = Path("~/gdrive/archive/art/vir output/hamiltonian_cycle") / file_name

# %%
save_cycle_video(cycle_image, output, settings, ffmpeg=ffmpeg, show_progress=True)

# %%
