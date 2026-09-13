"""Replay exact a=2 spatial workloads, then compare complete growth implementations."""

import argparse
import copy
import gc
import importlib
import inspect
import json
import os
import platform
import resource
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

import numba
import numpy as np
from numba import njit
from pixel_frontier_indexes import STAT_NAMES, fixed_tree_class, occupancy_class, packed_scan_class

from vir.core.base.misc import set_seed

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / 'experiments'))
common = importlib.import_module('compare_color_orders')
hyperplane = importlib.import_module('implementations.nearest_neighbor.kd_tree_with_labeled_points_hyperplane')
closest_pixel_to_best = common.MODULES[2]
get_nearest_query = importlib.import_module('implementations.rainbow_smoke.growth_helpers').get_nearest_query
capture = importlib.import_module('gallery_inputs').capture
orders = importlib.import_module('make_color_order_cases').orders

DEFAULT_VARIANTS = ('aabb_tight', 'aabb_loose', 'aabb_int', 'hyperplane', 'quad8', 'unpainted8', 'flat8')


def emit(event):
    usage = resource.getrusage(resource.RUSAGE_SELF)
    print(
        json.dumps(
            event
            | dict(
                utc=datetime.now(UTC).isoformat(),
                peak_rss_bytes=int(usage.ru_maxrss * (1 if sys.platform == 'darwin' else 1024)),
            )
        ),
        flush=True,
    )


def sources():
    return common.hashes() | {
        str(path.relative_to(common.ROOT)): common.digest(path.read_bytes())
        for path in (
            Path(__file__),
            Path(__file__).with_name('pixel_frontier_indexes.py'),
            PROJECT / 'experiments/gallery_inputs.py',
            PROJECT / 'experiments/make_color_order_cases.py',
            Path(hyperplane.__file__),
        )
    }


def cases(shape, seed=0):
    catalog = {order['id']: order for order in orders()}
    catalog['rgb_chroma_down'] = dict(id='rgb_chroma_down', kind='legacy', o='_`C~')
    names = (
        'shuffle',
        'hsv_hue',
        'oklab_hue',
        'rgb_chroma_down',
        'oklab_chroma_down',
        'hsv_b12_angle_ascending_interleave_w0_b0',
        'hsv_b12_angle_ascending_interleave_w1_b1',
        'oklab_b8_population_descending_concat_w1_b1',
        'oklab_stride32_ascending',
        'corners_rankings_toward_binary',
        'corners_nearest_away_opposites',
        'corner7_toward',
        'center_away',
    )
    base = dict(a=2, c='allrgb', q=0, cd=2, cj=1e-9, g='f', pd=2, x=seed, shape=list(shape), layout='random')
    output = {name: base | dict(id=name, order=catalog[name]) for name in names}
    for name in ('shuffle', 'oklab_hue', 'corners_rankings_toward_binary'):
        output[f'q1_{name}'] = output[name] | dict(id=f'q1_{name}', q=1)
    for name, palette in (
        ('gray_line', dict(kind='ramp', stops=['000000', 'ffffff'], width=0)),
        ('thin_sheet', dict(kind='thin')),
        ('clusters', dict(kind='clusters')),
        ('constant', dict(kind='constant')),
    ):
        output[name] = base | dict(id=name, c=name, palette=palette, order=catalog['shuffle'])
    # This exact color oracle avoids quadratic duplicate-color work in the spatial stress control.
    output['constant']['cj'] = 0
    for pd in (1, 'inf'):
        for name in ('shuffle', 'corners_rankings_toward_binary'):
            key = f'pd{pd}_{name}'
            output[key] = output[name] | dict(id=key, pd=pd)
    output['eight_shuffle'] = output['shuffle'] | dict(id='eight_shuffle', g='e')
    output['eight_pdinf_shuffle'] = output['pdinf_shuffle'] | dict(id='eight_pdinf_shuffle', g='e')
    return output


def eligible(variant, case):
    return not variant.startswith('unpainted') or float(case['pd']) in (1, 2) or case['g'] == 'e'


@cache
def pixel_factory(variant, metric, instrument=False):
    unpainted = variant.startswith('unpainted')
    regular = variant.startswith(('quad', 'flat', 'hybrid', 'unpainted'))
    if regular:
        scan_factor = int(variant.removeprefix('hybrid_scan')) if variant.startswith('hybrid_scan') else 0
        tile = 8 if scan_factor else int(''.join(c for c in variant if c.isdigit()))
        cls = occupancy_class(
            metric,
            tile=tile,
            flat=variant.startswith('flat'),
            local='hybrid' in variant,
            scan_factor=scan_factor,
            instrument=instrument,
        )
    elif variant == 'scan':
        cls = packed_scan_class(metric)
    elif variant == 'balanced':
        cls = fixed_tree_class()
    elif variant == 'hyperplane':
        cls = hyperplane.get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass(
            np.int32, np.float64, np.int32, prune_empty_subtrees=True
        )
    else:
        if variant not in ('aabb_tight', 'aabb_loose', 'aabb_int'):
            raise ValueError(variant)
        cls = common.previous.aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
            np.int32,
            np.int32 if variant == 'aabb_int' else np.float64,
            np.int32,
            maintain_tight_bounds=variant != 'aabb_loose',
        )

    if regular:

        @njit
        def create(height, width):
            return cls(height, width, unpainted)
    elif variant in ('balanced', 'scan'):

        @njit
        def create(height, width):
            return cls(height, width)
    else:

        @njit
        def create(height, width):
            return cls(height * width, 2, height * width)

    return create


@cache
def grow_factory(parameters, variant, color_backend, side, jitter, trace):
    """Transform the existing a=2 factory; color lookup is common to every pixel candidate."""
    accepted = inspect.signature(closest_pixel_to_best.make_grow).parameters
    parameters = {key: value for key, value in parameters if key in accepted}
    source = inspect.getsource(closest_pixel_to_best.make_grow)
    namespace = dict(vars(closest_pixel_to_best))
    replace = common.previous.replace
    namespace['create_pixels'] = pixel_factory(variant, parameters['pixel_distance_metric'])
    source = replace(
        source,
        'frontier = NearestNeighborIndex(len(graph), len(canvas.shape), len(graph))',
        'frontier = create_pixels(canvas.shape[0], canvas.shape[1])',
    )
    if color_backend == 'constant_label_oracle':
        source = replace(
            source,
            'placed = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))',
            'minimum_label = len(graph)',
        )
        source = replace(source, 'nonlocal color_index', 'nonlocal color_index, minimum_label')
        source = replace(source, 'placed[node] = colors[paint[node]]', 'minimum_label = min(minimum_label, node)')
        source = replace(
            source, 'closest_color_node, _ = nearest_color(placed, color)', 'closest_color_node = minimum_label'
        )
    else:
        if color_backend == 'lattice':
            cls = common.get_rgb_lattice_jitclass(np.int32, np.float64, np.int32, distance_metric=2.0)
            constructor = f'ColorIndex(colors, {side}, {jitter!r})'
            source = replace(
                source,
                'closest_color_node, _ = nearest_color(placed, color)',
                'closest_color_node, _ = placed.nearest(color_index)',
            )
        elif color_backend == 'balanced':
            cls = common.get_kd_tree_with_active_points_jitclass(np.int32, np.float64, np.int32)
            constructor = 'ColorIndex(colors)'
        else:
            cls = common.get_grid_class(mode='grid', metric=2.0, grid_side=int(color_backend[4:]))
            constructor = 'ColorIndex(colors, len(graph))'
        if color_backend in ('lattice', 'balanced'):
            source = replace(source, 'placed[node] = colors[paint[node]]', 'placed.activate(paint[node], node)')
        namespace['ColorIndex'] = cls
        source = replace(
            source, 'placed = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))', f'placed = {constructor}'
        )
    if variant.startswith('unpainted'):
        begin = source.index('            if is_start:')
        end = source.index('            paint[node] =', begin)
        source = source[:begin] + '            frontier.remove(node)\n' + source[end:]
        begin = source.index('            for neighbor in graph.get_neighbors(node):')
        end = source.index('        for start in starts:', begin)
        source = source[:begin] + '\n' + source[end:]
        source = replace(source, '        has_been_marked_as_frontier = np.zeros(len(graph), dtype=np.bool_)\n', '')
    if trace:
        source = replace(
            source,
            '        color_index = 0',
            '        queries = np.full(len(graph), -1, np.int32)\n        color_index = 0',
        )
        source = replace(
            source,
            '            closest_color_coordinates =',
            '            queries[color_index] = closest_color_node\n            closest_color_coordinates =',
        )
        source = replace(source, '        return paint', '        return paint, queries')
    namespace = common.previous.compile_source(source, namespace, f'pixel_grow_{time.time_ns()}')
    return namespace['make_grow'](**parameters)


@cache
def replay_factory(variant, metric):
    nearest = get_nearest_query(metric)
    unpainted = variant.startswith('unpainted')

    @njit
    def replay(index, graph, paint, marked, sequence, queries, actual, width, starts_count, begin, end, query):
        peak, active_sum = index.num_active, 0
        for position in range(begin, end):
            node = sequence[position]
            if position < starts_count:
                actual[position] = node
                if unpainted or marked[node]:
                    index.remove(node)
            else:
                if query:
                    actual[position], _ = nearest(index, divmod(np.int64(queries[position]), width))
                else:
                    actual[position] = node
                index.remove(node)
            paint[node] = position
            if not unpainted:
                for neighbor in graph.get_neighbors(node):
                    if paint[neighbor] == -1 and not marked[neighbor]:
                        index[neighbor] = divmod(neighbor, width)
                        marked[neighbor] = True
            peak = max(peak, index.num_active)
            active_sum += index.num_active
        return peak, active_sum

    return replay


def array_bytes(index):
    if hasattr(index, 'tree'):
        index = index.tree
    names = set(common.storage(index)['arrays']) | {
        'bits',
        'masks',
        'ycodes',
        'xcodes',
        'stack',
        'children',
        'subtree_has_live_points',
        'ys',
        'xs',
    }
    total = sum(getattr(index, name).nbytes for name in names if hasattr(index, name))
    return total + array_bytes(index.packed) if hasattr(index, 'packed') else total


def replay(captured, sequence, queries, variant, *, query=True, instrument=False):
    case = captured['case']
    h, w = case['shape']
    create = pixel_factory(variant, float(case['pd']), instrument)
    step = replay_factory(variant, float(case['pd']))
    set_seed(0)
    started = time.perf_counter()
    index = create(h, w)
    allocation = time.perf_counter() - started
    paint = np.full(h * w, -1, np.int64)
    marked = np.zeros(h * w, np.bool_)
    actual = np.empty(h * w, np.int32)
    phases, peak, active_sum = [], 0, 0
    for begin, end in zip(
        np.linspace(0, h * w, 17, dtype=int)[:-1], np.linspace(0, h * w, 17, dtype=int)[1:], strict=True
    ):
        started = time.perf_counter()
        maximum, total = step(
            index,
            captured['inputs']['canvas'].graph,
            paint,
            marked,
            sequence,
            queries,
            actual,
            w,
            len(captured['inputs']['starts']),
            int(begin),
            int(end),
            query,
        )
        phases.append(time.perf_counter() - started)
        peak, active_sum = max(peak, maximum), active_sum + total
    if not np.array_equal(actual, sequence):
        mismatch = int(np.flatnonzero(actual != sequence)[0])
        raise AssertionError(f'{variant} differs at query {mismatch}: {actual[mismatch]} != {sequence[mismatch]}')
    if index.num_active:
        raise AssertionError('Index not empty after complete replay.')
    result = dict(
        seconds=allocation + sum(phases),
        allocation_seconds=allocation,
        phase_seconds=phases,
        array_bytes=array_bytes(index),
        peak_members=peak,
        mean_members=active_sum / (h * w),
        query_count=len(sequence) - len(captured['inputs']['starts']) if query else 0,
        exact_queries=True if query else None,
    )
    if instrument and hasattr(index, 'stats'):
        result['stats'] = dict(zip(STAT_NAMES, map(int, index.stats), strict=True))
    return result


def grow(captured, factory):
    inputs = dict(captured['inputs'])
    inputs['paint'] = inputs['paint'].copy()
    inputs['rng'] = copy.deepcopy(inputs['rng'])
    set_seed(0)
    started = time.perf_counter()
    result = factory(**inputs)
    return result, time.perf_counter() - started


def backend(case):
    if case['id'] == 'constant':
        return 'constant_label_oracle'
    if case['c'] != 'allrgb':
        return 'balanced'
    return 'lattice' if case['q'] == 0 else 'grid512'


def worker(args):
    case = cases(args.shape, args.seed)[args.worker]
    originals = sources()
    variants = [variant for variant in args.variants if eligible(variant, case)]
    growth_variants = set(variants if args.growth_variants is None else args.growth_variants)
    growth_repeats = args.repeats if args.growth_repeats is None else args.growth_repeats
    emit(
        dict(
            event='case',
            case=case,
            variants=variants,
            color_backend=backend(case),
            source_digest=common.digest(originals),
        )
    )

    def arm(event, **details):
        emit(dict(event=event, case_id=case['id'], **details))
        signal.setitimer(signal.ITIMER_REAL, max(0.001, min(args.phase_limit, args.deadline - time.time())))

    arm('preparation_started')
    captured = capture(case)
    captured['case'] = case
    if backend(case) == 'constant_label_oracle':
        colors = captured['inputs']['colors']
        if not np.all(colors == colors[0]):
            raise ValueError('The constant color oracle requires identical coordinates.')
    warm = capture(case, warm=True)
    warm['case'] = case | dict(shape=[8, 8])
    parameters = tuple(sorted(captured['factory'].items()))
    side = round(np.prod(case['shape']) ** (1 / 3))
    reference = grow_factory(parameters, 'aabb_tight', backend(case), side, case['cj'], True)
    arm('compilation_started', variant='aabb_tight')
    (warm_paint, warm_queries), _ = grow(warm, reference)
    warm_sequence = np.argsort(warm_paint).astype(np.int32)
    for variant in variants:
        replay(warm, warm_sequence, warm_queries, variant)
        replay(warm, warm_sequence, warm_queries, variant, query=False)
        if args.instrument and variant.startswith(('quad', 'flat', 'hybrid', 'unpainted')):
            replay(warm, warm_sequence, warm_queries, variant, instrument=True)
    arm('trace_started')
    (expected, queries), seconds = grow(captured, reference)
    sequence = np.empty(len(expected), np.int32)
    sequence[expected] = np.arange(len(expected), dtype=np.int32)
    if not np.array_equal(np.sort(expected), np.arange(len(expected))):
        raise AssertionError('Growth did not paint each pixel exactly once.')
    count = len(captured['inputs']['starts'])
    dy = queries[count:].astype(np.int64) // case['shape'][1] - sequence[count:] // case['shape'][1]
    dx = queries[count:].astype(np.int64) % case['shape'][1] - sequence[count:] % case['shape'][1]
    distance = (
        np.sqrt(dy * dy + dx * dx)
        if float(case['pd']) == 2
        else (abs(dy) + abs(dx) if float(case['pd']) == 1 else np.maximum(abs(dy), abs(dx)))
    )
    emit(
        dict(
            event='trace',
            case_id=case['id'],
            seconds=seconds,
            preparation_seconds=captured['prep_seconds'],
            paint_sha256=common.digest(expected),
            queries_sha256=common.digest(queries),
            colors_sha256=common.digest(captured['inputs']['colors']),
            starts=captured['inputs']['starts'].tolist(),
            initial_rng_sha256=common.digest(captured['rng_state']),
            distance_quantiles=dict(
                zip(
                    ('min', 'p50', 'p90', 'p99', 'max'),
                    np.quantile(distance, [0, 0.5, 0.9, 0.99, 1]).tolist(),
                    strict=True,
                )
            ),
        )
    )
    del dy, dx, distance
    for repeat in range(args.repeats):
        for variant in variants[:: 1 if repeat % 2 == 0 else -1]:
            for query in (True, False) if repeat % 2 == 0 else (False, True):
                arm('replay_started', variant=variant, repeat=repeat, queries=query)
                result = replay(captured, sequence, queries, variant, query=query)
                emit(dict(event='replay', case_id=case['id'], variant=variant, repeat=repeat, queries=query, **result))
            if args.growth and variant in growth_variants and repeat < growth_repeats:
                arm('growth_compilation_started', variant=variant)
                factory = grow_factory(parameters, variant, backend(case), side, case['cj'], False)
                grow(warm, factory)
                arm('growth_started', variant=variant, repeat=repeat)
                paint, elapsed = grow(captured, factory)
                if not np.array_equal(paint, expected):
                    raise AssertionError(f'Complete growth differs: {variant}')
                emit(
                    dict(
                        event='growth',
                        case_id=case['id'],
                        variant=variant,
                        repeat=repeat,
                        seconds=elapsed,
                        exact_paint=True,
                        paint_sha256=common.digest(paint),
                    )
                )
                del paint
            gc.collect()
    if args.instrument:
        for variant in variants:
            if variant.startswith(('quad', 'flat', 'hybrid', 'unpainted')):
                arm('profile_started', variant=variant)
                emit(
                    dict(
                        event='profile',
                        case_id=case['id'],
                        variant=variant,
                        **replay(captured, sequence, queries, variant, instrument=True),
                    )
                )
    if sources() != originals:
        raise RuntimeError('Measured sources changed during this worker.')
    signal.setitimer(signal.ITIMER_REAL, 0)
    emit(dict(event='case_completed', case_id=case['id'], source_hashes_unchanged=True))


def verify():
    """Exhaustive query oracles on varied square-grid subsets, including partial edge tiles."""
    emit(
        dict(
            event='verification_sources',
            source_sha256=sources(),
            numba=numba.__version__,
            numpy=np.__version__,
            boundscheck=numba.config.BOUNDSCHECK,
        )
    )
    random = np.random.default_rng(80391)
    checks = 0
    for metric in (1, 2, np.inf):
        for variant in (
            'quad1',
            'quad4',
            'quad8',
            'hybrid8',
            'flat8',
            'unpainted1',
            'unpainted4',
            'unpainted8',
            'unpainted_hybrid8',
            'scan',
            'hybrid_scan16',
            'hybrid_scan32',
            'aabb_int',
            'hyperplane',
            'balanced',
        ):
            for h, w in ((5, 7), (17, 23), (65, 97)):
                index = pixel_factory(variant, metric)(h, w)
                active = np.full(h * w, variant.startswith('unpainted'))
                labels = np.arange(h * w)
                for _ in range(150):
                    label = random.integers(h * w)
                    if active[label]:
                        index.remove(label)
                    else:
                        index[label] = divmod(label, w)
                    active[label] = not active[label]
                    assert index.num_active == active.sum()
                    if not active.any():
                        continue
                    for _ in range(4):
                        qy, qx = random.integers(h), random.integers(w)
                        dy, dx = abs(labels[active] // w - qy), abs(labels[active] % w - qx)
                        distances = (
                            dy * dy + dx * dx if metric == 2 else (dy + dx if metric == 1 else np.maximum(dy, dx))
                        )
                        expected = labels[active][np.argmin(distances)]
                        actual, _ = get_nearest_query(metric)(index, (qy, qx))
                        assert actual == expected, (variant, metric, h, w, actual, expected)
                        checks += 1
    emit(dict(event='verification', exact_queries=checks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shape', nargs=2, type=int, default=(512, 512))
    parser.add_argument('--only', nargs='+')
    parser.add_argument('--variants', nargs='+', default=DEFAULT_VARIANTS)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--growth', action='store_true')
    parser.add_argument('--growth-variants', nargs='+', help='Limit full growth to these replay variants.')
    parser.add_argument('--growth-repeats', type=int, help='Limit full growth repetitions while retaining all replays.')
    parser.add_argument('--instrument', action='store_true')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--worker')
    parser.add_argument('--phase-limit', type=float, default=600)
    parser.add_argument(
        '--deadline',
        type=float,
        default=time.time() + 22 * 3600,
        help='Absolute Unix time at which the entire batch must stop.',
    )
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.repeats < 0:
        parser.error('--repeats must be nonnegative.')
    if args.growth_variants is not None or args.growth_repeats is not None:
        if not args.growth:
            parser.error('--growth-variants and --growth-repeats require --growth.')
        if args.growth_variants is not None and not set(args.growth_variants) <= set(args.variants):
            parser.error('--growth-variants must be a subset of --variants.')
        if args.growth_repeats is not None and not 0 <= args.growth_repeats <= args.repeats:
            parser.error('--growth-repeats must be between zero and --repeats.')
    if numba.config.DISABLE_JIT:
        parser.error('JIT is required.')
    if args.verify:
        verify()
        return
    if args.worker:
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        worker(args)
        return
    if args.output is None:
        parser.error('--output is required.')
    names = args.only or list(cases(args.shape, args.seed))
    if not set(names) <= cases(args.shape, args.seed).keys():
        parser.error('Unknown case.')
    env = os.environ | dict.fromkeys(
        ('NUMBA_NUM_THREADS', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'),
        '1',
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('a') as destination:
        destination.write(
            json.dumps(
                dict(
                    event='environment',
                    utc=datetime.now(UTC).isoformat(),
                    source_sha256=sources(),
                    python=sys.version,
                    numpy=np.__version__,
                    numba=numba.__version__,
                    platform=platform.platform(),
                    arguments=vars(args) | dict(output=str(args.output)),
                )
            )
            + '\n'
        )
        destination.flush()
        for name in names:
            if time.time() >= args.deadline:
                emit(dict(event='deadline_reached'))
                break
            emit(dict(event='worker_started', case_id=name, shape=args.shape))
            command = [
                sys.executable,
                str(Path(__file__).resolve()),
                *sys.argv[1:],
                '--worker',
                name,
                '--deadline',
                str(args.deadline),
            ]
            try:
                result = subprocess.run(
                    command,
                    env=env,
                    stdout=destination,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=max(1, args.deadline - time.time()),
                )
            except subprocess.TimeoutExpired:
                event = dict(event='deadline_reached', case_id=name)
                destination.write(json.dumps(event) + '\n')
                emit(event)
                break
            event = dict(event='worker_exit', case_id=name, returncode=result.returncode, stderr=result.stderr[-12000:])
            destination.write(json.dumps(event) + '\n')
            destination.flush()
            emit(event)
    emit(dict(event='study_completed', output=str(args.output)))


if __name__ == '__main__':
    main()
