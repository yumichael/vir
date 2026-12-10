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
    at1,
)
from vir.systems.rainbow_smoke.growth_helpers import UNFILLED
from vir.systems.rainbow_smoke_runtime.bindings import (
    ColorLookupConstructor,
    color_lookup_class,
)
from vir.systems.rainbow_smoke_runtime.canvas import GrowthCanvas
from vir.systems.rainbow_smoke_runtime.priority import discover_frontier, random_labels
from vir.systems.rainbow_smoke_runtime.selection import ColorPlan


@cache
def get_neighborhood_representative_algorithm(algorithm_name: str):
    match algorithm_name:
        case 'arithmetic_mean':

            @njit(inline='always')
            def compute_representative_color(
                rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].mean()

        case 'coordinate_median':

            @njit(inline='always')
            def compute_representative_color(
                rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = np.median(boundary_colors[:, i])

        case 'coordinate_minimum':

            @njit(inline='always')
            def compute_representative_color(
                rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].min()

        case 'coordinate_maximum':

            @njit(inline='always')
            def compute_representative_color(
                rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].max()

        case 'midrange':

            @njit(inline='always')
            def compute_representative_color(
                rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = (boundary_colors[:, i].min() + boundary_colors[:, i].max()) / 2

        case 'random_member':

            @njit(inline='always')
            def compute_representative_color(
                rng: np.random.Generator,
                boundary_colors: Matrix[StandardFloat],
                representative_color_buffer: Vector[StandardFloat],
            ) -> None:
                representative_color_buffer[:] = boundary_colors[rng.integers(0, boundary_colors.shape[0]), :]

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
    growth_priority: str = 'node',
):
    ColorIndex = color_lookup or color_lookup_class(ColorPlan('legacy'), color_distance_metric, float_type, int_type)
    compute_representative_color = get_neighborhood_representative_algorithm(neighborhood_representative_algorithm)
    by_node = growth_priority == 'node'
    randomized = growth_priority == 'random'
    temporal = not by_node and not randomized
    latest = growth_priority == 'latest'

    @njit
    def grow(
        rng: np.random.Generator,
        canvas: GrowthCanvas,
        paint: Vector[StandardInt],
        starts: Iterable[Integer],
        colors: Matrix[StandardFloat],
        priority_rng: np.random.Generator | None = None,
    ) -> Vector[StandardInt]:
        graph = canvas.graph
        assert len(graph) == len(colors)
        frontier = ColorIndex(colors)
        color_index = 0
        boundary_colors_buffer = np.empty((graph.max_neighbors_count, colors.shape[1]), dtype=float_type)
        representative_color_buffer = np.empty(colors.shape[1], dtype=float_type)
        discovered = 0
        if randomized:
            assert priority_rng is not None
            labels_by_node, nodes_by_label = random_labels(len(paint), int_type, priority_rng)
        elif temporal:
            labels_by_node = np.full(len(paint), -1, dtype=int_type)
            nodes_by_label = np.empty(len(paint), dtype=int_type)
        else:
            labels_by_node = nodes_by_label = paint

        def place_color(node: Integer, is_start: bool):
            nonlocal color_index, discovered
            assert paint[node] == UNFILLED
            label = node if by_node else at1(labels_by_node, node)
            if is_start:
                for neighbor in graph.get_neighbors(node):
                    if paint[neighbor] != UNFILLED:
                        frontier.remove(label)
                        break
            else:
                frontier.remove(label)
            paint[node] = color_index
            color_index += 1
            if temporal:
                assert priority_rng is not None
                discovered = discover_frontier(
                    graph, node, paint, labels_by_node, nodes_by_label, discovered, latest, priority_rng
                )
            boundary_colors_buffer[0, :] = colors[paint[node]]
            for neighbor in graph.get_neighbors(node):
                if paint[neighbor] == UNFILLED:
                    neighbor_label = neighbor if by_node else at1(labels_by_node, neighbor)
                    boundary_nodes_count = 1
                    for neighbor_neighbor in graph.get_neighbors(neighbor):
                        if paint[neighbor_neighbor] != UNFILLED and neighbor_neighbor != node:
                            boundary_colors_buffer[boundary_nodes_count, :] = colors[paint[neighbor_neighbor]]
                            boundary_nodes_count += 1
                    if boundary_nodes_count > 1:
                        frontier.remove(neighbor_label)
                    boundary_colors = boundary_colors_buffer[:boundary_nodes_count]
                    compute_representative_color(rng, boundary_colors, representative_color_buffer)
                    frontier.put(neighbor_label, representative_color_buffer, -1)

        for start in starts:
            place_color(start, True)

        while frontier:
            color = colors[color_index, :]
            label, _ = frontier.nearest(color, color_index)
            node = label if by_node else at1(nodes_by_label, label)
            place_color(node, False)

        return paint

    return grow
