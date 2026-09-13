"""Broader order/palette study, reusing the preceding study's exact growth/index clones.

Read a JSON list of cases. Compilation is cached across cases in this process; every timed growth checks paint and
the supplied generator state. Production and historical experiment sources are never edited by this harness.
"""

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

import compare_boundary_lattice as previous
import numba
import numpy as np
from lattice_boundary_indexes import STAT_NAMES

from vir.core.color import ColorArray, ColorRepresentation

ROOT = previous.ROOT
hyperplane = importlib.import_module('implementations.nearest_neighbor.kd_tree_with_labeled_points_hyperplane')
ColorDomain = importlib.import_module('implementations.iris').ColorDomain
DEFAULTS = dict(
    a=0,
    c='allrgb',
    q=0,
    cd=2,
    g='f',
    nra='a',
    fcp='inf',
    start='center',
    x=0,
    h=0.0,
    cj=1e-9,
    shape=[512, 512],
    repeats=1,
)
EXTRA_SOURCES = [
    Path(__file__),
    Path(hyperplane.__file__),
    previous.PROJECT / 'implementations/rainbow_smoke/rainbow_smoke_helper.py',
    ROOT / 'src/vir/core/color/translations.py',
]


def hashes():
    paths = set(previous.SOURCES + EXTRA_SOURCES)
    # Color generation/permutation now includes Iris; capture that implementation as well as the direct growth sources.
    paths.update((previous.PROJECT / 'implementations').rglob('*.py'))
    for package in ('core/color', 'core/structures/grid'):
        paths.update((ROOT / 'src/vir' / package).rglob('*.py'))
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(paths)}


def capture(case, shape=None, order=None):
    shape = shape or case['shape']
    saved = {}

    def capture_growth(**kwargs):
        saved['inputs'] = kwargs
        raise previous.InputsCaptured

    def capture_factory(**kwargs):
        saved['factory'] = kwargs
        return capture_growth

    extra = dict(fcp=float(case['fcp'])) if case['a'] == 0 else dict(nra=case['nra'])
    start = case['start']
    if start == 'center':
        extra['ss'] = [(shape[0] // 2, shape[1] // 2)]
    elif start.isdigit():
        extra['sn'] = int(start)
    else:
        extra['s'] = start
    original = previous.PLAY.rainbow_smoke_internal_factory
    original_reorder = previous.PLAY.get_color_reorder
    original_generator = previous.PLAY.compile_generator

    def research_reorder(*args, **kwargs):
        indices = original_reorder(*args, **kwargs)
        transform = case.get('order_transform') if order is None else None
        if transform is None:
            return indices
        rng = np.random.default_rng(91731 + case['x'])
        if transform == 'band_shuffle':
            indices = indices.reshape(16, -1).copy()
            for band in indices:
                rng.shuffle(band)
        elif transform == 'block_shuffle':
            indices = indices.reshape(-1, 256)
            indices = indices[rng.permutation(len(indices))]
        elif transform == 'stride':
            indices = indices.reshape(-1, 32).T
        elif transform == 'block_reverse':
            indices = indices.reshape(-1, 256)[:, ::-1]
        elif transform == 'alternate_halves':
            indices = indices.reshape(2, -1).T
        elif transform == 'chroma_modulo':
            rgb = kwargs['color_translations'].get(ColorRepresentation.SRGB).values
            chroma = rgb.max(axis=1) - rgb.min(axis=1)
            indices = np.lexsort((rng.permutation(len(indices)), chroma % 0.0625))
        elif transform == 'sort_random_blocks':
            chroma = kwargs['color_translations'].get(ColorRepresentation.OKLCH).values[:, 1]
            indices = indices.reshape(-1, 256)
            permutation = np.argsort(chroma[indices], axis=1, kind='stable')
            indices = np.take_along_axis(indices, permutation, axis=1)
        else:
            raise ValueError(f'Unknown research order transform: {transform}')
        indices = indices.ravel().copy()
        if not np.array_equal(np.sort(indices), np.arange(len(indices))):
            raise AssertionError('Research order must be a permutation.')
        return indices

    class ResearchGenerator:
        def generate(self, length, *, rng_key):
            rng = np.random.default_rng(64189 + rng_key)
            values = rng.random((length, 3))
            match case['c'].removeprefix('research:'):
                case 'uniform':
                    pass
                case 'thin':
                    values[:, 2] = 0.5
                case 'clusters':
                    values = values * 0.01 + rng.integers(0, 2, (length, 3)) * 0.85
                case 'constant':
                    values[:] = 0.5
                case _:
                    raise ValueError('Unknown research palette.')
            return ColorDomain.to_vector_array(ColorArray(values, ColorRepresentation.SRGB))

    previous.PLAY.rainbow_smoke_internal_factory = capture_factory
    previous.PLAY.get_color_reorder = research_reorder
    if case['c'].startswith('research:'):
        previous.PLAY.compile_generator = lambda *args, **kwargs: ResearchGenerator()
    started = time.perf_counter()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            previous.PLAY.rainbow_smoke(
                z=tuple(shape),
                a=case['a'],
                c=case['c'],
                o=case['o'] if order is None else order,
                q=case['q'],
                cd=float(case['cd']),
                cj=float(case['cj']),
                g=case['g'],
                x=case['x'],
                h=float(case['h']),
                int=np.int64,
                float=np.float64,
                **extra,
            )
    except previous.InputsCaptured:
        pass
    finally:
        previous.PLAY.rainbow_smoke_internal_factory = original
        previous.PLAY.get_color_reorder = original_reorder
        previous.PLAY.compile_generator = original_generator
    saved['prep_seconds'] = time.perf_counter() - started
    saved['rng_state'] = copy.deepcopy(saved['inputs']['rng'].bit_generator.state)
    return saved


def settings_for(case, captured, variant):
    if variant in ('hyperplane', 'hyperplane_live'):
        return {}
    if variant == 'lattice' and case['c'] != 'allrgb':
        raise ValueError('Only allrgb establishes the original RGB-lattice provenance.')
    palette_side = round(np.prod(case['shape']) ** (1 / 3))
    return previous.variant_settings(
        variant,
        case['a'],
        palette_side=palette_side,
        max_neighbors=captured['inputs']['canvas'].graph.max_neighbors_count,
        nra=captured['factory']['neighborhood_representative_algorithm'],
        q=case['q'],
        cd=float(case['cd']),
        jitter=case['cj'],
        max_grid_mib=512,
    )


@cache
def compiled_grow(algorithm, parameters, variant, serialized_settings, instrument):
    parameters = dict(parameters)
    settings = json.loads(serialized_settings)
    if 'factors' in settings:
        settings['factors'] = tuple(settings['factors'])
    if variant not in ('hyperplane', 'hyperplane_live'):
        return previous.make_grow(algorithm, parameters, variant, settings, instrument)
    module = previous.MODULES[algorithm]
    source = inspect.getsource(module.make_grow)
    name = 'boundary' if algorithm == 0 else 'frontier'
    source = previous.replace(source, '        return paint', f'        return paint, {name}')
    namespace = dict(vars(module))
    namespace['get_nearest_neighbor_index_jitclass'] = partial(
        hyperplane.get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass,
        prune_empty_subtrees=variant == 'hyperplane_live',
    )
    namespace = previous.compile_source(source, namespace, f'grow_a{algorithm}_{variant}')
    names = inspect.signature(module.make_grow).parameters
    return namespace['make_grow'](**{name: parameters[name] for name in names})


def digest(value):
    if isinstance(value, np.ndarray):
        value = value.tobytes()
    elif not isinstance(value, bytes):
        value = json.dumps(value, sort_keys=True).encode()
    return hashlib.sha256(value).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('--only', nargs='+')
    parser.add_argument('--shape', nargs=2, type=int)
    parser.add_argument('--repeats', type=int)
    parser.add_argument('--variants', nargs='+')
    parser.add_argument('--instrument', action='store_true')
    parser.add_argument('--check-inputs-only', action='store_true')
    args = parser.parse_args()
    if numba.config.DISABLE_JIT:
        parser.error('This study requires JIT.')
    cases = json.loads(args.cases.read_text())
    if args.only:
        cases = [case for case in cases if case['id'] in args.only]
        if set(args.only) != {case['id'] for case in cases}:
            parser.error('Unknown case ID.')
    originals = hashes()
    previous.emit(
        dict(
            event='environment',
            timestamp=datetime.now(UTC).isoformat(),
            python=sys.version,
            executable=sys.executable,
            machine=platform.machine(),
            numpy=np.__version__,
            numba=numba.__version__,
            checkout=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            manifest=str(args.cases.resolve().relative_to(ROOT)),
            manifest_sha256=digest(args.cases.read_bytes()),
            options={key: str(value) if isinstance(value, Path) else value for key, value in vars(args).items()},
            boundscheck=numba.config.BOUNDSCHECK,
            source_sha256=originals,
        )
    )
    completed = 0
    warmed = set()
    for requested in cases:
        case = DEFAULTS | requested
        for key in ('shape', 'repeats', 'variants'):
            if getattr(args, key) is not None:
                case[key] = getattr(args, key)
        if 'variants' not in case:
            case['variants'] = ['baseline', 'tight', 'adaptive', 'grid16', 'grid32']
            if case['a'] == 0:
                case['variants'].insert(3, 'balanced')
            if case['c'] == 'allrgb' and case['q'] == 0 and (case['a'] == 0 or case['nra'] in ('mn', 'mx')):
                case['variants'].append('lattice')
        previous.emit(dict(event='case_started', case=case))
        # Validate each actual DSL expression even in the small input-only pass.
        captured = capture(case)
        previous.emit(
            dict(
                event='prepared',
                case_id=case['id'],
                seconds=captured['prep_seconds'],
                colors_sha256=digest(captured['inputs']['colors']),
                starts_sha256=digest(captured['inputs']['starts']),
                color_min=captured['inputs']['colors'].min(axis=0).tolist(),
                color_max=captured['inputs']['colors'].max(axis=0).tolist(),
            )
        )
        if args.check_inputs_only:
            continue
        variants = []
        for variant in case['variants']:
            try:
                settings = settings_for(case, captured, variant)
            except ValueError as error:
                previous.emit(dict(event='ineligible', case_id=case['id'], variant=variant, reason=str(error)))
                continue
            parameters = tuple(sorted(captured['factory'].items()))
            key = case['a'], parameters, variant, json.dumps(settings, sort_keys=True), args.instrument
            grow = compiled_grow(*key)
            if key not in warmed:
                # Grid/lattice class geometry remains that of the target case, as in the preceding study.
                warm = capture(case | dict(c='allrgb', start='center'), shape=(8, 8), order='~')
                previous.emit(dict(event='compile_started', case_id=case['id'], variant=variant))
                _, index, _, elapsed, checks = previous.run_grow(grow, warm)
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
                storage = previous.index_storage(index)
                for field in ('subtree_has_live_points',):
                    if hasattr(index, field):
                        size = getattr(index, field).nbytes
                        storage['arrays'][field] = size
                        storage['array_bytes'] += size
                record = dict(
                    event='growth',
                    case_id=case['id'],
                    variant=variant,
                    repeat=repeat,
                    seconds=elapsed,
                    reference_variant=variants[0][0],
                    paint_sha256=digest(paint),
                    rng_sha256=digest(final_rng),
                    **checks,
                    **storage,
                )
                if args.instrument and hasattr(index, 'stats'):
                    record['stats'] = dict(zip(STAT_NAMES, map(int, index.stats), strict=True))
                previous.emit(record)
                del index
                completed += 1
        if hashes() != originals:
            raise RuntimeError('Measured sources changed during the study.')
        previous.emit(dict(event='case_completed', case_id=case['id']))
    previous.emit(dict(event='study_completed', cases=len(cases), growth_runs=completed, source_hashes_unchanged=True))


if __name__ == '__main__':
    main()
