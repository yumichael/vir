# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
#   kernelspec:
#     display_name: vir (3.15.2)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Image-guided Hamiltonian cycle video
#
# Construct a minimum-cost grid-tree-induced cycle using image colors, local
# orientations and optional segmentation labels. The guide determines the
# geometry; an independent image of the output size can supply the palette.
# Use a named image spec such as `specs.bismuth_specs` to load a guide by path.
#
# Use double_pixels=True for a native-resolution guide (2048x2048 gives
# 4096x4096 output). Already doubled guides are detected automatically.
# Orientation scales are box-filter radii in analysis pixels. Each objective
# is normalized by its largest absolute splice cost. Set noise_weight=0
# for the unperturbed optimum; seed controls the optional perturbation.
#
# Segmentation is an optional integer NumPy label map at tree or output size.
# Set segmentation_weight > 0 to discourage boundary crossings.
# For connected tree-size regions and segmentation alone, there are exactly
# twice the number of regions minus two boundary crossings.

# %%
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from vir.systems.grid_trees.cycle_video import (
    ImageGuidedCycleSpec,
    ImageSpec,
    VideoSettings,
    prepare_cycle_image,
    save_cycle_video,
)
from vir.systems.grid_trees.cycle_video.cycle import cycle_ranks

import cycle_video_specs as specs

# %%
# A small synthetic example runs without any external files.
y, x = np.mgrid[-1:1:256j, -1:1:256j]
radius = np.hypot(x, y)
angle = np.arctan2(y, x)
guide = np.stack(
    (
        0.5 + 0.5 * np.cos(24 * radius + 4 * angle),
        0.5 + 0.5 * np.cos(16 * radius - 3 * angle),
        0.5 + 0.5 * np.sin(8 * angle),
    ),
    axis=-1,
)
guide = specs.handdrawn_squares_image_specs
# segmentation = np.load('labels.npy')
segmentation = None
image = None  # Or a separate RGB image of the output dimensions.
spec = ImageGuidedCycleSpec(
    name='Image guided',
    guide=guide,
    double_pixels=False,
    color_weight=0.0,
    orientation_weight=1.0,
    orientation_scales=(2, 8, 32),
    segmentation_weight=0.0,
    segmentation=segmentation,
    noise_weight=0.0,
    seed=0,
)

# %%
prepared = prepare_cycle_image(image, tree_specs=spec)
moore = prepare_cycle_image(prepared.pixels)
h, w = prepared.pixels.shape[:2]
ranks = cycle_ranks(prepared.walk, w).reshape(h, w)
fig, axes = plt.subplots(1, 2, figsize=(10, 5))
axes[0].imshow(prepared.pixels)
axes[0].set_title('Starting image')
axes[1].imshow(ranks, cmap='twilight')
axes[1].set_title('Image-guided cycle rank')
for ax in axes:
    ax.axis('off')
plt.show()

# %% [markdown]
# Compare equal fractional displacements with a standard Moore cycle.
# The Moore baseline requires square power-of-two output dimensions.

# %%
fractions = (0.01, 0.1, 0.25, 0.5)
fig, axes = plt.subplots(2, len(fractions), figsize=(14, 7))
for row, (label, cycle) in enumerate((('Guided', prepared), ('Moore', moore))):
    ordered = cycle.pixels.reshape(-1, 3)[cycle.walk]
    for column, fraction in enumerate(fractions):
        shifted = np.empty_like(ordered)
        shifted[cycle.walk] = np.roll(ordered, round(len(ordered) * fraction), axis=0)
        axes[row, column].imshow(shifted.reshape(h, w, 3))
        axes[row, column].set_title(f'{label}: {fraction:.0%}')
        axes[row, column].axis('off')
plt.show()

# %% [markdown]
# ## Encode
#
# Output names follow the cycle video notebook: starting image label and
# cycle label separated by ` | `, followed by easing, FPS, and frame count.
# The guide supplies the image label when image is None. With an independent
# starting image, the guide label is included in the cycle label.
# File paths use their stems; named image specs use their names.
# Set the guide/image labels explicitly for in-memory images. Customize the
# output filename manually to distinguish different objective settings.
# Use a new output filename for each encode (FFmpeg required).

# %%
ffmpeg = 'ffmpeg'
settings = VideoSettings(
    fps=60,
    frame_count=512,
    codec='hevc',
    pixel_format=None,
    quality=None,
    easing_exponent=6,
)


def source_label(source: ImageSpec | None) -> str | None:
    if isinstance(source, (str, Path)):
        return Path(source).stem
    if isinstance(source, dict):
        return source.get('name')
    return None


guide_label = source_label(spec['guide']) or 'Synthetic guide'  # Edit for a different in-memory guide.
image_label = guide_label if image is None else source_label(image) or 'image'  # Edit for an in-memory image.
cycle_label = '(guided)' if image is None else f'{guide_label} (guided)'

extension = '.mov' if settings.codec == 'prores4444' else '.mp4'


def simplify_number(x):
    if int(x) == x:
        return int(x)
    return x


file_name = (
    f'{image_label} | {cycle_label} '
    f'ease={settings.easing_exponent} fps={settings.fps} fc={settings.frame_count} '
    f'w=({simplify_number(spec['color_weight'])},{simplify_number(spec['orientation_weight'])},{simplify_number(spec['segmentation_weight'])},{simplify_number(spec['noise_weight'])}){extension}'
)
output = Path('~/gdrive/archive/art/vir output/cycle video/guided') / file_name
print(output)

# %%
save_cycle_video(prepared, output, settings, ffmpeg=ffmpeg, show_progress=True)

# %%
