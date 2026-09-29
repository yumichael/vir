"""Index widths preserve full growth, rendered colors, and RNG continuation."""

import json
from typing import cast

import numpy as np
import pytest

from tests.golden_support import array, invoke, mapping
from vir.core.structures.grid.grid_helper import create_connected_2d_grid
from vir.systems.rainbow_smoke import (
    best_neighbor,
    best_neighborhood_representative,
    closest_pixel_to_best,
    rainbow_smoke_play,
)
from vir.systems.rainbow_smoke_runtime.bindings import color_lookup_class, pixel_lookup_class
from vir.systems.rainbow_smoke_runtime.canvas import GrowthCanvas
from vir.systems.rainbow_smoke_runtime.selection import ColorPlan


@pytest.mark.parametrize('algorithm', range(3))
def test_public_integer_default_and_explicit_int64(algorithm: int) -> None:
    settings = dict(z=(2, 4), a=algorithm, q=0, o='~', ss=[(0, 0), (1, 3)], cj=1e-9, x=19)
    run = cast(object, rainbow_smoke_play.rainbow_smoke)
    default = mapping(invoke(run, **settings))
    wide = mapping(invoke(run, **settings, int=np.int64))
    default_paint, wide_paint = array(default['paint']), array(wide['paint'])
    assert default_paint.dtype == np.dtype(np.int32)
    assert wide_paint.dtype == np.dtype(np.int64)
    np.testing.assert_array_equal(default_paint, wide_paint)
    np.testing.assert_array_equal(array(default['image']), array(wide['image']), strict=True)


@pytest.mark.parametrize(
    'algorithm,plan,representative',
    [
        *[(0, ColorPlan(kind), 'arithmetic_mean') for kind in ('fixed', 'tight', 'hierarchy')],
        (0, ColorPlan('adaptive', side=8), 'arithmetic_mean'),
        (0, ColorPlan('grid', side=8, fallback_side=8, phases=4), 'arithmetic_mean'),
        *[
            (1, ColorPlan('grid', side=8, fallback_side=8, phases=4), r)
            for r in ('arithmetic_mean', 'coordinate_minimum', 'coordinate_maximum')
        ],
        (1, ColorPlan('adaptive', side=8), 'coordinate_minimum'),
        (1, ColorPlan('hierarchy'), 'coordinate_maximum'),
        (1, ColorPlan('tight'), 'arithmetic_mean'),
        (2, ColorPlan('lattice', lattice_side=4), 'arithmetic_mean'),
        (2, ColorPlan('fixed'), 'arithmetic_mean'),
        (2, ColorPlan('grid', side=8, fallback_side=8, compact=True, fallback='fixed'), 'arithmetic_mean'),
    ],
)
def test_growth_matches_across_integer_storage(
    algorithm: int,
    plan: ColorPlan,
    representative: str,
) -> None:
    colors = np.indices((4, 4, 4)).reshape(3, -1).T.astype(np.float64) * (64 / 255)
    colors = colors[np.random.default_rng(831).permutation(len(colors))]
    if plan.kind != 'lattice':
        colors[1::4] = colors[0, :]
    canvas = cast(GrowthCanvas, cast(object, create_connected_2d_grid((8, 8), 'eight')))
    results: list[tuple[object, str]] = []
    for count_type in (np.int32, np.int64):
        lookup = color_lookup_class(plan, 2, np.float64, count_type)
        pixel = pixel_lookup_class('occupancy', 2, np.float64, count_type)
        if algorithm == 0:
            grow = best_neighbor.make_grow(
                int_type=count_type,
                float_type=np.float64,
                color_distance_metric=2,
                frontier_choice_power=np.inf,
                color_lookup=lookup,
            )
        elif algorithm == 1:
            grow = best_neighborhood_representative.make_grow(
                int_type=count_type,
                float_type=np.float64,
                color_distance_metric=2,
                neighborhood_representative_algorithm=representative,
                color_lookup=lookup,
            )
        else:
            grow = closest_pixel_to_best.make_grow(
                int_type=count_type,
                float_type=np.float64,
                color_distance_metric=2,
                pixel_distance_metric=2,
                color_lookup=lookup,
                pixel_lookup=pixel,
            )
        paint = np.full(64, -1, count_type)
        rng = np.random.default_rng(591)
        _ = grow(rng=rng, canvas=canvas, paint=paint, starts=np.array([9, 10, 31, 59], count_type), colors=colors)
        state = json.dumps(cast(dict[str, object], rng.bit_generator.state), sort_keys=True)
        np.testing.assert_array_equal(np.sort(paint), np.arange(64))
        results.append((paint, state))
    np.testing.assert_array_equal(results[0][0], results[1][0])
    assert results[0][1] == results[1][1]
