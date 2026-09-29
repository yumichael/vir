"""Grow ordered colors at the frontier pixel closest to the best color match."""

from collections.abc import Iterable
from functools import lru_cache

import numpy as np
from numba import njit

from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
)
from vir.systems.rainbow_smoke.growth_helpers import UNFILLED
from vir.systems.rainbow_smoke_runtime.bindings import (
    ColorLookupConstructor,
    PixelLookupConstructor,
    color_lookup_class,
    pixel_lookup_class,
)
from vir.systems.rainbow_smoke_runtime.canvas import GrowthCanvas
from vir.systems.rainbow_smoke_runtime.selection import ColorPlan


@lru_cache(256)
def make_grow(
    *,
    int_type: StandardIntType,
    float_type: StandardFloatType,
    color_distance_metric: float,
    pixel_distance_metric: float,
    color_lookup: ColorLookupConstructor | None = None,
    pixel_lookup: PixelLookupConstructor | None = None,
):
    ColorIndex = color_lookup or color_lookup_class(ColorPlan('legacy'), color_distance_metric, float_type, int_type)
    PixelIndex = pixel_lookup or pixel_lookup_class('legacy', pixel_distance_metric, float_type, int_type)

    @njit
    def grow(
        *,
        rng: np.random.Generator,
        canvas: GrowthCanvas,
        paint: Vector[StandardInt],
        starts: Iterable[Integer],
        colors: Matrix[StandardFloat],
    ) -> Vector[StandardInt]:
        # This deterministic rule shares the growth RNG interface with the classic algorithms.
        _ = rng
        graph = canvas.graph
        assert len(graph) == len(colors)
        has_been_marked_as_frontier = np.zeros(len(graph), dtype=np.bool_)
        placed = ColorIndex(colors)
        frontier = PixelIndex(canvas.shape[0], canvas.shape[1])
        color_index = 0

        def place_color(node: Integer, is_start: bool):
            nonlocal color_index
            assert paint[node] == UNFILLED
            if is_start:
                for neighbor in graph.get_neighbors(node):
                    if paint[neighbor] != UNFILLED:
                        frontier.remove(node)
                        break
            else:
                frontier.remove(node)
            paint[node] = color_index
            color_index += 1
            placed.put(node, colors[at1(paint, node), :], at1(paint, node))
            for neighbor in graph.get_neighbors(node):
                if paint[neighbor] == UNFILLED and not has_been_marked_as_frontier[neighbor]:
                    frontier[neighbor] = canvas.get_coordinates(neighbor)
                    has_been_marked_as_frontier[neighbor] = True

        for start in starts:
            place_color(start, True)

        while frontier:
            color = colors[color_index, :]
            closest_color_node, _ = placed.nearest(color, color_index)
            closest_color_coordinates = canvas.get_coordinates(closest_color_node)
            closest_pixel_node, _ = frontier.nearest(closest_color_coordinates)
            place_color(closest_pixel_node, False)

        return paint

    return grow
