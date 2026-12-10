"""Dispatch growth algorithms to their implementation factories."""

from functools import lru_cache

import vir.systems.rainbow_smoke.best_neighbor as best_neighbor
import vir.systems.rainbow_smoke.best_neighborhood_representative as best_neighborhood_representative
import vir.systems.rainbow_smoke.closest_pixel_to_best as closest_pixel_to_best
from vir.core.base.numeric_types import StandardFloatType, StandardIntType
from vir.systems.rainbow_smoke.best_neighbor import (
    choose_frontier_node as choose_frontier_node,
)
from vir.systems.rainbow_smoke.best_neighbor import (
    custom_weighted_random_index as custom_weighted_random_index,
)
from vir.systems.rainbow_smoke.best_neighbor import (
    weighted_random_index as weighted_random_index,
)
from vir.systems.rainbow_smoke.best_neighborhood_representative import (
    get_neighborhood_representative_algorithm as get_neighborhood_representative_algorithm,
)
from vir.systems.rainbow_smoke.growth_helpers import UNFILLED as UNFILLED
from vir.systems.rainbow_smoke.growth_helpers import get_nearest_query as get_nearest_query
from vir.systems.rainbow_smoke_runtime.bindings import color_lookup_class, pixel_lookup_class
from vir.systems.rainbow_smoke_runtime.selection import ImplementationPlan


@lru_cache(256)
def rainbow_smoke_internal_factory(
    *,
    int_type: StandardIntType,
    float_type: StandardFloatType,
    algorithm_name: str,
    color_distance_metric: float,
    frontier_choice_power: float | None = None,
    neighborhood_representative_algorithm: str | None = None,
    pixel_distance_metric: float | None = None,
    implementation_plan: ImplementationPlan | None = None,
    growth_priority: str = 'node',
):
    color_lookup = (
        None
        if implementation_plan is None
        else color_lookup_class(implementation_plan.color, color_distance_metric, float_type, int_type)
    )
    pixel_lookup = (
        None
        if implementation_plan is None or implementation_plan.pixel is None or pixel_distance_metric is None
        else pixel_lookup_class(
            implementation_plan.pixel, pixel_distance_metric, float_type, int_type, ranked=growth_priority != 'node'
        )
    )
    match algorithm_name:
        case 'grow_by_best_neighbor_from_ordered_colors':
            assert frontier_choice_power is not None
            return best_neighbor.make_grow(
                int_type=int_type,
                float_type=float_type,
                color_distance_metric=color_distance_metric,
                color_lookup=color_lookup,
                growth_priority=growth_priority,
                frontier_choice_power=frontier_choice_power,
            )
        case 'grow_by_best_neighborhood_representative_from_ordered_colors':
            assert neighborhood_representative_algorithm is not None
            return best_neighborhood_representative.make_grow(
                int_type=int_type,
                float_type=float_type,
                color_distance_metric=color_distance_metric,
                color_lookup=color_lookup,
                growth_priority=growth_priority,
                neighborhood_representative_algorithm=neighborhood_representative_algorithm,
            )
        case 'grow_by_closest_pixel_to_best_from_ordered_colors':
            assert pixel_distance_metric is not None
            return closest_pixel_to_best.make_grow(
                int_type=int_type,
                float_type=float_type,
                color_distance_metric=color_distance_metric,
                color_lookup=color_lookup,
                pixel_distance_metric=pixel_distance_metric,
                pixel_lookup=pixel_lookup,
                growth_priority=growth_priority,
            )
        case _:
            assert False, f'Unknown algorithm name: {algorithm_name}'
