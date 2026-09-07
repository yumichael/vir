from vir.core.structures.nearest_neighbor.kd_tree_with_active_points import (
    get_kd_tree_with_active_points_jitclass,
)
from vir.core.structures.nearest_neighbor.kd_tree_with_labeled_points_aabb import (
    get_kd_tree_with_labeled_points_aabb_pruning_jitclass,
)
from vir.core.structures.nearest_neighbor.kd_tree_with_labeled_points_hyperplane import (
    get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass,
)

get_nearest_neighbor_index_jitclass = get_kd_tree_with_labeled_points_aabb_pruning_jitclass
