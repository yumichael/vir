"""Compare nearer-box-first KD traversal with cached bounds rechecked after a better answer.

Insertion, rebuilding, the depth allowance, and candidate selection stay unchanged. The extra distance stack
uses eight bytes per allocated KD row. This is an explicit research candidate, not a replacement policy.
"""

import inspect
from functools import cache, partial
from pathlib import Path

import selection_tail_minmax_guard as base

depth = base.depth
common = depth.common
ORIGINAL_GUARDED_FACTORY = depth.guarded_factory
ORIGINAL_GUARDED_GRID = depth.guarded_grid_class

NEAREST = '''        def nearest(self, reference_point):
            if self.root == -1 or self.num_active == 0:
                raise ValueError("Tree is empty.")
            if QUERY_STATS_ENABLED:
                self.query_stats[0] += 1
            best_label = self.tree_minimum_labels[self.root]
            best_idx = self._map_get(best_label)
            min_dist_sq = 0.0
            for d in range(self.dim):
                diff = self.points[best_idx, d] - reference_point[d]
                min_dist_sq += diff * diff
            if min_dist_sq == 0.0:
                return best_label, self.points[best_idx]

            stack, bounds = self._query_stack, self._query_bounds
            stack[0], bounds[0], top = self.root, 0.0, 1
            while top:
                top -= 1
                curr, bound = stack[top], bounds[top]
                if bound > min_dist_sq or (
                    bound == min_dist_sq and self.tree_minimum_labels[curr] >= best_label
                ):
                    if QUERY_STATS_ENABLED:
                        self.query_stats[1] += 1
                    continue
                if QUERY_STATS_ENABLED:
                    self.query_stats[2] += 1
                if self.tree_data[curr, IDX_VALID] == 1:
                    dist_sq = 0.0
                    for d in range(self.dim):
                        diff = self.points[curr, d] - reference_point[d]
                        dist_sq += diff * diff
                    label = self.tree_labels[curr]
                    if dist_sq < min_dist_sq or (dist_sq == min_dist_sq and label < best_label):
                        min_dist_sq, best_idx, best_label = dist_sq, curr, label

                near, far = self.tree_data[curr, IDX_LEFT], self.tree_data[curr, IDX_RIGHT]
                near_bound, far_bound = np.inf, np.inf
                if near != -1 and self.tree_bounds[near, 0, 0] <= self.tree_bounds[near, 0, 1]:
                    near_bound = _aabb_dist_sq(reference_point, self.tree_bounds[near], self.dim)
                if far != -1 and self.tree_bounds[far, 0, 0] <= self.tree_bounds[far, 0, 1]:
                    far_bound = _aabb_dist_sq(reference_point, self.tree_bounds[far], self.dim)
                if far_bound < near_bound:
                    near, far, near_bound, far_bound = far, near, far_bound, near_bound
                for child, child_bound in ((far, far_bound), (near, near_bound)):
                    if child != -1 and (child_bound < min_dist_sq or (
                        child_bound == min_dist_sq and self.tree_minimum_labels[child] < best_label
                    )):
                        stack[top], bounds[top] = child, child_bound
                        top += 1
            return best_label, self.points[best_idx]

'''


@cache
def ordered_factory(instrument=False):
    source = inspect.getsource(depth.counted_factory())
    source = common.replace(
        source,
        "('_query_stack', count_type_numba[:]),",
        "('_query_stack', count_type_numba[:]),\n"
        "        ('_query_bounds', nb.float64[:]),\n        ('query_stats', nb.int64[:]),",
    )
    source = common.replace(
        source,
        '            self._query_stack = np.empty(self._max_query_depth, dtype=count_type)',
        '            self._query_stack = np.empty(self._max_query_depth, dtype=count_type)\n'
        '            self._query_bounds = np.empty(self._max_query_depth, dtype=np.float64)\n'
        '            self.query_stats = np.zeros(3, dtype=np.int64)',
    )
    before, rest = source.split('        def nearest(', 1)
    _, after = rest.split('        def _nearest_metric(', 1)
    source = before + NEAREST + '        def _nearest_metric(' + after
    return common.compile_source(source, dict(vars(common.aabb), QUERY_STATS_ENABLED=instrument), 'ordered_kd')[
        'get_kd_tree_with_labeled_points_aabb_pruning_jitclass'
    ]


@cache
def ordered_guarded_factory(depth_limit=256, instrument=False):
    factory = common.compile_source(
        inspect.getsource(ORIGINAL_GUARDED_FACTORY),
        dict(vars(depth), counted_factory=partial(ordered_factory, instrument)),
        'ordered_guarded_kd',
    )['guarded_factory']
    return factory(depth_limit)


@cache
def ordered_grid_class(depth_limit, *args, instrument=False, **kwargs):
    factory = common.compile_source(
        inspect.getsource(ORIGINAL_GUARDED_GRID),
        dict(vars(depth), guarded_factory=partial(ordered_guarded_factory, instrument=instrument)),
        'ordered_guarded_grid',
    )['guarded_grid_class']
    return factory(depth_limit, *args, **kwargs)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant not in ('ordered_guard', 'ordered_minmax_guard'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    original_factory, original_grid = depth.guarded_factory, depth.guarded_grid_class
    depth.guarded_factory = partial(ordered_guarded_factory, instrument=instrument)
    depth.guarded_grid_class = partial(ordered_grid_class, instrument=instrument)
    try:
        inner = 'minmax_guard' if variant == 'ordered_minmax_guard' else 'depth_guard'
        return base.compiled_grow(algorithm, parameters, inner, settings_json, instrument)
    finally:
        depth.guarded_factory, depth.guarded_grid_class = original_factory, original_grid


def storage(index):
    result = depth.storage(index)
    active = index
    if hasattr(active, 'grid_work') and active.backup is not None:
        active = active.backup
    if hasattr(active, 'primary') and active.primary is not None:
        active = active.primary
    if hasattr(active, 'query_stats'):
        result['kd_query_work'] = dict(
            zip(('queries', 'pop_pruned', 'visited'), map(int, active.query_stats), strict=True)
        )
        result['arrays']['query_bounds'] = active._query_bounds.nbytes
        result['arrays']['query_stats'] = active.query_stats.nbytes
        result['array_bytes'] = sum(result['arrays'].values())
    return result


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_selection_tail_ordered_kd.py']
    return base.hashes() | {
        str(path.relative_to(base.policy.base.previous.ROOT)): base.policy.base.common.digest(path.read_bytes())
        for path in paths
    }


if __name__ == '__main__':
    base.policy.base.configure()
    base.policy.base.previous.compiled_grow = compiled_grow
    base.policy.base.previous.storage = storage
    base.policy.base.study.hashes = hashes
    base.policy.base.study.main(worker_script=Path(__file__))
