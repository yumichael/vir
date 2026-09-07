"""Compare hue/reference orders across all Rainbow Smoke algorithms, with 25 random starts."""

import argparse
import hashlib
import inspect
import json
import platform
import subprocess
import sys
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

import numba
import numpy as np
from bucket_octree import STAT_NAMES as OCTREE_STATS
from bucket_octree import get_octree_class
from color_order_inputs import PROJECT, ROOT, capture, previous
from lattice_boundary_indexes import STAT_NAMES as GRID_STATS
from lattice_boundary_indexes import get_grid_class, lattice_jitter_supported

from vir.core.structures.nearest_neighbor import get_kd_tree_with_active_points_jitclass
from vir.core.structures.nearest_neighbor.rgb_lattice import get_rgb_lattice_jitclass
from vir.systems.rainbow_smoke import best_neighbor, best_neighborhood_representative, closest_pixel_to_best

MODULES = (best_neighbor, best_neighborhood_representative, closest_pixel_to_best)
DEFAULTS = dict(
    c='allrgb',
    q=0,
    cd=2,
    g='f',
    x=0,
    cj=1e-9,
    fcp='inf',
    pd=2,
    nra='a',
    starts_count=25,
    shape=[64, 64],
    repeats=1,
    index_int=32,
)


def digest(value):
    if isinstance(value, np.ndarray):
        value = value.tobytes()
    elif not isinstance(value, bytes):
        value = json.dumps(value, sort_keys=True).encode()
    return hashlib.sha256(value).hexdigest()


def hashes():
    paths = set(previous.SOURCES)
    paths.update(
        PROJECT / 'experiments' / name
        for name in ('compare_color_orders.py', 'color_order_inputs.py', 'bucket_octree.py')
    )
    paths.update(Path(module.__file__) for module in MODULES)
    for package in ('systems/iris', 'core/color', 'core/structures/grid'):
        paths.update((ROOT / 'src/vir' / package).rglob('*.py'))
    paths.add(ROOT / 'src/vir/systems/rainbow_smoke/rainbow_smoke_helper.py')
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in sorted(paths)}


def default_variants(case):
    variants = ['tight'] if case['a'] == 1 else ['balanced']
    if case['a'] == 0:
        variants += ['baseline', 'tight']
    variants += ['grid32', 'grid64', 'grid128', 'grid256', 'octree64', 'heap64']
    if case['q'] == 0 and case['c'] == 'allrgb' and (case['a'] != 1 or case['nra'] == 'mn'):
        variants.append('lattice')
    return variants


def settings_for(case, variant):
    side = round(np.prod(case['shape']) ** (1 / 3))
    if variant == 'lattice':
        if case['c'] != 'allrgb' or case['q'] != 0 or (case['a'] == 1 and case['nra'] != 'mn'):
            raise ValueError('Original RGB lattice is not eligible for this configuration.')
        if not lattice_jitter_supported((256 // side) / 255.0, 2.0, case['cj']):
            raise ValueError('Jitter is outside the sufficient shell bound.')
        return dict(palette_side=side, jitter=case['cj'])
    if variant == 'balanced' and case['a'] == 1:
        raise ValueError('Moving representatives cannot use a fixed palette tree.')
    return {}


@cache
def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    settings = json.loads(settings_json)
    parameters = dict(parameters)
    module = MODULES[algorithm]
    name = ('boundary', 'frontier', 'placed')[algorithm]
    source = inspect.getsource(module.make_grow)
    source = previous.replace(source, '        return paint', f'        return paint, {name}')
    namespace = dict(vars(module))
    if variant in ('baseline', 'tight'):
        cls = previous.aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
            np.int32, np.float64, np.int32, maintain_tight_bounds=variant == 'tight'
        )
        constructor = 'ColorIndex(len(graph), colors.shape[1], len(graph))'
    elif variant == 'balanced':
        cls = get_kd_tree_with_active_points_jitclass(np.int32, np.float64, np.int32)
        constructor = 'ColorIndex(colors)'
        if algorithm == 0:
            source = previous.replace(source, 'boundary.remove(neighbor)', 'boundary.deactivate(paint[neighbor])')
            source = previous.replace(source, 'boundary[node] = color', 'boundary.activate(paint[node], node)')
        else:
            source = previous.replace(
                source, 'placed[node] = colors[paint[node]]', 'placed.activate(paint[node], node)'
            )
    elif variant == 'lattice' and algorithm == 2:
        cls = get_rgb_lattice_jitclass(np.int32, np.float64, np.int32, distance_metric=2.0)
        constructor = f'ColorIndex(colors, {settings["palette_side"]}, {settings["jitter"]!r})'
        source = previous.replace(source, 'placed[node] = colors[paint[node]]', 'placed.activate(paint[node], node)')
        source = previous.replace(source, 'nearest_color(placed, color)', 'placed.nearest(color_index)')
    elif variant.startswith(('octree', 'heap')):
        heap = variant.startswith('heap')
        side = int(variant.removeprefix('heap' if heap else 'octree'))
        cls = get_octree_class(side, heap, instrument)
        constructor = 'ColorIndex(colors, len(graph))'
    else:
        if variant == 'lattice':
            cls = get_grid_class(mode='lattice', metric=2.0, instrument=instrument, **settings)
        elif variant.startswith('grid'):
            cls = get_grid_class(mode='grid', metric=2.0, grid_side=int(variant[4:]), instrument=instrument)
        else:
            raise ValueError(f'Unknown backend: {variant}')
        constructor = 'ColorIndex(colors, len(graph))'
    source = previous.replace(
        source, f'{name} = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))', f'{name} = {constructor}'
    )
    namespace['ColorIndex'] = cls
    # The sand-circles spatial frontier is identical across color-index candidates.
    pixel_cls = previous.aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
        np.int32, np.float64, np.int32, maintain_tight_bounds=True
    )
    namespace['get_nearest_neighbor_index_jitclass'] = lambda **kwargs: pixel_cls
    namespace = previous.compile_source(
        source, namespace, f'order_grow_{algorithm}_{variant}_{len(list(Path(previous.TEMP.name).iterdir()))}'
    )
    names = inspect.signature(module.make_grow).parameters
    return namespace['make_grow'](**{key: parameters[key] for key in names})


def storage(index):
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
        'cell_ids',
        'assigned',
        'active_rows',
        'labels',
        'masks',
        'query_nodes',
        'query_depths',
        'query_origins',
        'query_distances',
    )
    arrays = {field: getattr(index, field).nbytes for field in fields if hasattr(index, field)}
    return dict(array_bytes=sum(arrays.values()), arrays=arrays)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--only', nargs='+')
    parser.add_argument('--shape', nargs=2, type=int)
    parser.add_argument('--variants', nargs='+')
    parser.add_argument('--repeats', type=int)
    parser.add_argument('--instrument', action='store_true')
    parser.add_argument('--inputs-only', action='store_true')
    args = parser.parse_args()
    if numba.config.DISABLE_JIT:
        parser.error('JIT is required.')
    cases = json.loads(args.manifest.read_text())
    if args.only:
        cases = [c for c in cases if c['id'] in args.only]
        if {c['id'] for c in cases} != set(args.only):
            parser.error('Unknown case ID.')
    originals = hashes()
    previous.emit(
        dict(
            event='environment',
            timestamp=datetime.now(UTC).isoformat(),
            python=sys.version,
            machine=platform.machine(),
            numpy=np.__version__,
            numba=numba.__version__,
            boundscheck=numba.config.BOUNDSCHECK,
            checkout=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            manifest=str(args.manifest.resolve()),
            manifest_sha256=digest(args.manifest.read_bytes()),
            source_sha256=originals,
        )
    )
    warmed = set()
    completed = 0
    for requested in cases:
        case = DEFAULTS | requested
        for key in ('shape', 'variants', 'repeats'):
            if getattr(args, key) is not None:
                case[key] = getattr(args, key)
        case.setdefault('variants', default_variants(case))
        previous.emit(dict(event='case_started', case=case))
        captured = capture(case)
        previous.emit(
            dict(
                event='prepared',
                case_id=case['id'],
                seconds=captured['prep_seconds'],
                colors_sha256=digest(captured['inputs']['colors']),
                starts_sha256=digest(captured['inputs']['starts']),
                initial_rng_sha256=digest(captured['rng_state']),
            )
        )
        if args.inputs_only:
            previous.emit(dict(event='case_completed', case_id=case['id']))
            continue
        variants = []
        for variant in case['variants']:
            try:
                settings = settings_for(case, variant)
            except ValueError as error:
                previous.emit(dict(event='ineligible', case_id=case['id'], variant=variant, reason=str(error)))
                continue
            key = (
                case['a'],
                tuple(sorted(captured['factory'].items())),
                variant,
                json.dumps(settings, sort_keys=True),
                args.instrument,
            )
            grow = compiled_grow(*key)
            if key not in warmed:
                previous.emit(dict(event='compile_started', case_id=case['id'], variant=variant))
                _, index, _, elapsed, checks = previous.run_grow(grow, capture(case, warm=True))
                previous.emit(dict(event='compiled', case_id=case['id'], variant=variant, seconds=elapsed, **checks))
                del index
                warmed.add(key)
            variants.append((variant, grow))
        baseline = baseline_rng = None
        for repeat in range(case['repeats']):
            for variant, grow in variants[:: 1 if repeat % 2 == 0 else -1]:
                previous.emit(dict(event='growth_started', case_id=case['id'], variant=variant, repeat=repeat))
                paint, index, final_rng, elapsed, checks = previous.run_grow(grow, captured, baseline, baseline_rng)
                if baseline is None:
                    baseline, baseline_rng = paint.copy(), final_rng
                result = dict(
                    event='growth',
                    case_id=case['id'],
                    variant=variant,
                    repeat=repeat,
                    seconds=elapsed,
                    reference_variant=variants[0][0],
                    paint_sha256=digest(paint),
                    rng_sha256=digest(final_rng),
                    **checks,
                    **storage(index),
                )
                if args.instrument and hasattr(index, 'stats'):
                    names = OCTREE_STATS if variant.startswith(('octree', 'heap')) else GRID_STATS
                    result['stats'] = dict(zip(names, map(int, index.stats), strict=True))
                previous.emit(result)
                del index
                completed += 1
        if hashes() != originals:
            raise RuntimeError('Measured sources changed during the study.')
        previous.emit(dict(event='case_completed', case_id=case['id']))
    previous.emit(dict(event='study_completed', cases=len(cases), growth_runs=completed, source_hashes_unchanged=True))


if __name__ == '__main__':
    main()
