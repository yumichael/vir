from fractions import Fraction
from pathlib import Path
from shutil import which
from subprocess import run

import numpy as np
import pytest
from PIL import Image

from vir.core.base.numeric_types import Array3D
from vir.systems.grid_trees.cycle_video import (
    CycleTransition,
    CycleTreeSpec,
    Resolution,
    VideoSettings,
    area_adjoint,
    area_average,
    canonical_frames,
    ending_frame,
    frame_schedule,
    iter_cycle_frames,
    prepare_cycle_image,
    prepare_multi_cycle,
    prepare_single_cycle,
    save_cycle_animation,
    synthesize_cycle_image,
)
from vir.systems.grid_trees.cycle_video.synthesis import (
    _measure,  # pyright: ignore[reportPrivateUsage] -- Differentiate the loss used by the optimizer.
    _project_orbits,  # pyright: ignore[reportPrivateUsage] -- Check the precision of the projection kernel.
)
from vir.systems.grid_trees.cycle_video.video import (
    _frame_offset,  # pyright: ignore[reportPrivateUsage] -- Compare the legacy traversal schedule.
)


def _image(side: int = 4) -> Array3D[np.uint8]:
    return np.arange(side * side * 3, dtype=np.uint16).reshape(side, side, 3).astype(np.uint8)


def _tree() -> CycleTreeSpec:
    return CycleTreeSpec(seed=2, p='radial')


def _shift(image: Array3D[np.uint8], cycle: CycleTreeSpec | None, step: int) -> Array3D[np.uint8]:
    walk = prepare_cycle_image(image, tree_specs=cycle).walk
    result = np.empty_like(image)
    result.reshape(-1, 3)[walk] = np.roll(image.reshape(-1, 3)[walk], step, axis=0)
    return result


def test_signed_absolute_offsets_and_cumulative_composition():
    image = _image()
    single = prepare_single_cycle([image] * 3, offsets=[-3, Fraction(3, 2), -10])
    assert [t.steps for t in single.transitions] == [27, -34, 23]
    open_animation = prepare_multi_cycle([image] * 3, [CycleTransition(None, -3), CycleTransition(_tree(), 1.25)])
    assert [t.steps for t in open_animation.transitions] == [-3, 20]
    start, middle, end = canonical_frames(open_animation, image)
    np.testing.assert_array_equal(start, image)
    np.testing.assert_array_equal(middle, _shift(image, None, -3))
    np.testing.assert_array_equal(end, _shift(middle, _tree(), 20))
    np.testing.assert_array_equal(ending_frame(open_animation, image), end)


def test_single_equals_multi_and_identity_closure_has_no_extra_target(tmp_path: Path):
    image = _image()
    path = tmp_path / 'reference.png'
    Image.fromarray(image).save(path)
    single = prepare_single_cycle([path, 255 - image, Image.fromarray(image)])
    np.testing.assert_equal([t.steps for t in single.transitions], [5, 6, 5])
    steps = [CycleTransition(None, t.steps) for t in single.transitions]
    multi = prepare_multi_cycle(single.references, steps[:-1], closure='perceptual', closing=steps[-1])
    assert multi.exact_loop and multi.closing_permutation is None
    a = synthesize_cycle_image(single, reference_weights=[1, 2, 3])
    b = synthesize_cycle_image(multi, reference_weights=[1, 2, 3], closure_weight=5)
    np.testing.assert_array_equal(a.pixels, b.pixels)
    assert a.orbit_sizes is None
    automatically_closed = prepare_multi_cycle(single.references, steps[:-1], closure='orbits', closing=steps[-1])
    orbit_result = synthesize_cycle_image(automatically_closed, reference_weights=[1, 2, 3])
    assert orbit_result.orbit_sizes == {1: 16}
    np.testing.assert_array_equal(a.pixels, orbit_result.pixels)
    assert b.closing_target_errors is None
    assert b.closure_errors == (0.0,)
    np.testing.assert_array_equal(ending_frame(single, a.pixels), a.pixels)


def test_average_is_inverse_permutation_weighted_mean():
    a = _image()
    b = 150 - a
    c = a * 3
    plan = prepare_multi_cycle([a, b, c], [CycleTransition(None, 5), CycleTransition(_tree(), -3)])
    expected = (a + 2 * _shift(b, None, -5).astype(float) + _shift(_shift(c, _tree(), 3), None, -5)) / 4
    result = synthesize_cycle_image(plan, reference_weights=[1, 2, 1])
    np.testing.assert_array_equal(result.pixels, np.rint(expected).astype(np.uint8))
    for frame, target, (mse,) in zip(
        canonical_frames(plan, result.pixels), plan.references, result.reference_errors, strict=True
    ):
        assert mse == pytest.approx(np.mean((frame.astype(float) - target) ** 2))


def test_area_averaging_and_adjoint():
    x = np.broadcast_to(np.arange(5, dtype=np.float32)[None, :, None], (3, 5, 3)).copy()
    y = np.arange(12, dtype=np.float32).reshape(2, 2, 3) / np.float32(12)
    ax = area_average(x, (2, 2))
    np.testing.assert_allclose(ax[0, :, 0], [0.8, 3.2])
    np.testing.assert_allclose(np.sum(ax * y), np.sum(x * area_adjoint(y, (3, 5))), rtol=1e-6)
    np.testing.assert_array_equal(area_average(x, (3, 5)), x)


@pytest.mark.parametrize('multiscale', [False, True])
def test_iterative_recovers_known_block_means_from_black(multiscale: bool):
    desired = np.repeat(np.repeat(np.array([[0, 80], [160, 240]], np.uint8), 2, axis=0), 2, axis=1)
    rgb = np.repeat(desired[..., None], 3, axis=2)
    plan = prepare_single_cycle([rgb, _shift(rgb, None, 2)], offsets=[0, 2])
    settings = [Resolution((2, 2)), Resolution(weight=2)] if multiscale else [Resolution((2, 2))]
    result = synthesize_cycle_image(
        plan,
        strategy='multiscale' if multiscale else 'single_scale',
        resolutions=settings,
        initial=np.zeros_like(rgb),
        max_iterations=150,
        tolerance=1e-4,
    )
    assert result.converged
    assert result.history[0].loss > result.history[-1].loss
    assert all(error == 0 for row in result.reference_errors for error in row)


def test_large_orbit_accumulates_float32_gradients_in_float64():
    size = 2**18
    tiny = np.float32(float.fromhex('0x1p-26'))
    gradient = np.empty((size, 3), dtype=np.float32)
    gradient[:] = (tiny, -tiny, tiny)
    gradient[0] = (1, -1, 1)
    gradient[-1, 2] = -1
    expected = gradient.mean(axis=0, dtype=np.float64).astype(np.float32)
    permutation = np.arange(1, size + 1, dtype=np.int32)
    permutation[-1] = 0

    _project_orbits(gradient, permutation, np.array([0], dtype=np.int32))

    np.testing.assert_array_equal(gradient, np.broadcast_to(expected, gradient.shape))


def test_orbit_constraints_and_retrace():
    starting = _image()
    transitions = [CycleTransition(None, 2), CycleTransition(_tree(), -3)]
    references = [starting, 255 - starting, starting * 3]
    plan = prepare_multi_cycle(references, transitions, closure='orbits', closing=CycleTransition(_tree(), 3))
    average = synthesize_cycle_image(plan)
    optimized = synthesize_cycle_image(plan, strategy='multiscale', resolutions=[Resolution((2, 3))], max_iterations=4)
    unconstrained = synthesize_cycle_image(prepare_multi_cycle(references, transitions))
    unrounded = np.mean(
        [references[0], _shift(references[1], None, -2), _shift(_shift(references[2], _tree(), 3), None, -2)],
        axis=0,
    )
    assert average.orbit_sizes == {8: 2}
    assert average.orbit_count == 2
    walk = prepare_cycle_image(starting).walk
    for parity in range(2):
        orbit = walk[parity::2]
        expected_color = np.rint(unrounded.reshape(-1, 3)[orbit].mean(axis=0))
        np.testing.assert_array_equal(average.pixels.reshape(-1, 3)[orbit], np.tile(expected_color, (len(orbit), 1)))
    assert not np.array_equal(average.pixels, unconstrained.pixels)
    for result in (average, optimized):
        np.testing.assert_array_equal(ending_frame(plan, result.pixels), result.pixels)
    retrace = prepare_multi_cycle(references, transitions, closure='retrace')
    assert [t.steps for t in retrace.transitions] == [2, -3, 3, -2]
    result = synthesize_cycle_image(retrace)
    np.testing.assert_array_equal(result.pixels, unconstrained.pixels)
    frames = [
        frame.copy() for frame in iter_cycle_frames(retrace, starting, VideoSettings(frame_count=16, easing_exponent=1))
    ]
    np.testing.assert_array_equal(frames[1:], frames[:0:-1])


def test_perceptual_closure_loss_gradient_and_penalty():
    image = _image()
    plan = prepare_multi_cycle(
        [image, 2 * image], [CycleTransition(None, 5)], closure='perceptual', closing=CycleTransition(_tree(), 7)
    )
    assert plan.closing_permutation is not None
    x = image.reshape(-1, 3).astype(np.float32)
    scratch = np.empty((3, 3), dtype=np.float32)
    gradient = np.zeros_like(x)
    mse = _measure(x, (4, 4), (3, 2), plan.closing_permutation, None, scratch, gradient, 1)
    end = x[plan.closing_permutation].reshape(4, 4, 3)
    assert mse == pytest.approx(np.mean(area_average(end - x.reshape(4, 4, 3), (3, 2)) ** 2))
    direction = np.random.default_rng(2).normal(size=x.shape).astype(np.float32)
    upper = _measure(x + 0.01 * direction, (4, 4), (3, 2), plan.closing_permutation, None, scratch)
    lower = _measure(x - 0.01 * direction, (4, 4), (3, 2), plan.closing_permutation, None, scratch)
    assert np.sum(gradient * direction) == pytest.approx((upper - lower) / 0.02, abs=0.003)

    baseline = synthesize_cycle_image(plan)
    result = synthesize_cycle_image(
        plan, strategy='multiscale', closure_weight=10, closure_resolutions=[Resolution(), Resolution((2, 2))]
    )
    assert baseline.closing_target_errors is not None
    assert result.closure_errors[0] < baseline.closure_errors[0]


def test_histogram_matching_and_input_validation():
    image = _image()
    plan = prepare_single_cycle([image, 50 + image], offsets=[0, 0])
    result = synthesize_cycle_image(plan, match_histograms=True)
    np.testing.assert_array_equal(result.targets[1], image)
    np.testing.assert_array_equal(result.pixels, image)
    with pytest.raises(ValueError, match='same dimensions'):
        prepare_single_cycle([image, _image(8)])
    with pytest.raises(ValueError, match='between each pair'):
        prepare_multi_cycle([image, image], [])
    with pytest.raises(ValueError, match='inside'):
        area_average(image, (5, 2))
    with pytest.raises(ValueError, match='positive weight'):
        synthesize_cycle_image(plan, reference_weights=[0, 0])


def test_scheduling_canonical_frames_continuity_and_palette():
    image = _image()
    plan = prepare_multi_cycle(
        [image] * 3,
        [
            CycleTransition(None, Fraction(-3, 2), duration=1, easing_exponent=1),
            CycleTransition(_tree(), 8, duration=2, easing_exponent=2),
        ],
    )
    settings = VideoSettings(fps=4, frame_count=30)
    schedule = frame_schedule(plan, settings)
    assert schedule == ((0, -6, -12, -18), (0, 0, 1, 2, 4, 6, 7, 8, 8))
    frames = [frame.copy() for frame in iter_cycle_frames(plan, image, settings)]
    expected = list(canonical_frames(plan, image))
    for index, frame in zip([0, 4, 12], expected, strict=True):
        np.testing.assert_array_equal(frames[index], frame)
    for k, step in enumerate(schedule[1], start=4):
        np.testing.assert_array_equal(frames[k], _shift(expected[1], _tree(), step))
    for frame in frames:
        np.testing.assert_array_equal(np.sort(frame.reshape(-1, 3), axis=0), np.sort(image.reshape(-1, 3), axis=0))


def test_global_easing_keeps_legacy_samples_and_adds_exact_anchors():
    image = _image(8)
    settings = VideoSettings(frame_count=21, easing_exponent=3)
    plain = prepare_single_cycle([image])
    (schedule,) = frame_schedule(plain, settings)
    assert tuple(offset % 64 for offset in schedule) == tuple(
        _frame_offset(k, settings.frame_count, 64, settings.easing_exponent) for k in range(settings.frame_count)
    )
    plan = prepare_single_cycle([image] * 3, offsets=[0, 7, 52])
    segments = frame_schedule(plan, settings)
    frames = [frame.copy() for frame in iter_cycle_frames(plan, image, settings)]
    assert len(frames) == settings.frame_count
    for index, frame in zip(
        [0, len(segments[0]), len(segments[0]) + len(segments[1])], canonical_frames(plan, image), strict=True
    ):
        np.testing.assert_array_equal(frames[index], frame)
    assert np.all(
        np.diff(
            np.concatenate([np.array(segment) + start for segment, start in zip(segments, [0, 7, 52], strict=True)])
        )
        >= 0
    )


@pytest.mark.parametrize('lossless', [False, True])
def test_animation_encodes_all_frames(tmp_path: Path, lossless: bool):
    ffmpeg = which('ffmpeg')
    if ffmpeg is None:
        pytest.skip('FFmpeg unavailable')
    image = _image(16)
    plan = prepare_multi_cycle([image, image], [CycleTransition(_tree(), -40)], closure='retrace')
    settings = (
        VideoSettings(frame_count=6, codec='ffv1')
        if lossless
        else VideoSettings(frame_count=6, codec='prores4444', pixel_format='yuva444p10le', quality=3)
    )
    path = save_cycle_animation(
        plan, image, tmp_path / ('synthesis.mkv' if lossless else 'synthesis.mov'), settings, ffmpeg=ffmpeg
    )
    decoded = run(
        [ffmpeg, '-v', 'error', '-i', str(path), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
        capture_output=True,
        check=True,
    ).stdout
    assert len(decoded) == settings.frame_count * image.nbytes
    if lossless:
        expected = b''.join(frame.tobytes() for frame in iter_cycle_frames(plan, image, settings))
        assert decoded == expected
