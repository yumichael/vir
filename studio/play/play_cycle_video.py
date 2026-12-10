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
    ImageSpec,
    NamedImageSpec,
    VideoSettings,
    prepare_cycle_image,
    save_cycle_video,
)

# %% [markdown]
# ## Choose the image and cycle
#
# - **Generate all-RGB.** Set `image` to a `CycleTreeSpec` to generate the starting image from that tree. Set `tree_specs` independently to choose the animation cycle. To use the same tree for both, leave `image = None` and set `tree_specs` to the tree. Each pixel dimension is twice its tree dimension. Set `tree_shape=(2048, 2048)` to use all $2^{24}$ RGB colors at 4096x4096.
# - **Use an existing image.** Set `image` to a `NamedImageSpec(name="Bismuth", path=Path("source.png"))`, a path, a Pillow image, or a NumPy array.
# - **Recover a traversal from an all-RGB reference.** Set `image = None` and `tree_specs = Path("reference.png")` to animate the reference along its own recovered traversal. You can also assign a Pillow image or NumPy array directly to `tree_specs`. Use `CyclePathSpec(name="My traversal", path=Path("reference.png"), require_cycle=True)` to name a file reference and require a closed cycle. The reference must preserve the exact Vir 3-D Moore RGB palette in a lossless image. You can supply a different starting `image` of the same dimensions. For an open path, pixel shifts wrap from one endpoint to the other. If you know the original Moore RGB palette seed, set `moore_seed` in the `CyclePathSpec` to animate the exact color order, including any jumps between pixels. Tile Walk uses `moore_seed=0`.
# - **Choose the animation cycle.** Set `use_moore = True` for a standard Moore curve on a square image with a power-of-two side of at least 2. Set it to `False` for the grid-tree cycle on an image with even dimensions. With an existing image, you can omit `tree_shape` to infer it for the grid-tree cycle. For a generated image, keep `tree_specs` in either mode to preserve its color arrangement.
#
# Arrays can be grayscale, RGB, or RGBA with integer values in `[0, 255]` or floating-point values in `[0, 1]`. Video input uses 8-bit RGB and discards alpha.

# %%
size = 2048
handdrawn_squares_specs = CycleTreeSpec(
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
og_lollipops_5_specs = CycleTreeSpec(
    name="OG lollipops 5",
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
og_lollipops_173_specs = CycleTreeSpec(
    name="OG lollipops 173",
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
size = 2048
cyclone_specs = CycleTreeSpec(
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
cyclone2_specs = CycleTreeSpec(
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
vortex01_specs = CycleTreeSpec(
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
vortex04_specs = CycleTreeSpec(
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
magic_spiral_specs = CyclePathSpec(
    name="Magic Spiral",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/copies of the best/radial/4096x4096 @cycle_moore(seed=0137,select_priority=-1,invert_distance_diffs=False,p='radial',starts_count=1,previous_count=2,cloudy=1.0,force_grow=10.0,spiral_factor=10.0).png"
    ),
    require_cycle=True,
)

# %%
magic_spiral_2_specs = CyclePathSpec(
    name="Magic Spiral 2",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/copies of the best/radial/s0237 @cycle_moore(seed=0237,select_priority=-1,invert_distance_diffs=False,p='radial',starts_count=25,previous_count=10,cloudy=10.0,force_grow=10.0,radial_spiral=10.0,original_start=True,initial_behavior='average').png"
    ),
    require_cycle=True,
)

# %%
really_og_lollipops_specs = CyclePathSpec(
    name="Really OG Lollipops",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/copies of the best/og geometric shapes/old moore(seed=0123, p=2.0, starts_count=100, previous_count=10, cloudy=0.2, force_grow=0.001, original_start=True, initial_behavior=average).png"
    ),
    require_cycle=True,
)

# %%
size = 2048
square_zoom_specs = CycleTreeSpec(
    name="Square Zoom",
    tree_shape=(size, size),
    p=np.inf,
    previous_count=2,
    # original_start=True,
    # initial_behavior='average',
    origins=[(size // 2, size // 2)],
    seed=0,
)

# %%
size = 2048
circle_zoom_10_specs = CycleTreeSpec(
    name="Circle Zoom 10",
    tree_shape=(size, size),
    p=2.0,
    previous_count=10,
    # original_start=True,
    # initial_behavior='average',
    origins=[(size // 2, size // 2)],
    seed=0,
)

# %%
size = 2048
circle_zoom_100_specs = CycleTreeSpec(
    name="Circle Zoom 100",
    tree_shape=(size, size),
    p=2.0,
    previous_count=100,
    # original_start=True,
    # initial_behavior='average',
    origins=[(size // 2, size // 2)],
    seed=0,
)

# %%
size = 2048
circle_zoom_1000_specs = CycleTreeSpec(
    name="Circle Zoom 1000",
    tree_shape=(size, size),
    p=2.0,
    previous_count=1000,
    # original_start=True,
    # initial_behavior='average',
    origins=[(size // 2, size // 2)],
    seed=0,
)

# %%
tile_walk_specs = CyclePathSpec(
    name="Tile Walk",
    moore_seed=0,
    path=Path(
        "~/gdrive/archive/art/vir output/(mosaic_shape=(32,32),detailed_shape=(128,128),tiles='squares',order='walk',p=inf,force_grow=0.1,cloudy=0.1,starts_count=1000,previous_count=1,select_priority=0,seed=0002)/(mosaic_shape=(32,32),detailed_shape=(128,128),tiles='squares',order='walk',p=inf,force_grow=0.1,cloudy=0.1,starts_count=1000,previous_count=1,select_priority=0,seed=0002)cycle_moore.png"
    ),
)

# %%
hairy_stone_blocks_specs = CyclePathSpec(
    name='Hairy Stone Blocks',
    path="~/gdrive/archive/art/grid_trees output/moore_systematic1/third iteration, publish/full sized search corner and further explorations/starts_count=25/[textured stone blocks] with cycle/publish copies/[textured stone blocks] 0019-i0013-s0121 @cycle_moore(seed=0121, p=0.5, starts_count=25, previous_count=5, cloudy=0.2, force_grow=0.0, original_start=True, initial_behavior='average').png",
)

# %%
nebula_specs = NamedImageSpec(
    name="Nebula",
    path=Path(
        "~/gdrive/archive/art/vir output/choice copies/(z=(4096,4096),a=0,o='ok_`B',q=0,cd=2,g='f',ss=[(2048,2048)],cj=1e-09,x=0)0m37.6s.png"
    ),
)

# %%
bismuth_specs = NamedImageSpec(
    name="Bismuth",
    path=Path("~/gdrive/archive/art/ai generated/Gemini_Generated_Image_4r4qbq4r4qbq4r4q.2.png"),
)

# %%
dabest_specs = NamedImageSpec(
    name="Dabest",
    path=Path("~/gdrive/mac/art/raytrace/demo/dabest.bmp"),
)

# %%
atrium_specs = NamedImageSpec(
    name="Atrium",
    path=Path("~/gdrive/archive/art/ai generated/Gemini_Generated_Image_z0dufzz0dufzz0du.2.png"),
)

# %%
image = bismuth_specs  # dabest_specs
# tree_specs = CyclePathSpec(
#     **{key: value for key, value in handdrawn_squares_specs.items() if key != 'tree_shape'},
#     tree_shape=(1080 // 2, 1920 // 2),
# )  # or Path("reference.png") with image = None
tree_specs = hairy_stone_blocks_specs
use_moore = False

# %%
cycle_image = prepare_cycle_image(image, tree_specs=tree_specs, use_moore=use_moore)
view(cycle_image.pixels)
plt.title("Video starting image")

# Place the Moore RGB color walk on the same spatial cycle used by the video.
pixel_count = len(cycle_image.walk)
color_bits = min(8, ((pixel_count - 1).bit_length() + 2) // 3)


def preview_color_seed(specs: CycleSpec | None) -> int:
    if specs is None or not isinstance(specs, dict):
        return 0
    if "path" in specs:
        return specs.get("moore_seed", 0)
    return specs.get("seed", 0)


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
# Output names join the starting image label and the cycle label with ` | ` when both are supplied. Labels use the `name` field of a spec or the stem of a plain file path. The standard spatial Moore curve uses `(Moore)` as its cycle label.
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


def source_label(source: ImageSpec | CycleSpec | None) -> str | None:
    if isinstance(source, (str, Path)):
        return Path(source).stem
    if isinstance(source, dict):
        return source.get("name")
    return None


def video_filename(
    *,
    image: ImageSpec | None,
    tree_specs: CycleSpec | None,
    use_moore: bool,
    settings: VideoSettings,
) -> str:
    standard_moore = use_moore and (tree_specs is None or (isinstance(tree_specs, dict) and "path" not in tree_specs))
    image_label = source_label(image)
    cycle_label = source_label(tree_specs)
    if standard_moore:
        if image is None:
            image_label = cycle_label or "all_rgb"
        image_label = image_label or "image"
        cycle_label = "(Moore)"
    stem = " | ".join(part for part in (image_label, cycle_label) if part) or "cycle_video"
    extension = ".mov" if settings.codec == "prores4444" else ".mp4"
    return f"{stem} ease={settings.easing_exponent} fps={settings.fps} fc={settings.frame_count}{extension}"


file_name = video_filename(
    image=image,
    tree_specs=tree_specs,
    use_moore=use_moore,
    settings=settings,
)
output = Path("~/gdrive/archive/art/vir output/hamiltonian_cycle") / file_name
print(output)

# %%
save_cycle_video(cycle_image, output, settings, ffmpeg=ffmpeg, show_progress=True)

# %%
