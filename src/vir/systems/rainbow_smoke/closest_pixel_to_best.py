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
from vir.systems.rainbow_smoke_runtime.priority import discover_frontier, random_labels, temporal_label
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
    growth_priority: str = 'node',
):
    ColorIndex = color_lookup or color_lookup_class(ColorPlan('legacy'), color_distance_metric, float_type, int_type)
    by_node = growth_priority == 'node'
    randomized = growth_priority == 'random'
    temporal = not by_node and not randomized
    latest = growth_priority == 'latest'
    PixelIndex = pixel_lookup or pixel_lookup_class(
        'legacy', pixel_distance_metric, float_type, int_type, ranked=not by_node
    )

    @njit
    def grow(
        rng: np.random.Generator,
        canvas: GrowthCanvas,
        paint: Vector[StandardInt],
        starts: Iterable[Integer],
        colors: Matrix[StandardFloat],
        priority_rng: np.random.Generator | None = None,
    ) -> Vector[StandardInt]:
        # This deterministic rule shares the growth RNG interface with the classic algorithms.
        graph = canvas.graph
        assert len(graph) == len(colors)
        has_been_marked_as_frontier = np.zeros(0 if temporal else len(graph), dtype=np.bool_)
        placed = ColorIndex(colors)
        frontier = PixelIndex(canvas.shape[0], canvas.shape[1])
        color_index = 0
        discovered = 0
        if randomized:
            assert priority_rng is not None
            frontier_labels, frontier_nodes = random_labels(len(paint), int_type, priority_rng)
            painted_nodes = frontier_nodes
        elif temporal:
            frontier_labels = np.full(len(paint), -1, dtype=int_type)
            frontier_nodes = np.empty(len(paint), dtype=int_type)
            painted_nodes = np.empty(len(paint), dtype=int_type)
        else:
            frontier_labels = frontier_nodes = painted_nodes = paint
        if not by_node:
            frontier.set_priorities(frontier_labels, frontier_nodes)

        def place_color(node: Integer, is_start: bool):
            nonlocal color_index, discovered
            assert paint[node] == UNFILLED
            if is_start:
                for neighbor in graph.get_neighbors(node):
                    if paint[neighbor] != UNFILLED:
                        frontier.remove(node)
                        break
            else:
                frontier.remove(node)
            paint[node] = color_index
            if by_node:
                label = node
            elif randomized:
                label = at1(frontier_labels, node)
            else:
                label = temporal_label(color_index, len(paint), latest)
                painted_nodes[label] = node
            placed.put(label, colors[color_index, :], color_index)
            color_index += 1
            if temporal:
                assert priority_rng is not None
                end = discover_frontier(
                    graph, node, paint, frontier_labels, frontier_nodes, discovered, latest, priority_rng
                )
                for order in range(discovered, end):
                    neighbor = at1(frontier_nodes, temporal_label(order, len(paint), latest))
                    frontier[neighbor] = canvas.get_coordinates(neighbor)
                discovered = end
            else:
                for neighbor in graph.get_neighbors(node):
                    if paint[neighbor] == UNFILLED and not has_been_marked_as_frontier[neighbor]:
                        frontier[neighbor] = canvas.get_coordinates(neighbor)
                        has_been_marked_as_frontier[neighbor] = True

        for start in starts:
            place_color(start, True)

        while frontier:
            color = colors[color_index, :]
            closest_label, _ = placed.nearest(color, color_index)
            closest_color_node = closest_label if by_node else at1(painted_nodes, closest_label)
            closest_color_coordinates = canvas.get_coordinates(closest_color_node)
            closest_pixel_node, _ = frontier.nearest(closest_color_coordinates)
            place_color(closest_pixel_node, False)

        return paint

    return grow
