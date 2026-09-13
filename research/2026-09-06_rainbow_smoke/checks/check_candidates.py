"""Small, standalone exact-output checks for the Rainbow Smoke research candidates."""

import argparse
import contextlib
import copy
import importlib.abc
import io
import json
import os
import sys
import time
from functools import partial
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


class ResearchImports(importlib.abc.MetaPathFinder):
    """Reject production modules that should have independent research copies."""

    def find_spec(self, fullname, path, target=None):
        for package in ('vir.systems.rainbow_smoke', 'vir.systems.iris', 'vir.core.structures.nearest_neighbor'):
            if fullname == package or fullname.startswith(package + '.'):
                raise ImportError(f'Research must use its frozen copy of {package}, but attempted to import {fullname}')
        return None


class Checks:
    def __init__(self):
        self.count = 0

    def run(self, name, captured, factory, expected=None):
        import numpy as np

        from vir.core.base.misc import set_seed

        print(f'  {name}', flush=True)
        inputs = dict(captured['inputs'])
        inputs['paint'] = np.full_like(inputs['paint'], -1)
        inputs['rng'] = copy.deepcopy(inputs['rng'])
        inputs['rng'].bit_generator.state = copy.deepcopy(captured['rng_state'])
        with contextlib.redirect_stdout(io.StringIO()):
            grow = factory()
            set_seed(0)
            result = grow(**inputs)
        paint = result[0] if isinstance(result, tuple) else result
        rng_state = copy.deepcopy(inputs['rng'].bit_generator.state)
        if not np.array_equal(np.sort(paint), np.arange(len(paint))):
            raise AssertionError(f'{name}: paint is not a complete permutation of color-row IDs')
        if expected is not None:
            if not np.array_equal(paint, expected[0]):
                raise AssertionError(f'{name}: paint differs from this case\'s baseline')
            if rng_state != expected[1]:
                raise AssertionError(f'{name}: final growth RNG state differs from this case\'s baseline')
        self.count += 1
        return paint.copy(), rng_state


def color_checks(checks):
    import palette_dispatch as dispatch

    baseline = importlib.import_module('implementations.rainbow_smoke.rainbow_smoke').rainbow_smoke_internal_factory
    common = dispatch.common
    for algorithm, nra in ((0, 'a'), (1, 'a'), (1, 'mn'), (1, 'mx'), (2, 'a')):
        for custom in (False, True):
            case = common.DEFAULTS | dict(
                id='candidate_check',
                a=algorithm,
                nra=nra,
                shape=[8, 8],
                starts_count=4,
                order=dict(kind='legacy', o='~'),
            )
            if custom:
                case.update(
                    c='research:check',
                    palette=dict(kind='quantized', side=2),
                    q=1,
                    cj=0,
                    order=dict(kind='zipper', axis=0),
                )
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                captured = dispatch.capture(case)
            prefix = f'color/a{algorithm}/{nra}/{"duplicate_oklab" if custom else "allrgb"}'
            expected = checks.run(f'{prefix}/reference', captured, partial(baseline, **captured['factory']))
            variants = ['baseline', 'tight', 'rebuild', 'hierarchy', 'grid8', 'octree8', 'heap8', 'adaptive8_2']
            if algorithm != 1:
                variants += ['balanced', 'spread', 'tie_pruned', 'spread_tie']
            if not custom and (algorithm != 1 or nra in ('mn', 'mx')):
                variants += ['lattice']
            for variant in variants:
                settings = dict(palette_side=4, jitter=case['cj']) if variant == 'lattice' else {}
                checks.run(
                    f'{prefix}/{variant}',
                    captured,
                    partial(
                        dispatch.compiled_grow,
                        algorithm,
                        tuple(captured['factory'].items()),
                        variant,
                        json.dumps(settings),
                        False,
                    ),
                    expected,
                )


def classic_checks(checks):
    import boundary_benchmark as early
    import compare_boundary_lattice as lattice
    import compare_boundary_orders as orders
    from boundary_indexes import get_index, growth_transform
    from compare_frontier_choice import specialized_grow
    from compare_representative_mean import direct_mean_transform

    variants = (
        'baseline',
        'no_map_reset',
        'pop_no_reset',
        'hinted',
        'refit',
        'refit_inplace',
        'refit_inplace_adaptive',
        'hinted_refit_inplace_adaptive',
        'live_counts',
    )
    for algorithm in (0, 1):
        with contextlib.redirect_stderr(io.StringIO()):
            captured = early.capture_inputs((8, 8), algorithm, '~', start='4')
        expected = None
        for variant in variants:
            value = checks.run(
                f'classic/a{algorithm}/{variant}',
                captured,
                partial(
                    early.make_grow,
                    algorithm,
                    captured['factory'],
                    get_index(variant),
                    growth_transform(variant, algorithm),
                ),
                expected,
            )
            if expected is None:
                expected = value
        if algorithm == 0:
            for variant in ('inline_choice', 'direct_choice'):
                checks.run(
                    f'classic/a0/{variant}',
                    captured,
                    partial(specialized_grow, captured['factory'], variant),
                    expected,
                )
        else:
            for variant in ('no_map_reset', 'refit'):
                checks.run(
                    f'classic/a1/mean_{variant}',
                    captured,
                    partial(early.make_grow, 1, captured['factory'], get_index(variant), direct_mean_transform),
                    expected,
                )
    # The classic lattice also stores fractional representative grids (including means).
    for algorithm, nra, metric in (
        (0, 'arithmetic_mean', 1.0),
        (0, 'arithmetic_mean', float('inf')),
        (1, 'arithmetic_mean', 2.0),
        (1, 'coordinate_median', 2.0),
        (1, 'midrange', 2.0),
        (1, 'random_member', 2.0),
    ):
        with contextlib.redirect_stderr(io.StringIO()):
            captured = lattice.capture_inputs((8, 8), algorithm, '~', nra=nra, cd=metric, start='4', jitter=0)
        expected = None
        for variant in ('baseline', 'hyperplane', 'hyperplane_live', 'grid8', 'lattice'):
            settings = (
                {}
                if variant.startswith('hyperplane')
                else lattice.variant_settings(
                    variant,
                    algorithm,
                    palette_side=4,
                    nra=nra,
                    max_neighbors=4,
                    q=0,
                    cd=metric,
                    jitter=0,
                    max_grid_mib=16,
                )
            )
            value = checks.run(
                f'classic/a{algorithm}/{nra}/cd{metric}/{variant}',
                captured,
                partial(
                    orders.compiled_grow,
                    algorithm,
                    tuple(captured['factory'].items()),
                    variant,
                    json.dumps(settings),
                    False,
                ),
                expected,
            )
            if expected is None:
                expected = value


def sand_checks(checks):
    import benchmark as early
    from rgb_lattice import make_lattice_grow

    inputs, _ = early.inputs(8, '~', start='4')
    captured = dict(inputs=inputs, rng_state=copy.deepcopy(inputs['rng'].bit_generator.state))
    variants = dict(
        baseline={},
        no_map_reset=dict(map_reset=False),
        pop_prune=dict(pop_prune=True),
        rebuild=dict(rebuild_interval=8),
        prebuilt=dict(static=True),
        prebuilt_pop=dict(static=True, pop_prune=True),
        prebuilt_pop_no_map_reset=dict(static=True, pop_prune=True, map_reset=False),
    )
    expected = None
    for variant, options in variants.items():
        value = checks.run(f'sand/{variant}', captured, partial(early.make_grow, **options), expected)
        if expected is None:
            expected = value
    for reset in (False, True):
        checks.run(f'sand/lattice/map_reset={reset}', captured, partial(make_lattice_grow, map_reset=reset), expected)
    for metric in (1.0, float('inf')):
        inputs, _ = early.inputs(8, '~', start='4', cd=metric, cj=0)
        captured = dict(inputs=inputs, rng_state=copy.deepcopy(inputs['rng'].bit_generator.state))
        expected = checks.run(f'sand/cd{metric}/baseline', captured, partial(early.make_grow, cd=metric))
        checks.run(f'sand/cd{metric}/lattice', captured, partial(make_lattice_grow, cd=metric, cj=0), expected)


def pixel_checks(checks):
    import compare_pixel_frontiers as pixels

    # Cross tile boundaries while keeping every run small. Eight-neighbor L-infinity
    # also exercises the all-unpainted-pixels equivalence outside Euclidean distance.
    for metric, connectivity in ((2.0, 'f'), (float('inf'), 'e')):
        case = pixels.common.DEFAULTS | dict(
            a=2, shape=[16, 32], starts_count=4, pd=metric, g=connectivity, order=dict(kind='legacy', o='~')
        )
        with contextlib.redirect_stderr(io.StringIO()):
            captured = pixels.capture(case)
        expected = None
        variants = (*pixels.DEFAULT_VARIANTS, 'scan', 'balanced', 'hybrid8', 'hybrid_scan32')
        for variant in variants:
            value = checks.run(
                f'pixel/pd{metric}/{variant}',
                captured,
                partial(
                    pixels.grow_factory, tuple(captured['factory'].items()), variant, 'balanced', 8, case['cj'], False
                ),
                expected,
            )
            if expected is None:
                expected = value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--jit',
        action=argparse.BooleanOptionalAction,
        default=False,
        help='Enable Numba compilation (default: disabled; set before importing candidates).',
    )
    parser.add_argument(
        '--group',
        nargs='+',
        choices=('color', 'classic', 'sand', 'pixel'),
        default=('color', 'classic', 'sand', 'pixel'),
        help='Run selected candidate families.',
    )
    args = parser.parse_args()
    os.environ['NUMBA_DISABLE_JIT'] = '0' if args.jit else '1'
    sys.meta_path.insert(0, ResearchImports())
    sys.path[:0] = [
        str(PROJECT),
        *(str(PROJECT / part / 'experiments') for part in ('classic', 'sand_circles')),
        str(PROJECT / 'experiments'),
    ]
    import numba
    import numpy as np

    print(
        f'Python {sys.version.split()[0]}, NumPy {np.__version__}, Numba {numba.__version__}; JIT={args.jit}',
        flush=True,
    )
    checks, started = Checks(), time.perf_counter()
    groups = dict(color=color_checks, classic=classic_checks, sand=sand_checks, pixel=pixel_checks)
    for group in args.group:
        groups[group](checks)
    print(f'{checks.count} candidate runs matched their case baselines in {time.perf_counter() - started:.1f}s.')


if __name__ == '__main__':
    main()
