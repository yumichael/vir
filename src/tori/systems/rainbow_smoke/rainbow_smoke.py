from functools import cache, lru_cache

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


@cache
def get_neighborhood_representative_algorithm(algorithm_name):
    match algorithm_name:
        case 'arithmetic_mean':

            @njit(inline='always')
            def compute_representative_color(rng, boundary_colors, representative_color_buffer):
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].mean()

        case 'coordinate_median':

            @njit(inline='always')
            def compute_representative_color(rng, boundary_colors, representative_color_buffer):
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = np.median(boundary_colors[:, i])

        case 'coordinate_minimum':

            @njit(inline='always')
            def compute_representative_color(rng, boundary_colors, representative_color_buffer):
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].min()

        case 'coordinate_maximum':

            @njit(inline='always')
            def compute_representative_color(rng, boundary_colors, representative_color_buffer):
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = boundary_colors[:, i].max()

        case 'midrange':

            @njit(inline='always')
            def compute_representative_color(rng, boundary_colors, representative_color_buffer):
                for i in range(boundary_colors.shape[1]):
                    representative_color_buffer[i] = (boundary_colors[:, i].min() + boundary_colors[:, i].max()) / 2

        case 'random_member':

            @njit(inline='always')
            def compute_representative_color(rng, boundary_colors, representative_color_buffer):
                representative_color_buffer[:] = boundary_colors[rng.integers(0, boundary_colors.shape[0])]

        case _:
            assert False, f'Unknown neighborhood representative algorithm: {algorithm_name}'

    return compute_representative_color


@cache
def get_nearest_query(distance_metric):
    """Bind the boundary lookup to the given distance distance metric.

    A number selects the Lp metric with that exponent, for any exponent >= 1. Metrics outside the Lp family would be
    named by string, and none are supported yet.

    Selecting the query here rather than inside the growth loop keeps the metric a compile-time constant, so the loop
    carries no per-lookup branch. Exponent 2 uses the index's dedicated Euclidean query rather than the general Lp
    one, which is both faster and bit-for-bit what the algorithm did before it took a metric at all.
    """
    assert isinstance(distance_metric, int | float), f'Unsupported distance metric: {distance_metric!r}'
    assert distance_metric >= 1.0, 'An Lp distance metric needs an exponent of at least 1.'

    if distance_metric == 1.0:

        @njit
        def nearest_query(structure, point):
            return structure.nearest_l1(point)

    elif distance_metric == 2.0:

        @njit
        def nearest_query(structure, point):
            return structure.nearest(point)

    elif distance_metric == np.inf:

        @njit
        def nearest_query(structure, point):
            return structure.nearest_linf(point)

    else:

        @njit
        def nearest_query(structure, point):
            return structure.nearest_lp(point, distance_metric)

    return nearest_query


@lru_cache(256)
def rainbow_smoke_internal_factory(
    *,
    count_type,
    color_channel_type,
    algorithm_name,
    color_distance_metric,
    frontier_choice_power=None,
    neighborhood_representative_algorithm=None,
    pixel_distance_metric=None,
):
    NearestNeighborIndex = get_nearest_neighbor_index_jitclass(
        count_type=count_type, coordinate_type=color_channel_type, label_type=count_type
    )
    nearest_color = get_nearest_query(color_distance_metric)

    match algorithm_name:
        case 'grow_by_best_neighbor_from_ordered_colors':
            # # The commented out asserts below are in the right spirit but it scatters the default value information if we allow them to get passed down as None.
            # assert frontier_choice_power is not None, 'frontier_choice_power is required for this algorithm'
            # assert neighborhood_representative_algorithm is None, (
            #     'neighborhood_representative_algorithm is not used in this algorithm'
            # )
            # assert pixel_distance_metric is None, 'pixel_distance_metric is not used in this algorithm'

            @njit
            def grow(*, rng, canvas, paint, starts, colors):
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

        case 'grow_by_best_neighborhood_representative_from_ordered_colors':
            # # The commented out asserts below are in the right spirit but it scatters the default value information if we allow them to get passed down as None.
            # assert frontier_choice_power is None, 'frontier_choice_power is not used in this algorithm'
            # assert neighborhood_representative_algorithm is not None, (
            #     'neighborhood_representative_algorithm is required for this algorithm'
            # )
            # assert pixel_distance_metric is None, 'pixel_distance_metric is not used in this algorithm'

            compute_representative_color = get_neighborhood_representative_algorithm(
                neighborhood_representative_algorithm
            )

            @njit
            def grow(*, rng, canvas, paint, starts, colors):
                graph = canvas.graph
                assert len(graph) == len(colors)
                frontier = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))
                color_index = 0
                boundary_colors_buffer = np.empty(
                    (graph.max_neighbors_count, colors.shape[1]), dtype=color_channel_type
                )
                representative_color_buffer = np.empty(colors.shape[1], dtype=color_channel_type)

                def place_color(node, is_start):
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
                            frontier[neighbor] = representative_color_buffer

                for start in starts:
                    place_color(start, True)

                while frontier:
                    color = colors[color_index]
                    _, node = nearest_color(frontier, color)
                    place_color(node, False)

                return paint

        case 'grow_by_closest_pixel_to_best_from_ordered_colors':
            # # The commented out asserts below are in the right spirit but it scatters the default value information if we allow them to get passed down as None.
            # assert frontier_choice_power is None, 'frontier_choice_power is not used in this algorithm'
            # assert neighborhood_representative_algorithm is None, (
            #     'neighborhood_representative_algorithm is not used in this algorithm'
            # )
            # assert pixel_distance_metric is not None, 'pixel_distance_metric is required for this algorithm'

            nearest_pixel = get_nearest_query(pixel_distance_metric)

            @njit
            def grow(*, rng, canvas, paint, starts, colors):
                graph = canvas.graph
                assert len(graph) == len(colors)
                has_been_marked_as_frontier = np.zeros(len(graph), dtype=np.bool_)
                placed = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))
                frontier = NearestNeighborIndex(len(graph), len(canvas.shape), len(graph))
                color_index = 0

                def place_color(node, is_start):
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
                    placed[node] = colors[paint[node]]
                    for neighbor in graph.get_neighbors(node):
                        if paint[neighbor] == UNFILLED and not has_been_marked_as_frontier[neighbor]:
                            frontier[neighbor] = canvas.get_coordinates(neighbor)
                            has_been_marked_as_frontier[neighbor] = True

                for start in starts:
                    place_color(start, True)

                while frontier:
                    color = colors[color_index]
                    _, closest_color_node = nearest_color(placed, color)
                    closest_color_coordinates = canvas.get_coordinates(closest_color_node)
                    _, closest_pixel_node = nearest_pixel(frontier, closest_color_coordinates)
                    place_color(closest_pixel_node, False)

                return paint

        case _:
            assert False, f'Unknown algorithm name: {algorithm_name}'

    return grow
