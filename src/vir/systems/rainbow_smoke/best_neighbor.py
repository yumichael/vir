"""Grow ordered colors from the boundary pixel with the nearest color."""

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
    color_lookup_class,
)
from vir.systems.rainbow_smoke_runtime.canvas import GrowthCanvas
from vir.systems.rainbow_smoke_runtime.priority import random_labels, temporal_label
from vir.systems.rainbow_smoke_runtime.selection import ColorPlan


@njit
def weighted_random_index(rng: np.random.Generator, weights: Vector[np.float64]) -> Integer:
    n = len(weights)
    if n == 0:
        raise ValueError("weights must be non-empty")
    for i in range(1, n):
        weights[i] += weights[i - 1]
    total = at1(weights, n - 1)
    if total <= 0.0:
        raise ValueError("sum of weights must be positive")
    r = rng.random() * total
    return np.searchsorted(weights, r, side='right')


@njit
def custom_weighted_random_index(rng: np.random.Generator, weights: Vector[np.float64], power: float) -> Integer:
    if power == 0.0:
        return rng.integers(0, len(weights))
    if np.isfinite(power):
        weights **= power
        return weighted_random_index(rng, weights)
    else:
        target_weight = np.max(weights) if power == np.inf else np.min(weights)
        for i in range(weights.shape[0]):
            weights[i] = weights[i] == target_weight
        return weighted_random_index(rng, weights)


@njit
def choose_frontier_node(
    rng: np.random.Generator,
    canvas: GrowthCanvas,
    paint: Vector[StandardInt],
    neighbor_counts: Vector[StandardInt],
    boundary_node: Integer,
    frontier_nodes_buffer: Vector[StandardInt],
    frontier_neighbor_counts_buffer: Vector[np.float64],
    frontier_choice_power: float,
) -> Integer:
    graph = canvas.graph
    frontier_nodes_count = 0
    for neighbor in graph.get_neighbors(boundary_node):
        if paint[neighbor] == -1:
            frontier_nodes_buffer[frontier_nodes_count] = neighbor
            frontier_neighbor_counts_buffer[frontier_nodes_count] = neighbor_counts[neighbor]
            frontier_nodes_count += 1
    frontier_nodes = frontier_nodes_buffer[:frontier_nodes_count]
    frontier_neighbor_counts = frontier_neighbor_counts_buffer[:frontier_nodes_count]
    frontier_node_index = custom_weighted_random_index(rng, frontier_neighbor_counts, frontier_choice_power)
    return at1(frontier_nodes, frontier_node_index)


@lru_cache(256)
def make_grow(
    *,
    int_type: StandardIntType,
    float_type: StandardFloatType,
    color_distance_metric: float,
    frontier_choice_power: float,
    color_lookup: ColorLookupConstructor | None = None,
    growth_priority: str = 'node',
):
    ColorIndex = color_lookup or color_lookup_class(ColorPlan('legacy'), color_distance_metric, float_type, int_type)
    by_node = growth_priority == 'node'
    randomized = growth_priority == 'random'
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
        neighbor_counts = np.zeros(len(graph), dtype=int_type)
        boundary = ColorIndex(colors)
        color_index = 0
        frontier_nodes_buffer = np.empty(graph.max_neighbors_count, dtype=int_type)
        frontier_neighbor_counts_buffer = np.empty(graph.max_neighbors_count, dtype=np.float64)
        if randomized:
            assert priority_rng is not None
            labels_by_node, nodes_by_label = random_labels(len(paint), int_type, priority_rng)
        else:
            labels_by_node = paint
            nodes_by_label = paint if by_node else np.empty(len(paint), dtype=int_type)

        def boundary_label(node: Integer) -> Integer:
            if by_node:
                return node
            if randomized:
                return at1(labels_by_node, node)
            return temporal_label(at1(paint, node), len(paint), latest)

        def place_color(node: Integer):
            nonlocal color_index
            assert paint[node] == UNFILLED
            color = colors[color_index, :]
            paint[node] = color_index
            color_index += 1
            is_boundary = False
            for neighbor in graph.get_neighbors(node):
                neighbor_counts[neighbor] += 1
                if paint[neighbor] == UNFILLED:
                    is_boundary = True
                elif graph.neighbor_counts[neighbor] == neighbor_counts[neighbor]:
                    boundary.remove(boundary_label(neighbor))
            if is_boundary:
                label = boundary_label(node)
                if not by_node and not randomized:
                    nodes_by_label[label] = node
                boundary.put(label, color, at1(paint, node))

        for start in starts:
            place_color(start)

        while boundary:
            color = colors[color_index, :]
            closest_label, _ = boundary.nearest(color, color_index)
            closest_color_node = closest_label if by_node else at1(nodes_by_label, closest_label)
            node = choose_frontier_node(
                rng=rng,
                canvas=canvas,
                paint=paint,
                neighbor_counts=neighbor_counts,
                boundary_node=closest_color_node,
                frontier_nodes_buffer=frontier_nodes_buffer,
                frontier_neighbor_counts_buffer=frontier_neighbor_counts_buffer,
                frontier_choice_power=frontier_choice_power,
            )
            place_color(node)

        return paint

    return grow
