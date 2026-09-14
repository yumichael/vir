"""Serial, capped geometry/order experiments, reusing the existing complete-growth harness."""

import argparse
import contextlib
import fcntl
import importlib
import inspect
import json
import os
import select
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from tempfile import TemporaryFile

import compare_color_orders as common
import gallery_inputs
import numpy as np
import psutil
from adaptive_bucket_index import adaptive_octree_class
from adaptive_color_indexes import hierarchy_class, spread_class, tie_pruning_class
from color_order_inputs import schedule
from palette_dispatch_policy import select_index

from vir.core.color import ColorRepresentation

PROJECT, ROOT = common.PROJECT, common.ROOT
sys.path.insert(0, str(PROJECT / 'sand_circles/experiments'))
pixel_factory = importlib.import_module('compare_pixel_frontiers').pixel_factory

ORIGINAL_PALETTE = gallery_inputs.palette_values
ORIGINAL_ORDER = gallery_inputs.gallery_order
ORIGINAL_HASHES = common.hashes
ORIGINAL_STORAGE = common.storage


def shell_core_values(length, spec, seed):
    """A thin spherical shell plus a smaller interior cloud, before ordering and colorspace conversion."""
    rng = np.random.default_rng(64189 + seed)
    result = np.empty((length, 3))
    for begin in range(0, length, 262144):
        end = min(length, begin + 262144)
        u = rng.random((end - begin, 3))
        direction = rng.normal(size=u.shape)
        direction /= np.linalg.norm(direction, axis=1)[:, None]
        values = 0.5 + direction * (0.4 + spec.get('width', 1e-12) * (u[:, :1] - 0.5))
        core = rng.random(len(u)) < spec.get('core_fraction', 0.1)
        values[core] = 0.5 + (u[core] - 0.5) * spec.get('core_width', 0.01)
        result[begin:end] = np.clip(values, 0, 1)
    return result


def antipodal_pairs(indices, translations, spec, seed):
    """Alternate RGB-complementary rows, ordering whole pairs by shuffle or the first endpoint's hue."""
    if len(indices) % 2:
        raise ValueError('Antipodal pairing requires an even number of colors.')
    rgb = translations.get(ColorRepresentation.SRGB).values
    ordered = indices[np.lexsort((rgb[indices, 2], rgb[indices, 1], rgb[indices, 0]))]
    middle = len(ordered) // 2
    first, second = ordered[:middle], ordered[middle:][::-1]
    midpoint_sum = rgb[ordered[0]] + rgb[ordered[-1]]
    for begin in range(0, middle, 262144):
        end = min(middle, begin + 262144)
        if not np.allclose(rgb[first[begin:end]] + rgb[second[begin:end]], midpoint_sum, rtol=0, atol=2e-15):
            raise ValueError('Palette is not symmetric under reversal of RGB lexicographic order.')
    if spec.get('pair_order', 'shuffle') == 'hue':
        hue = translations.get(ColorRepresentation.OKLCH).values[first, 2]
        order = np.argsort(np.nan_to_num(hue), kind='stable')
    else:
        order = np.random.default_rng(419 + seed).permutation(middle)
    result = np.empty(len(indices), dtype=indices.dtype)
    result[::2], result[1::2] = first[order], second[order]
    return result


def palette_values(length, spec, seed):
    """Finite RGB inputs: variable-thickness sheets/curves, shells, and imbalanced or repeated clusters."""
    kind = spec['kind']
    if kind == 'shell_core':
        return shell_core_values(length, spec, seed)
    if kind not in ('sheet', 'line', 'helix', 'shell', 'outliers', 'clumps', 'quantized'):
        return ORIGINAL_PALETTE(length, spec, seed)
    rng = np.random.default_rng(64189 + seed)
    result = np.empty((length, 3))
    width = spec.get('width', 1e-6)
    centers = np.random.default_rng(719 + spec.get('centers_seed', 0)).uniform(0.1, 0.9, (spec.get('centers', 8), 3))
    for start in range(0, length, 262144):
        stop = min(length, start + 262144)
        u = rng.random((stop - start, 3))
        if kind == 'sheet':
            values = u.copy()
            values[:, 2] = 0.5 + width * (u[:, 2] - 0.5)
            if spec.get('tilted', False):
                values[:, 2] += 0.4 * (u[:, 0] - u[:, 1])
        elif kind == 'line':
            values = np.repeat(u[:, :1], 3, axis=1)
            values = values * (1 - width) + u * width
            if spec.get('axis', False):
                values[:, 1:] = 0.5 + width * (u[:, 1:] - 0.5)
        elif kind == 'helix':
            angle = 2 * np.pi * spec.get('turns', 7) * u[:, 0]
            values = np.column_stack((0.5 + 0.35 * np.cos(angle), 0.5 + 0.35 * np.sin(angle), 0.1 + 0.8 * u[:, 0]))
            values += width * (u - 0.5)
        elif kind == 'shell':
            direction = rng.normal(size=u.shape)
            direction /= np.linalg.norm(direction, axis=1)[:, None]
            values = 0.5 + direction * (0.4 + width * (u[:, :1] - 0.5))
        elif kind == 'outliers':
            values = 0.2 + u * width
            mask = rng.random(len(u)) < spec.get('fraction', 0.001)
            values[mask] = 0.8 + 0.15 * u[mask]
        elif kind == 'clumps':
            weights = np.arange(1, len(centers) + 1, dtype=float) ** -spec.get('skew', 0)
            which = rng.choice(len(centers), len(u), p=weights / weights.sum())
            values = centers[which] + (u - 0.5) * width
        else:
            side = spec.get('side', 2)
            values = np.floor(u * side) / max(1, side - 1)
        result[start:stop] = np.clip(values, 0, 1)
    return result


def order_values(indices, translations, spec, seed):
    """Sorted, alternating-extreme, strided, and blocked schedules on observable color coordinates."""
    if spec['kind'] == 'antipodal_pairs':
        return antipodal_pairs(indices, translations, spec, seed)
    if spec['kind'] not in ('axis', 'zipper', 'rank_bands', 'octant_blocks'):
        return ORIGINAL_ORDER(indices, translations, spec, seed)
    rep = ColorRepresentation.OKLAB if spec.get('space') == 'oklab' else ColorRepresentation.SRGB
    values = translations.get(rep).values
    if spec['kind'] == 'octant_blocks':
        split = np.median(values, axis=0)
        assignment = (values[:, 0] > split[0]) * 4 + (values[:, 1] > split[1]) * 2 + (values[:, 2] > split[2])
        groups = [indices[assignment[indices] == i] for i in (0, 7, 1, 6, 2, 5, 3, 4)]
        return schedule(groups, np.arange(8), spec.get('interleave', False))
    if 'point' in spec:
        key = np.sum((values - spec['point']) ** 2, axis=1)
    else:
        key = values[:, spec.get('axis', 0)]
    ordered = indices[np.argsort(key[indices], kind='stable')]
    if spec.get('reverse', False):
        ordered = ordered[::-1].copy()
    if spec['kind'] == 'zipper':
        middle = (len(ordered) + 1) // 2
        return schedule([ordered[:middle], ordered[middle:][::-1]], np.arange(2), True)
    if spec['kind'] == 'rank_bands':
        groups = np.array_split(ordered, spec.get('bands', 24))
        band_order = np.arange(len(groups))
        if spec.get('shuffle', False):
            np.random.default_rng(419 + seed).shuffle(band_order)
        return schedule(groups, band_order, spec.get('interleave', True))
    return ordered


def capture(case, *, warm=False):
    gallery_inputs.palette_values, gallery_inputs.gallery_order = palette_values, order_values
    try:
        result = gallery_inputs.capture(case, warm=warm)
    finally:
        gallery_inputs.palette_values, gallery_inputs.gallery_order = ORIGINAL_PALETTE, ORIGINAL_ORDER
    result['factory']['color_distance_metric'] = float(case['cd'])
    if not warm:
        started = time.perf_counter()
        values = features(result['inputs']['colors'])
        common.previous.emit(
            dict(
                event='features',
                case_id=case['id'],
                seconds=time.perf_counter() - started,
                **values,
                selection_proposal=select_index(case, values),
            )
        )
    return result


def _rank_correlation(values, positions):
    """Correlate average coordinate ranks with ordered sample ranks; return zero for a constant axis."""
    _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    ranks = (np.cumsum(counts) - 0.5 * counts)[inverse]
    centered_ranks = ranks - ranks.mean()
    centered_positions = positions - positions.mean()
    denominator = np.sqrt(np.dot(centered_ranks, centered_ranks) * np.dot(centered_positions, centered_positions))
    return float(np.dot(centered_ranks, centered_positions) / denominator) if denominator else 0.0


def features(colors, sample_size=16384):
    """Full extrema and bounded samples of geometry, local geometry, and order; no DSL inspection."""
    size = len(colors)
    low, high = colors.min(axis=0), colors.max(axis=0)
    coordinate_range = float(np.max(high - low))
    scale = coordinate_range or 1.0
    edges = np.linspace(0, size, min(size, sample_size) + 1, dtype=np.int64)
    rows = edges[:-1] + np.random.default_rng(1138).integers(0, np.diff(edges))
    sample = colors[rows]
    normalized = (sample - low) / scale
    eigenvalues = np.linalg.eigvalsh(np.cov(normalized.T))
    ids = np.minimum(31, np.floor(normalized * 32)).astype(np.int64)
    ids = ids[:, 0] * 1024 + ids[:, 1] * 32 + ids[:, 2]
    cells, counts = np.unique(ids, return_counts=True)
    mass = counts / len(sample)
    dominant = normalized[ids == cells[np.argmax(counts)]]
    local_eigenvalues = None
    if len(dominant) >= 8:
        local_scale = float(np.max(np.ptp(dominant, axis=0))) or 1.0
        local = (dominant - dominant.min(axis=0)) / local_scale
        local_eigenvalues = np.linalg.eigvalsh(np.cov(local.T)).tolist()
    jump_rows = rows[rows < size - 1]
    jumps = np.linalg.norm((colors[jump_rows + 1] - colors[jump_rows]) / scale, axis=1)
    adjacent = ((colors[jump_rows] - low) / scale + (colors[jump_rows + 1] - low) / scale) / 2
    palette_variance = float(np.var(normalized, axis=0).sum())
    midpoint_variance = float(np.var(adjacent, axis=0).sum())
    center = np.median(normalized, axis=0)
    radii = np.linalg.norm(normalized - center, axis=1)
    positions = np.arange(len(rows), dtype=np.float64)
    return dict(
        sample_size=len(rows),
        axis_extent_ratios=((high - low) / scale).tolist(),
        covariance_eigenvalues=eigenvalues.tolist(),
        grid32_occupied=len(counts),
        grid32_max_mass=float(mass.max()),
        grid32_effective_buckets=float(1 / np.sum(mass * mass)),
        exact_duplicate_fraction=1 - len(np.unique(sample, axis=0)) / len(sample),
        radius_quantiles=np.quantile(radii, [0.5, 0.9, 0.99, 1]).tolist(),
        jump_quantiles=np.quantile(jumps, [0, 0.5, 0.9, 0.99, 1]).tolist(),
        phase_jump_medians=[float(np.median(part)) for part in np.array_split(jumps, 8)],
        coordinate_range=coordinate_range,
        adjacent_midpoint_variance_ratio=midpoint_variance / palette_variance if palette_variance else 0.0,
        dominant_cell_sample_count=len(dominant),
        dominant_cell_covariance_eigenvalues=local_eigenvalues,
        coordinate_position_correlations=[_rank_correlation(normalized[:, d], positions) for d in range(3)],
        radius_position_correlation=_rank_correlation(radii, positions),
    )


@cache
def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    started = time.perf_counter()
    parameters, settings = dict(parameters), json.loads(settings_json)
    metric = parameters['color_distance_metric']
    module = common.MODULES[algorithm]
    name = ('boundary', 'frontier', 'placed')[algorithm]
    source, namespace = inspect.getsource(module.make_grow), dict(vars(module))
    replace = common.previous.replace
    source = replace(source, '        return paint', f'        return paint, {name}')
    if variant in ('balanced', 'spread', 'tie_pruned', 'spread_tie'):
        if variant in ('tie_pruned', 'spread_tie'):
            cls = tie_pruning_class(variant == 'spread_tie')
        elif variant == 'spread':
            cls = spread_class(instrument)
        elif instrument:
            from profile_boundary_orders import fixed_factory

            cls = fixed_factory()(np.int32, np.float64, np.int32)
        else:
            cls = common.get_kd_tree_with_active_points_jitclass(np.int32, np.float64, np.int32)
        constructor = 'ColorIndex(colors)'
        if algorithm == 0:
            source = replace(source, 'boundary.remove(neighbor)', 'boundary.deactivate(paint[neighbor])')
            source = replace(source, 'boundary[node] = color', 'boundary.activate(paint[node], node)')
        elif algorithm == 2:
            source = replace(source, 'placed[node] = colors[paint[node]]', 'placed.activate(paint[node], node)')
        else:
            raise ValueError('Moving representatives cannot use a fixed palette tree.')
    elif variant in ('tight', 'baseline', 'rebuild'):
        factory = (
            common.previous.adaptive_tree_factory()
            if variant == 'rebuild'
            else common.previous.aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass
        )
        if instrument:
            from profile_boundary_orders import dynamic_factory

            factory = dynamic_factory(variant == 'rebuild')
        cls = factory(np.int32, np.float64, np.int32, maintain_tight_bounds=variant != 'baseline')
        constructor = 'ColorIndex(len(graph), colors.shape[1], len(graph))'
    elif variant == 'hierarchy':
        cls = hierarchy_class(metric, instrument)
        constructor = 'ColorIndex(colors, len(graph))'
    elif variant.startswith('adaptive'):
        if metric != 2:
            raise ValueError('Adaptive octree supports Euclidean distances only.')
        side, threshold = map(int, variant.removeprefix('adaptive').split('_'))
        cls = adaptive_octree_class(side, threshold, instrument)
        constructor = 'ColorIndex(colors, len(graph))'
    elif variant == 'lattice' and algorithm == 2:
        cls = common.get_rgb_lattice_jitclass(np.int32, np.float64, np.int32, distance_metric=metric)
        constructor = f'ColorIndex(colors, {settings["palette_side"]}, {settings["jitter"]!r})'
        source = replace(source, 'placed[node] = colors[paint[node]]', 'placed.activate(paint[node], node)')
        source = replace(source, 'nearest_color(placed, color)', 'placed.nearest(color_index)')
    else:
        if variant.startswith(('octree', 'heap')):
            if metric != 2:
                raise ValueError('Existing research octree supports Euclidean distances only.')
            heap = variant.startswith('heap')
            cls = common.get_octree_class(int(variant.removeprefix('heap' if heap else 'octree')), heap, instrument)
        elif variant.startswith('grid'):
            side, _, option = variant[4:].partition('_')
            if option not in ('', 'unique') or (option == 'unique' and algorithm != 2):
                raise ValueError('Coordinate compaction requires algorithm 2.')
            cls = common.get_grid_class(
                mode='grid',
                metric=metric,
                grid_side=int(side),
                instrument=instrument,
                merge_equal_points=option == 'unique',
            )
        elif variant == 'lattice':
            cls = common.get_grid_class(mode='lattice', metric=metric, instrument=instrument, **settings)
        else:
            raise ValueError(variant)
        constructor = 'ColorIndex(colors, len(graph))'
    source = replace(
        source, f'{name} = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))', f'{name} = {constructor}'
    )
    namespace['ColorIndex'] = cls
    if algorithm == 2:
        namespace['create_pixels'] = pixel_factory('hybrid_scan32', parameters['pixel_distance_metric'])
        source = replace(
            source,
            'frontier = NearestNeighborIndex(len(graph), len(canvas.shape), len(graph))',
            'frontier = create_pixels(canvas.shape[0], canvas.shape[1])',
        )
    namespace = common.previous.compile_source(
        source, namespace, f'dispatch_{algorithm}_{variant}_{len(list(Path(common.previous.TEMP.name).iterdir()))}'
    )
    accepted = inspect.signature(module.make_grow).parameters
    grow = namespace['make_grow'](**{key: parameters[key] for key in accepted})
    common.previous.emit(
        dict(event='factory_prepared', algorithm=algorithm, variant=variant, seconds=time.perf_counter() - started)
    )
    return grow


def hashes():
    paths = [
        Path(__file__),
        Path(__file__).with_name('adaptive_color_indexes.py'),
        Path(__file__).with_name('adaptive_bucket_index.py'),
        Path(__file__).with_name('palette_dispatch_policy.py'),
        Path(gallery_inputs.__file__),
        PROJECT / 'classic/experiments/profile_boundary_orders.py',
    ]
    paths += list((PROJECT / 'sand_circles/experiments').glob('*pixel_frontier*.py'))
    return ORIGINAL_HASHES() | {str(path.relative_to(ROOT)): common.digest(path.read_bytes()) for path in paths}


def storage(index):
    result = ORIGINAL_STORAGE(index)
    for name in (
        'tree_minimum_rows',
        'label_to_leaf',
        'children',
        'parents',
        'heights',
        'minimum_labels',
        'bounds',
        'free_next',
        'stack',
        'measures',
        'roots',
        'leaf_counts',
    ):
        if hasattr(index, name):
            result['arrays'][name] = getattr(index, name).nbytes
    if hasattr(index, 'forest'):
        for name, size in storage(index.forest)['arrays'].items():
            if name != 'points':  # The forest and octree share the point array.
                result['arrays'][f'forest.{name}'] = size
        result['promoted_leaves'] = int(np.count_nonzero(index.roots != -2))
        result['promoted_active_points'] = len(index.forest)
    result['array_bytes'] = sum(result['arrays'].values())
    return result


def worker():
    import full_resolution_worker

    common.DEFAULTS['starts_count'] = 24
    if 'hierarchy' in sys.argv:
        common.GRID_STATS = ('queries', 'boxes', 'leaves', 'inserts', 'removes', 'rotations', 'resizes', 'peak_active')
    elif any(arg.startswith('adaptive') for arg in sys.argv):
        common.GRID_STATS = common.OCTREE_STATS
    elif '--instrument' in sys.argv and any(
        v in sys.argv for v in ('baseline', 'tight', 'rebuild', 'balanced', 'spread')
    ):
        from profile_boundary_orders import NAMES

        common.GRID_STATS = NAMES
    common.capture, common.compiled_grow = capture, compiled_grow
    common.hashes, common.storage = hashes, storage
    full_resolution_worker.main()


def run(args):
    """One isolated worker per case/backend; append its events to one resumable ledger."""
    cases = json.loads(args.manifest.read_text())
    source_hashes = hashes()
    records = [json.loads(line) for line in args.output.read_text().splitlines()] if args.output.exists() else []
    references = {}
    for record in records:
        if record['event'] in ('prepared', 'growth'):
            fields = (
                ('colors_sha256', 'starts_sha256', 'initial_rng_sha256')
                if record['event'] == 'prepared'
                else ('paint_sha256', 'rng_sha256')
            )
            references[record['case_id'], record['event']] = tuple(record[field] for field in fields)
    done = {
        (r['case_id'], r['variant'], r['repeat'])
        for r in records
        if r['event'] == 'attempt_finished' and r['status'] not in ('error', 'deadline')
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    lock_directory = PROJECT / 'results/palette_dispatch_runtime'
    lock_directory.mkdir(exist_ok=True)
    with (lock_directory / 'run.lock').open('a') as lock, args.output.open('a') as output:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

        def emit(event):
            event = dict(timestamp=datetime.now(UTC).isoformat()) | event
            output.write(json.dumps(event) + '\n')
            output.flush()
            if event['event'] in ('attempt_started', 'attempt_finished', 'queue_completed'):
                print(json.dumps(event), flush=True)

        emit(
            dict(
                event='queue_started',
                manifest_sha256=common.digest(args.manifest.read_bytes()),
                source_sha256=source_hashes,
                deadline=args.deadline,
                cap=args.cap,
                memory_gib=args.memory_gib,
            )
        )
        for case in cases:
            for repeat in range(case.get('repeats', 1)):
                variants = case['variants'][:: 1 if repeat % 2 == 0 else -1]
                for variant in variants:
                    key = case['id'], variant, repeat
                    if key in done:
                        continue
                    if time.time() >= args.deadline:
                        emit(dict(event='queue_deadline'))
                        return
                    if hashes() != source_hashes:
                        raise RuntimeError('Measured sources changed during the queue.')
                    environment = os.environ | dict(
                        NUMBA_NUM_THREADS='1',
                        OMP_NUM_THREADS='1',
                        OPENBLAS_NUM_THREADS='1',
                        VECLIB_MAXIMUM_THREADS='1',
                        NUMBA_DISABLE_JIT='0',
                        VIR_BENCH_DEADLINE=str(args.deadline),
                        VIR_BENCH_GROWTH_LIMIT=str(case.get('cap', args.cap)),
                        VIR_BENCH_SETUP_LIMIT='300',
                    )
                    command = [
                        sys.executable,
                        str(getattr(args, 'worker_script', __file__)),
                        str(args.manifest.resolve()),
                        '--only',
                        case['id'],
                        '--variants',
                        variant,
                        '--repeats',
                        '1',
                    ]
                    if case.get('instrument', False):
                        command.append('--instrument')
                    emit(dict(event='attempt_started', case_id=key[0], variant=variant, repeat=repeat))
                    with TemporaryFile() as errors:
                        process = subprocess.Popen(
                            command, stdout=subprocess.PIPE, stderr=errors, env=environment, pass_fds=(lock.fileno(),)
                        )
                        child, buffered = psutil.Process(process.pid), b''
                        started, peak, phase, result, cutoff = time.monotonic(), 0, 'setup', None, None
                        try:
                            while True:
                                ready, _, _ = select.select([process.stdout], [], [], 0.25)
                                if ready:
                                    chunk = os.read(process.stdout.fileno(), 65536)
                                    if not chunk:
                                        break
                                    buffered += chunk
                                    while b'\n' in buffered:
                                        line, buffered = buffered.split(b'\n', 1)
                                        event = json.loads(line)
                                        event['attempt_repeat'] = repeat
                                        peak = max(peak, event.get('process_peak_rss_bytes', 0))
                                        emit(event)
                                        if event['event'] in ('prepared', 'growth'):
                                            fields = (
                                                ('colors_sha256', 'starts_sha256', 'initial_rng_sha256')
                                                if event['event'] == 'prepared'
                                                else ('paint_sha256', 'rng_sha256')
                                            )
                                            signature = tuple(event[field] for field in fields)
                                            reference_key = event['case_id'], event['event']
                                            if reference_key in references and references[reference_key] != signature:
                                                raise AssertionError(
                                                    f'Cross-worker exactness mismatch: {reference_key}, {variant}'
                                                )
                                            references[reference_key] = signature
                                        if event['event'] == 'growth_started':
                                            phase = 'growth'
                                        elif event['event'] == 'growth':
                                            result, phase = event, 'verification'
                                with contextlib.suppress(psutil.NoSuchProcess):
                                    peak = max(peak, child.memory_info().rss)
                                if peak > args.memory_gib * 1024**3:
                                    cutoff = 'memory_limit'
                                if time.time() >= args.deadline:
                                    cutoff = 'deadline'
                                if cutoff:
                                    process.kill()
                                    break
                        finally:
                            if process.poll() is None:
                                try:
                                    process.wait(timeout=5)
                                except subprocess.TimeoutExpired:
                                    process.kill()
                            returncode = process.wait()
                            process.stdout.close()
                            errors.seek(0)
                            error = errors.read().decode(errors='replace')
                        status = cutoff or (
                            f'{phase}_timeout'
                            if returncode == -signal.SIGALRM
                            else 'completed'
                            if returncode == 0 and result is not None
                            else 'error'
                        )
                        emit(
                            dict(
                                event='attempt_finished',
                                case_id=key[0],
                                variant=variant,
                                repeat=repeat,
                                status=status,
                                seconds=time.monotonic() - started,
                                peak_rss_bytes=peak,
                                returncode=returncode,
                                error=error or None,
                            )
                        )
                        if status == 'error':
                            raise RuntimeError(f'Worker failed: {key}: {error[-2000:]}')
        emit(dict(event='queue_completed'))


if __name__ == '__main__':
    if '--output' not in sys.argv:
        worker()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument('manifest', type=Path)
        parser.add_argument('--output', type=Path, required=True)
        parser.add_argument('--cap', type=float, default=60)
        parser.add_argument('--deadline', type=float, default=1789169092)
        parser.add_argument('--memory-gib', type=float, default=16)
        run(parser.parse_args())
