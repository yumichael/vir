import sys
from math import prod
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from vir.core.algorithms.spacefill import create_2d_moore_curve_walk, generate_moore_colors_walk
from vir.core.base.numeric_types import Array3D
from vir.core.color.color_utilities import format_image
from vir.systems.grid_trees.cycle_video import (
    CyclePathSpec,
    CycleTreeSpec,
    NamedImageSpec,
    VideoSettings,
    prepare_cycle_image,
    save_cycle_video,
)
from vir.systems.grid_trees.cycle_video.cycle import cycle_ranks
from vir.systems.grid_trees.cycle_video.video import (
    _frame_offset,  # pyright: ignore[reportPrivateUsage] -- Check the exact offset sequence.
    _shift_frame,  # pyright: ignore[reportPrivateUsage] -- Compare the reusable buffer with a NumPy roll.
)


def test_linear_spacing_includes_wraparound():
    length, frames = 2**24, 2**12
    offsets = [_frame_offset(k, frames, length, 1) for k in range(frames)]
    assert offsets == list(range(0, length, 2**12))
    assert (offsets[0] - offsets[-1]) % length == 2**12
    assert [_frame_offset(k, 8, 4, 1) for k in range(8)] == [0, 0, 1, 2, 2, 2, 3, 0]


def test_easing_matches_backup():
    length, frames = 2**24, 480
    half = frames / 2
    midpoint = length // 2
    expected = [
        round(midpoint * (k / half) ** 6)
        if k <= half
        else round(midpoint + (length - midpoint) * (1 - (1 - (k - half) / half) ** 6))
        for k in range(frames)
    ]
    assert [_frame_offset(k, frames, length, 6) for k in range(frames)] == [x % length for x in expected]


@pytest.mark.parametrize('side', [2, 8])
def test_moore_walk_and_shift(side: int):
    pixels: Array3D[np.uint8] = np.arange(side * side * 3, dtype=np.uint8).reshape(side, side, 3)
    prepared = prepare_cycle_image(pixels)
    expected = [row * side + col for row, col in create_2d_moore_curve_walk(side)]
    np.testing.assert_array_equal(prepared.walk, expected)
    ranks = cycle_ranks(prepared.walk, side)
    colors = prepared.pixels.reshape(-1, 3)[prepared.walk]
    frame = np.empty_like(colors)
    for step in (0, 1, len(colors) - 1):
        _shift_frame(colors, ranks, step, frame)
        np.testing.assert_array_equal(frame[prepared.walk], np.roll(colors, step, axis=0))


def test_generated_tree_image_matches_loaded_image(tmp_path: Path):
    specs: CycleTreeSpec = CycleTreeSpec(tree_shape=(2, 8), seed=1)
    generated = prepare_cycle_image(tree_specs=specs)
    assert generated.pixels.shape == (4, 16, 3)
    cycle_ranks(generated.walk, 16)
    np.testing.assert_array_equal(
        generated.pixels.reshape(-1, 3)[generated.walk], format_image(generate_moore_colors_walk(1, 2))
    )
    assert len(np.unique(generated.pixels.reshape(-1, 3), axis=0)) == prod(generated.pixels.shape[:2])
    image_path = tmp_path / 'source.png'
    Image.fromarray(generated.pixels).save(image_path)
    loaded = prepare_cycle_image(image_path, tree_specs=CycleTreeSpec(seed=1))
    np.testing.assert_array_equal(loaded.walk, generated.walk)
    np.testing.assert_array_equal(loaded.pixels, generated.pixels)


def test_incompatible_cycle_inputs():
    pixels = np.zeros((6, 8, 3), dtype=np.uint8)
    with pytest.raises(ValueError, match='square'):
        prepare_cycle_image(pixels)
    with pytest.raises(ValueError, match=r'\(3, 4\)'):
        prepare_cycle_image(pixels, tree_specs=CycleTreeSpec(tree_shape=(4, 4), seed=0))
    with pytest.raises(ValueError, match='four-neighbor'):
        prepare_cycle_image(pixels, tree_specs=CycleTreeSpec(seed=0, connectivity='knight'))
    with pytest.raises(ValueError, match='even'):
        prepare_cycle_image(pixels[:, :-1], tree_specs=CycleTreeSpec(seed=0))
    with pytest.raises(ValueError, match='bits per channel'):
        prepare_cycle_image(tree_specs=CycleTreeSpec(tree_shape=(4, 5), seed=0))


@pytest.mark.parametrize("show_progress", [False, True])
def test_failed_encoder_leaves_no_output(tmp_path: Path, show_progress: bool):
    prepared = prepare_cycle_image(np.zeros((32, 32, 3), dtype=np.uint8))
    path = tmp_path / 'failed.mp4'
    # Python reads the encoder's first option as a help request and exits.
    with pytest.raises(RuntimeError, match=r'FFmpeg failed \(exit status 0'):
        save_cycle_video(
            prepared, path, VideoSettings(frame_count=512), ffmpeg=sys.executable, show_progress=show_progress
        )
    assert not path.exists()
    assert list(tmp_path.iterdir()) == []


def test_explicit_moore_cycle_preserves_generated_image():
    specs = CycleTreeSpec(tree_shape=(4, 4), seed=1)
    tree = prepare_cycle_image(tree_specs=specs, use_moore=False)
    moore = prepare_cycle_image(tree_specs=specs, use_moore=True)
    standard = prepare_cycle_image(tree.pixels)
    np.testing.assert_array_equal(moore.pixels, tree.pixels)
    np.testing.assert_array_equal(moore.walk, standard.walk)
    assert not np.array_equal(moore.walk, tree.walk)


def test_explicit_cycle_choice_with_existing_image():
    pixels = np.zeros((8, 8, 3), dtype=np.uint8)
    specs = CycleTreeSpec(seed=1)
    moore = prepare_cycle_image(pixels, tree_specs=specs, use_moore=True)
    np.testing.assert_array_equal(moore.walk, prepare_cycle_image(pixels).walk)
    with pytest.raises(ValueError, match='grid-tree specifications'):
        prepare_cycle_image(pixels, use_moore=False)
    with pytest.raises(ValueError, match='square'):
        prepare_cycle_image(tree_specs=CycleTreeSpec(tree_shape=(2, 8), seed=1), use_moore=True)


@pytest.mark.parametrize('closed', [True, False])
def test_reconstruct_moore_reference(tmp_path: Path, closed: bool):
    pixels = np.zeros((8, 8, 3), dtype=np.uint8)
    if closed:
        walk = prepare_cycle_image(pixels, use_moore=True).walk
    else:
        raster = np.arange(64, dtype=np.int32).reshape(8, 8)
        raster[1::2] = raster[1::2, ::-1]
        walk = raster.ravel()

    reference = np.empty_like(pixels)
    reference.reshape(-1, 3)[walk] = format_image(generate_moore_colors_walk(5, 2))
    path = tmp_path / 'reference.png'
    Image.fromarray(reference).save(path)
    specs = CyclePathSpec(name='Reference', path=path)
    recovered = prepare_cycle_image(pixels, tree_specs=specs, use_moore=True)
    assert recovered.closed == closed
    np.testing.assert_array_equal(recovered.pixels, pixels)
    cycle_ranks(recovered.walk, 8, recovered.closed)
    for source in (path, str(path), reference, Image.fromarray(reference)):
        direct = prepare_cycle_image(tree_specs=source)
        assert direct.closed == closed
        np.testing.assert_array_equal(direct.pixels, reference)
        np.testing.assert_array_equal(direct.walk, recovered.walk)

    if closed:
        start = int(walk.argmin())
        expected = np.roll(walk, -start)
        if expected[1] > expected[-1]:
            expected = np.roll(expected[::-1], 1)
        specs['require_cycle'] = True
        np.testing.assert_array_equal(prepare_cycle_image(tree_specs=specs).walk, expected)
    else:
        expected = walk
        np.testing.assert_array_equal(prepare_cycle_image(tree_specs=specs).pixels, reference)
        specs['require_cycle'] = True
        with pytest.raises(ValueError, match='Hamiltonian cycle'):
            prepare_cycle_image(tree_specs=specs)
    np.testing.assert_array_equal(recovered.walk, expected)


def test_seeded_moore_reference_preserves_jumps(tmp_path: Path):
    colors = format_image(generate_moore_colors_walk(5, 2))
    walk = np.arange(64, dtype=np.int32)
    walk[[0, 32]] = walk[[32, 0]]
    reference = np.empty((8, 8, 3), dtype=np.uint8)
    reference.reshape(-1, 3)[walk] = colors
    path = tmp_path / 'reference.png'
    Image.fromarray(reference).save(path)
    specs = CyclePathSpec(name='Seeded reference', path=path, moore_seed=5)

    with pytest.raises(ValueError, match='Hamiltonian path'):
        prepare_cycle_image(tree_specs=path)
    prepared = prepare_cycle_image(tree_specs=specs)
    assert prepared.closed
    assert not prepared.require_neighbors
    np.testing.assert_array_equal(prepared.walk, walk)
    np.testing.assert_array_equal(prepared.pixels, reference)
    ranks = cycle_ranks(prepared.walk, 8, require_neighbors=prepared.require_neighbors)
    np.testing.assert_array_equal(ranks[walk], np.arange(64))

    specs['require_cycle'] = True
    with pytest.raises(ValueError, match='four-neighbors'):
        prepare_cycle_image(tree_specs=specs)


def test_reject_invalid_path_reference(tmp_path: Path):
    path = tmp_path / 'invalid.png'
    Image.fromarray(np.zeros((8, 8, 3), dtype=np.uint8)).save(path)
    specs = CyclePathSpec(name='Invalid', path=path)
    with pytest.raises(ValueError, match='exactly once'):
        prepare_cycle_image(tree_specs=specs)
    specs['moore_seed'] = 0
    with pytest.raises(ValueError, match='exactly once'):
        prepare_cycle_image(tree_specs=specs)
    with pytest.raises(ValueError, match='same dimensions'):
        prepare_cycle_image(np.zeros((8, 10, 3), dtype=np.uint8), tree_specs=specs)


def test_starting_image_can_use_a_different_tree_from_the_animation():
    source_specs = CycleTreeSpec(name='Source', tree_shape=(4, 4), seed=1)
    animation_specs = CycleTreeSpec(name='Animation', tree_shape=(4, 4), seed=2)
    source = prepare_cycle_image(tree_specs=source_specs)
    animation = prepare_cycle_image(tree_specs=animation_specs)
    prepared = prepare_cycle_image(source_specs, tree_specs=animation_specs)
    np.testing.assert_array_equal(prepared.pixels, source.pixels)
    np.testing.assert_array_equal(prepared.walk, animation.walk)
    assert not np.array_equal(prepared.walk, source.walk)


def test_named_image_path_supplies_starting_pixels_without_reconstruction(tmp_path: Path):
    pixels = np.full((8, 8, 3), 42, dtype=np.uint8)
    path = tmp_path / 'source.png'
    Image.fromarray(pixels).save(path)
    prepared = prepare_cycle_image(NamedImageSpec(name='Source', path=path), use_moore=True)
    np.testing.assert_array_equal(prepared.pixels, pixels)
    np.testing.assert_array_equal(prepared.walk, prepare_cycle_image(pixels).walk)
