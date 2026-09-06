"""Grow ordered colors at the closest frontier neighborhood representative."""

from functools import cache

import numpy as np
from numba import njit

from vir.core.structures.nearest_neighbor.kd_tree_with_labeled_points_aabb import (
    get_kd_tree_with_labeled_points_aabb_pruning_jitclass as get_nearest_neighbor_index_jitclass,
)
from vir.systems.rainbow_smoke.growth_helpers import UNFILLED, get_nearest_query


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


def make_grow(*, int_type, float_type, color_distance_metric, neighborhood_representative_algorithm):
    NearestNeighborIndex = get_nearest_neighbor_index_jitclass(
        count_type=int_type, coordinate_type=float_type, label_type=int_type
    )
    nearest_color = get_nearest_query(color_distance_metric)
    compute_representative_color = get_neighborhood_representative_algorithm(neighborhood_representative_algorithm)

    @njit
    def grow(*, rng, canvas, paint, starts, colors):
        graph = canvas.graph
        assert len(graph) == len(colors)
        frontier = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))
        color_index = 0
        boundary_colors_buffer = np.empty((graph.max_neighbors_count, colors.shape[1]), dtype=float_type)
        representative_color_buffer = np.empty(colors.shape[1], dtype=float_type)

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
            node, _ = nearest_color(frontier, color)
            place_color(node, False)

        return paint

    return grow
