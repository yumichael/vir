"""Grow ordered colors at the closest frontier neighborhood representative."""

from collections.abc import Iterable
from functools import cache, lru_cache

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
)
from vir.systems.rainbow_smoke.growth_helpers import UNFILLED
from vir.systems.rainbow_smoke_runtime.bindings import (
    ColorLookupConstructor,
    color_lookup_class,
)
from vir.systems.rainbow_smoke_runtime.canvas import GrowthCanvas
from vir.systems.rainbow_smoke_runtime.selection import ColorPlan


@cache
def get_neighborhood_representative_algorithm(algorithm_name: str):
    match algorithm_name:
        case 'arithmetic_mean':

            @njit(inline='always')
            def compute_representative_color(
                _rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].mean()

        case 'coordinate_median':

            @njit(inline='always')
            def compute_representative_color(
                _rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = np.median(boundary_colors[:, i])

        case 'coordinate_minimum':

            @njit(inline='always')
            def compute_representative_color(
                _rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].min()

        case 'coordinate_maximum':

            @njit(inline='always')
            def compute_representative_color(
                _rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].max()

        case 'midrange':

            @njit(inline='always')
            def compute_representative_color(
                _rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = (boundary_colors[:, i].min() + boundary_colors[:, i].max()) / 2

        case 'random_member':

            @njit(inline='always')
            def compute_representative_color(
                _rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                representative_color_buffer[:] = boundary_colors[_rng.integers(0, boundary_colors.shape[0]), :]

        case _:
            assert False, f'Unknown neighborhood representative algorithm: {algorithm_name}'

    return compute_representative_color


@lru_cache(256)
def make_grow(
    *,
    int_type: StandardIntType,
    float_type: StandardFloatType,
    color_distance_metric: float,
    neighborhood_representative_algorithm: str,
    color_lookup: ColorLookupConstructor | None = None,
):
    ColorIndex = color_lookup or color_lookup_class(ColorPlan('legacy'), color_distance_metric, float_type, int_type)
    compute_representative_color = get_neighborhood_representative_algorithm(neighborhood_representative_algorithm)

    @njit
    def grow(
        *,
        rng: np.random.Generator,
        canvas: GrowthCanvas,
        paint: Vector[StandardInt],
        starts: Iterable[Integer],
        colors: Matrix[StandardFloat],
    ) -> Vector[StandardInt]:
        graph = canvas.graph
        assert len(graph) == len(colors)
        frontier = ColorIndex(colors)
        color_index = 0
        boundary_colors_buffer = np.empty((graph.max_neighbors_count, colors.shape[1]), dtype=float_type)
        representative_color_buffer = np.empty(colors.shape[1], dtype=float_type)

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
            boundary_colors_buffer[0, :] = colors[paint[node]]
            for neighbor in graph.get_neighbors(node):
                if paint[neighbor] == UNFILLED:
                    boundary_nodes_count = 1
                    for neighbor_neighbor in graph.get_neighbors(neighbor):
                        if paint[neighbor_neighbor] != UNFILLED and neighbor_neighbor != node:
                            boundary_colors_buffer[boundary_nodes_count, :] = colors[paint[neighbor_neighbor]]
                            boundary_nodes_count += 1
                    if boundary_nodes_count > 1:
                        frontier.remove(neighbor)
                    boundary_colors = boundary_colors_buffer[:boundary_nodes_count]
                    compute_representative_color(rng, boundary_colors, representative_color_buffer)
                    frontier.put(neighbor, representative_color_buffer, -1)

        for start in starts:
            place_color(start, True)

        while frontier:
            color = colors[color_index, :]
            node, _ = frontier.nearest(color, color_index)
            place_color(node, False)

        return paint

    return grow
