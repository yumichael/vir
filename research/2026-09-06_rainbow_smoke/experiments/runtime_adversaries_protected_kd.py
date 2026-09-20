"""Add live minimum-label pruning to the existing periodically rebuilt KD fallback.

The Euclidean query seeds its incumbent with the globally smallest live label. Tight-bound ancestor updates also
maintain subtree label minima. The insertion and rebuild policies stay unchanged, so insertion chains remain a risk.
"""

import inspect
from functools import cache
from pathlib import Path

import runtime_adversaries_hierarchy_fallback as previous

rebuilt = previous.previous
image = previous.image
study = previous.study
common = study.previous.common.previous
ORIGINAL_ADAPTIVE_FACTORY = common.adaptive_tree_factory
ORIGINAL_GRID_FACTORY = rebuilt.rebuilt_grid_class


@cache
def protected_factory():
    source = inspect.getsource(ORIGINAL_ADAPTIVE_FACTORY())
    replace = common.replace
    source = replace(
        source,
        '    # Rebuild constant:',
        "    if not maintain_tight_bounds:\n        raise ValueError('Live label minima require tight-bound maintenance.')\n\n    # Rebuild constant:",
    )
    source = replace(
        source,
        "('tree_labels', label_type_numba[:]),",
        "('tree_labels', label_type_numba[:]),\n        ('tree_minimum_labels', label_type_numba[:]),",
    )
    source = replace(
        source,
        '            self.tree_labels = np.zeros(max_size, dtype=label_type)',
        '            self.tree_labels = np.zeros(max_size, dtype=label_type)\n'
        '            self.tree_minimum_labels = np.full(max_size, LARGEST_POSSIBLE_LABEL, dtype=label_type)',
    )
    source = replace(
        source,
        '\n        def _refit_bounds_upward(self, idx):',
        '''
            self._rebuild_minimum_labels()

        def _rebuild_minimum_labels(self):
            if self.root == -1:
                return
            self._query_stack[0] = self.root
            top, count = 1, 0
            while top:
                top -= 1
                node = self._query_stack[top]
                self.indices_buffer[count] = node
                count += 1
                for side in (IDX_LEFT, IDX_RIGHT):
                    child = self.tree_data[node, side]
                    if child != -1:
                        self._query_stack[top] = child
                        top += 1
            for position in range(count - 1, -1, -1):
                node = self.indices_buffer[position]
                minimum = self.tree_labels[node]
                for side in (IDX_LEFT, IDX_RIGHT):
                    child = self.tree_data[node, side]
                    if child != -1:
                        minimum = min(minimum, self.tree_minimum_labels[child])
                self.tree_minimum_labels[node] = minimum

        def _refit_bounds_upward(self, idx):''',
    )
    source = replace(
        source,
        '                changed = False',
        '''                changed = False
                minimum = LARGEST_POSSIBLE_LABEL
                if self.tree_data[idx, IDX_VALID] == 1:
                    minimum = self.tree_labels[idx]
                for side in (IDX_LEFT, IDX_RIGHT):
                    child = self.tree_data[idx, side]
                    if child != -1:
                        minimum = min(minimum, self.tree_minimum_labels[child])
                if minimum != self.tree_minimum_labels[idx]:
                    self.tree_minimum_labels[idx] = minimum
                    changed = True''',
    )
    source = replace(
        source,
        '            self.tree_labels[idx] = label',
        '            self.tree_labels[idx] = label\n            self.tree_minimum_labels[idx] = label',
    )
    source = replace(
        source,
        '                # Update bounds of the current ancestor to include the new point',
        '                self.tree_minimum_labels[curr] = min(self.tree_minimum_labels[curr], label)\n'
        '                # Update bounds of the current ancestor to include the new point',
    )
    source = replace(
        source,
        '''            min_dist_sq = np.inf
            best_idx = -1
            best_label = LARGEST_POSSIBLE_LABEL''',
        '''            best_label = self.tree_minimum_labels[self.root]
            best_idx = self._map_get(best_label)
            min_dist_sq = 0.0
            for d in range(self.dim):
                diff = self.points[best_idx, d] - reference_point[d]
                min_dist_sq += diff * diff
            if min_dist_sq == 0.0:
                return best_label, self.points[best_idx]''',
    )
    euclidean, rest = source.split('        def _nearest_metric(', 1)
    euclidean = replace(
        euclidean,
        '                curr = stack[stack_top]',
        '                curr = stack[stack_top]\n'
        '                if min_dist_sq == 0.0 and self.tree_minimum_labels[curr] >= best_label:\n'
        '                    continue',
    )
    for child in ('far_child', 'near_child'):
        euclidean = replace(
            euclidean,
            f'                    if dist_to_box <= min_dist_sq:\n                        stack[stack_top] = {child}',
            '                    if dist_to_box < min_dist_sq or (dist_to_box == min_dist_sq\n'
            f'                            and self.tree_minimum_labels[{child}] < best_label):\n'
            f'                        stack[stack_top] = {child}',
        )
    source = euclidean + '        def _nearest_metric(' + rest
    return common.compile_source(source, vars(common.aabb), 'protected_rebuilt_kd_factory')[
        'get_kd_tree_with_labeled_points_aabb_pruning_jitclass'
    ]


@cache
def protected_grid_class(*args, **kwargs):
    original = common.adaptive_tree_factory
    common.adaptive_tree_factory = protected_factory
    try:
        # A fresh factory avoids reusing a cached, unprotected tree behind the same grid parameters.
        factory = common.compile_source(
            inspect.getsource(ORIGINAL_GRID_FACTORY), vars(rebuilt), 'protected_image_grid_factory'
        )['rebuilt_grid_class']
        return factory(*args, **kwargs)
    finally:
        common.adaptive_tree_factory = original


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'image_budget_protected_kd':
        return previous.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    factory = rebuilt.rebuilt_grid_class
    rebuilt.rebuilt_grid_class = protected_grid_class
    try:
        grow = rebuilt.compiled_grow(algorithm, parameters, 'image_budget_rebuild', settings_json, instrument)
    finally:
        rebuilt.rebuilt_grid_class = factory
    selected = image.base.base.CURRENT['selected']
    case = image.base.base.base.CURRENT['case']
    if case.get('force_migration_pilot', False):
        selected = 'guard8_to8_p0_f16'
    common.emit(
        dict(
            event='resolved_selection',
            case_id=case['id'],
            variant=variant,
            resolved_variant=('image_offset_protected_kd_' if image.base.GUARD.fullmatch(selected) else '') + selected,
        )
    )
    return grow


def hashes():
    path = Path(__file__)
    return previous.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
    }


if __name__ == '__main__':
    image.base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
