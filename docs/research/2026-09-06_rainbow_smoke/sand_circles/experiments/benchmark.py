"""Shared harness for the sand circles performance investigation.

Input preparation and the growth loop are taken directly from Vir. Instrumented
copies count tree work. Timed variants use uninstrumented source. JIT warmups are
excluded. Generated modules live in a process-local temporary directory.
"""

import argparse
import contextlib
import hashlib
import importlib
import io
import json
import sys
import time
from functools import cache
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory

import numba as nb
import numpy as np

ROOT = Path(__file__).resolve().parents[5]
RESULTS = Path(__file__).resolve().parents[1] / 'results'
_GENERATED_MODULES = TemporaryDirectory(prefix='vir_sand_circles_')
_MODULE_IDS = count()
OUT = Path(_GENERATED_MODULES.name)
TREE_PATH = ROOT / 'src/vir/core/structures/nearest_neighbor/kd_tree_with_labeled_points_aabb.py'
GROW_PATH = ROOT / 'src/vir/systems/rainbow_smoke/rainbow_smoke.py'
play = importlib.import_module('vir.systems.rainbow_smoke.rainbow_smoke_play')
ORDERS = ('~', '_h~', '_`C~', 'ok_a', 'ok_`A')
STAT_NAMES = [
    'inserts',
    'insert_steps',
    'max_insert_depth',
    'queries',
    'query_visits',
    'max_query_visits',
    'rebuilds',
    'removes',
    'max_active',
    'dead_query_visits',
]


@cache
def verify_source():
    """Fail before applying source transformations to a different baseline."""
    if nb.config.DISABLE_JIT:
        raise RuntimeError('These benchmarks require Numba JIT; unset NUMBA_DISABLE_JIT before running.')
    metadata = json.loads((RESULTS / 'metadata.json').read_text())
    changed = [
        path
        for path, expected in metadata['source_sha256'].items()
        if hashlib.sha256((ROOT / path).read_bytes()).hexdigest() != expected
    ]
    if changed:
        raise RuntimeError(
            'Source differs from the measured baseline: '
            + ', '.join(changed)
            + '. Review the experiment transformations and provenance before rerunning.'
        )


def case_arguments(parser, orders=ORDERS):
    parser.add_argument(
        '--shape',
        nargs=2,
        type=int,
        metavar=('HEIGHT', 'WIDTH'),
        default=(512, 512),
        help='Canvas shape for an allrgb palette (default: 512 512).',
    )
    parser.add_argument('--orders', nargs='+', default=orders, help='Color-order strings to compare.')


def paint_checks(paint, baseline=None):
    return dict(
        same_paint=baseline is None or bool(np.array_equal(baseline, paint)),
        complete=bool(np.all(paint >= 0)),
        unique=bool(len(np.unique(paint)) == len(paint)),
    )


def require_matching_paint(checks):
    if not all(checks.values()):
        raise AssertionError(f'Paint validation failed: {checks}')


def emit(record):
    print(json.dumps(record), flush=True)


class InputsCaptured(Exception):
    pass


def inputs(side, order, q=0, start='center', int_type=np.int64, float_type=np.float64, *, cd=2.0, cj=1e-9):
    verify_source()
    shape = (side, side) if isinstance(side, int) else tuple(side)
    saved = {}

    def capture(**kwargs):
        saved.update(kwargs)
        raise InputsCaptured

    original_factory = play.rainbow_smoke_internal_factory
    play.rainbow_smoke_internal_factory = lambda **kwargs: capture
    start_kwargs = dict(ss=[(shape[0] // 2, shape[1] // 2)]) if start == 'center' else dict(sn=int(start))
    t = time.perf_counter()
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            play.rainbow_smoke(
                z=shape, a=2, o=order, q=q, g='f', cd=cd, cj=cj, x=0, int=int_type, float=float_type, **start_kwargs
            )
    except InputsCaptured:
        pass
    finally:
        play.rainbow_smoke_internal_factory = original_factory
    return saved, time.perf_counter() - t


def module_from_source(name, source):
    name = f'{name}_{next(_MODULE_IDS)}'
    path = OUT / (name + '.py')
    path.write_text(source)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def tree_factory(instrument=False, pop_prune=False, static=False, map_reset=True):
    verify_source()
    source = TREE_PATH.read_text()
    if not map_reset:
        source = source.replace('                self.label_to_index_map[:] = -1\n', '')
        source = source.replace('            self.label_to_index_map[:] = -1\n', '')
    if instrument:
        source = source.replace(
            "('atol', coordinate_type_numba),", "('atol', coordinate_type_numba),\n        ('stats', nb.int64[:]),"
        )
        source = source.replace(
            'self.capacity = max_size',
            'self.stats = np.zeros(10, dtype=np.int64)\n            self.capacity = max_size',
        )
        source = source.replace(
            '"""Compacts arrays and rebuilds a balanced KD-Tree with AABBs."""',
            '"""Compacts arrays and rebuilds a balanced KD-Tree with AABBs."""\n            self.stats[6] += 1',
        )
        source = source.replace(
            '            curr = self.root\n            while True:',
            '            self.stats[0] += 1\n            self.stats[8] = max(self.stats[8], self.num_active)\n            curr = self.root\n            insert_depth = 0\n            while True:\n                insert_depth += 1\n                self.stats[1] += 1\n                self.stats[2] = max(self.stats[2], insert_depth)',
        )
        source = source.replace(
            '        def remove(self, label: label_type):\n',
            '        def remove(self, label: label_type):\n            self.stats[7] += 1\n',
        )
        begin, end = source.index('        def nearest(self,'), source.index('        def _nearest_metric(')
        nearest = source[begin:end]
        nearest = nearest.replace(
            '            while stack_top > 0:',
            '            self.stats[3] += 1\n            query_visits = 0\n            while stack_top > 0:',
        )
        nearest = nearest.replace(
            '                curr = stack[stack_top]',
            '                curr = stack[stack_top]\n                query_visits += 1\n                self.stats[4] += 1\n                if self.tree_data[curr, IDX_VALID] == 0:\n                    self.stats[9] += 1',
        )
        nearest = nearest.replace(
            '            return self.tree_labels[best_idx], self.points[best_idx]',
            '            self.stats[5] = max(self.stats[5], query_visits)\n            return self.tree_labels[best_idx], self.points[best_idx]',
        )
        source = source[:begin] + nearest + source[end:]
    if pop_prune:
        begin, end = source.index('        def nearest(self,'), source.index('        def _nearest_metric(')
        nearest = source[begin:end].replace(
            '                # Check point at current node',
            '                if _aabb_dist_sq(reference_point, self.tree_bounds[curr], self.dim) > min_dist_sq:\n                    continue\n\n                # Check point at current node',
        )
        source = source[:begin] + nearest + source[end:]
    if static:
        source = source.replace(
            "('atol', coordinate_type_numba),", "('atol', coordinate_type_numba),\n        ('parent', nb.int64[:]),"
        )
        source = source.replace(
            'self.capacity = max_size',
            'self.parent = np.full(max_size, -1, dtype=np.int64)\n            self.capacity = max_size',
        )
        methods = '''
        def build_inactive(self, colors):
            self.points[:] = colors
            for i in range(self.capacity):
                self.tree_labels[i] = i
                self.tree_data[i, IDX_VALID] = 1
            self.num_active = self.capacity
            self.next_free_idx = self.capacity
            self._rebuild()
            for i in range(self.capacity):
                for child in (self.tree_data[i, IDX_LEFT], self.tree_data[i, IDX_RIGHT]):
                    if child != -1:
                        self.parent[child] = i
            self.num_active = 0
            self.tree_data[:, IDX_VALID] = 0
            self.tree_bounds[:, :, 0] = np.inf
            self.tree_bounds[:, :, 1] = -np.inf

        def activate(self, idx, label):
            self.tree_labels[idx] = label
            self.tree_data[idx, IDX_VALID] = 1
            self.num_active += 1
            curr = idx
            while curr != -1:
                for d in range(self.dim):
                    self.tree_bounds[curr, d, 0] = min(self.tree_bounds[curr, d, 0], self.points[idx, d])
                    self.tree_bounds[curr, d, 1] = max(self.tree_bounds[curr, d, 1], self.points[idx, d])
                curr = self.parent[curr]

'''
        source = source.replace('        def set_absolute_tolerance', methods + '        def set_absolute_tolerance')
    module = module_from_source(f'tree_i{int(instrument)}_p{int(pop_prune)}_s{int(static)}_m{int(map_reset)}', source)
    return module.get_kd_tree_with_labeled_points_aabb_pruning_jitclass


def make_grow(instrument=False, rebuild_interval=0, pop_prune=False, static=False, map_reset=True, cd=2.0):
    if static and rebuild_interval:
        raise ValueError('The inactive prebuilt tree does not support periodic rebuilding.')
    tree_getter = tree_factory(instrument, pop_prune, static, map_reset)
    source = GROW_PATH.read_text()
    begin = source.index("        case 'grow_by_closest_pixel_to_best_from_ordered_colors':")
    part = source[begin:]
    if rebuild_interval:
        part = part.replace(
            '                    placed[node] = colors[paint[node]]',
            f'                    placed[node] = colors[paint[node]]\n                    if color_index % {rebuild_interval} == 0:\n                        placed._rebuild()',
        )
    if static:
        part = part.replace(
            '                color_index = 0',
            '                placed.build_inactive(colors)\n                color_index = 0',
        )
        part = part.replace(
            '                    placed[node] = colors[paint[node]]',
            '                    placed.activate(paint[node], node)',
        )
    part = part.replace('                return paint', '                return paint, placed, frontier')
    source = source[:begin] + part
    module = module_from_source(
        f'grow_i{int(instrument)}_r{rebuild_interval}_p{int(pop_prune)}_s{int(static)}_m{int(map_reset)}', source
    )
    module.get_nearest_neighbor_index_jitclass = tree_getter
    return module.rainbow_smoke_internal_factory(
        int_type=np.int64,
        float_type=np.float64,
        algorithm_name='grow_by_closest_pixel_to_best_from_ordered_colors',
        color_distance_metric=float(cd),
        pixel_distance_metric=2.0,
    )


def stats(tree):
    result = dict(zip(STAT_NAMES, map(int, tree.stats), strict=True))
    result['active'] = int(tree.num_active)
    result['stored'] = int(tree.next_free_idx)
    result['mean_insert_depth'] = result['insert_steps'] / max(1, result['inserts'])
    result['mean_query_visits'] = result['query_visits'] / max(1, result['queries'])
    return result


def benchmark_growth(side=512, orders=ORDERS, instrument=True, intervals=(0,)):
    warm, _ = inputs(8, '~')
    variants = []
    for interval in intervals:
        grow = make_grow(instrument=instrument, rebuild_interval=interval)
        warm['paint'][:] = -1
        t = time.perf_counter()
        grow(**warm)
        emit(dict(event='compiled', instrument=instrument, interval=interval, seconds=time.perf_counter() - t))
        variants.append((interval, grow))
    for order in orders:
        args, prep = inputs(side, order)
        baseline = None
        for interval, grow in variants:
            args['paint'][:] = -1
            t = time.perf_counter()
            paint, placed, frontier = grow(**args)
            elapsed = time.perf_counter() - t
            checks = paint_checks(paint, baseline)
            if baseline is None:
                baseline = paint.copy()
            record = dict(
                event='growth',
                side=side,
                order=order,
                q=0,
                interval=interval,
                instrument=instrument,
                prep_seconds=prep,
                seconds=elapsed,
                **checks,
            )
            if instrument:
                record.update(placed=stats(placed), frontier=stats(frontier))
            emit(record)
            require_matching_paint(checks)
            del placed, frontier


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Count baseline color and frontier tree operations.')
    case_arguments(parser)
    args = parser.parse_args()
    benchmark_growth(side=tuple(args.shape), orders=args.orders)
