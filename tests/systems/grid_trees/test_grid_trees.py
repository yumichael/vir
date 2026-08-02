import numpy as np

from tori.core.color import ColorArray, ColorRepresentation
from tori.systems.grid_trees import generate_tree_grid_artifacts


def test_tree_maker():
    # Just checking the classic to make sure there's no regression
    test_params = dict(
        seed=0,
        connectivity='four',
        # select_priority=-1,
        p=np.inf,
        force_grow=0.001,
        growth_metric_p=None,
        cloudy=1.0,
        starts_count=25,
        previous_count=5,
        original_start=True,
        initial_behavior='average',
        # invert_distance_diffs=True,
    )

    size = 8
    colorspace_cycle_walks = {
        "test": ColorArray(np.zeros((size * size * 4, 3), dtype=np.float32), ColorRepresentation.SRGB)
    }

    test = generate_tree_grid_artifacts(
        tree_shape=(size, size),
        generate_cycle=True,
        generate_corner=True,
        colorspace_cycle_walks=colorspace_cycle_walks,
        **test_params,
    )

    assert test['search_grayscale_image'] is not None
    assert test['search_corner_image'] is not None
    assert test['cycle_grayscale_image'] is not None
    assert test['cycle_moore_image'] is not None
    assert test['cycle_test_image'].shape == (size * 2, size * 2, 3)
