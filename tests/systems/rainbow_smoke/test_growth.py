"""Original dynamic-tree growth behavior captured at commit 222d59f.

The fixtures include duplicate colors, exact distance ties, and adjacent starts.
They matched with JIT enabled and disabled in 32-bit and 64-bit runs.
"""

import hashlib
import json
from typing import cast

import numpy as np
import pytest

from vir.core.base.misc import set_seed
from vir.core.base.numeric_types import StandardFloatType, StandardIntType
from vir.core.structures.grid import create_connected_2d_grid
from vir.systems.rainbow_smoke import best_neighbor, best_neighborhood_representative, closest_pixel_to_best
from vir.systems.rainbow_smoke_runtime.canvas import GrowthCanvas

GROWTH_FACTORIES = (
    best_neighbor.make_grow,
    best_neighborhood_representative.make_grow,
    closest_pixel_to_best.make_grow,
)


@pytest.mark.parametrize(
    ('int_type', 'float_type'),
    [(np.int64, np.float64), (np.int32, np.float32)],
    ids=['64_bit', '32_bit'],
)
@pytest.mark.parametrize(
    ('algorithm', 'options', 'expected_paint', 'expected_rng_digest'),
    [
        pytest.param(
            0,
            {'color_distance_metric': 1.0, 'frontier_choice_power': -np.inf},
            [
                [4, 9, 8, 3, 6, 14, 21, 26],
                [7, 0, 1, 13, 5, 11, 28, 23],
                [15, 18, 10, 25, 19, 30, 16, 31],
                [17, 22, 20, 12, 29, 27, 24, 2],
            ],
            'fd265015598be74199b83bc42498293e2a64d6e5c5a92ecf7fa1121afe8f1bbc',
            id='a0_min',
        ),
        pytest.param(
            0,
            {'color_distance_metric': 1.5, 'frontier_choice_power': -1.5},
            [
                [11, 6, 5, 3, 19, 26, 29, 28],
                [9, 0, 1, 13, 8, 27, 21, 30],
                [4, 18, 10, 20, 25, 23, 24, 14],
                [7, 15, 17, 12, 22, 31, 16, 2],
            ],
            'fd265015598be74199b83bc42498293e2a64d6e5c5a92ecf7fa1121afe8f1bbc',
            id='a0_negative',
        ),
        pytest.param(
            0,
            {'color_distance_metric': 2.0, 'frontier_choice_power': 0.0},
            [
                [4, 9, 22, 5, 13, 19, 26, 29],
                [7, 0, 1, 3, 6, 14, 25, 27],
                [12, 10, 8, 21, 11, 16, 31, 30],
                [15, 17, 18, 20, 23, 28, 24, 2],
            ],
            '44db048208b0eda0db6acbac83135a2fd4cccd9f61108644e37a42052fdd09ce',
            id='a0_uniform',
        ),
        pytest.param(
            0,
            {'color_distance_metric': np.inf, 'frontier_choice_power': 1.5},
            [
                [6, 5, 3, 11, 13, 21, 26, 30],
                [9, 0, 1, 8, 14, 19, 25, 27],
                [10, 7, 4, 16, 20, 22, 29, 31],
                [15, 12, 17, 18, 23, 28, 24, 2],
            ],
            'fd265015598be74199b83bc42498293e2a64d6e5c5a92ecf7fa1121afe8f1bbc',
            id='a0_positive',
        ),
        pytest.param(
            0,
            {'color_distance_metric': 2.0, 'frontier_choice_power': np.inf},
            [
                [6, 3, 4, 7, 22, 25, 28, 30],
                [5, 0, 1, 9, 15, 24, 21, 26],
                [11, 8, 10, 17, 20, 23, 19, 14],
                [13, 12, 18, 31, 29, 27, 16, 2],
            ],
            'fd265015598be74199b83bc42498293e2a64d6e5c5a92ecf7fa1121afe8f1bbc',
            id='a0_max',
        ),
        pytest.param(
            1,
            {'color_distance_metric': 2.0, 'neighborhood_representative_algorithm': 'arithmetic_mean'},
            [
                [5, 3, 8, 11, 14, 23, 28, 30],
                [6, 0, 1, 13, 16, 21, 29, 31],
                [4, 10, 12, 26, 19, 27, 25, 24],
                [7, 9, 15, 17, 18, 20, 22, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a1_mean',
        ),
        pytest.param(
            1,
            {'color_distance_metric': 1.0, 'neighborhood_representative_algorithm': 'coordinate_median'},
            [
                [4, 9, 22, 3, 5, 13, 19, 20],
                [7, 0, 1, 6, 8, 27, 29, 25],
                [15, 10, 18, 11, 21, 28, 30, 24],
                [12, 17, 14, 26, 16, 23, 31, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a1_median',
        ),
        pytest.param(
            1,
            {'color_distance_metric': np.inf, 'neighborhood_representative_algorithm': 'coordinate_minimum'},
            [
                [3, 5, 6, 8, 10, 12, 15, 17],
                [13, 0, 1, 19, 25, 20, 27, 18],
                [4, 11, 14, 16, 29, 22, 30, 21],
                [7, 9, 23, 28, 31, 24, 26, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a1_min',
        ),
        pytest.param(
            1,
            {'color_distance_metric': 1.5, 'neighborhood_representative_algorithm': 'coordinate_maximum'},
            [
                [4, 9, 22, 3, 5, 8, 13, 19],
                [7, 0, 1, 24, 6, 11, 14, 21],
                [10, 25, 30, 31, 16, 29, 27, 26],
                [12, 15, 17, 18, 20, 23, 28, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a1_max',
        ),
        pytest.param(
            1,
            {'color_distance_metric': 2.0, 'neighborhood_representative_algorithm': 'midrange'},
            [
                [12, 3, 5, 6, 8, 13, 19, 27],
                [10, 0, 1, 11, 21, 23, 25, 26],
                [4, 15, 14, 22, 16, 29, 28, 24],
                [7, 9, 17, 18, 20, 31, 30, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a1_midrange',
        ),
        pytest.param(
            1,
            {'color_distance_metric': 2.0, 'neighborhood_representative_algorithm': 'random_member'},
            [
                [4, 7, 15, 3, 5, 6, 11, 14],
                [9, 0, 1, 13, 8, 31, 21, 16],
                [10, 26, 19, 27, 29, 25, 28, 23],
                [12, 17, 18, 20, 22, 30, 24, 2],
            ],
            'b79fadc6b1cbc82d47c9e94141f50b29afa5d4359eed9e574d48883ee170a285',
            id='a1_random',
        ),
        pytest.param(
            2,
            {'color_distance_metric': 2.0, 'pixel_distance_metric': 2.0},
            [
                [7, 4, 3, 5, 8, 22, 26, 29],
                [9, 0, 1, 6, 11, 16, 23, 30],
                [12, 10, 13, 14, 21, 24, 27, 31],
                [15, 17, 18, 19, 20, 25, 28, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a2_euclidean',
        ),
        pytest.param(
            2,
            {'color_distance_metric': 1.0, 'pixel_distance_metric': np.inf},
            [
                [4, 3, 5, 8, 18, 20, 25, 29],
                [6, 0, 1, 12, 17, 22, 26, 30],
                [7, 9, 10, 13, 19, 23, 27, 31],
                [11, 14, 15, 16, 21, 24, 28, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a2_l1',
        ),
        pytest.param(
            2,
            {'color_distance_metric': np.inf, 'pixel_distance_metric': 1.0},
            [
                [5, 3, 6, 8, 11, 16, 23, 26],
                [4, 0, 1, 12, 15, 17, 18, 27],
                [7, 9, 13, 19, 22, 20, 28, 30],
                [10, 14, 21, 24, 25, 29, 31, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a2_linf',
        ),
        pytest.param(
            2,
            {'color_distance_metric': 1.5, 'pixel_distance_metric': 3.0},
            [
                [7, 4, 3, 5, 8, 22, 26, 29],
                [9, 0, 1, 6, 11, 16, 23, 30],
                [12, 10, 13, 14, 21, 24, 27, 31],
                [15, 17, 18, 19, 20, 25, 28, 2],
            ],
            '6724c34daf32d7d59847dfd14682b9ad727b19aa61f34400b962430af45a9f8c',
            id='a2_lp',
        ),
    ],
)
def test_dynamic_tree_growth_preserves_paint_and_rng(
    algorithm: int,
    options: dict[str, float | str],
    expected_paint: list[list[int]],
    expected_rng_digest: str,
    int_type: StandardIntType,
    float_type: StandardFloatType,
):
    set_seed(31415)
    canvas = create_connected_2d_grid((4, 8), 'eight')
    colors = np.random.default_rng(2718).integers(0, 4, size=(32, 3)).astype(float_type) / 4
    starts = np.array([9, 10, 31], dtype=int_type)
    paint = np.full(32, -1, dtype=int_type)
    rng = np.random.default_rng(1963)
    grow = GROWTH_FACTORIES[algorithm](int_type=int_type, float_type=float_type, **options)

    result = grow(
        rng=rng,
        canvas=cast(GrowthCanvas, canvas),  # pyright: ignore[reportInvalidCast] -- Grid2D inherits a variable-length shape annotation; its Numba specification fixes rank at two.
        paint=paint,
        starts=starts,
        colors=colors,
    )

    assert result is paint
    np.testing.assert_array_equal(paint.reshape(4, 8), expected_paint)
    # Include the cached uint32 in the fingerprint: floating draws alone can miss a change to integer draws.
    rng_digest = hashlib.sha256(json.dumps(rng.bit_generator.state, sort_keys=True).encode()).hexdigest()
    assert rng_digest == expected_rng_digest
