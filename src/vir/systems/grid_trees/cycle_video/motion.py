"""Cycle specifications and cumulative raster-to-start permutations."""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
from typing import Literal

import numpy as np
from numba import njit

from vir.core.base.numeric_types import Array3D, Integer, Vector, at1
from vir.systems.grid_trees.cycle_video.cycle import (
    CycleImage,
    CycleSpec,
    ImageSource,
    cycle_ranks,
    load_pixels,
    prepare_cycle_image,
)

type Rotation = Integer | float | Fraction
type Closure = Literal['none', 'perceptual', 'retrace', 'orbits']
type Permutation = Vector[np.int32] | None
type CycleSource = CycleSpec | CycleImage | None


@dataclass(frozen=True)
class CycleTransition:
    """Positive displacement moves colors forward in the walk.

    Integers are pixel steps. Floats and fractions are fractions of the walk.
    Duration is in seconds. An omitted easing exponent uses the video setting.
    """

    cycle: CycleSource = None
    displacement: Rotation = 0
    duration: float | None = None
    easing_exponent: float | None = None
    use_moore: bool | None = None


@dataclass(frozen=True, eq=False)
class PreparedTransition:
    walk: Vector[np.int32]
    steps: int
    duration: float | None
    easing_exponent: float | None


@dataclass(frozen=True, eq=False)
class CycleAnimation:
    references: tuple[Array3D[np.uint8], ...]
    transitions: tuple[PreparedTransition, ...]
    closure: Closure | Literal['traversal']
    exact_loop: bool
    # None denotes identity when a closing transition was evaluated.
    closing_permutation: Permutation = None

    @property
    def shape(self) -> tuple[int, int]:
        return self.references[0].shape[:2]


def _steps(displacement: Rotation, length: int) -> int:
    if isinstance(displacement, (int, np.integer)):
        return int(displacement)
    if isinstance(displacement, float) and not isfinite(displacement):
        raise ValueError('Rotation must be finite.')
    return round(Fraction(str(displacement)) * length)


def _references(sources: Sequence[ImageSource]) -> tuple[Array3D[np.uint8], ...]:
    if len(sources) == 0:
        raise ValueError('Supply at least one reference image.')
    references = tuple(load_pixels(source) for source in sources)
    if any(image.shape != references[0].shape for image in references):
        raise ValueError('All reference images must have the same dimensions.')
    if min(references[0].shape[:2]) < 2:
        raise ValueError('Both image dimensions must be at least 2.')
    return references


def _prepare_walk(pixels: Array3D[np.uint8], cycle: CycleSource, use_moore: bool | None) -> Vector[np.int32]:
    prepared = (
        cycle if isinstance(cycle, CycleImage) else prepare_cycle_image(pixels, tree_specs=cycle, use_moore=use_moore)
    )
    if prepared.pixels.shape != pixels.shape or prepared.walk.shape != (pixels.shape[0] * pixels.shape[1],):
        raise ValueError('The cycle and reference images must have the same dimensions.')
    if not prepared.closed or prepared.walk.dtype != np.int32:
        raise ValueError('Synthesis requires a closed Hamiltonian cycle with int32 indices.')
    cycle_ranks(prepared.walk, pixels.shape[1])
    return prepared.walk


def _transition(walk: Vector[np.int32], steps: int, duration: float | None, easing: float | None) -> PreparedTransition:
    if duration is not None and (not isfinite(duration) or duration <= 0):
        raise ValueError('Transition durations must be finite and positive.')
    if easing is not None and (not isfinite(easing) or easing <= 0):
        raise ValueError('Easing exponents must be finite and positive.')
    return PreparedTransition(walk, steps, duration, easing)


def prepare_single_cycle(
    references: Sequence[ImageSource],
    cycle: CycleSource = None,
    *,
    offsets: Sequence[Rotation] | None = None,
    durations: Sequence[float | None] | None = None,
    easing_exponents: Sequence[float | None] | None = None,
    use_moore: bool | None = None,
) -> CycleAnimation:
    """Visit absolute offsets in order, then finish one traversal from the first offset.

    The first offset sets the origin. Timing sequences include the closing transition.
    """
    images = _references(references)
    walk = _prepare_walk(images[0], cycle, use_moore)
    count = len(images)
    if offsets is not None and len(offsets) != count:
        raise ValueError('Supply one offset per reference.')
    if durations is not None and len(durations) != count:
        raise ValueError('Supply one duration per transition, including closure.')
    if easing_exponents is not None and len(easing_exponents) != count:
        raise ValueError('Supply one easing exponent per transition, including closure.')
    positions = (
        [round(Fraction(i * len(walk), count)) for i in range(count)]
        if offsets is None
        else [_steps(value, len(walk)) for value in offsets]
    )
    positions.append(positions[0] + len(walk))
    transitions = tuple(
        _transition(
            walk,
            positions[i + 1] - positions[i],
            None if durations is None else durations[i],
            None if easing_exponents is None else easing_exponents[i],
        )
        for i in range(count)
    )
    return CycleAnimation(images, transitions, 'traversal', exact_loop=True)


def prepare_multi_cycle(
    references: Sequence[ImageSource],
    transitions: Sequence[CycleTransition],
    *,
    closure: Closure = 'none',
    closing: CycleTransition | None = None,
) -> CycleAnimation:
    """Prepare one relative shift between each pair of references."""
    images = _references(references)
    if len(transitions) != len(images) - 1:
        raise ValueError('Supply one transition between each pair of references.')
    if closure not in ('none', 'perceptual', 'retrace', 'orbits'):
        raise ValueError(f'Unknown closure strategy {closure!r}.')  # pyright: ignore[reportUnreachable] -- Validate notebook input.
    if (closure in ('perceptual', 'orbits')) != (closing is not None):
        raise ValueError('Supply a closing transition for perceptual or orbit closure.')

    walks: dict[tuple[int, bool | None], Vector[np.int32]] = {}
    prepared: list[PreparedTransition] = []
    for spec in (*transitions, *((closing,) if closing is not None else ())):
        key = id(spec.cycle), spec.use_moore
        walk = walks.get(key)
        if walk is None:
            walk = walks[key] = _prepare_walk(images[0], spec.cycle, spec.use_moore)
        prepared.append(_transition(walk, _steps(spec.displacement, len(walk)), spec.duration, spec.easing_exponent))

    closing_permutation = None
    if closure == 'retrace':
        prepared.extend(
            PreparedTransition(item.walk, -item.steps, item.duration, item.easing_exponent)
            for item in reversed(tuple(prepared))
        )
    elif closing is not None:
        closing_permutation = final_permutation(prepared)
        if closing_permutation is not None and _is_identity(closing_permutation):
            closing_permutation = None

    exact = closure in ('retrace', 'orbits') or (closure == 'perceptual' and closing_permutation is None)
    return CycleAnimation(images, tuple(prepared), closure, exact, closing_permutation=closing_permutation)


@njit
def _is_identity(permutation: Vector[np.int32]) -> bool:
    for i in range(len(permutation)):
        if at1(permutation, i) != i:
            return False
    return True


@njit
def _compose(walk: Vector[np.int32], step: int, previous: Permutation, output: Vector[np.int32]) -> None:
    length = len(walk)
    for index in range(length):
        source = int(at1(walk, index))
        destination = int(at1(walk, (index + step) % length))
        output[destination] = source if previous is None else at1(previous, source)


def cumulative_permutations(
    transitions: Sequence[PreparedTransition],
    buffers: list[Vector[np.int32]] | None = None,
) -> Iterator[Permutation]:
    """Yield raster-to-start gather maps, starting with identity (None).

    The iterator reuses two buffers. Copy a map to retain it after advancing.
    """
    if buffers is None:
        buffers = []
    current = None
    slot = 0
    yield current
    for transition in transitions:
        length = len(transition.walk)
        step = transition.steps % length
        if step:
            if len(buffers) <= slot:
                buffers.append(np.empty(length, dtype=np.int32))
            output = buffers[slot]
            _compose(transition.walk, step, current, output)
            current = output
            slot = 1 - slot
        yield current


def final_permutation(transitions: Sequence[PreparedTransition]) -> Permutation:
    final = None
    for current in cumulative_permutations(transitions):
        final = current
    return final
