"""Runtime legacy comparisons through preparation, growth, and image rendering.

Small forced plans cover storage routes independently of selector thresholds. Grid
sides are reduced to keep CI memory small; selected metric/template/fallback rules
are preserved. Stored artwork and RNG baselines also detect shared regressions.
"""

import json
from collections.abc import Callable
from dataclasses import replace
from functools import cache, lru_cache
from importlib import import_module
from typing import Protocol, TypedDict, cast, final

import numpy as np
import pytest
from numpy.typing import NDArray

from tests.golden_support import Arrays, GoldenStore, array, invoke, json_bytes
from vir.core.base.jit import instance_type, jitclass
from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
)
from vir.core.structures.nearest_neighbor.adaptive_buckets import get_adaptive_bucket_class
from vir.core.structures.nearest_neighbor.capacity import HIERARCHY_CAPACITY
from vir.core.structures.nearest_neighbor.guarded_color_index import get_guarded_color_index_class
from vir.core.structures.nearest_neighbor.pixel_frontier import get_pixel_frontier_class, packed_scan_class
from vir.systems.iris import ColorVectorSpace, VectorArray
from vir.systems.rainbow_smoke import rainbow_smoke_play
from vir.systems.rainbow_smoke.rainbow_smoke import rainbow_smoke_internal_factory
from vir.systems.rainbow_smoke_runtime import bindings, selection
from vir.systems.rainbow_smoke_runtime.selection import ColorPlan, ImplementationPlan


class _Result(TypedDict):
    paint: Vector[StandardInt]
    image: NDArray[np.uint8]
    implementation: dict[str, object]


class _PublicSmoke(Protocol):
    def __call__(self, **parameters: object) -> _Result: ...


# The parameter decorator exposes dynamic keyword aliases. The result fields used
# here are the public function's documented arrays and implementation metadata.
_run = cast(_PublicSmoke, cast(object, rainbow_smoke_play.rainbow_smoke))


def _map_plan[**P](
    select: Callable[P, ImplementationPlan], transform: Callable[[ImplementationPlan], ImplementationPlan]
) -> Callable[P, ImplementationPlan]:
    def mapped(*args: P.args, **kwargs: P.kwargs) -> ImplementationPlan:
        return transform(select(*args, **kwargs))

    return mapped


@pytest.fixture
def small_plans(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep real selection, limiting only bucket allocation in these tiny tests."""

    def shrink(plan: ImplementationPlan) -> ImplementationPlan:
        return replace(plan, color=replace(plan.color, side=min(plan.color.side, 8), fallback_side=8))

    monkeypatch.setattr(rainbow_smoke_play, 'select_implementation', _map_plan(selection.select_implementation, shrink))


@pytest.fixture
def isolated_compilation(monkeypatch: pytest.MonkeyPatch) -> None:
    # Instrumented constructors need their own bindings. Keep existing production
    # caches intact so unrelated growth kernels and legacy checks stay compiled.
    # The package exports a function with the submodule's name.
    growth_dispatch = import_module('vir.systems.rainbow_smoke.rainbow_smoke')
    monkeypatch.setattr(growth_dispatch, 'color_lookup_class', cache(bindings.color_lookup_class.__wrapped__))
    monkeypatch.setattr(growth_dispatch, 'pixel_lookup_class', cache(bindings.pixel_lookup_class.__wrapped__))
    isolated_factory = lru_cache(256)(rainbow_smoke_internal_factory.__wrapped__)

    def factory(**settings: object) -> object:
        plan = settings['implementation_plan']
        assert isinstance(plan, ImplementationPlan)
        target = rainbow_smoke_internal_factory if plan.version == 0 else isolated_factory
        return invoke(target, **settings)

    monkeypatch.setattr(rainbow_smoke_play, 'rainbow_smoke_internal_factory', factory)


def assert_public_pair(
    monkeypatch: pytest.MonkeyPatch,
    parameters: dict[str, object],
    *,
    golden: GoldenStore,
    case: str,
) -> _Result:
    # Keep historical artwork on its original integer width and node priority.
    parameters = dict(z=(8, 8), x=19, q=1, g='e', sn=4, o='ok_`C~', cj=1e-9, int=np.int64, go=-1) | parameters
    prepared: list[Arrays] = []
    original_factory = cast(object, vars(rainbow_smoke_play)['rainbow_smoke_internal_factory'])

    def observed_factory(**settings: object) -> object:
        grow = invoke(original_factory, **settings)

        def observed_grow(**arguments: object) -> object:
            prepared.append(dict(colors=array(arguments['colors']).copy(), starts=array(arguments['starts']).copy()))
            return invoke(grow, **arguments)

        return observed_grow

    monkeypatch.setattr(rainbow_smoke_play, 'rainbow_smoke_internal_factory', observed_factory)
    generators: list[np.random.Generator] = []
    default_rng = np.random.default_rng

    def capture(seed: int | np.random.SeedSequence | None = None) -> np.random.Generator:
        rng = default_rng(seed)
        generators.append(rng)
        return rng

    monkeypatch.setattr(np.random, 'default_rng', capture)
    results: list[_Result] = []
    states: list[str] = []
    preparation_states: list[str] = []
    ranked = parameters['go'] != -1
    for version in (0, 1, None):
        generators.clear()
        result = _run(**(parameters | dict(la=version)))
        results.append(result)
        # Initialization creates the artwork generator first, before the four
        # independent preparation generators and any selector sampling.
        stream_count = 6 if ranked else 5
        assert len(generators) >= stream_count
        states.append(json.dumps(cast(dict[str, object], generators[0].bit_generator.state), sort_keys=True))
        preparation_states.append(
            json.dumps([g.bit_generator.state for g in generators[:stream_count]], sort_keys=True)
        )
        np.testing.assert_array_equal(np.sort(result['paint']), np.arange(result['paint'].size))
    old, current, latest = results
    np.testing.assert_array_equal(current['paint'], latest['paint'])
    np.testing.assert_array_equal(current['image'], latest['image'])
    assert preparation_states[1] == preparation_states[2]
    np.testing.assert_array_equal(current['paint'], old['paint'])
    np.testing.assert_array_equal(current['image'], old['image'])
    assert current['image'].dtype == old['image'].dtype == np.uint8
    assert current['paint'].dtype == old['paint'].dtype
    assert states[0] == states[1]
    assert preparation_states[0] == preparation_states[1]
    golden.check(
        'rainbow_smoke',
        case,
        dict(paint=current['paint'], image=current['image'], rng=json_bytes(preparation_states[0])) | prepared[0],
        parameters=parameters,
        covers=('public_pipeline', 'legacy_current_parity', 'six_rng_streams' if ranked else 'five_rng_streams', case),
        mode_reason='Float32 preparation and distance arithmetic differ between NumPy and Numba.'
        if parameters.get('float') is np.float32
        else None,
    )
    assert old['implementation']['version'] == 0 and current['implementation']['version'] == 1
    return current


# These cases execute the actual selector, including every allrgb metric family,
# all six moving representatives, both canvas lookup routes, and varied starts.
SELECTED_CASES: list[dict[str, object]] = [
    dict(a=0, q=0, cd=1, fcp=-np.inf, g='f'),
    dict(a=0, q=1, cd=2, fcp=0),
    dict(a=0, q=1, cd=np.inf, fcp=1.5),
    dict(a=0, q=0, cd=1.5),
    dict(a=1, q=0, cd=2, nra='a'),
    dict(a=1, q=1, cd=1, nra='mn'),
    dict(a=1, q=1, cd=np.inf, nra='mx', g='t', s='b_~trbl', sn=None),
    dict(a=1, q=1, cd=np.inf, nra='md'),
    dict(a=1, q=1, cd=2, nra='mr', ss=[(1, 1), (6, 6)], sn=None),
    dict(a=1, q=1, cd=2, nra='x'),
    dict(a=1, q=1, cd=1.5, nra='a'),
    *[dict(a=2, q=0, cd=metric, pd=metric, cj=0.0) for metric in (1, 2, np.inf)],
    dict(a=2, q=0, cd=2, cj=0.01),
    *[dict(a=2, q=1, cd=metric, pd=3) for metric in (1, 2, np.inf)],
    dict(a=2, q=1, cd=1.5, pd=1.5),
]


@pytest.mark.usefixtures('small_plans')
@pytest.mark.parametrize('dtype', [np.float32, np.float64])
@pytest.mark.parametrize('parameters', SELECTED_CASES)
def test_selected_public_outputs_and_rng_match_legacy(
    golden: GoldenStore,
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    dtype: StandardFloatType,
    parameters: dict[str, object],
) -> None:
    assert_public_pair(monkeypatch, parameters | {'float': dtype}, golden=golden, case=_case(request))


# Fixed palettes cannot store moving representatives. All other mutable routes
# are exercised for every growth rule, including the grid kernel without templates.
DIRECT_PLANS = [
    ColorPlan('grid', side=8, fallback_side=8, phases=0),
    ColorPlan('grid', side=8, fallback_side=8, phases=4),
    ColorPlan('adaptive', side=8),
    ColorPlan('hierarchy'),
    ColorPlan('tight'),
]


def _force_plan(monkeypatch: pytest.MonkeyPatch, color: ColorPlan) -> None:
    def override(plan: ImplementationPlan) -> ImplementationPlan:
        return replace(plan, color=color) if plan.version == 1 else plan

    monkeypatch.setattr(
        rainbow_smoke_play, 'select_implementation', _map_plan(selection.select_implementation, override)
    )


@pytest.mark.usefixtures('small_plans')
@pytest.mark.parametrize('dtype', [np.float32, np.float64])
@pytest.mark.parametrize(
    'algorithm,plan',
    [(a, p) for a in (0, 1, 2) for p in DIRECT_PLANS] + [(a, ColorPlan('fixed')) for a in (0, 2)],
)
def test_each_direct_color_route_matches_legacy(
    golden: GoldenStore,
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    dtype: StandardFloatType,
    algorithm: int,
    plan: ColorPlan,
) -> None:
    _force_plan(monkeypatch, plan)
    parameters: dict[str, object] = dict(a=algorithm, float=dtype)
    if algorithm == 1:
        parameters['nra'] = 'mx'
    result = assert_public_pair(monkeypatch, parameters, golden=golden, case=_case(request))
    assert result['implementation']['color'] == {name: getattr(plan, name) for name in plan.__dataclass_fields__}


def _check_migration(monkeypatch: pytest.MonkeyPatch, plan: ColorPlan, *, migrate: bool = True) -> None:

    def guarded(
        metric: float,
        coordinate_type: StandardFloatType,
        *,
        count_type: StandardIntType = np.int32,
        **_settings: object,
    ):
        Index = get_guarded_color_index_class(
            metric,
            coordinate_type,
            grid_side=8,
            fallback_side=8,
            fallback=plan.fallback,
            phases=plan.phases,
            compact=plan.compact,
            count_type=count_type,
            point_budget=0 if migrate else 512,
            grace_queries=0,
        )

        @final
        @jitclass([('inner', instance_type(Index))])
        class CheckedIndex:
            def __init__(self, palette: Matrix[StandardFloat], capacity: int) -> None:
                self.inner = Index(palette, capacity)

            def __len__(self) -> int:
                return len(self.inner)

            def put(self, label: Integer, point: Vector[StandardFloat], row: Integer) -> None:
                self.inner.put(label, point, row)

            def remove(self, label: Integer) -> None:
                self.inner.remove(label)

            def nearest(self, point: Vector[StandardFloat]) -> tuple[Integer, Vector[StandardFloat]]:
                answer = self.inner.nearest(point)
                # Explicit raises keep pytest's assertion-rewrite helpers out of
                # code that Numba must compile inside the production growth loop.
                if migrate:
                    if self.inner.grid is not None or self.inner.backup is None:
                        raise AssertionError('Expected a migrated index during growth.')
                    if self.inner.switched_at != 1 or self.inner.migrated <= 0:
                        raise AssertionError('Migration did not preserve the initial live membership.')
                else:
                    if self.inner.grid is None or self.inner.backup is not None:
                        raise AssertionError('Expected growth to keep using the compact grid.')
                return answer

        return CheckedIndex

    monkeypatch.setattr(bindings, 'get_guarded_color_index_class', guarded)


@pytest.mark.usefixtures('small_plans', 'isolated_compilation')
@pytest.mark.parametrize('dtype', [np.float32, np.float64])
@pytest.mark.parametrize(
    'algorithm,fallback',
    [(a, f) for a in (0, 1, 2) for f in ('adaptive', 'hierarchy', 'tight')] + [(a, 'fixed') for a in (0, 2)],
)
def test_migration_during_public_growth_matches_legacy(
    golden: GoldenStore,
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    dtype: StandardFloatType,
    algorithm: int,
    fallback: str,
) -> None:
    assert fallback in ('adaptive', 'hierarchy', 'tight', 'fixed')
    plan = ColorPlan('grid', side=8, fallback_side=8, fallback=fallback, phases=4)
    _force_plan(monkeypatch, plan)
    _check_migration(monkeypatch, plan)
    parameters: dict[str, object] = dict(a=algorithm, float=dtype)
    if algorithm == 1:
        parameters['nra'] = 'x'
    assert_public_pair(monkeypatch, parameters, golden=golden, case=_case(request))


@pytest.mark.usefixtures('small_plans', 'isolated_compilation')
@pytest.mark.parametrize('priority', ['earliest', 'latest', 'random'])
def test_priority_migration_preserves_updated_representatives(
    golden: GoldenStore, monkeypatch: pytest.MonkeyPatch, priority: str
) -> None:
    plan = ColorPlan('grid', side=8, fallback_side=8, fallback='adaptive')
    _force_plan(monkeypatch, plan)
    _check_migration(monkeypatch, plan)
    _use_repeated_palette(monkeypatch, np.float64)
    assert_public_pair(
        monkeypatch,
        dict(a=1, c='test_palette', q=0, cj=0.0, nra='x', go=priority),
        golden=golden,
        case=f'priority_migration_{priority}',
    )


def _use_repeated_palette(monkeypatch: pytest.MonkeyPatch, dtype: StandardFloatType) -> None:
    # Iris compilation is a separate subsystem. Supply its documented generator
    # boundary with repeated colors, while retaining public conversion/order/render.
    palette = np.tile(
        np.array([[0.0, 0.0, 0.0], [0.75, 0.25, 0.5], [0.25, 0.75, 0.5], [1.0, 1.0, 1.0]], dtype), (16, 1)
    )

    class Generator:
        def generate(self, length: int, *, rng_key: int) -> VectorArray:
            assert length == len(palette) and rng_key == 19
            return VectorArray(palette.copy(), ColorVectorSpace.SRGB)

    def compile_generator(_source: str, **_settings: object) -> Generator:
        return Generator()

    monkeypatch.setattr(rainbow_smoke_play, 'compile_generator', compile_generator)


@pytest.mark.usefixtures('small_plans', 'isolated_compilation')
@pytest.mark.parametrize('dtype', [np.float32, np.float64])
@pytest.mark.parametrize('migrate', [False, True])
def test_arbitrary_palette_compaction_and_migration_match_legacy(
    golden: GoldenStore,
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    dtype: StandardFloatType,
    migrate: bool,
) -> None:
    _use_repeated_palette(monkeypatch, dtype)
    plan = ColorPlan('grid', side=8, fallback_side=8, fallback='fixed', phases=4, compact=True)
    _force_plan(monkeypatch, plan)
    _check_migration(monkeypatch, plan, migrate=migrate)
    assert_public_pair(
        monkeypatch, dict(a=2, c='test_palette', cj=0.0, float=dtype), golden=golden, case=_case(request)
    )


@pytest.mark.usefixtures('small_plans')
@pytest.mark.parametrize('dtype', [np.float32, np.float64])
@pytest.mark.parametrize('algorithm', [0, 1, 2])
@pytest.mark.parametrize('order', [None, '~', 'test_permuter'])
def test_arbitrary_palette_public_selection_and_ordering_match_legacy(
    golden: GoldenStore,
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    dtype: StandardFloatType,
    algorithm: int,
    order: str | None,
) -> None:
    _use_repeated_palette(monkeypatch, dtype)

    class Permuter:
        def get_permutation(self, input_array: VectorArray, *, rng_key: int) -> Vector[StandardInt]:
            assert rng_key == 19 and len(input_array.values) == 64
            return np.arange(63, -1, -1, dtype=np.int64)

    def compile_permuter(_source: str, **_settings: object) -> Permuter:
        return Permuter()

    monkeypatch.setattr(rainbow_smoke_play, 'compile_permuter', compile_permuter)
    assert_public_pair(
        monkeypatch,
        dict(a=algorithm, c='test_palette', q=0, o=order, cj=0.0, float=dtype),
        golden=golden,
        case=_case(request),
    )


@pytest.mark.parametrize('version', [None, 1])
def test_public_capacity_error_precedes_canvas_allocation(monkeypatch: pytest.MonkeyPatch, version: int | None) -> None:
    def no_canvas(*_args: object, **_kwargs: object) -> None:
        pytest.fail('Unsupported capacity reached canvas allocation.')

    monkeypatch.setattr(rainbow_smoke_play, 'create_connected_2d_grid', no_canvas)
    with pytest.raises(ValueError, match='int32 node capacity'):
        _run(z=(1, HIERARCHY_CAPACITY + 1), a=0, q=0, x=0, sn=1, la=version)


def test_public_paint_dtype_capacity_error_precedes_allocation() -> None:
    with pytest.raises(ValueError, match='pixel count must fit int_type'):
        _run(z=(65536, 65536), a=0, q=0, x=0, sn=1, la=0, int=np.int32)


def _case(request: pytest.FixtureRequest) -> str:
    return ''.join(
        c if c.isalnum() or c in '_-' else '_'
        for c in cast(pytest.Item, cast(object, request.node)).name.removeprefix('test_')
    )


@pytest.mark.usefixtures('small_plans', 'isolated_compilation')
@pytest.mark.parametrize('algorithm', [0, 1, 2])
def test_promoted_buckets_preserve_golden(
    algorithm: int,
    monkeypatch: pytest.MonkeyPatch,
    golden: GoldenStore,
    request: pytest.FixtureRequest,
) -> None:
    _use_repeated_palette(monkeypatch, np.float64)
    _force_plan(monkeypatch, ColorPlan('adaptive', side=8))

    def promoted(
        metric: float, side: int, coordinate_type: StandardFloatType, *, count_type: StandardIntType = np.int32
    ):
        Index = get_adaptive_bucket_class(metric, side, coordinate_type, promotion_threshold=1, count_type=count_type)

        @final
        @jitclass([('inner', instance_type(Index))])
        class CheckedIndex:
            def __init__(self, palette: Matrix[StandardFloat], capacity: int) -> None:
                self.inner = Index(palette, capacity)

            def __len__(self) -> int:
                return len(self.inner)

            def put(self, label: Integer, point: Vector[StandardFloat], row: Integer) -> None:
                self.inner.put(label, point, row)

            def remove(self, label: Integer) -> None:
                self.inner.remove(label)

            def nearest(self, point: Vector[StandardFloat]) -> tuple[Integer, Vector[StandardFloat]]:
                promoted = False
                for cell in range(len(self.inner.roots)):
                    if at1(self.inner.roots, cell) != -2:
                        promoted = True
                        break
                if not promoted:
                    raise AssertionError('No adaptive leaf was promoted before the query.')
                return self.inner.nearest(point)

        return CheckedIndex

    monkeypatch.setattr(bindings, 'get_adaptive_bucket_class', promoted)
    assert_public_pair(
        monkeypatch, dict(a=algorithm, c='test_palette', q=0, cj=0.0, sn=24), golden=golden, case=_case(request)
    )


@pytest.mark.usefixtures('small_plans', 'isolated_compilation')
@pytest.mark.parametrize('metric', [1.0, 2.0, 3.0, np.inf])
@pytest.mark.parametrize('packed', [False, True])
def test_pixel_search_routes_preserve_golden(
    metric: float,
    packed: bool,
    monkeypatch: pytest.MonkeyPatch,
    golden: GoldenStore,
    request: pytest.FixtureRequest,
) -> None:
    constructed: list[float] = []

    def pixel_index(metric: float, *, count_type: StandardIntType = np.int32):
        constructed.append(metric)
        # Exercise the production packed kernel directly and occupancy search
        # with its packed fallback disabled, so both implementations must work.
        return (
            packed_scan_class(metric, count_type=count_type)
            if packed
            else get_pixel_frontier_class(metric, scan_factor=0, count_type=count_type)
        )

    monkeypatch.setattr(bindings, 'get_pixel_frontier_class', pixel_index)
    assert_public_pair(monkeypatch, dict(a=2, q=0, pd=metric, z=(16, 32), sn=24), golden=golden, case=_case(request))
    assert constructed == [metric]
