from typing import cast

import numpy as np
import pytest

from tests.typing_support import runtime_checked
from vir.core.base.numeric_types import StandardFloatType
from vir.core.color import (
    ColorArray,
    ColorProperty,
    ColorRepresentation,
    ColorVectorSpace,
    convert_colors,
    get_color_property,
)


def test_color_property_identifies_its_vector_space_and_canonical_representation():
    assert ColorProperty.SRGB_CHROMA.vector_space is ColorVectorSpace.SRGB
    assert ColorProperty.SRGB_CHROMA.canonical_representation is ColorRepresentation.SRGB
    assert ColorProperty.SRGB_CHROMA != ColorVectorSpace.SRGB
    assert ColorProperty.SRGB_CHROMA != "srgb_chroma"
    assert str(ColorProperty.SRGB_CHROMA) == "srgb_chroma"


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_get_srgb_chroma_preserves_shape_and_dtype(dtype: StandardFloatType):
    backing = np.array(
        [
            [[0.1, 0.8, 0.3], [0.4, 0.4, 0.4], [0.9, -0.2, 0.5], [0.7, 0.2, 0.6]],
            [[0.6, 0.3, 0.1], [0.2, 0.9, 0.5], [0.1, 0.1, 0.8], [0.3, 0.7, 0.4]],
        ],
        dtype=dtype,
    )
    values = backing[:, ::2]
    colors = ColorArray(values, ColorRepresentation.SRGB)

    chroma = get_color_property(colors, ColorProperty.SRGB_CHROMA)

    expected = np.max(values, axis=-1) - np.min(values, axis=-1)
    np.testing.assert_array_equal(chroma, expected)
    assert chroma.shape == colors.color_shape
    assert chroma.dtype == colors.dtype
    assert not np.shares_memory(chroma, colors.values)


def test_get_srgb_chroma_propagates_nan_and_ieee_infinities():
    values = np.array(
        [
            [np.nan, 0.2, 0.3],
            [np.inf, 0.2, -np.inf],
            [np.inf, np.inf, np.inf],
        ],
        dtype=np.float64,
    )
    colors = ColorArray(values, ColorRepresentation.SRGB)

    with np.errstate(invalid="ignore"):
        chroma = get_color_property(colors, ColorProperty.SRGB_CHROMA)

    assert np.isnan(cast(np.float64, chroma[0]))
    assert np.isposinf(cast(np.float64, chroma[1]))
    assert np.isnan(cast(np.float64, chroma[2]))


def test_get_srgb_chroma_accepts_one_color_and_empty_arrays():
    one = ColorArray(np.array([0.2, 0.9, 0.4], dtype=np.float32), ColorRepresentation.SRGB)
    empty = ColorArray(np.empty((2, 0, 3), dtype=np.float64), ColorRepresentation.SRGB)

    one_chroma = get_color_property(one, ColorProperty.SRGB_CHROMA)
    empty_chroma = get_color_property(empty, ColorProperty.SRGB_CHROMA)

    assert one_chroma.shape == ()
    assert one_chroma.item() == pytest.approx(0.7)
    assert empty_chroma.shape == (2, 0)


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_get_srgb_chroma_accepts_every_supported_input_representation(dtype: StandardFloatType):
    source = ColorArray(
        np.array(
            [
                [[0.1, 0.3, 0.8], [0.9, 0.2, 0.4]],
                [[0.7, 0.6, 0.2], [0.3, 0.8, 0.5]],
            ],
            dtype=dtype,
        ),
        ColorRepresentation.SRGB,
    )
    expected = np.max(source.values, axis=-1) - np.min(source.values, axis=-1)

    for representation in ColorRepresentation:
        represented = convert_colors(source, representation)
        chroma = get_color_property(represented, ColorProperty.SRGB_CHROMA)

        np.testing.assert_allclose(chroma, expected, rtol=2e-5, atol=2e-6)
        assert chroma.shape == source.color_shape
        assert chroma.dtype == np.dtype(dtype)


def test_get_color_property_requires_typed_inputs():
    colors = ColorArray(np.zeros((2, 3), dtype=np.float64), ColorRepresentation.SRGB)

    with pytest.raises(TypeError, match="ColorArray"):
        runtime_checked(get_color_property)(colors.values, ColorProperty.SRGB_CHROMA)
    with pytest.raises(TypeError, match="ColorProperty"):
        runtime_checked(get_color_property)(colors, "srgb_chroma")
