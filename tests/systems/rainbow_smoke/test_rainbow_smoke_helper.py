import numpy as np
import pytest

from vir.core.color import (
    ColorArray,
    ColorProperty,
    ColorRepresentation,
    ColorTranslations,
    convert_colors,
    get_color_property,
)
from vir.systems.rainbow_smoke.rainbow_smoke_helper import (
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


@pytest.mark.parametrize("color_order", ["sf_rk;0", "sf~_rk;0", "ok_lch", "_rgb", "_`R~"])
def test_legacy_color_order_detection_accepts_only_the_defined_legacy_prefixes(color_order: str):
    assert is_legacy_color_order(color_order)


@pytest.mark.parametrize("color_order", ["<!h", ":color:<!h", "  <!h", "*", "rgb"])
def test_legacy_color_order_detection_defers_every_other_string_to_iris(color_order: str):
    assert not is_legacy_color_order(color_order)


@pytest.mark.parametrize(
    ("color_order", "representation", "coordinate_order"),
    [
        ("_hsv", ColorRepresentation.SRGB_HSV, (2, 1, 0)),
        ("ok_lch", ColorRepresentation.OKLCH, (2, 1, 0)),
    ],
)
def test_get_color_reorder_uses_cached_tagged_representation(
    color_order: str, representation: ColorRepresentation, coordinate_order: tuple[int, int, int]
):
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

    hsl = convert_colors(colors.srgb, ColorRepresentation.SRGB_HSL)
    ctl = np.empty_like(hsl.values)
    ctl[..., 0] = get_color_property(colors.srgb, ColorProperty.SRGB_CHROMA)
    ctl[..., 1:] = hsl.values[..., 1:]
    expected = np.lexsort([ctl[..., coordinate] for coordinate in (2, 1, 0)])
    np.testing.assert_array_equal(reorder, expected)


@pytest.mark.parametrize('shape', [(3,), (2, 2, 3)])
def test_color_reorder_rejects_non_palette_shapes(shape: tuple[int, ...]):
    translations = ColorTranslations(ColorArray(np.zeros(shape, dtype=np.float64), ColorRepresentation.SRGB))
    with pytest.raises(ValueError, match='palette with shape'):
        get_color_reorder(
            'sf_rk;0',
            color_translations=translations,
            rng_color_shuffle=np.random.default_rng(1),
            rng_gray_hues=np.random.default_rng(2),
            hue_offset=0.0,
        )
