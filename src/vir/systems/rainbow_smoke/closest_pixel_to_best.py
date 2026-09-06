"""Grow ordered colors at the frontier pixel closest to the best color match."""

import numpy as np
from numba import njit

from vir.core.structures.nearest_neighbor.kd_tree_with_labeled_points_aabb import (
    get_kd_tree_with_labeled_points_aabb_pruning_jitclass as get_nearest_neighbor_index_jitclass,
)
from vir.systems.rainbow_smoke.growth_helpers import UNFILLED, get_nearest_query


def make_grow(*, int_type, float_type, color_distance_metric, pixel_distance_metric):
    NearestNeighborIndex = get_nearest_neighbor_index_jitclass(
        count_type=int_type, coordinate_type=float_type, label_type=int_type
    )
    nearest_color = get_nearest_query(color_distance_metric)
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
            closest_color_node, _ = nearest_color(placed, color)
            closest_color_coordinates = canvas.get_coordinates(closest_color_node)
            closest_pixel_node, _ = nearest_pixel(frontier, closest_color_coordinates)
            place_color(closest_pixel_node, False)

        return paint

    return grow
