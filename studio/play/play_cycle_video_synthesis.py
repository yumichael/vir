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
# # Cycle video synthesis
#
# Fit a shared palette arrangement to several reference images. A frame moves colors through its cycle without changing them. Replace the example images with paths, PIL images, or arrays of the same dimensions.
#
# Integers specify pixel steps. Floats or fractions specify a fraction of a traversal. Positive values follow the walk and negative values reverse it. Resolutions are (rows, columns). Omit cycle specs for Moore, pass a seeded grid-tree spec, or pass a Vir all-RGB reference image to reconstruct its cycle.

# %%
from vir.studio import *

from fractions import Fraction
from pathlib import Path
from typing import Literal

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from vir.systems.grid_trees.cycle_video import (
    CycleAnimation,
    CycleTransition,
    CycleTreeSpec,
    Resolution,
    VideoSettings,
    area_average,
    canonical_frames,
    ending_frame,
    prepare_multi_cycle,
    prepare_single_cycle,
    save_cycle_animation,
    synthesize_cycle_image,
)
from vir.systems.grid_trees.cycle_video.cycle import ImageSource
from vir.systems.grid_trees.cycle_video.synthesis import OptimizationProgress, Strategy

# %% [markdown]
# ## References and cycles
#
# Choose an example below. Single-cycle mode visits absolute offsets and completes one traversal. Multi-cycle mode uses a relative displacement on each transition. Retracing reverses the preceding movements. Perceptual closure fits the first reference again at the end. Orbit closure keeps a shared color on each orbit of the closing permutation.

# %%
side = 128
y, x = np.ogrid[:side, :side]


def reference_figure(shape, color):
    rgb = np.empty((side, side, 3), dtype=np.uint8)
    rgb[:] = (18, 23, 39)
    rgb[shape] = color
    return rgb


references: list[ImageSource] = [
    reference_figure((x - 63) ** 2 + (y - 63) ** 2 < 40**2, (255, 180, 75)),
    reference_figure((abs(x - 63) + abs(y - 63)) < 52, (91, 205, 238)),
    reference_figure((abs(x - 63) < 16) | (abs(y - 63) < 16), (235, 108, 163)),
]
# references = [Path('first.png'), Path('second.png'), Path('third.png')]

type Example = Literal['single', 'open', 'retrace', 'perceptual', 'orbits']
example: Example = 'single'


def prepare_example(name: Example) -> CycleAnimation:
    if name == 'single':
        return prepare_single_cycle(references, offsets=[0, Fraction(1, 3), Fraction(2, 3)])
    tree = CycleTreeSpec(seed=2, p='radial')
    # A saved traversal can also be supplied as Path('all_rgb.png').
    transitions = [CycleTransition(None, Fraction(1, 4)), CycleTransition(tree, -0.23)]
    if name == 'open':
        return prepare_multi_cycle(references, transitions)
    if name == 'retrace':
        return prepare_multi_cycle(references, transitions, closure='retrace')
    closing = CycleTransition(tree, 0.23) if name == 'orbits' else CycleTransition(None, 0.25)
    return prepare_multi_cycle(references, transitions, closure=name, closing=closing)


animation = prepare_example(example)
height, width = animation.shape
preview_resolution = (min(32, height), min(32, width))


# %%
def show_images(images, labels, *, resolution=None):
    figure, axes = plt.subplots(1, len(images), figsize=(4 * len(images), 4), squeeze=False, layout='constrained')
    for axis, image, label in zip(axes[0], images, labels, strict=True):
        shown = image if resolution is None else np.rint(area_average(image, resolution)).astype(np.uint8)
        axis.imshow(shown, interpolation='nearest')
        axis.set_title(label)
        axis.set_axis_off()
    plt.show()
    plt.close(figure)


show_images(animation.references, [f'Reference {i}' for i in range(1, len(references) + 1)])


# %% [markdown]
# ## Synthesis
#
# Use `average` for the full-resolution weighted pixelwise fit, `single_scale` for one spatial resolution, or `multiscale` for a mix of resolutions. `Resolution()` selects native resolution. Reference and resolution weights are relative within their respective sets. Histogram matching aligns each RGB channel's distribution to the first reference. Enable a start-to-end penalty with perceptual closure and an iterative strategy.


# %%
def resolution_levels(method: Strategy) -> list[Resolution] | None:
    if method == 'average':
        return None
    if method == 'single_scale':
        return [Resolution(preview_resolution)]
    return [Resolution(preview_resolution), Resolution((min(16, height), min(16, width)), 2), Resolution(weight=0.1)]


def default_closure_weight(plan: CycleAnimation, method: Strategy) -> float:
    return 0.5 if plan.closure == 'perceptual' and method != 'average' else 0


strategy: Strategy = 'multiscale'
resolutions = resolution_levels(strategy)
reference_weights = [1] * len(references)
match_histograms = False
closure_weight = default_closure_weight(animation, strategy)
closure_resolutions = [Resolution(preview_resolution), Resolution(weight=0.25)]
max_iterations = 60
tolerance = 0.08


def report_progress(status: OptimizationProgress):
    if status.iteration == 1 or status.iteration % 5 == 0:
        print(f'Iteration {status.iteration:>3}  MSE {status.loss:.3f}  RMS update {status.rms_update:.4f}', flush=True)


result = synthesize_cycle_image(
    animation,
    strategy=strategy,
    reference_weights=reference_weights,
    resolutions=resolutions,
    match_histograms=match_histograms,
    closure_weight=closure_weight,
    closure_resolutions=closure_resolutions,
    max_iterations=max_iterations,
    tolerance=tolerance,
    progress=report_progress,
)
if result.history:
    last = result.history[-1]
    print(f'Converged {result.converged} after {last.iteration} iterations. Final RMS update {last.rms_update:.4f}.')
if result.orbit_sizes is not None:
    print(f'{result.orbit_count:,} orbits. Counts by size {result.orbit_sizes}')

# %% [markdown]
# ## Canonical frames and closure
#
# Errors are mean squared differences per RGB channel on the saved 8-bit palette. With histogram matching enabled, the errors are against the matched targets. The previews show the original references.

# %%
for i, (frame, reference, errors) in enumerate(
    zip(canonical_frames(animation, result.pixels), animation.references, result.reference_errors, strict=True),
    start=1,
):
    comparison = (frame, reference)
    print(f'Reference {i} MSE by resolution {dict(zip(result.resolutions, errors, strict=True))}')
    show_images(comparison, ('Synthesized', f'Reference {i}'))
    show_images(
        comparison,
        (f'Synthesized {preview_resolution}', f'Reference {i} {preview_resolution}'),
        resolution=preview_resolution,
    )

if animation.closure != 'none':
    end = ending_frame(animation, result.pixels)
    show_images((result.pixels, end), ('Starting frame', 'Ending frame'))
    show_images((result.pixels, end), ('Starting frame reduced', 'Ending frame reduced'), resolution=preview_resolution)
    print(f'Start-to-end MSE by resolution {dict(zip(result.closure_resolutions, result.closure_errors, strict=True))}')
    if result.closing_target_errors is not None:
        print(f'End-to-first-reference MSE {dict(zip(result.resolutions, result.closing_target_errors, strict=True))}')

# %% [markdown]
# ## Save the starting image and encode the animation
#
# Set an output directory and a fresh name, then run the save cell. Lossless RGB uses FFV1 in .mkv. For Apple playback, HEVC uses .mp4 or .mov and ProRes 4444 uses .mov. Set `duration` in seconds and `easing_exponent` on individual transitions, or use global easing for a forward single traversal. Set `global_easing = False` to ease individual single-cycle transitions independently.

# %%
output_directory = None  # Path('~/Movies/cycle synthesis').expanduser()
name = f'cycle_synthesis_{example}'
settings = VideoSettings(fps=60, frame_count=240, codec='ffv1', pixel_format=None, quality=None, easing_exponent=3)
global_easing = None
local_ffmpeg = Path('~/.local/bin/ffmpeg').expanduser()
ffmpeg = local_ffmpeg if local_ffmpeg.is_file() else 'ffmpeg'


# %%
def save_outputs(output_directory: Path | None) -> None:
    if output_directory is None:
        return
    output_directory = output_directory.expanduser()
    output_directory.mkdir(parents=True, exist_ok=True)
    image_path = output_directory / f'{name}.png'
    extension = {'ffv1': '.mkv', 'prores4444': '.mov', 'hevc': '.mp4'}[settings.codec]
    video_path = output_directory / f'{name}{extension}'
    if image_path.exists() or video_path.exists():
        raise FileExistsError('Choose a fresh output name.')
    with image_path.open('xb') as file:
        Image.fromarray(result.pixels).save(file, format='PNG')
    print(image_path)
    print(
        save_cycle_animation(
            animation,
            result.pixels,
            video_path,
            settings,
            ffmpeg=ffmpeg,
            global_easing=global_easing,
            show_progress=True,
        )
    )


save_outputs(output_directory)
