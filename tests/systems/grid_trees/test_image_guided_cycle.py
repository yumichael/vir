import itertools
from pathlib import Path
from typing import cast

import numpy as np
import pytest
from PIL import Image

from vir.core.base.numeric_types import Matrix, Vector, at2, iter_scalars
from vir.systems.grid_trees.cycle_video import ImageGuidedCycleSpec, NamedImageSpec, prepare_cycle_image
from vir.systems.grid_trees.cycle_video.cycle import cycle_ranks
from vir.systems.grid_trees.cycle_video.image_guided import (
    image_guided_edge_weights,
    minimum_spanning_cycle,
    splice_edge_weights,
)


def _cost(walk: Vector[np.int32], horizontal: Matrix[np.float32], vertical: Matrix[np.float32]) -> float | np.float32:
    width = horizontal.shape[1] + 1
    total = 0.0
    for a, b in zip(iter_scalars(walk), iter_scalars(np.roll(walk, -1)), strict=True):
        y, x = divmod(int(a), width)
        ny, nx = divmod(int(b), width)
        total += at2(horizontal, y, min(x, nx)) if y == ny else at2(vertical, min(y, ny), x)
    return total


def test_splice_costs_and_optimality():
    rng = np.random.default_rng(14)
    horizontal = rng.integers(-9, 10, size=(4, 3)).astype(np.float32)
    vertical = rng.integers(-9, 10, size=(3, 4)).astype(np.float32)
    h, v = splice_edge_weights(horizontal, vertical)
    walk = minimum_spanning_cycle(h, v)
    cycle_ranks(walk, 4)
    # The four spanning trees of the 2x2 grid each omit one edge.
    weights = np.concatenate((h.ravel(), v.ravel()))
    base = horizontal[:, ::2].sum() + vertical[::2, :].sum()
    expected = min(sum(combo) for combo in itertools.combinations(weights, 3))
    assert _cost(walk, horizontal, vertical) == pytest.approx(base + expected)


@pytest.mark.parametrize('shape', [(1, 1), (1, 5), (5, 1), (3, 4), (8, 8)])
def test_valid_reproducible_cycle(shape: tuple[int, int]):
    guide = np.random.default_rng(3).integers(0, 256, (*shape, 3), dtype=np.uint8)
    spec = ImageGuidedCycleSpec(guide=guide, double_pixels=True, seed=9)
    first = prepare_cycle_image(tree_specs=spec)
    second = prepare_cycle_image(tree_specs=spec)
    assert first.pixels.shape == (2 * shape[0], 2 * shape[1], 3)
    assert len(first.walk) == 4 * shape[0] * shape[1]
    cycle_ranks(first.walk, 2 * shape[1])
    np.testing.assert_array_equal(first.walk, second.walk)
    np.testing.assert_array_equal(first.pixels[::2, ::2], guide)


def test_doubled_guide_equivalence():
    guide = np.random.default_rng(2).integers(0, 256, (5, 7, 3), dtype=np.uint8)
    doubled = np.repeat(np.repeat(guide, 2, axis=0), 2, axis=1)
    a = image_guided_edge_weights(guide, double_pixels=True, orientation_scales=(0, 2), seed=7)
    b = image_guided_edge_weights(doubled, orientation_scales=(0, 2), seed=7)
    for left, right in zip(a, b, strict=True):
        np.testing.assert_array_equal(left, right)
    np.testing.assert_array_equal(minimum_spanning_cycle(*a), minimum_spanning_cycle(*b))


def test_named_image_guide_matches_path(tmp_path: Path):
    pixels = np.random.default_rng(3).integers(0, 256, (4, 6, 3), dtype=np.uint8)
    path = tmp_path / 'guide.png'
    Image.fromarray(pixels).save(path)
    named = prepare_cycle_image(tree_specs=ImageGuidedCycleSpec(guide=NamedImageSpec(name='Guide', path=path)))
    plain = prepare_cycle_image(tree_specs=ImageGuidedCycleSpec(guide=path))
    np.testing.assert_array_equal(named.pixels, pixels)
    np.testing.assert_array_equal(named.walk, plain.walk)


def test_segmentation_boundary_crossings():
    guide = np.zeros((4, 6, 3), dtype=np.uint8)
    labels = np.repeat(np.arange(3, dtype=np.int32), 2)[None, :].repeat(4, axis=0)
    spec = ImageGuidedCycleSpec(
        guide=guide,
        double_pixels=True,
        color_weight=0,
        orientation_weight=0,
        segmentation_weight=1,
        segmentation=labels,
        noise_weight=0,
    )
    prepared = prepare_cycle_image(tree_specs=spec)
    expanded = np.repeat(np.repeat(labels, 2, axis=0), 2, axis=1)
    # Indexing a flat int32 array with the walk produces one int32 label per pixel.
    ordered = cast(Vector[np.int32], expanded.ravel()[prepared.walk])
    assert np.count_nonzero(np.not_equal(ordered, np.roll(ordered, 1))) == 4


def test_orientation_prefers_vertical_contours():
    guide = np.zeros((5, 5, 3), dtype=np.uint8)
    guide[:, 2:] = 255
    h, v = image_guided_edge_weights(
        guide,
        double_pixels=True,
        color_weight=0,
        orientation_weight=1,
        orientation_scales=(0,),
        noise_weight=0,
    )
    assert np.all(h >= 0)
    assert np.all(v <= 0)
    assert h.max() > 0
    assert v.min() < 0


def test_independent_pixels_and_invalid_inputs():
    guide = np.zeros((3, 4, 3), dtype=np.uint8)
    pixels = np.full((6, 8, 3), 123, dtype=np.uint8)
    spec = ImageGuidedCycleSpec(guide=guide, double_pixels=True)
    prepared = prepare_cycle_image(pixels, tree_specs=spec)
    np.testing.assert_array_equal(prepared.pixels, pixels)
    with pytest.raises(ValueError, match='dimensions'):
        prepare_cycle_image(pixels[:, :-1], tree_specs=spec)
    with pytest.raises(ValueError, match='Moore'):
        prepare_cycle_image(tree_specs=spec, use_moore=True)
    with pytest.raises(ValueError, match='even'):
        prepare_cycle_image(tree_specs=ImageGuidedCycleSpec(guide=guide))
    with pytest.raises(ValueError, match='segmentation'):
        image_guided_edge_weights(guide, double_pixels=True, segmentation_weight=1)
