"""Count tree work separately from timings; compare instrumented growth with the unchanged tree."""

import argparse
import hashlib
import importlib
import inspect
import json
import time
from functools import cache, partial
from pathlib import Path

import compare_boundary_lattice as previous
import compare_boundary_orders as study
import numpy as np

fixed = importlib.import_module('implementations.nearest_neighbor.kd_tree_with_active_points')

NAMES = (
    'queries',
    'visited_nodes',
    'point_comparisons',
    'max_query_visits',
    'insertion_steps',
    'refit_steps',
    'sets',
    'removes',
    'rebuilds',
    'rebuilt_points',
    'peak_active',
)


@cache
def dynamic_factory(adaptive):
    factory = (
        previous.adaptive_tree_factory()
        if adaptive
        else previous.aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass
    )
    source = inspect.getsource(factory)
    source = previous.replace(
        source, "('atol', coordinate_type_numba),", "('atol', coordinate_type_numba),\n        ('stats', nb.int64[:]),"
    )
    source = previous.replace(
        source,
        'self.capacity = max_size',
        'self.capacity = max_size\n            self.stats = np.zeros(11, dtype=np.int64)',
    )
    source = previous.replace(
        source,
        '"""Compacts arrays and rebuilds a balanced KD-Tree with AABBs."""',
        '"""Compacts arrays and rebuilds a balanced KD-Tree with AABBs."""\n            self.stats[8] += 1\n            self.stats[9] += self.num_active',
    )
    source = previous.replace(
        source, '            while idx != -1:', '            while idx != -1:\n                self.stats[5] += 1'
    )
    source = previous.replace(
        source, '            while True:', '            while True:\n                self.stats[4] += 1'
    )
    source = previous.replace(
        source,
        '            self.num_active += 1',
        '            self.num_active += 1\n            self.stats[6] += 1\n            self.stats[10] = max(self.stats[10], self.num_active)',
    )
    source = previous.replace(
        source,
        '        def remove(self, label: label_type):',
        '        def remove(self, label: label_type):\n            self.stats[7] += 1',
    )
    start, stop = source.index('        def nearest(self,'), source.index('        def _nearest_metric(')
    query = source[start:stop]
    query = previous.replace(
        query,
        '            while stack_top > 0:',
        '            self.stats[0] += 1\n            visits = 0\n            while stack_top > 0:',
    )
    query = previous.replace(
        query,
        '                curr = stack[stack_top]',
        '                curr = stack[stack_top]\n                visits += 1\n                self.stats[1] += 1',
    )
    query = previous.replace(
        query,
        '                if self.tree_data[curr, IDX_VALID] == 1:',
        '                if self.tree_data[curr, IDX_VALID] == 1:\n                    self.stats[2] += 1',
    )
    query = previous.replace(
        query,
        '            return self.tree_labels[best_idx], self.points[best_idx]',
        '            self.stats[3] = max(self.stats[3], visits)\n            return self.tree_labels[best_idx], self.points[best_idx]',
    )
    source = source[:start] + query + source[stop:]
    return previous.compile_source(source, vars(previous.aabb), f'profile_dynamic_{adaptive}')[factory.__name__]


@cache
def fixed_factory():
    query = inspect.getsource(fixed._make_nearest_query)
    query = previous.replace(
        query, '        while stack_top:', '        tree.stats[0] += 1\n        visits = 0\n        while stack_top:'
    )
    query = previous.replace(
        query,
        '            curr = stack[stack_top]',
        '            curr = stack[stack_top]\n            visits += 1\n            tree.stats[1] += 1',
    )
    query = previous.replace(
        query,
        '            if tree.active[curr]:',
        '            if tree.active[curr]:\n                tree.stats[2] += 1',
    )
    query = previous.replace(
        query,
        '        return tree.tree_labels[best_idx], tree.points[best_idx]',
        '        tree.stats[3] = max(tree.stats[3], visits)\n        return tree.tree_labels[best_idx], tree.points[best_idx]',
    )
    namespace = previous.compile_source(query, vars(fixed), 'profile_fixed_query')
    source = inspect.getsource(fixed.get_kd_tree_with_active_points_jitclass)
    source = previous.replace(source, "('dim', count_numba),", "('dim', count_numba),\n        ('stats', nb.int64[:]),")
    source = previous.replace(
        source,
        '            self.num_active = 0',
        '            self.num_active = 0\n            self.stats = np.zeros(11, dtype=np.int64)',
    )
    source = previous.replace(
        source,
        '            self.num_active += 1',
        '            self.num_active += 1\n            self.stats[6] += 1\n            self.stats[10] = max(self.stats[10], self.num_active)',
    )
    source = previous.replace(
        source, '            self.num_active -= 1', '            self.num_active -= 1\n            self.stats[7] += 1'
    )
    if source.count('            while curr != -1:') != 2:
        raise ValueError('Expected activation and deactivation ancestor walks.')
    source = source.replace(
        '            while curr != -1:', '            while curr != -1:\n                self.stats[5] += 1'
    )
    return previous.compile_source(source, namespace, 'profile_fixed_factory')[
        'get_kd_tree_with_active_points_jitclass'
    ]


@cache
def make_grow(algorithm, parameters, variant):
    parameters = dict(parameters)
    module = previous.MODULES[algorithm]
    source = inspect.getsource(module.make_grow)
    name = 'boundary' if algorithm == 0 else 'frontier'
    source = previous.replace(source, '        return paint', f'        return paint, {name}')
    namespace = dict(vars(module))
    if variant == 'balanced':
        namespace['get_nearest_neighbor_index_jitclass'] = fixed_factory()
        source = previous.replace(
            source,
            f'{name} = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))',
            f'{name} = NearestNeighborIndex(colors)',
        )
        source = previous.replace(source, 'boundary.remove(neighbor)', 'boundary.deactivate(paint[neighbor])')
        source = previous.replace(source, 'boundary[node] = color', 'boundary.activate(paint[node], node)')
    else:
        namespace['get_nearest_neighbor_index_jitclass'] = partial(
            dynamic_factory(variant == 'adaptive'), maintain_tight_bounds=variant != 'baseline'
        )
    namespace = previous.compile_source(source, namespace, f'profile_grow_{algorithm}_{variant}')
    names = inspect.signature(module.make_grow).parameters
    return namespace['make_grow'](**{name: parameters[name] for name in names})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('--only', nargs='+', required=True)
    parser.add_argument('--shape', nargs=2, type=int, default=[512, 512])
    args = parser.parse_args()
    hashes = study.hashes() | {
        str(Path(__file__).relative_to(study.ROOT)): hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    }
    previous.emit(dict(event='profile_environment', source_sha256=hashes))
    for requested in json.loads(args.cases.read_text()):
        if requested['id'] not in args.only:
            continue
        case = study.DEFAULTS | requested | dict(shape=args.shape)
        if float(case['cd']) != 2:
            raise ValueError('Tree counters are specialized for Euclidean queries.')
        previous.emit(dict(event='profile_case', case=case))
        captured = study.capture(case)
        if case['a'] == 0:
            cls = fixed.get_kd_tree_with_active_points_jitclass(np.int64, np.float64, np.int64)
            index = cls(captured['inputs']['colors'][:64])
            del index
            for repeat in range(3):
                previous.set_seed(0)
                started = time.perf_counter()
                index = cls(captured['inputs']['colors'])
                elapsed = time.perf_counter() - started
                previous.emit(
                    dict(
                        event='constructor_only', case_id=case['id'], variant='balanced', repeat=repeat, seconds=elapsed
                    )
                )
                del index
        baseline = baseline_rng = None
        variants = ['baseline', 'tight', 'adaptive'] + (['balanced'] if case['a'] == 0 else [])
        for variant in variants:
            original = study.compiled_grow(case['a'], tuple(sorted(captured['factory'].items())), variant, '{}', False)
            paint, index, final_rng, _, checks = previous.run_grow(original, captured, baseline, baseline_rng)
            if baseline is None:
                baseline, baseline_rng = paint.copy(), final_rng
            del index
            grow = make_grow(case['a'], tuple(sorted(captured['factory'].items())), variant)
            paint, index, final_rng, _, checks = previous.run_grow(grow, captured, baseline, baseline_rng)
            previous.emit(
                dict(
                    event='tree_profile',
                    case_id=case['id'],
                    variant=variant,
                    stats=dict(zip(NAMES, map(int, index.stats), strict=True)),
                    paint_sha256=study.digest(paint),
                    rng_sha256=study.digest(final_rng),
                    **checks,
                )
            )
            del index
    if study.hashes() != {
        key: value for key, value in hashes.items() if key != str(Path(__file__).relative_to(study.ROOT))
    }:
        raise RuntimeError('Sources changed during profiling.')
    previous.emit(dict(event='profile_completed'))


if __name__ == '__main__':
    main()
