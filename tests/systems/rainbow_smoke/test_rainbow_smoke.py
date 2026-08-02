import numpy as np
import pytest

from tori.core.color import translations as color_translations_module
from tori.core.color.color_utilities import format_image_255, get_all_rgb_colors
from tori.systems.iris import ColorVectorSpace, Policy, VectorArray
from tori.systems.rainbow_smoke import rainbow_smoke, rainbow_smoke_play


def _rainbow_smoke_kwargs():
    return dict(
        canvas_shape=(2, 4),
        algorithm="minimum_neighbor_ordered_colors",
        colorspace="rgb",
        connectivity="four",
        frontier_choice_power=np.inf,
        start="b_t",
        seed=0,
    )


def _colors_in_paint_order(result):
    return result["image"].reshape((-1, 3))[np.argsort(result["paint"])]


@pytest.mark.parametrize("colorspace", ["rgb", "oklab"])
def test_rainbow_smoke_uses_tagged_colors_until_njit_algorithm_boundary(colorspace):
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


def test_rainbow_smoke_reports_aligned_progress_and_structured_timings(monkeypatch):
    output = []
    monkeypatch.setattr(rainbow_smoke_play, '_print_progress', output.append)

    result = rainbow_smoke(**_rainbow_smoke_kwargs())

    phases = [
        'validate_parameters',
        'initialize_random',
        'create_canvas',
        'allocate_paint',
        'choose_starts',
        'generate_colors',
        'permute_colors',
        'prepare_colors',
        'compile_algorithm',
        'grow',
        'render_image',
    ]
    assert output[0] == (
        '[rainbow_smoke]  phase=-                    event=start  elapsed_s=        - total_s=    0.000'
    )
    assert output[-1].startswith(
        '[rainbow_smoke]  phase=-                    event=done   elapsed_s=        - total_s='
    )
    assert [message.split()[1].removeprefix('phase=') for message in output[1:-1:2]] == phases
    assert all('event=start' in message for message in output[1:-1:2])
    assert all('event=done' in message for message in output[2:-1:2])
    assert list(result['timings']) == phases
    assert result['time_internal'] == result['timings']['grow']
    assert result['time'] >= sum(result['timings'].values())


def test_iris_generator_uses_requested_settings_and_preserves_generated_order(monkeypatch):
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
    compile_call = {}
    generate_call = {}

    class Generator:
        def generate(self, length, *, rng_key):
            generate_call.update(length=length, rng_key=rng_key)
            return VectorArray(values, ColorVectorSpace.SRGB)

    def compile_generator(source, **kwargs):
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


def test_iris_permuter_reorders_original_allrgb_uint8_without_repacking(monkeypatch):
    compile_call = {}
    permutation_call = {}

    class Permuter:
        def get_permutation(self, input_array, *, rng_key):
            permutation_call.update(input_array=input_array, rng_key=rng_key)
            return np.arange(len(input_array) - 1, -1, -1, dtype=np.int32)

    def compile_permuter(source, **kwargs):
        compile_call.update(source=source, **kwargs)
        return Permuter()

    def reject_repacking(_values):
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
    assert permutation_call["input_array"].vector_space is ColorVectorSpace.SRGB
    expected = (get_all_rgb_colors(1) * 128).astype(np.uint8)[::-1]
    np.testing.assert_array_equal(_colors_in_paint_order(result), expected)
    assert result["params_aliased"]["o"] == "<[1':]"
