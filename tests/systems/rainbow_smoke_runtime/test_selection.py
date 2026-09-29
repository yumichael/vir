"""Parameter eligibility and coordinate-based selection, without order parsing."""

from dataclasses import replace

import numpy as np
import pytest

from vir.core.base.numeric_types import Matrix, StandardFloat, StandardFloatType
from vir.core.structures.nearest_neighbor.capacity import HIERARCHY_CAPACITY, INT32_CAPACITY
from vir.systems.rainbow_smoke_runtime.features import exact_grid_work, palette_features
from vir.systems.rainbow_smoke_runtime.selection import (
    ALGORITHM_NAMES,
    ImplementationPlan,
    resolve_algorithm_version,
    select_implementation,
)


def _select(
    algorithm: int,
    space: str,
    metric: float,
    colors: Matrix[StandardFloat],
    representative: str = 'arithmetic_mean',
    jitter: float = 0.0,
    allrgb: bool = True,
    pixel_metric: float = 2,
    square_grid: bool = True,
) -> ImplementationPlan:
    return select_implementation(
        algorithm_name=ALGORITHM_NAMES[algorithm],
        requested_version=None,
        colors=colors,
        colorspace=space,
        allrgb=allrgb,
        color_jitter=jitter,
        color_metric=metric,
        representative=representative,
        pixel_metric=pixel_metric,
        canvas_shape=(4096, 4096),
        starts_count=24,
        square_grid=square_grid,
    )


@pytest.mark.parametrize('dtype', [np.float32, np.float64])
@pytest.mark.parametrize('metric', [1.0, 2.0, np.inf])
@pytest.mark.parametrize('space', ['rgb', 'oklab'])
def test_allrgb_parameter_matrix(dtype: StandardFloatType, metric: float, space: str) -> None:
    # Selection needs the palette size/dtype; constructors separately validate actual lattice coordinates.
    colors = np.broadcast_to(np.zeros((1, 3), dtype), (4096**2, 3))
    for algorithm in (0, 1, 2):
        plan = _select(algorithm, space, metric, colors)
        assert plan.version == 1
        if algorithm < 2:
            assert plan.color.kind == 'grid' and plan.color.side == (64 if space == 'rgb' else 128)
            assert plan.color.phases == 4 and plan.color.image_offset_budget == 128
            assert not plan.color.local_offset_guard and plan.color.fallback == 'adaptive'
            assert plan.pixel is None
        elif space == 'rgb':
            assert plan.color.kind == 'lattice' and plan.color.lattice_side == 256
        else:
            assert plan.color.kind == 'grid' and plan.color.side == 512
            assert plan.color.fallback == ('adaptive' if metric == 2 else 'fixed')


@pytest.mark.parametrize(
    'representative',
    ['arithmetic_mean', 'coordinate_median', 'coordinate_minimum', 'coordinate_maximum', 'midrange', 'random_member'],
)
def test_oklab_linf_moving_representative_backup(representative: str) -> None:
    colors = np.zeros((64, 3))
    plan = _select(1, 'oklab', np.inf, colors, representative)
    expected = 'adaptive' if representative in ('arithmetic_mean', 'midrange') else 'tight'
    assert plan.color.fallback == expected
    assert _select(1, 'oklab', 1, colors, representative).color.fallback == 'adaptive'


def test_precision_sensitive_lattice_eligibility_and_large_jitter() -> None:
    colors64 = np.broadcast_to(np.zeros((1, 3)), (4096**2, 3))
    colors32 = np.broadcast_to(np.zeros((1, 3), np.float32), (4096**2, 3))
    assert _select(2, 'rgb', 2, colors64, jitter=1.2e-6).color.kind == 'lattice'
    assert _select(2, 'rgb', 2, colors32, jitter=1.2e-6).color.side == 256
    assert _select(2, 'rgb', 2, colors64, jitter=1.0).color.side == 256
    for algorithm in (0, 1):
        a = _select(algorithm, 'rgb', 2, colors32)
        b = _select(algorithm, 'rgb', 2, colors32, jitter=1.0)
        assert a == b


def test_general_metric_and_canvas_fallbacks() -> None:
    colors = np.random.default_rng(61).random((64, 3))
    assert _select(0, 'rgb', 3, colors).color.kind == 'tight'
    assert _select(2, 'rgb', 3, colors).color.kind == 'fixed'
    assert _select(2, 'rgb', 2, colors, pixel_metric=3).pixel == 'occupancy'
    assert _select(2, 'rgb', 2, colors, pixel_metric=1.5).pixel == 'tight'
    assert _select(2, 'rgb', 2, colors, square_grid=False).pixel == 'tight'


@pytest.mark.parametrize('algorithm', [0, 1, 2])
@pytest.mark.parametrize('size', [HIERARCHY_CAPACITY, HIERARCHY_CAPACITY + 1, INT32_CAPACITY + 1])
def test_node_capacity_error_without_large_allocation(algorithm: int, size: int) -> None:
    colors = np.broadcast_to(np.zeros((1, 3)), (size, 3))
    if size == HIERARCHY_CAPACITY:
        assert _select(algorithm, 'oklab', 2, colors).color.kind == 'grid'
    else:
        with pytest.raises(ValueError, match='int32 node capacity'):
            _ = _select(algorithm, 'oklab', 2, colors)


def test_features_are_finite_for_constant_and_narrow_palettes() -> None:
    for scale in (0.0, 1e-160, 1e-12, 1.0):
        colors = np.random.default_rng(41).random((64, 3)) * scale
        features = palette_features(colors, 256)
        assert features.size == 64 and np.isfinite(features.extent)
        for algorithm in (0, 1, 2):
            plan = _select(algorithm, 'rgb', 2, colors, allrgb=False)
            assert plan.color.kind in ('fixed', 'hierarchy', 'tight', 'grid', 'adaptive')
    singleton = palette_features(np.zeros((1, 3)), 256)
    assert singleton.extent == 0


def test_exact_population_screen_excludes_seed_pairs() -> None:
    colors = np.repeat(np.array([(0.0, 0.0, 0.0), (1.0, 1.0, 1.0)]), [5, 3], axis=0)
    assert exact_grid_work(colors, 256, 3) == (10 + 3 - 3) / 8
    features = palette_features(colors, 256)
    assert features.duplicate_fraction == 0.75
    assert features.largest_exact_mass == 5 / 8
    assert replace(features, exact_grid_work=1.25).exact_grid_work == 1.25


def test_selection_does_not_consume_global_rng() -> None:
    colors = np.random.default_rng(573).random((128, 3))
    np.random.seed(938)
    expected = np.random.random()
    np.random.seed(938)
    _ = _select(2, 'rgb', 2, colors, allrgb=False)
    assert np.random.random() == expected


@pytest.mark.parametrize('algorithm', ALGORITHM_NAMES)
def test_versions_are_integers_local_to_each_algorithm(algorithm: str) -> None:
    assert resolve_algorithm_version(algorithm, None) == 1
    assert resolve_algorithm_version(algorithm, 0) == 0
    assert resolve_algorithm_version(algorithm, 1) == 1
    for invalid in (-1, 2, True):
        with pytest.raises(ValueError, match='legacy_algorithm'):
            _ = resolve_algorithm_version(algorithm, invalid)
