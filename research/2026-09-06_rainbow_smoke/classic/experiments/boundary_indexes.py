"""Experimental index variants for the dynamic boundary investigation."""

import sys
from functools import cache
from pathlib import Path

from boundary_benchmark import sand


def _replace(source, old, new, count=None):
    if old not in source:
        raise ValueError(f'Transformation anchor missing: {old[:90]!r}')
    return source.replace(old, new) if count is None else source.replace(old, new, count)


def _metric_counters(source):
    begin, end = source.index('        def _nearest_metric('), source.index('        def nearest_l1(')
    part = source[begin:end]
    part = _replace(
        part,
        '            while stack_top > 0:',
        '''            self.stats[3] += 1
            query_visits = 0
            while stack_top > 0:''',
    )
    part = _replace(
        part,
        '                curr = stack[stack_top]',
        '''                curr = stack[stack_top]
                query_visits += 1
                self.stats[4] += 1
                if self.tree_data[curr, IDX_VALID] == 0:
                    self.stats[9] += 1''',
    )
    part = _replace(
        part,
        '            return self.tree_labels[best_idx], self.points[best_idx]',
        '''            self.stats[5] = max(self.stats[5], query_visits)
            return self.tree_labels[best_idx], self.points[best_idx]''',
    )
    return source[:begin] + part + source[end:]


@cache
def get_index(variant, instrument=False):
    options = {
        'baseline': dict(map_reset=True, pop_prune=False),
        'no_map_reset': dict(map_reset=False, pop_prune=False),
        'pop_no_reset': dict(map_reset=False, pop_prune=True),
    }
    if variant in options:
        getter = sand.tree_factory(instrument=instrument, **options[variant])
        if not instrument:
            return getter
        source = _metric_counters(Path(sys.modules[getter.__module__].__file__).read_text())
        module = sand.module_from_source(f'boundary_index_{variant}_all_metrics', source)
        return module.get_kd_tree_with_labeled_points_aabb_pruning_jitclass
    supported = {
        'hinted',
        'refit',
        'refit_inplace',
        'refit_inplace_adaptive',
        'hinted_refit_inplace_adaptive',
        'live_counts',
    }
    if variant not in supported:
        raise ValueError(f'Unknown index variant: {variant}')
    getter = sand.tree_factory(instrument=instrument, map_reset=False)
    source = Path(sys.modules[getter.__module__].__file__).read_text()
    if instrument:
        source = _metric_counters(source)
    hint = 'hinted' in variant
    counts = variant == 'live_counts'
    refit = 'refit' in variant or counts
    inplace = 'inplace' in variant
    adaptive = 'adaptive' in variant

    if hint:
        source = _replace(
            source,
            "('atol', coordinate_type_numba),",
            "('atol', coordinate_type_numba),\n        ('hint_idx', nb.int64),",
        )
        source = _replace(
            source, 'self.capacity = max_size', 'self.capacity = max_size\n            self.hint_idx = -1'
        )
        source = _replace(
            source,
            '            if self.num_active == 0:\n',
            '            self.hint_idx = -1\n            if self.num_active == 0:\n',
            1,
        )
        source = _replace(
            source,
            '            self.points[idx] = point\n',
            '            self.points[idx] = point\n            self.hint_idx = idx\n',
            1,
        )
        begin, end = source.index('        def nearest(self,'), source.index('        def _nearest_metric(')
        nearest = source[begin:end]
        nearest = _replace(
            nearest,
            '            while stack_top > 0:',
            '''            hint = self.hint_idx
            if hint >= 0 and self.tree_data[hint, IDX_VALID] == 1:
                min_dist_sq = 0.0
                for d in range(self.dim):
                    diff = self.points[hint, d] - reference_point[d]
                    min_dist_sq += diff * diff
                best_idx = hint
                best_label = self.tree_labels[hint]

            while stack_top > 0:''',
        )
        source = source[:begin] + nearest + source[end:]
        begin, end = source.index('        def _nearest_metric('), source.index('        def nearest_l1(')
        nearest = source[begin:end]
        nearest = _replace(
            nearest,
            '            while stack_top > 0:',
            '''            hint = self.hint_idx
            if hint >= 0 and self.tree_data[hint, IDX_VALID] == 1:
                min_measure = point_distance_measure(self.points, hint, reference_point, self.dim, metric_code, p)
                best_idx = hint
                best_label = self.tree_labels[hint]

            while stack_top > 0:''',
        )
        source = source[:begin] + nearest + source[end:]

    if refit:
        source = _replace(
            source,
            "('atol', coordinate_type_numba),",
            "('atol', coordinate_type_numba),\n        ('parent', nb.int64[:]),\n        ('update_count', nb.int64),\n        ('refit_steps', nb.int64),\n        ('changes_since_rebuild', nb.int64),",
        )
        source = _replace(
            source,
            'self.capacity = max_size',
            '''self.capacity = max_size
            self.parent = np.full(max_size, -1, dtype=np.int64)
            self.update_count = 0
            self.refit_steps = 0
            self.changes_since_rebuild = 0''',
        )
        source = _replace(
            source,
            '            if self.num_active == 0:\n',
            '            self.changes_since_rebuild = 0\n            if self.num_active == 0:\n',
            1,
        )
        source = _replace(
            source,
            '            idx = self.next_free_idx\n',
            '            idx = self.next_free_idx\n            self.parent[idx] = -1\n',
            1,
        )
        for side in ('LEFT', 'RIGHT'):
            source = _replace(
                source,
                f'                        self.tree_data[curr, IDX_{side}] = idx',
                f'                        self.tree_data[curr, IDX_{side}] = idx\n                        self.parent[idx] = curr',
            )
        source = _replace(
            source,
            '\n        def __setitem__(',
            '''
            for i in range(self.next_free_idx):
                self.parent[i] = -1
            for i in range(self.next_free_idx):
                for side in (IDX_LEFT, IDX_RIGHT):
                    child = self.tree_data[i, side]
                    if child != -1:
                        self.parent[child] = i

        def _refit_up(self, idx):
            while idx != -1:
                changed = False
                for d in range(self.dim):
                    low = np.inf
                    high = -np.inf
                    if self.tree_data[idx, IDX_VALID] == 1:
                        low = self.points[idx, d]
                        high = low
                    for side in (IDX_LEFT, IDX_RIGHT):
                        child = self.tree_data[idx, side]
                        if child != -1:
                            low = min(low, self.tree_bounds[child, d, 0])
                            high = max(high, self.tree_bounds[child, d, 1])
                    if low != self.tree_bounds[idx, d, 0] or high != self.tree_bounds[idx, d, 1]:
                        changed = True
                        self.tree_bounds[idx, d, 0] = low
                        self.tree_bounds[idx, d, 1] = high
                if not changed:
                    break
                idx = self.parent[idx]

        def __setitem__(''',
        )
        if instrument:
            source = _replace(
                source,
                '            while idx != -1:\n',
                '            while idx != -1:\n                self.refit_steps += 1\n',
                1,
            )
        if counts:
            source = _replace(
                source,
                "('atol', coordinate_type_numba),",
                "('atol', coordinate_type_numba),\n        ('live_counts', nb.int64[:]),",
            )
            source = _replace(
                source,
                'self.capacity = max_size',
                'self.capacity = max_size\n            self.live_counts = np.zeros(max_size, dtype=np.int64)',
            )
            source = _replace(
                source,
                '            self.parent[idx] = -1\n',
                '            self.parent[idx] = -1\n            self.live_counts[idx] = 1\n',
                1,
            )
            source = _replace(
                source,
                '                # Update bounds of the current ancestor',
                '                self.live_counts[curr] += 1\n                # Update bounds of the current ancestor',
                1,
            )
            helper = '''@njit
def _compute_live_counts(data, counts, idx):
    if idx == -1:
        return 0
    value = 1 + _compute_live_counts(data, counts, data[idx, IDX_LEFT]) + _compute_live_counts(data, counts, data[idx, IDX_RIGHT])
    counts[idx] = value
    return value


'''
            source = _replace(
                source,
                "@njit(inline='always')\ndef _aabb_dist_sq",
                helper + "@njit(inline='always')\ndef _aabb_dist_sq",
                1,
            )
            begin, end = source.index('        def _refit_up('), source.index('        def __setitem__(')
            method = '''            _compute_live_counts(self.tree_data, self.live_counts, self.root)

        def _refit_up(self, idx):
            while idx != -1:
                self.live_counts[idx] -= 1
'''
            if instrument:
                method += '                self.refit_steps += 1\n'
            method += '                idx = self.parent[idx]\n\n'
            source = source[:begin] + method + source[end:]
        begin, end = source.index('        def nearest(self,'), source.index('        def nearest_l1(')
        query = source[begin:end]
        for child in ('near_child', 'far_child'):
            condition = f'self.live_counts[{child}] > 0' if counts else f'self.tree_bounds[{child}, 0, 0] != np.inf'
            query = _replace(query, f'if {child} != -1:', f'if {child} != -1 and {condition}:')
        source = source[:begin] + query + source[end:]
        begin, end = source.index('        def remove(self,'), source.index('        def nearest(self,')
        remove = source[begin:end]
        remove = _replace(
            remove,
            '            self.num_active -= 1\n',
            '            self.num_active -= 1\n            self._refit_up(idx)\n',
        )
        source = source[:begin] + remove + source[end:]
        if adaptive:
            source = _replace(
                source,
                '            existing_idx = self._map_get(label)\n',
                '''            self.changes_since_rebuild += 1
            if self.changes_since_rebuild >= max(4096, self.num_active):
                self._rebuild()
            existing_idx = self._map_get(label)
''',
                1,
            )
        if inplace:
            old = '''            if existing_idx != -1:
                self.tree_data[existing_idx, IDX_VALID] = 0
                self.num_active -= 1'''
            new = '''            if existing_idx != -1:
                self.points[existing_idx] = point
                self._refit_up(existing_idx)
'''
            if hint:
                new += '                self.hint_idx = existing_idx\n'
            if instrument:
                new += '                self.update_count += 1\n'
            new += '                return'
            source = _replace(source, old, new, 1)
        else:
            old = '''            if existing_idx != -1:
                self.tree_data[existing_idx, IDX_VALID] = 0
                self.num_active -= 1'''
            source = _replace(source, old, old + '\n                self._refit_up(existing_idx)', 1)
    module = sand.module_from_source(f'boundary_index_{variant}_i{int(instrument)}', source)
    return module.get_kd_tree_with_labeled_points_aabb_pruning_jitclass


def growth_transform(variant, algorithm):
    if 'inplace' not in variant or algorithm != 1:
        return None

    def transform(part):
        return _replace(
            part,
            '''                            if boundary_nodes_count > 1:
                                frontier.remove(neighbor)
''',
            '',
        )

    return transform
