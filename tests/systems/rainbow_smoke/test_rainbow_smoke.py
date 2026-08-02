import numpy as np
import pytest

from tori.systems.rainbow_smoke import rainbow_smoke


@pytest.mark.parametrize("colorspace", ["rgb", "oklab"])
def test_rainbow_smoke_uses_tagged_colors_until_njit_algorithm_boundary(colorspace):
    result = rainbow_smoke(
        canvas_shape=(2, 4),
        algorithm="minimum_neighbor_ordered_colors",
        color_order="_rgb",
        colorspace=colorspace,
        connectivity="four",
        frontier_choice_power=np.inf,
        start="b_t",
        seed=0,
    )

    assert result["image"].shape == (2, 4, 3)
    assert result["image"].dtype == np.dtype(np.uint8)
    np.testing.assert_array_equal(np.sort(result["paint"]), np.arange(8))
    assert len(np.unique(result["image"].reshape((-1, 3)), axis=0)) == 8
