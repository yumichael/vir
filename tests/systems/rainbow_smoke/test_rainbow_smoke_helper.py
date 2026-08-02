import numpy as np
import pytest

from tori.core.color import ColorArray, ColorProperty, ColorRepresentation, convert_colors, get_color_property
from tori.core.color.color_utilities import format_image_255
from tori.systems.rainbow_smoke.rainbow_smoke_helper import (
    ColorTranslations,
    get_color_reorder,
    is_legacy_color_order,
)


def _make_translations():
    rgb_uint8 = np.array(
        [
            [0, 0, 0],
            [255, 255, 255],
            [255, 0, 0],
            [0, 255, 0],
            [0, 0, 255],
            [51, 179, 102],
            [204, 76, 153],
            [102, 128, 230],
        ],
        dtype=np.uint8,
    )
    srgb = ColorArray(rgb_uint8.astype(np.float64) / 255.0, ColorRepresentation.SRGB)
    return ColorTranslations(colors=srgb, rgb_uint8=rgb_uint8)


def test_color_translations_caches_tagged_native_conversions_and_ctl_property():
    colors = _make_translations()

    hsv = colors.get(ColorRepresentation.SRGB_HSV)
    ctl = colors.get_ctl()
    hsl = convert_colors(colors.srgb, ColorRepresentation.SRGB_HSL)

    assert hsv is colors.get(ColorRepresentation.SRGB_HSV)
    assert hsv.representation is ColorRepresentation.SRGB_HSV
    np.testing.assert_allclose(ctl[..., 0], get_color_property(colors.srgb, ColorProperty.SRGB_CHROMA))
    np.testing.assert_allclose(ctl[..., 1:], hsl.values[..., 1:])
    assert ctl.dtype == colors.srgb.dtype


def test_color_translations_preserves_native_colors_and_derives_packed_srgb():
    srgb = _make_translations().srgb
    oklab = convert_colors(srgb, ColorRepresentation.OKLAB)

    colors = ColorTranslations(colors=oklab)

    assert colors.get(ColorRepresentation.OKLAB) is oklab
    np.testing.assert_array_equal(colors.rgb_uint8, format_image_255(srgb.values))


@pytest.mark.parametrize("color_order", ["sf_rk;0", "sf~_rk;0", "ok_lch", "_rgb", "_`R~"])
def test_legacy_color_order_detection_accepts_only_the_defined_legacy_prefixes(color_order):
    assert is_legacy_color_order(color_order)


@pytest.mark.parametrize("color_order", ["<!h", ":color:<!h", "  <!h", "*", "rgb"])
def test_legacy_color_order_detection_defers_every_other_string_to_iris(color_order):
    assert not is_legacy_color_order(color_order)


@pytest.mark.parametrize(
    ("color_order", "representation", "coordinate_order"),
    [
        ("_hsv", ColorRepresentation.SRGB_HSV, (2, 1, 0)),
        ("ok_lch", ColorRepresentation.OKLCH, (2, 1, 0)),
    ],
)
def test_get_color_reorder_uses_cached_tagged_representation(color_order, representation, coordinate_order):
    colors = _make_translations()

    reorder = get_color_reorder(
        color_order,
        color_translations=colors,
        rng_color_shuffle=np.random.default_rng(1),
        rng_gray_hues=np.random.default_rng(2),
        hue_offset=0.125,
    )

    represented = colors.get(representation)
    expected = np.lexsort([represented.values[..., coordinate] for coordinate in coordinate_order])
    np.testing.assert_array_equal(reorder, expected)


def test_get_color_reorder_builds_ctl_from_core_hsl_and_srgb_chroma():
    colors = _make_translations()

    reorder = get_color_reorder(
        "_ctl",
        color_translations=colors,
        rng_color_shuffle=np.random.default_rng(1),
        rng_gray_hues=np.random.default_rng(2),
        hue_offset=0.0,
    )

    ctl = colors.get_ctl()
    expected = np.lexsort([ctl[..., coordinate] for coordinate in (2, 1, 0)])
    np.testing.assert_array_equal(reorder, expected)


def test_color_translations_validates_packed_and_float_color_pair():
    rgb_uint8 = np.zeros((2, 3), dtype=np.uint8)
    srgb = ColorArray(np.zeros((2, 3), dtype=np.float64), ColorRepresentation.SRGB)

    with pytest.raises(TypeError, match="uint8"):
        ColorTranslations(srgb, rgb_uint8.astype(np.int64))
    with pytest.raises(TypeError, match="ColorArray"):
        ColorTranslations(srgb.values, rgb_uint8)
    with pytest.raises(ValueError, match="same shape"):
        ColorTranslations(srgb, rgb_uint8[:1])
