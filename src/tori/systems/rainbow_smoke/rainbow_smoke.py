from functools import lru_cache

import numpy as np
from numba import njit

from tori.core.structures.nearest_neighbor import get_nearest_neighbor_index_jitclass


@njit
def weighted_random_index(rng, weights):
    n = len(weights)
    if n == 0:
        raise ValueError("weights must be non-empty")
    for i in range(1, n):
        weights[i] += weights[i - 1]
    total = weights[n - 1]
    if total <= 0.0:
        raise ValueError("sum of weights must be positive")
    r = rng.random() * total
    return np.searchsorted(weights, r, side='right')


@njit
def custom_weighted_random_index(rng, weights, power):
    if power == 0.0:
        return rng.integers(0, len(weights))
    if np.isfinite(power):
        weights **= power
        return weighted_random_index(rng, weights)
    else:
        target_weight = weights.max() if power == np.inf else weights.min()
        for i in range(weights.shape[0]):
            weights[i] = weights[i] == target_weight
        return weighted_random_index(rng, weights)


UNFILLED = -1


@njit
def choose_frontier_node(
    rng,
    canvas,
    paint,
    neighbor_counts,
    boundary_node,
    frontier_nodes_buffer,
    frontier_neighbor_counts_buffer,
    frontier_choice_power,
):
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
    return frontier_nodes[frontier_node_index]


@lru_cache(256)
def get_nearest_color_query(color_distance_metric):
    """Bind the boundary lookup to the given color distance metric.

    A number selects the Lp metric with that exponent, for any exponent >= 1. Metrics outside the Lp family would be
    named by string, and none are supported yet.

    Selecting the query here rather than inside the growth loop keeps the metric a compile-time constant, so the loop
    carries no per-lookup branch. Exponent 2 uses the index's dedicated Euclidean query rather than the general Lp
    one, which is both faster and bit-for-bit what the algorithm did before it took a metric at all.
    """
    assert isinstance(color_distance_metric, int | float), f'Unsupported color metric: {color_distance_metric!r}'
    assert color_distance_metric >= 1.0, 'An Lp color metric needs an exponent of at least 1.'

    if color_distance_metric == 1.0:

        @njit
        def nearest_color(boundary, color):
            return boundary.nearest_l1(color)

    elif color_distance_metric == 2.0:

        @njit
        def nearest_color(boundary, color):
            return boundary.nearest(color)

    elif color_distance_metric == np.inf:

        @njit
        def nearest_color(boundary, color):
            return boundary.nearest_linf(color)

    else:

        @njit
        def nearest_color(boundary, color):
            return boundary.nearest_lp(color, color_distance_metric)

    return nearest_color


@lru_cache(256)
def rainbow_smoke_internal_factory(
    *, count_type, color_channel_type, algorithm_name, frontier_choice_power, color_distance_metric
):
    NearestNeighborIndex = get_nearest_neighbor_index_jitclass(
        count_type=count_type, coordinate_type=color_channel_type, label_type=count_type
    )
    nearest_color = get_nearest_color_query(color_distance_metric)

    match algorithm_name:
        case 'grow_by_best_neighbor_from_ordered_colors':

            @njit
            def grow_by_best_neighbor_from_ordered_colors(*, rng, canvas, paint, starts, colors):
                graph = canvas.graph
                assert len(graph) == len(colors)
                neighbor_counts = np.zeros(len(graph), dtype=count_type)
                boundary = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))
                color_index = 0
                frontier_nodes_buffer = np.empty(graph.max_neighbors_count, dtype=count_type)
                frontier_neighbor_counts_buffer = np.empty(graph.max_neighbors_count, dtype=np.float64)

                def place_color(node):
                    nonlocal color_index
                    assert paint[node] == UNFILLED
                    color = colors[color_index]
                    paint[node] = color_index
                    color_index += 1
                    is_boundary = False
                    for neighbor in graph.get_neighbors(node):
                        neighbor_counts[neighbor] += 1
                        if paint[neighbor] == UNFILLED:
                            is_boundary = True
                        elif graph.neighbor_counts[neighbor] == neighbor_counts[neighbor]:
                            boundary.remove(neighbor)
                    if is_boundary:
                        boundary[node] = color

                for start in starts:
                    place_color(start)

                while boundary:
                    color = colors[color_index]
                    _, closest_color_node = nearest_color(boundary, color)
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

            return grow_by_best_neighbor_from_ordered_colors

        case _:
            assert False, f'Unknown algorithm name: {algorithm_name}'
