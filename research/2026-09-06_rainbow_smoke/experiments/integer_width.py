"""Compare production integer storage without keeping another source snapshot.

Run `uv run python <this-file> --help`. Each job uses a fresh process, warms the
exact production specialization, and emits JSON records. The controller runs jobs
serially, caps wall time/RSS, and checks source hashes before every job. Dependency
versions are recorded, not frozen. Research imports production by user request.
"""

import argparse
import gc
import hashlib
import json
import os
import platform
import resource
import subprocess
import sys
import threading
import time
from dataclasses import asdict, dataclass, replace
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class Case:
    name: str
    algorithm: int
    order: str = '~'
    space: str = 'rgb'
    representative: str = 'arithmetic_mean'
    palette: str = 'allrgb'
    graph: str = 'four'
    metric: float = 2.0
    pixel_metric: float = 2.0
    seed: int = 591
    force: str = ''
    jitter: float = 1e-9


def cases():
    ordinary = [
        Case(f'a{a}_{q}_{o}', a, order=o, space=q, representative=r)
        for a, r in (
            (0, 'arithmetic_mean'),
            (1, 'arithmetic_mean'),
            (1, 'coordinate_minimum'),
            (1, 'coordinate_maximum'),
            (2, 'arithmetic_mean'),
        )
        for q, o in (('rgb', '~'), ('oklab', 'ok_h~'), ('oklab', 'ok_C~'))
    ]
    # Name representatives explicitly so manifests cannot conflate algorithm-1 cases.
    ordinary = [
        Case(**(asdict(c) | {'name': c.name + ('_' + c.representative if c.algorithm == 1 else '')})) for c in ordinary
    ]
    return [
        *ordinary,
        Case('a0_rgb_hue_stride', 0, 'hue_stride'),
        Case('a1_oklab_hue_stride_min', 1, 'hue_stride', 'oklab', 'coordinate_minimum'),
        Case('a2_rgb_corner_stride', 2, 'corner_stride'),
        Case('a0_rgb_corner_stride', 0, 'corner_stride'),
        Case('a0_clumps', 0, palette='clumps'),
        Case('a1_line_min', 1, representative='coordinate_minimum', palette='line'),
        Case('a1_repeats_max', 1, representative='coordinate_maximum', palette='repeated', jitter=0.0),
        Case('a2_repeated', 2, palette='repeated', jitter=0.0),
        Case('a2_constant', 2, palette='constant', jitter=0.0),
        Case('a0_rgb_eight', 0, graph='eight'),
        Case('a1_oklab_eight_min', 1, 'ok_C~', 'oklab', 'coordinate_minimum', graph='eight'),
        Case('a2_oklab_eight', 2, 'ok_h~', 'oklab', graph='eight'),
        Case('a0_rgb_linf', 0, 'hue_stride', metric=float('inf')),
        Case('a1_oklab_linf_max', 1, 'ok_h~', 'oklab', 'coordinate_maximum', metric=float('inf')),
        Case('a2_rgb_l3_canvas', 2, 'corner_stride', pixel_metric=3),
        Case('a0_rgb_lp', 0, metric=1.5),
        Case('a0_forced_fixed', 0, force='fixed'),
        Case(
            'a1_forced_hierarchy',
            1,
            representative='coordinate_minimum',
            palette='repeated',
            jitter=0.0,
            force='hierarchy',
        ),
    ]


def source_hashes():
    paths = [Path(__file__), ROOT / 'pyproject.toml', ROOT / 'uv.lock', *sorted((ROOT / 'src/vir').rglob('*.py'))]
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def peak_rss_bytes():
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value if sys.platform == 'darwin' else value * 1024


def emit(record):
    print(json.dumps(record, sort_keys=True), flush=True)


def worker(case, bits, variant, repeats):
    import numpy as np
    from numba import njit

    from vir.core.base.misc import set_seed
    from vir.core.color import ColorArray, ColorRepresentation, ColorTranslations
    from vir.core.color.color_utilities import get_all_rgb_colors
    from vir.core.structures.grid.grid import get_grid_2d_jitclass
    from vir.core.structures.grid.grid_helper import neighborhoods
    from vir.systems.rainbow_smoke import best_neighbor, best_neighborhood_representative, closest_pixel_to_best
    from vir.systems.rainbow_smoke.rainbow_smoke_helper import get_color_reorder
    from vir.systems.rainbow_smoke_runtime.bindings import color_lookup_class, pixel_lookup_class
    from vir.systems.rainbow_smoke_runtime.selection import ALGORITHM_NAMES, ColorPlan, select_implementation

    count = 2 ** (3 * bits)
    shape = (2 ** ((3 * bits) // 2), 2 ** ((3 * bits + 1) // 2))
    sequences = np.random.SeedSequence(case.seed).spawn(5)
    shuffle, gray = np.random.default_rng(sequences[2]), np.random.default_rng(sequences[3])
    began = time.perf_counter()
    if case.palette == 'allrgb':
        values = get_all_rgb_colors(bits).astype(np.float64) * (256 // 2**bits) / 255.0
    else:
        rng = np.random.default_rng(case.seed)
        if case.palette == 'constant':
            values = np.full((count, 3), 0.375)
        elif case.palette == 'repeated':
            support = rng.random((64, 3))
            values = support[np.arange(count) % len(support)]
        elif case.palette == 'line':
            t = np.linspace(0, 1, count)
            values = np.column_stack((t, 0.2 + t * 0.5, 1 - t))
        else:
            support = rng.random((8, 3)) * 0.8 + 0.1
            values = support[np.arange(count) % 8] + rng.random((count, 3)) * 0.002
    translations = ColorTranslations(ColorArray(values, ColorRepresentation.SRGB))
    if case.order == 'hue_stride':
        # Sort by Oklab hue, divide the sorted sequence into 24 equal bands,
        # then visit the first row of every band, the second row, and so on.
        hue = translations.get(ColorRepresentation.OKLCH).values[:, 2]
        ordered = np.argsort(hue, kind='stable')
        bands = np.array_split(ordered, 24)
        length = min(map(len, bands))
        order = np.concatenate((np.stack([b[:length] for b in bands], axis=1).ravel(), *[b[length:] for b in bands]))
    elif case.order == 'corner_stride':
        # Partition by nearest RGB corner, sort each group by corner distance,
        # and interleave the eight equally sized allrgb groups.
        corner = (values >= 0.5).astype(np.int8)
        group = corner[:, 0] * 4 + corner[:, 1] * 2 + corner[:, 2]
        distance = np.sum((values - corner) ** 2, axis=1)
        ordered = np.lexsort((np.arange(count), distance, group))
        order = ordered.reshape(8, -1).T.ravel()
    else:
        order = get_color_reorder(
            case.order, color_translations=translations, rng_color_shuffle=shuffle, rng_gray_hues=gray, hue_offset=0.0
        )
    representation = ColorRepresentation.OKLAB if case.space == 'oklab' else ColorRepresentation.SRGB
    colors = np.ascontiguousarray(translations.get(representation).values[order])
    colors += np.random.default_rng(sequences[1]).random(colors.shape) * case.jitter
    del translations, values, order
    gc.collect()
    preparation_seconds = time.perf_counter() - began
    # These hashes are outside the growth timing and shared across all widths.
    color_hash = hashlib.sha256(memoryview(colors)).hexdigest()
    starts64 = np.random.default_rng(sequences[4]).choice(count, size=min(24, count), replace=False)
    began = time.perf_counter()
    plan = select_implementation(
        algorithm_name=ALGORITHM_NAMES[case.algorithm],
        requested_version=None,
        colors=colors,
        colorspace=case.space,
        allrgb=case.palette == 'allrgb',
        color_jitter=case.jitter,
        color_metric=case.metric,
        representative=case.representative,
        pixel_metric=case.pixel_metric,
        canvas_shape=shape,
        starts_count=len(starts64),
    )
    if case.force:
        plan = replace(plan, color=ColorPlan(case.force), reason='Explicit storage-route diagnostic')
    selection_seconds = time.perf_counter() - began
    integer = np.int32 if variant == 'int32' else np.int64
    index_integer = None if variant == 'current' else (np.int64 if variant in ('int64', 'color64') else np.int32)
    pixel_integer = None if variant == 'current' else (np.int64 if variant in ('int64', 'pixel64') else np.int32)
    graph_type = np.int32 if variant == 'int32' else np.int64
    Grid = get_grid_2d_jitclass(graph_type)
    neighborhood = neighborhoods[case.graph]

    @njit
    def canvas(height, width):
        grid = Grid((height, width), len(neighborhood))
        for y in range(height):
            for x in range(width):
                for dy, dx in neighborhood:
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < height and 0 <= xx < width:
                        grid.add_connection((y, x), (yy, xx))
        return grid

    lookup = color_lookup_class(plan.color, case.metric, np.float64, integer, index_type=index_integer)
    pixel = (
        None
        if plan.pixel is None
        else pixel_lookup_class(plan.pixel, case.pixel_metric, np.float64, integer, index_type=pixel_integer)
    )
    common = dict(int_type=integer, float_type=np.float64, color_distance_metric=case.metric, color_lookup=lookup)
    if case.algorithm == 0:
        grow = best_neighbor.make_grow(**common, frontier_choice_power=np.inf)
    elif case.algorithm == 1:
        grow = best_neighborhood_representative.make_grow(
            **common, neighborhood_representative_algorithm=case.representative
        )
    else:
        grow = closest_pixel_to_best.make_grow(**common, pixel_distance_metric=case.pixel_metric, pixel_lookup=pixel)
    tiny_canvas = canvas(8, 8)
    tiny_colors = np.ascontiguousarray(colors[:64])
    tiny_starts = np.arange(4, dtype=integer)

    def run(small):
        paint = np.full(64, -1, integer)
        rng = np.random.default_rng(sequences[0])
        set_seed(case.seed)
        t = time.perf_counter()
        grow(rng=rng, canvas=small, paint=paint, starts=tiny_starts, colors=tiny_colors)
        return time.perf_counter() - t

    first = run(tiny_canvas)
    second = run(tiny_canvas)
    del tiny_canvas
    gc.collect()
    began = time.perf_counter()
    grid = canvas(*shape)
    graph_seconds = time.perf_counter() - began
    assert grid.graph.neighbors_array.dtype == np.dtype(graph_type)
    starts = starts64.astype(integer)
    base = dict(
        case=asdict(case),
        bits=bits,
        shape=shape,
        variant=variant,
        plan=asdict(plan),
        color_hash=color_hash,
        preparation_seconds=preparation_seconds,
        selection_seconds=selection_seconds,
        graph_seconds=graph_seconds,
        first_call_seconds=first,
        warm_small_seconds=second,
        compilation_excess_seconds=max(0, first - second),
        graph_bytes=grid.graph.neighbors_array.nbytes + grid.graph.neighbor_counts.nbytes,
    )
    emit(dict(kind='ready', **base))

    @njit
    def global_continuation():
        return np.random.random(4)

    _ = global_continuation()
    for repeat in range(repeats):
        paint = np.full(count, -1, integer)
        rng = np.random.default_rng(sequences[0])
        gc.collect()
        set_seed(case.seed)
        before = time.perf_counter()
        grow(rng=rng, canvas=grid, paint=paint, starts=starts, colors=colors)
        seconds = time.perf_counter() - before
        # Normalize integer storage only. Float data and RNG states must match exactly.
        paint_hash = hashlib.sha256(memoryview(paint.astype(np.int64, copy=False))).hexdigest()
        rng_state = dict(
            growth=rng.bit_generator.state, numba=global_continuation().tolist(), numpy=np.random.random(4).tolist()
        )
        image_hash = hashlib.sha256(memoryview(colors[paint])).hexdigest()
        emit(
            dict(
                kind='growth',
                **base,
                repeat=repeat,
                seconds=seconds,
                compute_seconds=preparation_seconds + selection_seconds + graph_seconds + seconds,
                paint_hash=paint_hash,
                image_hash=image_hash,
                rng_state=rng_state,
                peak_rss_bytes=peak_rss_bytes(),
                load_average=os.getloadavg(),
            )
        )
        del paint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--worker', help=argparse.SUPPRESS)
    parser.add_argument('--bits', type=int, default=6, choices=range(2, 9))
    parser.add_argument('--seed', type=int, help='Override the declared seed for independent confirmations')
    parser.add_argument('--cases', default='all', help='Comma-separated exact case names, or all')
    parser.add_argument('--variants', default='current,index32,int32,int64')
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--timeout', type=int, default=600, help='Maximum seconds per worker, including compilation')
    parser.add_argument('--rss-gib', type=float, default=16)
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    if args.list:
        for case in cases():
            emit(asdict(case))
        return
    if args.worker:
        job = json.loads(args.worker)

        def guard_memory():
            while True:
                if peak_rss_bytes() > job['rss_gib'] * 2**30:
                    os._exit(86)
                time.sleep(0.5)

        threading.Thread(target=guard_memory, daemon=True).start()
        worker(Case(**job['case']), job['bits'], job['variant'], job['repeats'])
        return
    if args.output is None:
        parser.error('--output is required')
    chosen = cases() if args.cases == 'all' else [c for c in cases() if c.name in args.cases.split(',')]
    if not chosen or (args.cases != 'all' and len(chosen) != len(args.cases.split(','))):
        parser.error('Unknown or repeated case name')
    if args.seed is not None:
        chosen = [replace(c, seed=args.seed) for c in chosen]
    variants = args.variants.split(',')
    if not set(variants) <= {'current', 'index32', 'int32', 'int64', 'color64', 'pixel64'}:
        parser.error('Unknown storage variant')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    hashes = source_hashes()
    metadata = dict(
        sources=hashes,
        python=sys.version,
        platform=platform.platform(),
        machine=platform.machine(),
        packages={p: version(p) for p in ('numpy', 'numba', 'llvmlite')},
        cases=[asdict(c) for c in chosen],
        variants=variants,
        bits=args.bits,
        repeats=args.repeats,
        timeout=args.timeout,
        rss_gib=args.rss_gib,
        git_head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
    )
    with args.output.with_suffix('.metadata.json').open('x') as out:
        json.dump(metadata, out, indent=2, sort_keys=True)
        out.write('\n')
    identities = {}
    with args.output.open('x') as out:
        for number, case in enumerate(chosen):
            # Counterbalance worker ordering across cases; repeats include independent allocations.
            for variant in variants[:: 1 if number % 2 == 0 else -1]:
                if source_hashes() != hashes:
                    raise RuntimeError('Source changed during the experiment; retain results and start a fresh batch.')
                job = dict(
                    case=asdict(case), bits=args.bits, variant=variant, repeats=args.repeats, rss_gib=args.rss_gib
                )
                emit(dict(kind='starting', case=case.name, variant=variant))
                import tempfile

                with tempfile.TemporaryFile(mode='w+') as stdout, tempfile.TemporaryFile(mode='w+') as stderr:
                    env = os.environ | dict.fromkeys(
                        (
                            'OMP_NUM_THREADS',
                            'OPENBLAS_NUM_THREADS',
                            'MKL_NUM_THREADS',
                            'NUMBA_NUM_THREADS',
                            'VECLIB_MAXIMUM_THREADS',
                        ),
                        '1',
                    )
                    env.pop('NUMBA_DISABLE_JIT', None)
                    began = time.monotonic()
                    child = subprocess.Popen(
                        [sys.executable, str(Path(__file__).resolve()), '--worker', json.dumps(job)],
                        cwd=ROOT,
                        env=env,
                        stdout=stdout,
                        stderr=stderr,
                    )
                    status = 'completed'
                    while child.poll() is None:
                        time.sleep(1)
                        if time.monotonic() - began > args.timeout:
                            status = 'timeout'
                        if status != 'completed':
                            child.kill()
                            break
                    code = child.wait()
                    if code == 86:
                        status = 'memory_limit'
                    stdout.seek(0)
                    for line in stdout:
                        record = json.loads(line)
                        if record['kind'] == 'growth':
                            identity = (
                                record['color_hash'],
                                record['paint_hash'],
                                record['image_hash'],
                                json.dumps(record['rng_state'], sort_keys=True),
                            )
                            expected = identities.setdefault(case.name, identity)
                            record['exact_match'] = identity == expected
                            if identity != expected:
                                status = 'output_mismatch'
                        out.write(json.dumps(record, sort_keys=True) + '\n')
                    stderr.seek(0)
                    errors = stderr.read()
                    if code and status == 'completed':
                        status = 'error'
                    record = dict(
                        kind='worker',
                        **job,
                        status=status,
                        exit_code=code,
                        wall_seconds=time.monotonic() - began,
                        stderr=errors,
                    )
                    out.write(json.dumps(record, sort_keys=True) + '\n')
                    out.flush()
                    emit(dict(kind='finished', case=case.name, variant=variant, status=status))
                    if status in ('error', 'output_mismatch'):
                        raise RuntimeError(f'{status}: {case.name}/{variant}; see {args.output}')


if __name__ == '__main__':
    main()
