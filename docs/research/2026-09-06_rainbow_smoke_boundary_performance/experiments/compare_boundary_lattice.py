"""Compare mutable lattice/grid candidates with current and proposed Rainbow Smoke indexes."""

import argparse
import contextlib
import copy
import hashlib
import importlib
import inspect
import io
import json
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from functools import cache, partial
from pathlib import Path
from tempfile import TemporaryDirectory

import numba
import numpy as np
from lattice_boundary_indexes import STAT_NAMES, get_grid_class, lattice_jitter_supported

from vir.core.base.misc import set_seed
from vir.core.structures.nearest_neighbor import get_kd_tree_with_active_points_jitclass
from vir.core.structures.nearest_neighbor import kd_tree_with_labeled_points_aabb as aabb
from vir.systems.rainbow_smoke import best_neighbor, best_neighborhood_representative

ROOT = Path(__file__).resolve().parents[4]
STUDY = Path(__file__).resolve().parents[1]
PLAY = importlib.import_module('vir.systems.rainbow_smoke.rainbow_smoke_play')
MODULES = (best_neighbor, best_neighborhood_representative)
TEMP = TemporaryDirectory(prefix='vir_boundary_lattice_')
SOURCES = [
    Path(__file__),
    Path(__file__).with_name('lattice_boundary_indexes.py'),
    *[Path(module.__file__) for module in MODULES],
    Path(aabb.__file__),
    Path(PLAY.__file__),
    ROOT / 'src/vir/systems/rainbow_smoke/growth_helpers.py',
    ROOT / 'src/vir/core/structures/nearest_neighbor/kd_tree_with_active_points.py',
    ROOT / 'src/vir/core/structures/nearest_neighbor/quickselect.py',
    ROOT / 'src/vir/core/structures/nearest_neighbor/metrics.py',
    ROOT / 'src/vir/core/structures/nearest_neighbor/rgb_lattice.py',
]


def emit(value):
    print(json.dumps(value), flush=True)


def source_hashes():
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in SOURCES}


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f'Expected exactly one source anchor: {old!r}')
    return source.replace(old, new, 1)


def compile_source(source, namespace, name):
    path = Path(TEMP.name) / f'{name}.py'
    path.write_text(source)
    namespace = dict(namespace)
    exec(compile(source, str(path), 'exec'), namespace)
    return namespace


class InputsCaptured(Exception):
    pass


def capture_inputs(
    shape,
    algorithm,
    order,
    *,
    q=0,
    cd=2.0,
    jitter=1e-9,
    connectivity='f',
    start='center',
    seed=0,
    fcp=np.inf,
    nra='arithmetic_mean',
):
    saved = {}

    def capture(**kwargs):
        saved['inputs'] = kwargs
        raise InputsCaptured

    def capture_factory(**kwargs):
        saved['factory'] = kwargs
        return capture

    extra = dict(fcp=float(fcp)) if algorithm == 0 else dict(nra=nra)
    if start == 'center':
        extra['ss'] = [(shape[0] // 2, shape[1] // 2)]
    elif start.isdigit():
        extra['sn'] = int(start)
    else:
        extra['s'] = start
    original = PLAY.rainbow_smoke_internal_factory
    PLAY.rainbow_smoke_internal_factory = capture_factory
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            PLAY.rainbow_smoke(
                z=tuple(shape),
                a=algorithm,
                o=order,
                q=q,
                cd=float(cd),
                cj=jitter,
                g=connectivity,
                x=seed,
                int=np.int64,
                float=np.float64,
                **extra,
            )
    except InputsCaptured:
        pass
    finally:
        PLAY.rainbow_smoke_internal_factory = original
    saved['prep_seconds'] = time.perf_counter() - started
    saved['rng_state'] = copy.deepcopy(saved['inputs']['rng'].bit_generator.state)
    return saved


@cache
def adaptive_tree_factory():
    source = inspect.getsource(aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass)
    source = replace(
        source,
        "('atol', coordinate_type_numba),",
        "('atol', coordinate_type_numba),\n        ('sets_since_rebuild', count_type_numba),",
    )
    source = replace(
        source, 'self.capacity = max_size', 'self.capacity = max_size\n            self.sets_since_rebuild = 0'
    )
    anchor = '"""Compacts arrays and rebuilds a balanced KD-Tree with AABBs."""'
    source = replace(source, anchor, anchor + '\n            self.sets_since_rebuild = 0')
    anchor = '            existing_idx = self._map_get(label)'
    source = replace(
        source,
        anchor,
        '''            self.sets_since_rebuild += 1
            if self.sets_since_rebuild >= max(4096, self.num_active):
                self._rebuild()
'''
        + anchor,
    )
    namespace = compile_source(source, vars(aabb), 'adaptive_aabb_factory')
    return namespace['get_kd_tree_with_labeled_points_aabb_pruning_jitclass']


def lattice_factors(algorithm, nra, max_neighbors):
    if algorithm == 0 or nra in ('random_member', 'coordinate_minimum', 'coordinate_maximum'):
        return (1,)
    if nra in ('midrange', 'coordinate_median'):
        return (2,)
    return tuple(range(1, max_neighbors + 1))


def variant_settings(variant, algorithm, *, palette_side, nra, max_neighbors, q, cd, jitter, max_grid_mib):
    if variant == 'balanced':
        if algorithm != 0:
            raise ValueError('The fixed active-point tree cannot store moving representatives.')
        return {}
    if variant in ('baseline', 'tight', 'adaptive'):
        return {}
    if variant == 'lattice':
        if q != 0:
            raise ValueError('Exact RGB lattice requires RGB distance coordinates.')
        factors = lattice_factors(algorithm, nra, max_neighbors)
        for factor in factors:
            if not lattice_jitter_supported((256 // palette_side) / (255.0 * factor), cd, jitter):
                raise ValueError('Jitter is outside the sufficient shell bound.')
        heads_bytes = sum((palette_side * f) ** 3 for f in factors) * 4
        if heads_bytes > max_grid_mib * 2**20:
            raise ValueError(
                f'Dense cell heads need {heads_bytes / 2**20:.1f} MiB, above the {max_grid_mib:g} MiB cap.'
            )
        return dict(mode='lattice', palette_side=palette_side, factors=factors, jitter=jitter)
    if variant.startswith('grid'):
        side = int(variant.removeprefix('grid'))
        if side < 1 or side > 256:
            raise ValueError('Bucket grid side must be between 1 and 256.')
        return dict(mode='grid', grid_side=side, jitter=jitter)
    raise ValueError(f'Unknown variant {variant!r}.')


def make_grow(algorithm, factory_parameters, variant, settings, instrument=False):
    module = MODULES[algorithm]
    source = inspect.getsource(module.make_grow)
    name = 'boundary' if algorithm == 0 else 'frontier'
    source = replace(source, '        return paint', f'        return paint, {name}')
    namespace = dict(vars(module))
    if variant in ('baseline', 'tight', 'adaptive'):
        factory = (
            adaptive_tree_factory()
            if variant == 'adaptive'
            else aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass
        )
        namespace['get_nearest_neighbor_index_jitclass'] = partial(factory, maintain_tight_bounds=variant != 'baseline')
    elif variant == 'balanced':
        namespace['get_nearest_neighbor_index_jitclass'] = get_kd_tree_with_active_points_jitclass
        source = replace(
            source,
            f'{name} = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))',
            f'{name} = NearestNeighborIndex(colors)',
        )
        source = replace(source, 'boundary.remove(neighbor)', 'boundary.deactivate(paint[neighbor])')
        source = replace(source, 'boundary[node] = color', 'boundary.activate(paint[node], node)')
    else:
        cls = get_grid_class(
            metric=float(factory_parameters['color_distance_metric']), instrument=instrument, **settings
        )
        namespace['get_nearest_neighbor_index_jitclass'] = lambda **kwargs: cls
        source = replace(
            source,
            f'{name} = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))',
            f'{name} = NearestNeighborIndex(colors, len(graph))',
        )
        if (
            algorithm == 1
            and variant == 'lattice'
            and factory_parameters['neighborhood_representative_algorithm'] == 'arithmetic_mean'
        ):
            source = replace(
                source,
                'frontier[neighbor] = representative_color_buffer',
                'frontier.set_in_group(neighbor, representative_color_buffer, boundary_nodes_count - 1)',
            )
    namespace = compile_source(source, namespace, f'grow_a{algorithm}_{variant}_{len(list(Path(TEMP.name).iterdir()))}')
    names = inspect.signature(module.make_grow).parameters
    return namespace['make_grow'](**{name: factory_parameters[name] for name in names})


def run_grow(grow, case, baseline=None, baseline_rng=None):
    inputs = case['inputs']
    inputs['paint'][:] = -1
    inputs['rng'].bit_generator.state = copy.deepcopy(case['rng_state'])
    set_seed(0)
    started = time.perf_counter()
    paint, index = grow(**inputs)
    elapsed = time.perf_counter() - started
    final_rng = copy.deepcopy(inputs['rng'].bit_generator.state)
    checks = dict(
        complete_unique=np.array_equal(np.sort(paint), np.arange(len(paint))),
        same_paint=baseline is None or np.array_equal(paint, baseline),
        same_rng=baseline_rng is None or final_rng == baseline_rng,
    )
    if not all(checks.values()):
        raise AssertionError(f'Output mismatch: {checks}')
    return paint, index, final_rng, elapsed, checks


def index_storage(index):
    fields = (
        'points',
        'heads',
        'next',
        'previous',
        'cells',
        'groups',
        'active_labels',
        'positions',
        'origin',
        'widths',
        'sides',
        'group_offsets',
        'group_counts',
        'stats',
        'tree_bounds',
        'tree_labels',
        'tree_data',
        'tree_parents',
        'label_to_index_map',
        '_query_stack',
        'indices_buffer',
        'workspace_buffer',
        'tree_children',
        'active',
        '_query_measures',
    )
    arrays = {field: getattr(index, field).nbytes for field in fields if hasattr(index, field)}
    return dict(array_bytes=sum(arrays.values()), arrays=arrays)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shape', nargs=2, type=int, default=(128, 256))
    parser.add_argument('--algorithms', nargs='+', type=int, choices=(0, 1), default=(0, 1))
    parser.add_argument('--orders', nargs='+', default=('~', '_h~', '_`C~', 'ok_a', 'ok_`A'))
    parser.add_argument('--variants', nargs='+', default=('baseline', 'tight', 'lattice', 'grid8', 'grid16', 'grid32'))
    parser.add_argument('--q', type=int, default=0)
    parser.add_argument('--cd', type=float, default=2.0)
    parser.add_argument('--jitter', type=float, default=1e-9)
    parser.add_argument('--connectivity', default='f')
    parser.add_argument('--start', default='center')
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--fcp', type=float, default=np.inf)
    parser.add_argument('--nra', default='arithmetic_mean')
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--instrument', action='store_true')
    parser.add_argument('--max-grid-mib', type=float, default=512)
    args = parser.parse_args()
    if numba.config.DISABLE_JIT:
        parser.error('Measurements require JIT.')
    palette_side = round(np.prod(args.shape) ** (1 / 3))
    if palette_side**3 != np.prod(args.shape) or palette_side not in (2, 4, 8, 16, 32, 64, 128, 256):
        parser.error('Shape must contain a supported allrgb palette.')
    hashes = source_hashes()
    configuration = dict(vars(args))
    for key in ('cd', 'fcp'):
        if not np.isfinite(configuration[key]):
            configuration[key] = str(configuration[key])
    emit(
        dict(
            event='environment',
            timestamp=datetime.now(UTC).isoformat(),
            python=sys.version,
            executable=sys.executable,
            machine=platform.machine(),
            numpy=np.__version__,
            numba=numba.__version__,
            checkout=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            configuration=configuration,
            source_sha256=hashes,
        )
    )
    options = {key: getattr(args, key) for key in ('q', 'cd', 'jitter', 'connectivity', 'start', 'seed', 'fcp', 'nra')}
    for algorithm in args.algorithms:
        warm = capture_inputs((8, 8), algorithm, '~', **options)
        variants = []
        warm_baseline = warm_rng = None
        for variant in args.variants:
            try:
                settings = variant_settings(
                    variant,
                    algorithm,
                    palette_side=palette_side,
                    max_neighbors=warm['inputs']['canvas'].graph.max_neighbors_count,
                    nra=args.nra,
                    q=args.q,
                    cd=args.cd,
                    jitter=args.jitter,
                    max_grid_mib=args.max_grid_mib,
                )
            except ValueError as error:
                emit(dict(event='ineligible', algorithm=algorithm, variant=variant, reason=str(error)))
                continue
            grow = make_grow(algorithm, warm['factory'], variant, settings, args.instrument)
            paint, index, final_rng, elapsed, checks = run_grow(grow, warm, warm_baseline, warm_rng)
            if warm_baseline is None:
                warm_baseline, warm_rng = paint.copy(), final_rng
            emit(
                dict(
                    event='compiled', algorithm=algorithm, variant=variant, settings=settings, seconds=elapsed, **checks
                )
            )
            variants.append((variant, grow))
            del index
        for order in args.orders:
            case = capture_inputs(args.shape, algorithm, order, **options)
            baseline = baseline_rng = None
            for repeat in range(args.repeats):
                for variant, grow in variants[:: 1 if repeat % 2 == 0 else -1]:
                    emit(dict(event='growth_started', algorithm=algorithm, order=order, variant=variant, repeat=repeat))
                    paint, index, final_rng, elapsed, checks = run_grow(grow, case, baseline, baseline_rng)
                    if baseline is None:
                        baseline, baseline_rng = paint.copy(), final_rng
                    record = dict(
                        event='growth',
                        algorithm=algorithm,
                        order=order,
                        variant=variant,
                        repeat=repeat,
                        reference_variant=variants[0][0],
                        seconds=elapsed,
                        prep_seconds=case['prep_seconds'],
                        paint_sha256=hashlib.sha256(paint.tobytes()).hexdigest(),
                        rng_sha256=hashlib.sha256(json.dumps(final_rng, sort_keys=True).encode()).hexdigest(),
                        **checks,
                        **index_storage(index),
                    )
                    if args.instrument and hasattr(index, 'stats'):
                        record['stats'] = dict(zip(STAT_NAMES, map(int, index.stats), strict=True))
                    emit(record)
                    del index
    if source_hashes() != hashes:
        raise RuntimeError('Source changed during the run.')


if __name__ == '__main__':
    main()
