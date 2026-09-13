"""Dispatch growth algorithms to their implementation factories."""

from functools import lru_cache

from implementations.rainbow_smoke import best_neighbor, best_neighborhood_representative, closest_pixel_to_best
from implementations.rainbow_smoke.best_neighbor import (
    choose_frontier_node,
    custom_weighted_random_index,
    weighted_random_index,
)
from implementations.rainbow_smoke.best_neighborhood_representative import get_neighborhood_representative_algorithm
from implementations.rainbow_smoke.growth_helpers import UNFILLED, get_nearest_query

__all__ = [
    'UNFILLED',
    'choose_frontier_node',
    'custom_weighted_random_index',
    'get_nearest_query',
    'get_neighborhood_representative_algorithm',
    'rainbow_smoke_internal_factory',
    'weighted_random_index',
]


@lru_cache(256)
def rainbow_smoke_internal_factory(
    *,
    int_type,
    float_type,
    algorithm_name,
    color_distance_metric,
    frontier_choice_power=None,
    neighborhood_representative_algorithm=None,
    pixel_distance_metric=None,
):
    match algorithm_name:
        case 'grow_by_best_neighbor_from_ordered_colors':
            return best_neighbor.make_grow(
                int_type=int_type,
                float_type=float_type,
                color_distance_metric=color_distance_metric,
                frontier_choice_power=frontier_choice_power,
            )
        case 'grow_by_best_neighborhood_representative_from_ordered_colors':
            return best_neighborhood_representative.make_grow(
                int_type=int_type,
                float_type=float_type,
                color_distance_metric=color_distance_metric,
                neighborhood_representative_algorithm=neighborhood_representative_algorithm,
            )
        case 'grow_by_closest_pixel_to_best_from_ordered_colors':
            return closest_pixel_to_best.make_grow(
                int_type=int_type,
                float_type=float_type,
                color_distance_metric=color_distance_metric,
                pixel_distance_metric=pixel_distance_metric,
            )
        case _:
            assert False, f'Unknown algorithm name: {algorithm_name}'
