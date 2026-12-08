"""Preview and export cycle synthesis experiments from notebooks."""

from collections.abc import Sequence
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from vir.core.base.numeric_types import Array3D
from vir.systems.grid_trees.cycle_video import (
    CycleAnimation,
    OptimizationProgress,
    SynthesisResult,
    VideoSettings,
    area_average,
    canonical_frames,
    ending_frame,
    save_cycle_animation,
)

type RGBImage = Array3D[np.uint8]
type ImageSize = tuple[int, int]


def cycle_demo_references() -> list[RGBImage]:
    """Create small reference images so the synthesis playground runs without files."""
    y, x = np.ogrid[:128, :128]
    shapes = (
        ((x - 63) ** 2 + (y - 63) ** 2 < 40**2, (255, 180, 75)),
        (np.abs(x - 63) + np.abs(y - 63) < 52, (91, 205, 238)),
        ((np.abs(x - 63) < 16) | (np.abs(y - 63) < 16), (235, 108, 163)),
    )
    references: list[RGBImage] = []
    for mask, color in shapes:
        image = np.full((128, 128, 3), (18, 23, 39), dtype=np.uint8)
        image[mask] = color
        references.append(image)
    return references


def _view_images(images: Sequence[RGBImage], labels: Sequence[str], size: ImageSize | None = None) -> None:
    # Matplotlib's artist keyword arguments are untyped.
    figure = plt.figure(figsize=(4 * len(images), 4), layout='constrained')  # pyright: ignore[reportUnknownMemberType]
    for index, (image, label) in enumerate(zip(images, labels, strict=True), start=1):
        axis = figure.add_subplot(1, len(images), index)
        shown = image if size is None else np.rint(area_average(image, size)).astype(np.uint8)
        axis.imshow(shown, interpolation='nearest')  # pyright: ignore[reportUnknownMemberType]
        axis.set_title(label)  # pyright: ignore[reportUnknownMemberType]
        axis.set_axis_off()
    plt.show()  # pyright: ignore[reportUnknownMemberType]
    plt.close(figure)


def view_cycle_references(animation: CycleAnimation) -> None:
    """Preview the unmodified reference images."""
    _view_images(animation.references, [f'Reference {i}' for i in range(1, len(animation.references) + 1)])


def report_cycle_progress(status: OptimizationProgress) -> None:
    """Print periodic optimizer progress while a notebook cell runs."""
    if status.iteration == 1 or status.iteration % 5 == 0:
        print(f'Iteration {status.iteration:>3}  MSE {status.loss:.3f}  RMS update {status.rms_update:.4f}', flush=True)


def view_cycle_synthesis(
    animation: CycleAnimation, result: SynthesisResult, *, preview_resolution: ImageSize = (32, 32)
) -> None:
    """Show convergence, RGB mean squared errors, canonical frames, and loop closure."""
    height, width = animation.shape
    rows, columns = preview_resolution
    preview = (min(height, rows), min(width, columns))

    if result.history:
        last = result.history[-1]
        print(
            f'Converged {result.converged} after {last.iteration} iterations. Final RMS update {last.rms_update:.4f}.'
        )
    if result.orbit_count is not None:
        print(f'{result.orbit_count:,} orbits. Counts by size {result.orbit_sizes}.')
    if any(target is not original for target, original in zip(result.targets, animation.references, strict=True)):
        print('Errors use histogram-matched targets. Previews show the original references.')

    frames = canonical_frames(animation, result.pixels)
    for i, (frame, reference, errors) in enumerate(
        zip(frames, animation.references, result.reference_errors, strict=True), start=1
    ):
        print(f'Reference {i} MSE by resolution {dict(zip(result.resolutions, errors, strict=True))}')
        images = (frame, reference)
        labels = ('Synthesized', f'Reference {i}')
        _view_images(images, labels)
        _view_images(images, [f'{label} {preview}' for label in labels], preview)

    if animation.closure != 'none':
        images = (result.pixels, ending_frame(animation, result.pixels))
        labels = ('Starting frame', 'Ending frame')
        _view_images(images, labels)
        _view_images(images, [f'{label} {preview}' for label in labels], preview)
        print(
            f'Start-to-end MSE by resolution {dict(zip(result.closure_resolutions, result.closure_errors, strict=True))}'
        )
        if result.closing_target_errors is not None:
            print(
                f'End-to-first-reference MSE {dict(zip(result.resolutions, result.closing_target_errors, strict=True))}'
            )


def save_cycle_synthesis(
    animation: CycleAnimation,
    result: SynthesisResult,
    output_stem: str | Path,
    settings: VideoSettings,
    *,
    global_easing: bool | None = None,
    ffmpeg: str | Path | None = None,
) -> tuple[Path, Path]:
    """Save the lossless starting PNG and stream the video to a new output path."""
    stem = Path(output_stem).expanduser()
    image_path = stem.with_name(stem.name + '.png')
    extension = {'ffv1': '.mkv', 'prores4444': '.mov', 'hevc': '.mp4'}[settings.codec]
    video_path = stem.with_name(stem.name + extension)
    if image_path.exists() or video_path.exists():
        raise FileExistsError('Choose a fresh output name.')
    if ffmpeg is None:
        local = Path('~/.local/bin/ffmpeg').expanduser()
        ffmpeg = local if local.is_file() else 'ffmpeg'
    stem.parent.mkdir(parents=True, exist_ok=True)
    with image_path.open('xb') as file:
        Image.fromarray(result.pixels).save(file, format='PNG')
    video_path = save_cycle_animation(
        animation, result.pixels, video_path, settings, global_easing=global_easing, ffmpeg=ffmpeg, show_progress=True
    )
    return image_path, video_path
