import numpy as np
import pytest

from tests.typing_support import runtime_checked
from vir.core.base.numeric_types import at2
from vir.core.color import ColorArray, ColorRepresentation
from vir.core.color.color_utilities import get_colorspace_cycle_color_walks, sort_colors_generalized


def test_sort_colors_generalized_preserves_representation():
    colors = ColorArray(
        np.array([[0.8, 0.1, 0.3], [0.2, 0.9, 0.4], [0.5, 0.4, 0.7]], dtype=np.float32),
        ColorRepresentation.SRGB,
    )
    attributes = np.array([[2.0, 0.0], [1.0, 2.0], [1.0, 1.0]])

    sorted_colors = sort_colors_generalized(colors, attributes, [0, 1])

    assert sorted_colors.representation is ColorRepresentation.SRGB
    np.testing.assert_array_equal(sorted_colors.values, colors.values[[2, 1, 0]])


def test_colorspace_cycle_walks_are_deterministic_tagged_srgb_permutations():
    values = np.array(
        [
            [0.0, 0.0, 0.0],
            [1.0, 1.0, 1.0],
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [0.2, 0.7, 0.4],
            [0.8, 0.3, 0.6],
            [0.4, 0.5, 0.9],
        ],
        dtype=np.float64,
    )
    colors = ColorArray(values, ColorRepresentation.SRGB)

    walks = get_colorspace_cycle_color_walks(seed=12, rgb_colors=colors, wraps=(1, 3))
    repeated = get_colorspace_cycle_color_walks(seed=12, rgb_colors=colors, wraps=(1, 3))

    assert walks.keys() == {"okh", "okh3"}
    expected_rows = sorted(
        (float(at2(values, i, 0)), float(at2(values, i, 1)), float(at2(values, i, 2))) for i in range(len(values))
    )
    for name, walk in walks.items():
        assert walk.representation is ColorRepresentation.SRGB
        assert walk.values.dtype == values.dtype
        assert (
            sorted(
                (
                    float(at2(walk.values.reshape(-1, 3), i, 0)),
                    float(at2(walk.values.reshape(-1, 3), i, 1)),
                    float(at2(walk.values.reshape(-1, 3), i, 2)),
                )
                for i in range(len(walk.values))
            )
            == expected_rows
        )
        np.testing.assert_array_equal(walk.values, repeated[name].values)


def test_colorspace_cycle_walks_require_a_one_dimensional_srgb_color_array():
    srgb_image = ColorArray(np.zeros((2, 2, 3), dtype=np.float64), ColorRepresentation.SRGB)
    oklab_walk = ColorArray(np.zeros((4, 3), dtype=np.float64), ColorRepresentation.OKLAB)

    with pytest.raises(TypeError, match="ColorArray"):
        _ = runtime_checked(get_colorspace_cycle_color_walks)(0, srgb_image.values, (1,))
    with pytest.raises(ValueError, match="sRGB representation"):
        _ = get_colorspace_cycle_color_walks(0, oklab_walk, (1,))
    with pytest.raises(ValueError, match="one-dimensional color walk"):
        _ = get_colorspace_cycle_color_walks(0, srgb_image, (1,))
