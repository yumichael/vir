import colorsys

import numpy as np
import pytest

import vir.core.color.conversions as conversion_module
from tests.typing_support import runtime_checked
from vir.core.base import ufuncs as uf
from vir.core.base.numeric_types import Matrix, StandardFloat, StandardFloatType, at2
from vir.core.color import ColorArray, ColorConversionSettings, ColorRepresentation, convert_colors

_DIRECT_CONVERSION_EDGES = (
    (ColorRepresentation.SRGB, ColorRepresentation.SRGB_CMY),
    (ColorRepresentation.SRGB_CMY, ColorRepresentation.SRGB),
    (ColorRepresentation.SRGB, ColorRepresentation.SRGB_HSV),
    (ColorRepresentation.SRGB_HSV, ColorRepresentation.SRGB),
    (ColorRepresentation.SRGB, ColorRepresentation.SRGB_HSL),
    (ColorRepresentation.SRGB_HSL, ColorRepresentation.SRGB),
    (ColorRepresentation.SRGB, ColorRepresentation.LINEAR_SRGB),
    (ColorRepresentation.LINEAR_SRGB, ColorRepresentation.SRGB),
    (ColorRepresentation.LINEAR_SRGB, ColorRepresentation.OKLAB),
    (ColorRepresentation.OKLAB, ColorRepresentation.LINEAR_SRGB),
    (ColorRepresentation.OKLAB, ColorRepresentation.OKLCH),
    (ColorRepresentation.OKLCH, ColorRepresentation.OKLAB),
)


def test_convert_colors_is_out_of_place_for_same_representation_and_noncontiguous_input():
    backing = np.arange(72, dtype=np.float32).reshape(4, 6, 3)
    colors = ColorArray(backing[:, ::2], ColorRepresentation.SRGB)

    converted = convert_colors(colors, ColorRepresentation.SRGB)

    np.testing.assert_array_equal(converted.values, colors.values)
    assert converted.representation is ColorRepresentation.SRGB
    assert converted.values.dtype == colors.values.dtype
    assert not np.shares_memory(converted.values, colors.values)


@pytest.mark.parametrize(
    ("representation", "expected"),
    [
        (
            ColorRepresentation.SRGB_HSV,
            [
                [0.0, 1.0, 1.0],
                [1.0 / 3.0, 1.0, 1.0],
                [2.0 / 3.0, 1.0, 1.0],
                [np.nan, 0.0, 1.0],
                [np.nan, 0.0, 0.25],
            ],
        ),
        (
            ColorRepresentation.SRGB_HSL,
            [
                [0.0, 1.0, 0.5],
                [1.0 / 3.0, 1.0, 0.5],
                [2.0 / 3.0, 1.0, 0.5],
                [np.nan, 0.0, 1.0],
                [np.nan, 0.0, 0.25],
            ],
        ),
    ],
)
def test_srgb_to_cylindrical_representations_uses_turns_and_nan_achromatic_hue(
    representation: ColorRepresentation, expected: list[list[float]]
):
    values = np.array(
        [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [1.0, 1.0, 1.0],
            [0.25, 0.25, 0.25],
        ],
        dtype=np.float64,
    )
    colors = ColorArray(values, ColorRepresentation.SRGB)

    converted = convert_colors(colors, representation)

    np.testing.assert_allclose(converted.values, expected, atol=1e-15, equal_nan=True)


def test_srgb_cylindrical_conversions_match_python_standard_library():
    rgb = np.random.default_rng(2357).random((64, 3))
    colors = ColorArray(rgb, ColorRepresentation.SRGB)
    expected_hsv = np.array(
        [
            colorsys.rgb_to_hsv(float(at2(rgb, i, 0)), float(at2(rgb, i, 1)), float(at2(rgb, i, 2)))
            for i in range(len(rgb))
        ]
    )
    hls = [
        colorsys.rgb_to_hls(float(at2(rgb, i, 0)), float(at2(rgb, i, 1)), float(at2(rgb, i, 2)))
        for i in range(len(rgb))
    ]
    expected_hsl = np.array([[hue, saturation, lightness] for hue, lightness, saturation in hls])

    for representation, expected in (
        (ColorRepresentation.SRGB_HSV, expected_hsv),
        (ColorRepresentation.SRGB_HSL, expected_hsl),
    ):
        converted = convert_colors(colors, representation)
        restored = convert_colors(ColorArray(expected, representation), ColorRepresentation.SRGB)

        np.testing.assert_allclose(converted.values, expected, rtol=1e-14, atol=1e-14)
        np.testing.assert_allclose(restored.values, rgb, rtol=1e-14, atol=1e-14)


@pytest.mark.parametrize("representation", [ColorRepresentation.SRGB_HSV, ColorRepresentation.SRGB_HSL])
def test_achromatic_cylindrical_inverse_does_not_read_nan_hue(representation: ColorRepresentation):
    cylindrical = ColorArray(
        np.array([[np.nan, 0.0, 0.25], [np.inf, 0.0, 0.75]], dtype=np.float64),
        representation,
    )

    converted = convert_colors(cylindrical, ColorRepresentation.SRGB)

    np.testing.assert_array_equal(converted.values, [[0.25, 0.25, 0.25], [0.75, 0.75, 0.75]])


@pytest.mark.parametrize("representation", [ColorRepresentation.SRGB_HSV, ColorRepresentation.SRGB_HSL])
def test_cylindrical_inverse_wraps_finite_hue_and_rejects_nonfinite_active_hue(representation: ColorRepresentation):
    cylindrical = ColorArray(
        np.array(
            [
                [-1.0 / 6.0, 1.0, 0.7],
                [5.0 / 6.0, 1.0, 0.7],
                [7.0 / 6.0, 1.0, 0.7],
                [1.0 / 6.0, 1.0, 0.7],
                [np.nan, 1.0, 0.7],
                [np.inf, 1.0, 0.7],
            ],
            dtype=np.float64,
        ),
        representation,
    )

    converted = convert_colors(cylindrical, ColorRepresentation.SRGB)

    np.testing.assert_allclose(converted.values[0, :], converted.values[1, :], rtol=1e-15, atol=1e-15)
    np.testing.assert_allclose(converted.values[2, :], converted.values[3, :], rtol=1e-15, atol=1e-15)
    assert np.all(np.isnan(converted.values[4:]))


def test_srgb_transfer_conversion_uses_iris_branches_without_clamping():
    encoded_values = np.array(
        [
            [-0.5, 0.0, 0.04045],
            [0.25, 0.5, 1.5],
        ],
        dtype=np.float64,
    )
    encoded = ColorArray(encoded_values, ColorRepresentation.SRGB)

    linear = convert_colors(encoded, ColorRepresentation.LINEAR_SRGB)

    expected = np.empty_like(encoded_values)
    linear_branch = encoded_values <= 0.04045
    expected[linear_branch] = encoded_values[linear_branch] / 12.92
    expected[~linear_branch] = ((encoded_values[~linear_branch] + 0.055) / 1.055) ** 2.4
    np.testing.assert_allclose(linear.values, expected, rtol=1e-15, atol=1e-15)

    restored = convert_colors(linear, ColorRepresentation.SRGB)
    restored_expected = np.empty_like(expected)
    encoded_branch = expected <= 0.0031308
    restored_expected[encoded_branch] = 12.92 * expected[encoded_branch]
    restored_expected[~encoded_branch] = 1.055 * expected[~encoded_branch] ** (1.0 / 2.4) - 0.055
    np.testing.assert_allclose(restored.values, restored_expected, rtol=1e-15, atol=1e-15)


def test_srgb_cmy_conversion_complements_each_channel_and_is_its_own_inverse():
    encoded_values = np.array(
        [
            [0.0, 0.5, 1.0],
            [-0.25, 0.25, 1.75],
        ],
        dtype=np.float64,
    )
    encoded = ColorArray(encoded_values, ColorRepresentation.SRGB)

    subtractive = convert_colors(encoded, ColorRepresentation.SRGB_CMY)
    restored = convert_colors(subtractive, ColorRepresentation.SRGB)

    np.testing.assert_allclose(subtractive.values, 1.0 - encoded_values, rtol=0, atol=0)
    np.testing.assert_allclose(restored.values, 1.0 - subtractive.values, rtol=0, atol=0)
    # One kernel pair serves both directions because the complement is an involution.
    assert (
        conversion_module._DIRECT_CONVERSIONS[ColorRepresentation.SRGB, ColorRepresentation.SRGB_CMY]  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
        is conversion_module._DIRECT_CONVERSIONS[ColorRepresentation.SRGB_CMY, ColorRepresentation.SRGB]  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
    )


def test_linear_srgb_to_oklab_matches_updated_reference_primaries():
    linear = ColorArray(np.eye(3, dtype=np.float64), ColorRepresentation.LINEAR_SRGB)

    oklab = convert_colors(linear, ColorRepresentation.OKLAB)

    expected = np.array(
        [
            [0.6279553606, 0.2248630611, 0.1258462985],
            [0.8664396115, -0.2338875742, 0.1794984799],
            [0.4520137184, -0.0324569842, -0.3115281477],
        ]
    )
    np.testing.assert_allclose(oklab.values, expected, rtol=1e-10, atol=1e-10)


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_linear_srgb_oklab_round_trip_preserves_negative_and_extended_values(dtype: StandardFloatType):
    values = np.array(
        [
            [-0.5, 0.2, 1.4],
            [1.2, -0.25, 0.4],
            [-1.0, -0.5, -0.1],
            [2.0, 1.5, 0.75],
        ],
        dtype=dtype,
    )
    linear = ColorArray(values, ColorRepresentation.LINEAR_SRGB)

    oklab = convert_colors(linear, ColorRepresentation.OKLAB)
    restored = convert_colors(oklab, ColorRepresentation.LINEAR_SRGB)

    tolerance = 2e-5 if dtype is np.float32 else 2e-6
    np.testing.assert_allclose(restored.values, values, rtol=tolerance, atol=tolerance)
    assert oklab.values.dtype == np.dtype(dtype)
    assert restored.values.dtype == np.dtype(dtype)


def test_oklab_to_oklch_uses_turns_and_zero_chroma_bypass():
    lab = ColorArray(
        np.array([[0.7, 0.3, 0.4], [0.2, 0.0, 0.0]], dtype=np.float64),
        ColorRepresentation.OKLAB,
    )

    lch = convert_colors(lab, ColorRepresentation.OKLCH)
    restored = convert_colors(lch, ColorRepresentation.OKLAB)

    expected_hue = uf.arctan2(0.4, 0.3) / (2.0 * np.pi)
    np.testing.assert_allclose(lch.values[0, :], np.array([0.7, 0.5, expected_hue]), rtol=1e-15, atol=1e-15)
    assert lch.values[1, 0] == 0.2
    assert lch.values[1, 1] == 0.0
    assert np.isnan(at2(lch.values.reshape(-1, 3), 1, 2))
    np.testing.assert_allclose(restored.values, lab.values, rtol=1e-15, atol=1e-15)


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_conversion_graph_connects_every_supported_representation(dtype: StandardFloatType):
    source = ColorArray(
        np.array([[0.1, 0.3, 0.8], [0.9, 0.2, 0.4]], dtype=dtype),
        ColorRepresentation.SRGB,
    )
    expected_by_representation = {
        representation: convert_colors(source, representation) for representation in ColorRepresentation
    }

    for source_colors in expected_by_representation.values():
        for target_representation, expected in expected_by_representation.items():
            converted = convert_colors(source_colors, target_representation)
            restored = convert_colors(converted, source_colors.representation)

            np.testing.assert_allclose(converted.values, expected.values, rtol=2e-5, atol=2e-6)
            np.testing.assert_allclose(restored.values, source_colors.values, rtol=4e-5, atol=4e-6)
            assert converted.representation is target_representation
            assert converted.values.dtype == np.dtype(dtype)
            assert converted.color_shape == source.color_shape


def test_convert_colors_accepts_empty_arrays_and_requires_typed_inputs():
    empty = ColorArray(np.empty((2, 0, 3), dtype=np.float64), ColorRepresentation.SRGB_HSL)

    converted = convert_colors(empty, ColorRepresentation.OKLCH)

    assert converted.values.shape == (2, 0, 3)
    assert converted.representation is ColorRepresentation.OKLCH
    with pytest.raises(TypeError, match="ColorArray"):
        _ = runtime_checked(convert_colors)(empty.values, ColorRepresentation.SRGB)
    with pytest.raises(TypeError, match="ColorRepresentation"):
        _ = runtime_checked(convert_colors)(empty, "oklab")
    with pytest.raises(TypeError, match="ColorConversionSettings"):
        _ = runtime_checked(convert_colors)(empty, ColorRepresentation.SRGB, settings="parallel")


def test_convert_colors_selects_serial_or_parallel_kernels_from_the_explicit_threshold(monkeypatch: pytest.MonkeyPatch):
    edge = (ColorRepresentation.SRGB, ColorRepresentation.SRGB_HSV)
    selected: list[str] = []

    def serial(values: Matrix[StandardFloat], output: Matrix[StandardFloat]):
        selected.append("serial")
        output[:] = values

    def parallel(values: Matrix[StandardFloat], output: Matrix[StandardFloat]):
        selected.append("parallel")
        output[:] = values

    monkeypatch.setitem(
        conversion_module._DIRECT_CONVERSIONS,  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
        edge,
        conversion_module._ConversionKernels(serial=serial, parallel=parallel),  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
    )
    colors = ColorArray(np.zeros((3, 3), dtype=np.float64), ColorRepresentation.SRGB)

    _ = convert_colors(
        colors,
        ColorRepresentation.SRGB_HSV,
        settings=ColorConversionSettings(parallel_min_color_count=None),
    )
    _ = convert_colors(
        colors,
        ColorRepresentation.SRGB_HSV,
        settings=ColorConversionSettings(parallel_min_color_count=4),
    )
    _ = convert_colors(
        colors,
        ColorRepresentation.SRGB_HSV,
        settings=ColorConversionSettings(parallel_min_color_count=3),
    )
    monkeypatch.setattr(
        conversion_module,
        "get_color_conversion_settings",
        lambda: ColorConversionSettings(parallel_min_color_count=1),
    )
    _ = convert_colors(colors, ColorRepresentation.SRGB_HSV)

    assert selected == ["serial", "serial", "parallel", "parallel"]


@pytest.mark.parametrize(("source_representation", "target_representation"), _DIRECT_CONVERSION_EDGES)
@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_parallel_direct_conversions_match_serial(
    source_representation: ColorRepresentation, target_representation: ColorRepresentation, dtype: StandardFloatType
):
    values = np.random.default_rng(2357).random((257, 3), dtype=dtype)
    values[0] = 0.0
    values[1] = np.nan
    colors = ColorArray(values, source_representation)

    serial = convert_colors(
        colors,
        target_representation,
        settings=ColorConversionSettings(parallel_min_color_count=None),
    )
    parallel = convert_colors(
        colors,
        target_representation,
        settings=ColorConversionSettings(parallel_min_color_count=1),
    )

    np.testing.assert_allclose(parallel.values, serial.values, rtol=0.0, atol=0.0, equal_nan=True)
