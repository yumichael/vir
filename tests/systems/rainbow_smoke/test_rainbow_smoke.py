from datetime import datetime

import numpy as np
import pytest

from vir.core.base.numeric_types import Matrix, StandardFloat
from vir.core.color import translations as color_translations_module
from vir.core.color.color_utilities import format_image_255, get_all_rgb_colors
from vir.core.structures.nearest_neighbor import get_nearest_neighbor_index_jitclass
from vir.systems.iris import ColorVectorSpace, Policy, VectorArray
from vir.systems.rainbow_smoke import rainbow_smoke, rainbow_smoke_play
from vir.systems.rainbow_smoke.rainbow_smoke import get_nearest_query
from vir.systems.rainbow_smoke.rainbow_smoke_play import RainbowSmokeResult


def _rainbow_smoke_kwargs():
    return dict(
        canvas_shape=(2, 4),
        algorithm="grow_by_best_neighbor_from_ordered_colors",
        colorspace="rgb",
        connectivity="four",
        frontier_choice_power=np.inf,
        start="b_t",
        seed=0,
    )


def _colors_in_paint_order(result: RainbowSmokeResult):
    return result["image"].reshape((-1, 3))[np.argsort(result["paint"])]


@pytest.mark.parametrize("colorspace", ["rgb", "oklab"])
def test_rainbow_smoke_uses_tagged_colors_until_njit_algorithm_boundary(colorspace: str):
    result = rainbow_smoke(
        **_rainbow_smoke_kwargs()
        | dict(
            colorspace=colorspace,
            color_set="allrgb",
            color_order="_rgb",
        )
    )

    assert result["image"].shape == (2, 4, 3)
    assert result["image"].dtype == np.dtype(np.uint8)
    np.testing.assert_array_equal(np.sort(result["paint"]), np.arange(8))
    assert len(np.unique(result["image"].reshape((-1, 3)), axis=0)) == 8


def test_default_color_permuter_preserves_allrgb_uint8_order():
    result = rainbow_smoke(**_rainbow_smoke_kwargs())

    expected = (get_all_rgb_colors(1) * 128).astype(np.uint8)
    np.testing.assert_array_equal(_colors_in_paint_order(result), expected)


def test_rainbow_smoke_reports_aligned_progress_and_structured_timings(capsys: pytest.CaptureFixture[str]):
    result = rainbow_smoke(**_rainbow_smoke_kwargs())
    output = capsys.readouterr().err.splitlines()

    phases = [
        'validate_parameters',
        'initialize_random',
        'create_canvas',
        'allocate_paint',
        'choose_starts',
        'generate_colors',
        'permute_colors',
        'prepare_colors',
        'select_implementation',
        'compile_algorithm',
        'grow',
        'render_image',
    ]
    assert all(message.startswith('[rainbow_smoke]  time=') for message in output)
    assert all(
        datetime.fromisoformat(message.split()[1].removeprefix('time=')).tzinfo is not None for message in output
    )
    assert (
        output[0].split(' phase=', 1)[1]
        == '-                         event=start  elapsed_s=        - total_s=    0.000'
    )
    assert (
        output[-1]
        .split(' phase=', 1)[1]
        .startswith('-                         event=done   elapsed_s=        - total_s=')
    )
    assert [message.split()[2].removeprefix('phase=') for message in output[1:-1:2]] == phases
    assert all('event=start' in message for message in output[1:-1:2])
    assert all('event=done' in message for message in output[2:-1:2])
    assert list(result['timings']) == phases
    assert result['time_internal'] == result['timings']['grow']
    assert result['time'] >= sum(result['timings'].values())


def test_iris_generator_uses_requested_settings_and_preserves_generated_order(monkeypatch: pytest.MonkeyPatch):
    values = np.array(
        [
            [0.0, 0.0, 0.0],
            [0.1, 0.2, 0.3],
            [0.2, 0.3, 0.4],
            [0.3, 0.4, 0.5],
            [0.4, 0.5, 0.6],
            [0.5, 0.6, 0.7],
            [0.6, 0.7, 0.8],
            [0.7, 0.8, 0.9],
        ],
        dtype=np.float32,
    )
    compile_call: dict[str, object] = {}
    generate_call: dict[str, object] = {}

    class Generator:
        def generate(self, length: int, *, rng_key: int):
            generate_call.update(length=length, rng_key=rng_key)
            return VectorArray(values, ColorVectorSpace.SRGB)

    def compile_generator(source: str, **kwargs: object):
        compile_call.update(source=source, **kwargs)
        return Generator()

    monkeypatch.setattr(rainbow_smoke_play, "compile_generator", compile_generator)

    result = rainbow_smoke(
        **_rainbow_smoke_kwargs()
        | dict(
            color_generator="s<J",
            int_type=np.int32,
            float_type=np.float32,
        )
    )

    assert compile_call == {
        "source": "s<J",
        "environment": "color",
        "count_dtype": np.int32,
        "value_dtype": np.float32,
        "inexact_index_policy": Policy.ALLOW,
        "representative_read_policy": Policy.ALLOW,
        "nan_output_policy": Policy.ERROR,
    }
    assert generate_call == {"length": 8, "rng_key": 0}
    np.testing.assert_array_equal(_colors_in_paint_order(result), format_image_255(values))
    assert result["params_aliased"]["c"] == "s<J"


# Three colors placed so that each of L1, L2 and Linf picks a different one from the origin, which pins down which
# index query every metric routes to. Distances from the origin:
#   L1:   red 3.0    green 4.0    blue 3.6      -> red
#   L2^2: red 9.0    green 8.0    blue 7.2      -> blue
#   Linf: red 3.0    green 2.0    blue 2.4      -> green
METRIC_PROBE_COLORS: Matrix[StandardFloat] = np.array([[3.0, 0.0, 0.0], [2.0, 2.0, 0.0], [2.4, 1.2, 0.0]])
RED, GREEN, BLUE = 0, 1, 2


@pytest.mark.parametrize(
    ("color_distance_metric", "expected_label"),
    [(1.0, RED), (1.5, BLUE), (2.0, BLUE), (3.0, BLUE), (np.inf, GREEN)],
)
def test_color_distance_metric_selects_matching_index_query(color_distance_metric: float, expected_label: int):
    nearest_color = get_nearest_query(color_distance_metric)
    index = get_nearest_neighbor_index_jitclass(np.int64, np.float64, np.int64)(8, 3, 8)
    for label in range(len(METRIC_PROBE_COLORS)):
        index[label] = METRIC_PROBE_COLORS[label, :]

    label, point = nearest_color(index, np.zeros(3))

    assert label == expected_label
    np.testing.assert_array_equal(point, METRIC_PROBE_COLORS[expected_label, :])


def test_color_distance_metric_rejects_unsupported_specifications():
    # Exponents below 1 are not metrics, and no non-Lp metric is named yet.
    for color_distance_metric in (0.5, 0, -1, 'ciede2000'):
        with pytest.raises(AssertionError):
            _ = rainbow_smoke(**_rainbow_smoke_kwargs() | dict(color_distance_metric=color_distance_metric))


def test_color_distance_metric_defaults_to_euclidean():
    default = rainbow_smoke(**_rainbow_smoke_kwargs())
    explicit_float = rainbow_smoke(**_rainbow_smoke_kwargs() | dict(color_distance_metric=2.0))
    explicit_int = rainbow_smoke(**_rainbow_smoke_kwargs() | dict(color_distance_metric=2))

    np.testing.assert_array_equal(default["paint"], explicit_float["paint"])
    np.testing.assert_array_equal(default["paint"], explicit_int["paint"])
    assert explicit_float["params_aliased"]["cd"] == 2.0


@pytest.mark.parametrize("color_distance_metric", [1, 1.5, 2, 3, np.inf])
def test_color_distance_metric_still_paints_every_pixel(color_distance_metric: float):
    result = rainbow_smoke(
        **_rainbow_smoke_kwargs() | dict(canvas_shape=(8, 8), color_distance_metric=color_distance_metric)
    )

    np.testing.assert_array_equal(np.sort(result["paint"]), np.arange(64))
    assert len(np.unique(result["image"].reshape((-1, 3)), axis=0)) == 64


def test_color_distance_metric_reaches_the_growth_loop():
    """A metric far enough from Euclidean has to reorder some placement, not just compile to a different query."""
    euclidean = rainbow_smoke(**_rainbow_smoke_kwargs() | dict(canvas_shape=(16, 32)))

    for color_distance_metric in (3, np.inf):
        result = rainbow_smoke(
            **_rainbow_smoke_kwargs() | dict(canvas_shape=(16, 32), color_distance_metric=color_distance_metric)
        )
        assert not np.array_equal(result["paint"], euclidean["paint"]), color_distance_metric


def test_iris_permuter_reorders_original_allrgb_uint8_without_repacking(monkeypatch: pytest.MonkeyPatch):
    compile_call: dict[str, object] = {}
    permutation_call: dict[str, object] = {}

    class Permuter:
        def get_permutation(self, input_array: VectorArray, *, rng_key: int):
            permutation_call.update(input_array=input_array, rng_key=rng_key)
            return np.arange(len(input_array) - 1, -1, -1, dtype=np.int32)

    def compile_permuter(source: str, **kwargs: object):
        compile_call.update(source=source, **kwargs)
        return Permuter()

    def reject_repacking(_values: object):
        raise AssertionError("allrgb must retain its original packed RGB array")

    monkeypatch.setattr(rainbow_smoke_play, "compile_permuter", compile_permuter)
    monkeypatch.setattr(color_translations_module, "format_image_255", reject_repacking)

    result = rainbow_smoke(
        **_rainbow_smoke_kwargs()
        | dict(
            color_generator="allrgb",
            color_permuter="<[1':]",
            int_type=np.int32,
            float_type=np.float32,
        )
    )

    assert compile_call == {
        "source": "<[1':]",
        "environment": "color",
        "count_dtype": np.int32,
        "value_dtype": np.float32,
        "inexact_index_policy": Policy.ALLOW,
        "representative_read_policy": Policy.ALLOW,
    }
    assert permutation_call["rng_key"] == 0
    assert isinstance(permutation_call["input_array"], VectorArray)
    assert permutation_call["input_array"].vector_space is ColorVectorSpace.SRGB
    expected = (get_all_rgb_colors(1) * 128).astype(np.uint8)[::-1]
    np.testing.assert_array_equal(_colors_in_paint_order(result), expected)
    assert result["params_aliased"]["o"] == "<[1':]"


@pytest.mark.parametrize(
    ('parameters', 'invalid_parameter'),
    [
        (dict(a=0, nra='a'), 'neighborhood_representative_algorithm'),
        (dict(a=0, pd=2), 'pixel_distance_metric'),
        (dict(a=1, fcp=np.inf), 'frontier_choice_power'),
        (dict(a=1, pd=2), 'pixel_distance_metric'),
        (dict(a=2, fcp=0), 'frontier_choice_power'),
        (dict(a=2, nra='a'), 'neighborhood_representative_algorithm'),
    ],
)
def test_incompatible_algorithm_options_fail_before_rainbow_smoke_starts(
    monkeypatch: pytest.MonkeyPatch, parameters: dict[str, object], invalid_parameter: str
):
    def reject_start(*_args: object, **_kwargs: object):
        pytest.fail('Parameter validation must finish before rainbow_smoke starts')

    monkeypatch.setattr(rainbow_smoke_play, 'ProgressReporter', reject_start)

    with pytest.raises(ValueError, match=f"'{invalid_parameter}' may only be supplied for algorithm"):
        _ = rainbow_smoke(x=0, z=(2, 4), q=0, s='b_t', **parameters)


@pytest.mark.parametrize(
    'parameters',
    [
        dict(a=0),
        dict(a=1),
        dict(a=2),
        dict(algorithm='grow_by_best_neighbor_from_ordered_colors', fcp=0),
        dict(algorithm='average_neighbors_ordered_colors', nra='mn'),
        dict(algorithm='grow_by_closest_pixel_to_best_from_ordered_colors', pd=1),
    ],
)
def test_each_algorithm_paints_with_default_or_matching_explicit_options(parameters: dict[str, object]):
    arguments = dict(x=0, z=(2, 4), q=0, s='b_t') | parameters

    result = rainbow_smoke(**arguments)

    np.testing.assert_array_equal(np.sort(result['paint']), np.arange(8))
    assert result['image'].shape == (2, 4, 3)
    assert result['image'].dtype == np.dtype(np.uint8)
    assert len(np.unique(result['image'].reshape((-1, 3)), axis=0)) == 8
    assert result['params'] == arguments
