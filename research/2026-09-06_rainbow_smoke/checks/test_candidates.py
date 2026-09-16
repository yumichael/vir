"""Exact-output comparisons for the Rainbow Smoke research candidates."""

import copy
import importlib
import json
from dataclasses import dataclass
from functools import cache
from math import inf

import pytest

CLASSIC_VARIANTS = (
    'no_map_reset',
    'pop_no_reset',
    'hinted',
    'refit',
    'refit_inplace',
    'refit_inplace_adaptive',
    'hinted_refit_inplace_adaptive',
    'live_counts',
)
SAND_OPTIONS = dict(
    baseline={},
    no_map_reset=dict(map_reset=False),
    pop_prune=dict(pop_prune=True),
    rebuild=dict(rebuild_interval=8),
    prebuilt=dict(static=True),
    prebuilt_pop=dict(static=True, pop_prune=True),
    prebuilt_pop_no_map_reset=dict(static=True, pop_prune=True, map_reset=False),
)
PIXEL_VARIANTS = (
    'aabb_loose',
    'aabb_int',
    'hyperplane',
    'quad8',
    'unpainted8',
    'flat8',
    'scan',
    'balanced',
    'hybrid8',
    'hybrid_scan32',
)


@dataclass(frozen=True)
class Workload:
    family: str
    algorithm: int = 2
    nra: str = 'a'
    metric: float = 2.0
    custom: bool = False

    @property
    def id(self):
        if self.family == 'color':
            return f'color/a{self.algorithm}/{self.nra}/{"duplicate_oklab" if self.custom else "allrgb"}'
        if self.family == 'classic':
            return f'classic/a{self.algorithm}'
        if self.family == 'classic_lattice':
            return f'classic/lattice/a{self.algorithm}/{self.nra}/cd{self.metric:g}'
        return f'{self.family}/{"pd" if self.family == "pixel" else "cd"}{self.metric:g}'

    @property
    def reference(self):
        return {'color': 'reference', 'pixel': 'aabb_tight'}.get(self.family, 'baseline')

    @property
    def variants(self):
        if self.family == 'color':
            variants = [
                'baseline',
                'tight',
                'rebuild',
                'hierarchy',
                'grid8',
                'grid8_box',
                'octree8',
                'heap8',
                'adaptive8_2',
            ]
            if self.algorithm != 1:
                variants += ['balanced', 'spread', 'tie_pruned', 'spread_tie']
            if self.algorithm == 2:
                variants += ['grid8_unique', 'grid8_unique_box']
            if not self.custom and (self.algorithm != 1 or self.nra in ('mn', 'mx')):
                variants += ['lattice']
            return variants
        if self.family == 'classic':
            extra = ('inline_choice', 'direct_choice') if self.algorithm == 0 else ('mean_no_map_reset', 'mean_refit')
            return (*CLASSIC_VARIANTS, *extra)
        if self.family == 'classic_lattice':
            return ('hyperplane', 'hyperplane_live', 'grid8', 'lattice')
        if self.family == 'sand':
            if self.metric != 2:
                return ('lattice',)
            return (*[name for name in SAND_OPTIONS if name != 'baseline'], 'lattice_no_map_reset', 'lattice_map_reset')
        if self.family == 'pixel':
            return PIXEL_VARIANTS
        raise ValueError(self.family)


WORKLOADS = (
    *(
        Workload('color', algorithm, nra, custom=custom)
        for algorithm, nra in ((0, 'a'), (1, 'a'), (1, 'mn'), (1, 'mx'), (2, 'a'))
        for custom in (False, True)
    ),
    *(Workload('classic', algorithm) for algorithm in (0, 1)),
    *(
        Workload('classic_lattice', algorithm, nra, metric)
        for algorithm, nra, metric in (
            (0, 'arithmetic_mean', 1.0),
            (0, 'arithmetic_mean', inf),
            (1, 'arithmetic_mean', 2.0),
            (1, 'coordinate_median', 2.0),
            (1, 'midrange', 2.0),
            (1, 'random_member', 2.0),
        )
    ),
    *(Workload('sand', metric=metric) for metric in (2.0, 1.0, inf)),
    *(Workload('pixel', metric=metric) for metric in (2.0, inf)),
)


def capture(workload):
    """Prepare the same small palettes, starts, and metrics as the original runner."""
    if workload.family == 'color':
        import palette_dispatch as dispatch

        case = dispatch.common.DEFAULTS | dict(
            id='candidate_check',
            a=workload.algorithm,
            nra=workload.nra,
            shape=[8, 8],
            starts_count=4,
            order=dict(kind='legacy', o='~'),
        )
        if workload.custom:
            case.update(
                c='research:check', palette=dict(kind='quantized', side=2), q=1, cj=0, order=dict(kind='zipper', axis=0)
            )
        return dispatch.capture(case)
    if workload.family == 'classic':
        import boundary_benchmark as early

        return early.capture_inputs((8, 8), workload.algorithm, '~', start='4')
    if workload.family == 'classic_lattice':
        import compare_boundary_lattice as lattice

        return lattice.capture_inputs(
            (8, 8), workload.algorithm, '~', nra=workload.nra, cd=workload.metric, start='4', jitter=0
        )
    if workload.family == 'sand':
        import benchmark as early

        inputs, _ = early.inputs(8, '~', start='4', cd=workload.metric, cj=1e-9 if workload.metric == 2 else 0)
        return dict(inputs=inputs, rng_state=copy.deepcopy(inputs['rng'].bit_generator.state))
    if workload.family == 'pixel':
        import compare_pixel_frontiers as pixels

        # Cross tile boundaries; eight-neighbor L-infinity exercises the all-unpainted equivalence too.
        case = pixels.common.DEFAULTS | dict(
            a=2,
            shape=[16, 32],
            starts_count=4,
            pd=workload.metric,
            g='f' if workload.metric == 2 else 'e',
            order=dict(kind='legacy', o='~'),
        )
        return pixels.capture(case)
    raise ValueError(workload.family)


def make_grow(workload, captured, variant):
    parameters = captured.get('factory')
    if workload.family == 'color':
        import palette_dispatch as dispatch

        if variant == 'reference':
            module = importlib.import_module('implementations.rainbow_smoke.rainbow_smoke')
            return module.rainbow_smoke_internal_factory(**parameters)
        if variant.endswith('_box'):
            from grid_box_pruning import compiled_grow

            return compiled_grow(workload.algorithm, tuple(parameters.items()), variant, '{}', False)
        settings = dict(palette_side=4, jitter=1e-9) if variant == 'lattice' else {}
        return dispatch.compiled_grow(
            workload.algorithm, tuple(parameters.items()), variant, json.dumps(settings), False
        )
    if workload.family == 'classic':
        import boundary_benchmark as early
        from boundary_indexes import get_index, growth_transform
        from compare_frontier_choice import specialized_grow
        from compare_representative_mean import direct_mean_transform

        if variant in ('inline_choice', 'direct_choice'):
            return specialized_grow(parameters, variant)
        if variant.startswith('mean_'):
            return early.make_grow(1, parameters, get_index(variant.removeprefix('mean_')), direct_mean_transform)
        return early.make_grow(
            workload.algorithm, parameters, get_index(variant), growth_transform(variant, workload.algorithm)
        )
    if workload.family == 'classic_lattice':
        import compare_boundary_lattice as lattice
        import compare_boundary_orders as orders

        settings = (
            {}
            if variant.startswith('hyperplane')
            else lattice.variant_settings(
                variant,
                workload.algorithm,
                palette_side=4,
                nra=workload.nra,
                max_neighbors=4,
                q=0,
                cd=workload.metric,
                jitter=0,
                max_grid_mib=16,
            )
        )
        return orders.compiled_grow(workload.algorithm, tuple(parameters.items()), variant, json.dumps(settings), False)
    if workload.family == 'sand':
        import benchmark as early
        from rgb_lattice import make_lattice_grow

        if variant.startswith('lattice'):
            return make_lattice_grow(
                map_reset=variant == 'lattice_map_reset', cd=workload.metric, cj=1e-9 if workload.metric == 2 else 0
            )
        return early.make_grow(cd=workload.metric, **SAND_OPTIONS[variant])
    if workload.family == 'pixel':
        import compare_pixel_frontiers as pixels

        return pixels.grow_factory(
            tuple(parameters.items()), variant, 'balanced', 8, pixels.common.DEFAULTS['cj'], False
        )
    raise ValueError(workload.family)


def run_growth(captured, grow):
    import numpy as np

    from vir.core.base.misc import set_seed

    inputs = dict(captured['inputs'])
    inputs['paint'] = np.full_like(inputs['paint'], -1)
    inputs['rng'] = copy.deepcopy(inputs['rng'])
    inputs['rng'].bit_generator.state = copy.deepcopy(captured['rng_state'])
    set_seed(0)
    result = grow(**inputs)
    paint = result[0] if isinstance(result, tuple) else result
    np.testing.assert_array_equal(
        np.sort(paint), np.arange(len(paint)), err_msg='Paint must be a complete permutation of color-row IDs.'
    )
    return paint.copy(), copy.deepcopy(inputs['rng'].bit_generator.state)


@pytest.fixture(scope='module')
def prepared_workloads(research_runtime):
    """Prepare and validate each selected workload's reference once, independent of test order."""

    @cache
    def prepare(workload):
        captured = capture(workload)
        expected = run_growth(captured, make_grow(workload, captured, workload.reference))
        return captured, expected

    return prepare


@pytest.mark.parametrize(
    'workload,variant',
    [
        pytest.param(workload, variant, id=f'{workload.id}/{variant}')
        for workload in WORKLOADS
        for variant in workload.variants
    ],
)
def test_candidate(workload, variant, prepared_workloads):
    import numpy as np

    captured, expected = prepared_workloads(workload)
    paint, rng_state = run_growth(captured, make_grow(workload, captured, variant))
    np.testing.assert_array_equal(paint, expected[0], err_msg='Paint differs from this workload\'s reference.')
    assert rng_state == expected[1], 'Final growth RNG state differs from this workload\'s reference.'
