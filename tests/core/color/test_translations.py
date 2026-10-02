import numpy as np
import pytest

from tests.typing_support import runtime_checked
from vir.core.color import ColorArray, ColorRepresentation, ColorTranslations, convert_colors
from vir.core.color.color_utilities import format_image_255


def _make_srgb():
    values = np.array(
        [
            [0.0, 0.0, 0.0],
            [1.0, 1.0, 1.0],
            [1.0, 0.0, 0.0],
            [0.2, 0.7, 0.4],
        ],
        dtype=np.float64,
    )
    return ColorArray(values, ColorRepresentation.SRGB)


def test_color_translations_caches_tagged_conversions_from_source_colors():
    srgb = _make_srgb()
    colors = ColorTranslations(srgb)

    hsv = colors.get(ColorRepresentation.SRGB_HSV)

    assert colors.colors is srgb
    assert colors.srgb is srgb
    assert hsv is colors.get(ColorRepresentation.SRGB_HSV)
    assert hsv.representation is ColorRepresentation.SRGB_HSV


def test_color_translations_preserves_native_colors_and_derives_packed_srgb():
    srgb = _make_srgb()
    oklab = convert_colors(srgb, ColorRepresentation.OKLAB)

    colors = ColorTranslations(oklab)

    assert colors.get(ColorRepresentation.OKLAB) is oklab
    np.testing.assert_allclose(colors.srgb.values, srgb.values, rtol=1e-6, atol=1e-6)
    np.testing.assert_array_equal(colors.rgb_uint8, format_image_255(srgb.values))


def test_color_translations_retains_caller_supplied_packed_colors():
    srgb = _make_srgb()
    rgb_uint8 = np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12]], dtype=np.uint8)

    colors = ColorTranslations(srgb, rgb_uint8)

    assert colors.rgb_uint8 is rgb_uint8


def test_color_translations_validates_packed_and_float_color_pair():
    rgb_uint8 = np.zeros((2, 3), dtype=np.uint8)
    srgb = ColorArray(np.zeros((2, 3), dtype=np.float64), ColorRepresentation.SRGB)

    with pytest.raises(TypeError, match="uint8"):
        _ = runtime_checked(ColorTranslations)(srgb, runtime_checked(rgb_uint8.astype)(np.int64))
    with pytest.raises(TypeError, match="ColorArray"):
        _ = runtime_checked(ColorTranslations)(srgb.values, rgb_uint8)
    with pytest.raises(ValueError, match="same shape"):
        _ = ColorTranslations(srgb, rgb_uint8[:1])
