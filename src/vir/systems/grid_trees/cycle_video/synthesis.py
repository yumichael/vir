"""Synthesize RGB colors shared by an animation's canonical arrangements."""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from math import isfinite, sqrt
from typing import Literal

import numpy as np
from numba import njit

from vir.core.base.numeric_types import Array3D, Matrix, StandardFloat, Vector, at1, at2
from vir.systems.grid_trees.cycle_video.motion import (
    CycleAnimation,
    Permutation,
    cumulative_permutations,
    final_permutation,
)
from vir.systems.grid_trees.cycle_video.spatial import (
    RGB,
    Shape,
    add_area_adjoint,
    area_average,
    reduce_area,
    validate_resolution,
)

type Strategy = Literal['average', 'single_scale', 'multiscale']
_TILE = 65536
_TARGET_CACHE_BYTES = 32 * 2**20


@dataclass(frozen=True)
class Resolution:
    """Spatial size in rows and columns. None selects the original resolution."""

    shape: Shape | None = None
    weight: float = 1


@dataclass(frozen=True)
class OptimizationProgress:
    iteration: int
    loss: float
    rms_update: float


@dataclass(frozen=True)
class SynthesisResult:
    pixels: Array3D[np.uint8]
    targets: tuple[Array3D[np.uint8], ...]
    resolutions: tuple[Shape, ...]
    reference_errors: tuple[tuple[float, ...], ...]
    closing_target_errors: tuple[float, ...] | None
    closure_resolutions: tuple[Shape, ...]
    closure_errors: tuple[float, ...]
    history: tuple[OptimizationProgress, ...]
    converged: bool | None
    # Counts keyed by orbit size, including singleton orbits.
    orbit_sizes: dict[int, int] | None

    @property
    def orbit_count(self) -> int | None:
        return None if self.orbit_sizes is None else sum(self.orbit_sizes.values())


def _normalized(weights: Sequence[float], count: int) -> tuple[float, ...]:
    if len(weights) != count or any(not isfinite(w) or w < 0 for w in weights) or max(weights, default=0) == 0:
        raise ValueError('Supply one finite, nonnegative weight per item, with at least one positive weight.')
    largest = max(weights)
    scaled = tuple(value / largest for value in weights)
    total = sum(scaled)
    return tuple(value / total for value in scaled)


def _levels(levels: Sequence[Resolution], shape: Shape) -> tuple[tuple[Shape, float], ...]:
    weights = _normalized(tuple(level.weight for level in levels), len(levels))
    result = tuple((shape if level.shape is None else level.shape, w) for level, w in zip(levels, weights, strict=True))
    for target, _ in result:
        validate_resolution(shape, target)
    return result


@njit
def _histogram(pixels: Matrix[np.uint8]) -> Matrix[np.int64]:
    counts = np.zeros((3, 256), dtype=np.int64)
    for pixel in range(len(pixels)):
        for channel in range(3):
            counts[channel, int(at2(pixels, pixel, channel))] += 1
    return counts


@njit
def _apply_histogram_lookup(pixels: Matrix[np.uint8], lookup: Matrix[np.uint8]) -> Matrix[np.uint8]:
    result = np.empty_like(pixels)
    for i in range(len(pixels)):
        for channel in range(3):
            result[i, channel] = at2(lookup, channel, int(at2(pixels, i, channel)))
    return result


def _match_histograms(images: tuple[Array3D[np.uint8], ...]) -> tuple[Array3D[np.uint8], ...]:
    # Map each channel's empirical CDF to the first reference's channel.
    first = images[0]
    target_cdf = _histogram(first.reshape(-1, 3)).cumsum(axis=1)
    matched = [first]
    for image in images[1:]:
        source_cdf = _histogram(image.reshape(-1, 3)).cumsum(axis=1)
        lookup = np.empty((3, 256), dtype=np.uint8)
        for channel in range(3):
            lookup[channel, :] = np.searchsorted(target_cdf[channel, :], source_cdf[channel, :])
        matched.append(_apply_histogram_lookup(image.reshape(-1, 3), lookup).reshape(image.shape))
    return tuple(matched)


@njit
def _weighted_add(
    pixels: Matrix[StandardFloat],
    target: Matrix[np.uint8],
    weight: float,
    permutation: Permutation,
) -> None:
    for i in range(len(pixels)):
        source = i if permutation is None else int(at1(permutation, i))
        for channel in range(3):
            pixels[source, channel] += weight * float(at2(target, i, channel))


@njit
def _mark_orbits(permutation: Vector[np.int32]) -> tuple[Vector[np.uint8], dict[int, int]]:
    marks = np.zeros(len(permutation), dtype=np.uint8)
    counts = {1: 0}
    for i in range(len(permutation)):
        if at1(marks, i):
            continue
        marks[i] = 1
        size = 1
        index = int(at1(permutation, i))
        while index != i:
            marks[index] = 1
            size += 1
            index = int(at1(permutation, index))
        if size > 1:
            marks[i] = 2
        counts[size] = counts.get(size, 0) + 1
    if counts[1] == 0:
        del counts[1]
    return marks, counts


@njit
def _project_orbits(
    pixels: Matrix[StandardFloat],
    permutation: Vector[np.int32],
    leaders: Vector[np.int32],
) -> None:
    for leader in leaders:
        start = int(leader)
        # Numba can keep float(float32) in float32. Widen before summing.
        red = np.float64(at2(pixels, start, 0))
        green = np.float64(at2(pixels, start, 1))
        blue = np.float64(at2(pixels, start, 2))
        size = 1
        index = int(at1(permutation, start))
        while index != start:
            red += np.float64(at2(pixels, index, 0))
            green += np.float64(at2(pixels, index, 1))
            blue += np.float64(at2(pixels, index, 2))
            size += 1
            index = int(at1(permutation, index))
        r, g, b = red / size, green / size, blue / size
        for _ in range(size):
            pixels[index, 0] = r
            pixels[index, 1] = g
            pixels[index, 2] = b
            index = int(at1(permutation, index))


@njit
def _subtract_and_square(
    residual: Matrix[np.float32],
    target: RGB | None,
    first: int,
) -> float:
    squared = 0.0
    for i in range(len(residual)):
        for channel in range(3):
            value = float(at2(residual, i, channel))
            if target is not None:
                value -= float(at2(target, first + i, channel))
            residual[i, channel] = value
            squared += value * value
    return squared


@njit
def _native_error(
    pixels: RGB,
    permutation: Permutation,
    target: RGB | None,
    gradient: Matrix[np.float32] | None,
    factor: float,
) -> float:
    squared = 0.0
    for i in range(len(pixels)):
        source = i if permutation is None else int(at1(permutation, i))
        for channel in range(3):
            goal = at2(pixels, i, channel) if target is None else at2(target, i, channel)
            residual = float(at2(pixels, source, channel)) - float(goal)
            squared += residual * residual
            if gradient is not None and factor and (target is not None or source != i):
                change = factor * residual
                gradient[source, channel] += change
                if target is None:
                    gradient[i, channel] -= change
    return squared / pixels.size


def _measure(
    pixels: RGB,
    shape: Shape,
    resolution: Shape,
    permutation: Permutation,
    target: RGB | None,
    scratch: Matrix[np.float32],
    gradient: Matrix[np.float32] | None = None,
    weight: float = 0,
) -> float:
    # A missing target compares the end of the animation to its actual start.
    if resolution == shape:
        return _native_error(pixels, permutation, target, gradient, 2 * weight / pixels.size)
    cells = resolution[0] * resolution[1]
    elements = 3 * cells
    target_tile = None
    if target is not None and len(target) != cells:
        target_tile = np.empty_like(scratch)
    squared = 0.0
    for first in range(0, cells, len(scratch)):
        residual = scratch[: min(cells - first, len(scratch)), :]
        reduce_area(pixels, shape, resolution, first, residual, permutation, target is None)
        if target_tile is not None and target is not None:
            tile = target_tile[: len(residual), :]
            reduce_area(target, shape, resolution, first, tile)
            squared += _subtract_and_square(residual, tile, 0)
        else:
            squared += _subtract_and_square(residual, target, first)
        if gradient is not None and weight:
            residual *= 2 * weight / elements
            add_area_adjoint(residual, shape, resolution, first, gradient, permutation, target is None)
    return squared / elements


def _targets_at_levels(
    images: Sequence[Array3D[np.uint8]], levels: Sequence[tuple[Shape, float]], shape: Shape
) -> tuple[tuple[RGB, ...], ...]:
    remaining = _TARGET_CACHE_BYTES
    targets: list[tuple[RGB, ...]] = []
    for image in images:
        original = image.reshape(-1, 3)
        row: list[RGB] = []
        for size, _ in levels:
            size_bytes = size[0] * size[1] * 3 * np.dtype(np.float32).itemsize
            if size == shape or size_bytes > remaining:
                row.append(original)
            else:
                row.append(area_average(image, size).reshape(-1, 3))
                remaining -= size_bytes
        targets.append(tuple(row))
    return tuple(targets)


def _loss(
    pixels: RGB,
    animation: CycleAnimation,
    levels: tuple[tuple[Shape, float], ...],
    targets: tuple[tuple[RGB, ...], ...],
    weights: tuple[float, ...],
    closure_levels: tuple[tuple[Shape, float], ...],
    closure_weight: float,
    scratch: Matrix[np.float32],
    gradient: Matrix[np.float32] | None,
    permutation_buffers: list[Vector[np.int32]],
) -> tuple[float, tuple[tuple[float, ...], ...], tuple[float, ...] | None, tuple[float, ...]]:
    shape = animation.shape
    if gradient is not None:
        gradient.fill(0)
    loss = 0.0
    errors: list[tuple[float, ...]] = []
    canonical = cumulative_permutations(animation.transitions[: len(animation.references) - 1], permutation_buffers)
    for permutation, target, weight in zip(canonical, targets, weights[: len(targets)], strict=True):
        row = tuple(
            _measure(pixels, shape, size, permutation, level, scratch, gradient, weight * level_weight)
            for (size, level_weight), level in zip(levels, target, strict=True)
        )
        errors.append(row)
        loss += weight * sum(mse * w for mse, (_, w) in zip(row, levels, strict=True))

    closing_target = None
    closure_errors: tuple[float, ...] = ()
    permutation = animation.closing_permutation
    if animation.closure != 'none':
        closure_errors = tuple(
            0.0
            if animation.exact_loop
            else _measure(pixels, shape, size, permutation, None, scratch, gradient, closure_weight * w)
            for size, w in closure_levels
        )
        loss += closure_weight * sum(mse * w for mse, (_, w) in zip(closure_errors, closure_levels, strict=True))
    if animation.closure == 'perceptual' and permutation is not None:
        closing_target = tuple(
            _measure(pixels, shape, size, permutation, target, scratch, gradient, weights[-1] * w)
            for (size, w), target in zip(levels, targets[0], strict=True)
        )
        loss += weights[-1] * sum(mse * w for mse, (_, w) in zip(closing_target, levels, strict=True))
    return loss, tuple(errors), closing_target, closure_errors


@njit
def _update(pixels: Matrix[StandardFloat], change: Matrix[np.float32], step: float) -> float:
    squared = 0.0
    for i in range(len(pixels)):
        for channel in range(3):
            previous = float(at2(pixels, i, channel))
            updated = at2(change, i, channel)
            value = np.float32(min(255.0, max(0.0, previous - step * float(updated))))
            pixels[i, channel] = value
            delta = previous - float(value)
            squared += delta * delta
    return sqrt(squared / pixels.size)


def synthesize_cycle_image(
    animation: CycleAnimation,
    *,
    strategy: Strategy = 'average',
    reference_weights: Sequence[float] | None = None,
    resolutions: Sequence[Resolution] | None = None,
    match_histograms: bool = False,
    closure_weight: float = 0,
    closure_resolutions: Sequence[Resolution] | None = None,
    max_iterations: int = 100,
    tolerance: float = 0.01,
    initial: Array3D[np.uint8] | None = None,
    progress: Callable[[OptimizationProgress], None] | None = None,
) -> SynthesisResult:
    """Fit RGB levels in [0, 255] and round once to the shared uint8 palette.

    Tolerance is the RMS projected update in RGB levels per pixel channel.
    Reconstruction and closure errors are mean squared errors in RGB levels.
    The average strategy fits full-resolution targets in closed form. Use an
    iterative strategy for an additional nonzero start-to-end penalty.
    """
    shape = animation.shape
    if strategy not in ('average', 'single_scale', 'multiscale'):
        raise ValueError(f'Unknown synthesis strategy {strategy!r}.')  # pyright: ignore[reportUnreachable] -- Validate notebook input.
    if strategy == 'average' and resolutions is not None:
        raise ValueError('The average strategy uses original-resolution reconstruction.')
    if strategy == 'single_scale' and (resolutions is None or len(resolutions) != 1):
        raise ValueError('Supply one resolution for single-scale optimization.')
    if not isfinite(closure_weight) or closure_weight < 0:
        raise ValueError('Closure weight must be finite and nonnegative.')
    perceptual = animation.closure == 'perceptual' and animation.closing_permutation is not None
    if closure_weight and animation.closure != 'perceptual':
        raise ValueError('The start-to-end penalty applies to perceptual closure.')
    if strategy == 'average' and closure_weight and perceptual:
        raise ValueError('Use an iterative strategy for the start-to-end penalty.')
    if type(max_iterations) is not int or max_iterations < 1 or not isfinite(tolerance) or tolerance < 0:
        raise ValueError('Use a positive iteration limit and finite nonnegative tolerance.')
    if initial is not None and (strategy == 'average' or initial.dtype != np.uint8 or initial.shape != (*shape, 3)):
        raise ValueError('An initial image requires an iterative strategy and matching uint8 RGB dimensions.')

    levels = _levels((Resolution(),) if resolutions is None else resolutions, shape)
    comparison_levels = levels if closure_resolutions is None else _levels(closure_resolutions, shape)
    images = _match_histograms(animation.references) if match_histograms else animation.references
    count = len(images)
    raw_weights = (1.0,) * count if reference_weights is None else reference_weights
    weights = _normalized(raw_weights, count)
    if perceptual:
        weights = _normalized((*weights, weights[0]), count + 1)

    permutation_buffers: list[Vector[np.int32]] = []
    dtype = np.float64 if strategy == 'average' else np.float32
    pixels = np.zeros((shape[0] * shape[1], 3), dtype=dtype)
    if initial is None:
        for permutation, target, weight in zip(
            cumulative_permutations(animation.transitions[: count - 1], permutation_buffers),
            images,
            weights[:count],
            strict=True,
        ):
            if weight:
                _weighted_add(pixels, target.reshape(-1, 3), weight, permutation)
        if perceptual and weights[-1]:
            _weighted_add(pixels, images[0].reshape(-1, 3), weights[-1], animation.closing_permutation)
    else:
        pixels[:] = initial.reshape(-1, 3)

    orbit_sizes = None
    leaders = None
    permutation = animation.closing_permutation
    if animation.closure == 'orbits':
        if permutation is None:
            orbit_sizes = {1: len(pixels)}
        else:
            marks, counts = _mark_orbits(permutation)
            orbit_sizes = dict(sorted(counts.items()))
            leaders = np.flatnonzero(np.equal(marks, 2)).astype(np.int32)
            del marks
            _project_orbits(pixels, permutation, leaders)

    targets = _targets_at_levels(images, levels, shape)
    scratch = np.empty((min(len(pixels), _TILE), 3), dtype=np.float32)
    history: list[OptimizationProgress] = []
    converged = None
    if strategy != 'average':
        gradient = np.empty(pixels.shape, dtype=np.float32)
        # An area row sums to one, and each column sums to output/input area.
        # This bounds the normalized Hessian by 2/pixels.size. An end-minus-start
        # operator has norm at most two, adding at most four times its weight.
        step = pixels.size / (2 * (1 + 4 * closure_weight * perceptual))
        converged = False
        for iteration in range(1, max_iterations + 1):
            loss, _, _, _ = _loss(
                pixels,
                animation,
                levels,
                targets,
                weights,
                comparison_levels,
                closure_weight,
                scratch,
                gradient,
                permutation_buffers,
            )
            if leaders is not None and permutation is not None:
                _project_orbits(gradient, permutation, leaders)
            rms = _update(pixels, gradient, step)
            status = OptimizationProgress(iteration, loss, rms)
            history.append(status)
            if progress is not None:
                progress(status)
            if rms <= tolerance:
                converged = True
                break

    np.rint(pixels, out=pixels)
    output = pixels.astype(np.uint8).reshape(*shape, 3)
    del pixels
    _, errors, closing_target, closure_errors = _loss(
        output.reshape(-1, 3),
        animation,
        levels,
        targets,
        weights,
        comparison_levels,
        closure_weight,
        scratch,
        None,
        permutation_buffers,
    )
    return SynthesisResult(
        output,
        images,
        tuple(size for size, _ in levels),
        errors,
        closing_target,
        tuple(size for size, _ in comparison_levels) if animation.closure != 'none' else (),
        closure_errors,
        tuple(history),
        converged,
        orbit_sizes,
    )


def canonical_frames(animation: CycleAnimation, pixels: Array3D[np.uint8]) -> Iterator[Array3D[np.uint8]]:
    """Yield the synthesized arrangements corresponding to the original references."""
    if pixels.shape != (*animation.shape, 3):
        raise ValueError('The synthesized image must match the animation dimensions.')
    flat = pixels.reshape(-1, 3)
    for permutation in cumulative_permutations(animation.transitions[: len(animation.references) - 1]):
        yield pixels if permutation is None else flat[permutation].reshape(pixels.shape)


def ending_frame(animation: CycleAnimation, pixels: Array3D[np.uint8]) -> Array3D[np.uint8]:
    """Return the actual ending arrangement, including any closing transition."""
    if pixels.shape != (*animation.shape, 3):
        raise ValueError('The synthesized image must match the animation dimensions.')
    permutation = animation.closing_permutation
    if animation.closure == 'none':
        permutation = final_permutation(animation.transitions)
    return pixels if permutation is None else pixels.reshape(-1, 3)[permutation].reshape(pixels.shape)
