"""Optimized growth retains the original placement rules and artwork RNG state."""

import json
from typing import cast

import numpy as np
import pytest

from vir.core.base.numeric_types import Matrix, StandardFloat, StandardFloatType, StandardInt, Vector
from vir.core.structures.grid.grid_helper import create_connected_2d_grid
from vir.systems.rainbow_smoke.rainbow_smoke import rainbow_smoke_internal_factory
from vir.systems.rainbow_smoke_runtime.canvas import GrowthCanvas
from vir.systems.rainbow_smoke_runtime.selection import ALGORITHM_NAMES, select_implementation


def _grow(
    colors: Matrix[StandardFloat],
    algorithm: int,
    metric: float,
    representative: str,
    connectivity: str,
    version: int,
    allrgb: bool,
    pixel_metric: float = 2,
    power: float = np.inf,
) -> tuple[Vector[StandardInt], str]:
    shape = (8, 8)
    canvas = cast(GrowthCanvas, cast(object, create_connected_2d_grid(shape, connectivity)))
    plan = select_implementation(
        algorithm_name=ALGORITHM_NAMES[algorithm],
        requested_version=version,
        colors=colors,
        colorspace='rgb',
        allrgb=allrgb,
        color_jitter=0,
        color_metric=metric,
        representative=representative,
        pixel_metric=pixel_metric,
        canvas_shape=shape,
        starts_count=4,
    )
    dtype = np.float32 if colors.dtype == np.float32 else np.float64
    grow = rainbow_smoke_internal_factory(
        int_type=np.int64,
        float_type=dtype,
        algorithm_name=ALGORITHM_NAMES[algorithm],
        color_distance_metric=metric,
        frontier_choice_power=power,
        neighborhood_representative_algorithm=representative,
        pixel_distance_metric=pixel_metric,
        implementation_plan=plan,
    )
    paint = np.full(len(colors), -1, np.int64)
    rng = np.random.default_rng(1963)
    _ = grow(rng=rng, canvas=canvas, paint=paint, starts=np.array([9, 10, 31, 59], np.int64), colors=colors)
    return paint, json.dumps(cast(dict[str, object], rng.bit_generator.state), sort_keys=True)


@pytest.mark.parametrize(
    'algorithm,metric,representative,pixel_metric,power',
    [
        (0, 1.0, 'arithmetic_mean', 2.0, -np.inf),
        (0, 2.0, 'arithmetic_mean', 2.0, 0.0),
        (0, np.inf, 'arithmetic_mean', 2.0, 1.5),
        (0, 1.5, 'arithmetic_mean', 2.0, np.inf),
        (1, 2.0, 'arithmetic_mean', 2.0, np.inf),
        (1, 1.0, 'coordinate_minimum', 2.0, np.inf),
        (1, np.inf, 'coordinate_maximum', 2.0, np.inf),
        (1, 2.0, 'coordinate_median', 2.0, np.inf),
        (1, 2.0, 'midrange', 2.0, np.inf),
        (1, 2.0, 'random_member', 2.0, np.inf),
        (2, 1.0, 'arithmetic_mean', np.inf, np.inf),
        (2, 2.0, 'arithmetic_mean', 3.0, np.inf),
        (2, np.inf, 'arithmetic_mean', 1.0, np.inf),
        (2, 1.5, 'arithmetic_mean', 1.5, np.inf),
    ],
)
@pytest.mark.parametrize('dtype', [np.float64, np.float32])
def test_duplicate_palette_growth_and_rng_match_legacy(
    algorithm: int, metric: float, representative: str, pixel_metric: float, power: float, dtype: StandardFloatType
) -> None:
    colors = np.random.default_rng(2718).integers(0, 4, size=(64, 3)).astype(dtype) / dtype(4)
    old, old_rng = _grow(colors, algorithm, metric, representative, 'eight', 0, False, pixel_metric, power)
    current, current_rng = _grow(colors, algorithm, metric, representative, 'eight', 1, False, pixel_metric, power)
    np.testing.assert_array_equal(current, old)
    assert current_rng == old_rng


@pytest.mark.parametrize('algorithm', [0, 1, 2])
@pytest.mark.parametrize('connectivity', ['four', 'eight', 'knight'])
def test_allrgb_growth_carries_across_connectivity(algorithm: int, connectivity: str) -> None:
    colors = np.indices((4, 4, 4)).reshape(3, -1).T.astype(np.float64) * (64 / 255)
    colors = colors[np.random.default_rng(185).permutation(64)]
    old, old_rng = _grow(colors, algorithm, 2, 'arithmetic_mean', connectivity, 0, True)
    current, current_rng = _grow(colors, algorithm, 2, 'arithmetic_mean', connectivity, 1, True)
    np.testing.assert_array_equal(current, old)
    assert current_rng == old_rng
