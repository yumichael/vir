import numpy as np
import pytest

from vir.core.base.jit import config
from vir.core.color import ColorArray, ColorRepresentation
from vir.systems.grid_trees import generate_tree_grid_artifacts
from vir.systems.grid_trees.tree_maker_new_high_float import GridTreeOptions


def test_tree_maker():
    # Just checking the classic to make sure there's no regression
    test_params: GridTreeOptions = {
        'seed': 0,
        'connectivity': 'four',
        'p': np.inf,
        'force_grow': 0.001,
        'growth_metric_p': None,
        'cloudy': 1.0,
        'starts_count': 25,
        'previous_count': 5,
        'original_start': True,
        'initial_behavior': 'average',
    }

    size = 8
    colorspace_cycle_walks = {
        "test": ColorArray(np.zeros((size * size * 4, 3), dtype=np.float32), ColorRepresentation.SRGB)
    }

    test = generate_tree_grid_artifacts(
        tree_shape=(size, size),
        generate_cycle=True,
        generate_corner=True,
        generate_moore=None,
        colorspace_cycle_walks=colorspace_cycle_walks,
        **test_params,
    )

    assert 'search_corner_image' in test and 'cycle_grayscale_image' in test and 'cycle_moore_image' in test
    assert test['search_grayscale_image'] is not None
    assert test['search_corner_image'] is not None
    assert test['cycle_grayscale_image'] is not None
    assert test['cycle_moore_image'] is not None
    assert isinstance(test['cycle_test_image'], np.ndarray)
    assert test['cycle_test_image'].shape == (size * 2, size * 2, 3)


def test_spiral_coordinates_reject_extra_rectangle_rows():
    from vir.systems.grid_trees.tile_walk.tile_walk import generate_spiral_coordinates

    bounds = np.array([[0, 0], [2, 2], [3, 3]], dtype=np.int64)
    # Numba's compiled unpacking raises ValueError without a message.
    expected_args = ('too many values to unpack (expected 2)',) if config.DISABLE_JIT else ()
    with pytest.raises(ValueError, check=lambda error: error.args == expected_args):
        generate_spiral_coordinates(bounds, 0, True, np.empty((4, 2), dtype=np.int64))


@pytest.mark.parametrize('metric', [np.float32(1.5), np.int64(3)])
def test_spiral_radius_accepts_numpy_numeric_scalars(metric: np.float32 | np.int64):
    actual = generate_tree_grid_artifacts(
        tree_shape=(4, 4), p='radial', spiral_factor=0.4, spiral_radius_metric=metric, seed=11, starts_count=1
    )
    expected = generate_tree_grid_artifacts(
        tree_shape=(4, 4), p='radial', spiral_factor=0.4, spiral_radius_metric=float(metric), seed=11, starts_count=1
    )
    np.testing.assert_array_equal(actual['search_grayscale_image'], expected['search_grayscale_image'])
