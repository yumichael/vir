import numpy as np
import pytest

from tori.core.color import (
    ColorArray,
    ColorProperty,
    ColorRepresentation,
    ColorVectorSpace,
    get_color_property,
)


def test_color_property_identifies_its_vector_space_and_canonical_representation():
    assert ColorProperty.SRGB_CHROMA.vector_space is ColorVectorSpace.SRGB
    assert ColorProperty.SRGB_CHROMA.canonical_representation is ColorRepresentation.SRGB
    assert ColorProperty.SRGB_CHROMA != ColorVectorSpace.SRGB
    assert ColorProperty.SRGB_CHROMA != "srgb_chroma"
    assert str(ColorProperty.SRGB_CHROMA) == "srgb_chroma"


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_get_srgb_chroma_preserves_shape_and_dtype(dtype):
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

    assert np.isnan(chroma[0])
    assert np.isposinf(chroma[1])
    assert np.isnan(chroma[2])


def test_get_srgb_chroma_accepts_one_color_and_empty_arrays():
    one = ColorArray(np.array([0.2, 0.9, 0.4], dtype=np.float32), ColorRepresentation.SRGB)
    empty = ColorArray(np.empty((2, 0, 3), dtype=np.float64), ColorRepresentation.SRGB)

    one_chroma = get_color_property(one, ColorProperty.SRGB_CHROMA)
    empty_chroma = get_color_property(empty, ColorProperty.SRGB_CHROMA)

    assert one_chroma.shape == ()
    assert one_chroma.item() == pytest.approx(0.7)
    assert empty_chroma.shape == (2, 0)


def test_get_color_property_requires_typed_inputs_and_canonical_representation():
    colors = ColorArray(np.zeros((2, 3), dtype=np.float64), ColorRepresentation.SRGB)
    hsv_colors = ColorArray(np.zeros((2, 3), dtype=np.float64), ColorRepresentation.SRGB_HSV)

    with pytest.raises(TypeError, match="ColorArray"):
        get_color_property(colors.values, ColorProperty.SRGB_CHROMA)
    with pytest.raises(TypeError, match="ColorProperty"):
        get_color_property(colors, "srgb_chroma")
    with pytest.raises(ValueError, match="requires srgb input, got srgb_hsv"):
        get_color_property(hsv_colors, ColorProperty.SRGB_CHROMA)
