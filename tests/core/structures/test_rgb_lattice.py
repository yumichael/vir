"""Guarded RGB lattice queries, exact jittered distances, and sparse-search fallbacks."""

from collections.abc import Sequence
from typing import cast

import numpy as np
import pytest
from numba import njit

from tests.typing_support import runtime_checked
from vir.core.base.numeric_types import Array, Integer, Matrix, StandardFloat, StandardInt, StandardIntType, Vector, at1
from vir.core.structures.nearest_neighbor import get_rgb_lattice_jitclass, supports_rgb_lattice
from vir.core.structures.nearest_neighbor.color_index import RgbLatticeState


@pytest.fixture(params=[1.0, 2.0, np.inf], ids=['l1', 'l2', 'linf'])
def metric(request: pytest.FixtureRequest):
    return cast(float, request.param)


@pytest.fixture(params=[np.int32, np.int64])
def int_type(request: pytest.FixtureRequest):
    return cast(StandardIntType, request.param)


def _palette(side: int) -> Matrix[StandardFloat]:
    cells = np.indices((side, side, side)).reshape(3, -1).T
    return np.ascontiguousarray(cells * (256 // side) / 255.0)


def _make_lattice(
    points: Matrix[StandardFloat],
    side: int,
    jitter: float,
    metric: float,
    int_type: StandardIntType = np.int32,
    label_type: StandardIntType | None = None,
):
    if label_type is None:
        label_type = int_type
    lattice = get_rgb_lattice_jitclass(int_type, np.float64, label_type, distance_metric=metric)
    result = lattice(points, side, jitter)
    assert result.cell_ids.dtype == np.dtype(int_type)
    assert result.assigned.dtype == np.dtype(int_type)
    return result


def _assert_nearest(
    lattice: RgbLatticeState,
    points: Matrix[StandardFloat],
    active_rows: Sequence[Integer] | Vector[StandardInt],
    labels: Vector[StandardInt],
    query_row: int,
    metric: float,
):
    rows = np.asarray(active_rows, dtype=np.int64)
    differences = np.abs(points[rows, :] - points[query_row, :])
    if metric == 1.0:
        distances = differences.sum(axis=1)
    elif metric == 2.0:
        distances = (differences * differences).sum(axis=1)
    else:
        distances = differences.max(axis=1)
    tied: Vector[np.int64] = rows[distances == distances.min()]
    best_label = np.min(labels[tied])
    expected_row = np.min(tied[labels[tied] == best_label])
    label, point = lattice.nearest(query_row)
    assert label == best_label
    np.testing.assert_array_equal(point, points[expected_row, :])


@pytest.mark.parametrize('side', [2, 4, 8, 16, 32, 64, 128, 256])
def test_eligibility_respects_spacing_and_metric(side: int, metric: float):
    spacing = (256 // side) / 255.0
    if metric == 1.0:
        accepted, rejected = spacing / 7, spacing / 6
    elif metric == 2.0:
        accepted, rejected = spacing**2 / 24, spacing**2 / 12
    else:
        accepted, rejected = spacing / 3, spacing / 2
    for jitter in (0.0, 1e-9, accepted):
        assert supports_rgb_lattice(
            palette_side=side, coordinate_type=np.float64, distance_metric=metric, jitter=jitter
        )
    assert not supports_rgb_lattice(
        palette_side=side, coordinate_type=np.float64, distance_metric=metric, jitter=rejected
    )


@pytest.mark.parametrize(
    'override',
    [{'palette_side': value} for value in (0, 1, 3, 257, 512, -8, 2.0, 2**80)]
    + [{'coordinate_type': value} for value in (np.float16, np.int64)]
    + [{'distance_metric': value} for value in (0.0, 1.5, 3.0, -np.inf, np.nan)]
    + [{'jitter': value} for value in (-1e-9, 1.0, np.nan, np.inf)],
)
def test_unsupported_configurations_are_ineligible(override: dict[str, object]):
    parameters: dict[str, object] = dict(palette_side=256, coordinate_type=np.float64, distance_metric=2.0, jitter=1e-9)
    parameters.update(override)
    assert not supports_rgb_lattice(**parameters)


@pytest.mark.parametrize('jitter', [0.0, 1e-9, 0.001])
def test_arbitrary_activation_order_matches_exhaustive_search(metric: float, int_type: StandardIntType, jitter: float):
    rng = np.random.default_rng(802)
    points = _palette(4)[rng.permutation(64)]
    points += rng.random(points.shape) * jitter
    lattice = _make_lattice(points, 4, jitter, metric, int_type)
    active: list[Integer] = []
    labels: Vector[StandardInt] = rng.integers(-100, 100, len(points), dtype=int_type)
    activation_order: Vector[np.int64] = rng.permutation(len(points))
    for i, row in enumerate(activation_order):
        lattice.activate(row, at1(labels, row))
        active.append(row)
        assert len(lattice) == len(active)
        if i % 8 == 0 or i == len(points) - 1:
            for query_row in (0, 31, 63):
                _assert_nearest(lattice, points, active, labels, query_row, metric)
    np.testing.assert_array_equal(lattice.active_rows[: len(lattice)], active)
    assert lattice.assigned.dtype == np.dtype(int_type)
    assert lattice.cell_ids.dtype == np.dtype(int_type)
    points[:] = -99
    assert np.all(lattice.points >= 0)


def test_jitter_selects_a_later_color_on_the_first_occupied_shell(metric: float):
    points = np.array([[0, 0, 0], [128, 0, 0], [64, 0, 0]], dtype=np.float64) / 255.0
    jitter = 1e-4
    points[2, 0] += 0.75 * jitter
    lattice = _make_lattice(points, 4, jitter, metric)
    lattice.activate(0, -100)
    lattice.activate(1, 100)
    label, point = lattice.nearest(2)
    assert label == 100
    np.testing.assert_array_equal(point, points[1, :])


@pytest.mark.parametrize('labels', [[7, -9, 0], [7, 7, 0]])
def test_shell_ties_use_label_then_input_row(metric: float, labels: list[int]):
    points = np.array([[128, 0, 0], [0, 0, 0], [64, 0, 0]], dtype=np.float64) / 255.0
    label_array = np.array(labels, dtype=np.int64)
    lattice = _make_lattice(points, 4, 0.0, metric)
    for row in (1, 0):
        lattice.activate(row, at1(label_array, row))
    _assert_nearest(lattice, points, [1, 0], label_array, 2, metric)
    # The exact query color is invisible until activated.
    lattice.activate(2, 1000)
    assert lattice.nearest(2)[0] == 1000


@pytest.mark.parametrize('reflect', [False, True])
def test_palette_boundaries_do_not_wrap_to_other_cells(metric: float, reflect: bool):
    cells = np.array([[0, 0, 0], [0, 0, 2], [255, 255, 255]])
    if reflect:
        cells = 255 - cells
    points = cells / 255.0
    lattice = _make_lattice(points, 256, 0.0, metric)
    for row in (1, 2):
        lattice.activate(row, row)
    assert lattice.nearest(0)[0] == 1


def test_empty_local_ball_scans_only_active_rows_and_preserves_ties(metric: float):
    points = np.array([[0, 0, 0], [248, 0, 0], [124, 0, 0]], dtype=np.float64) / 255.0
    lattice = _make_lattice(points, 64, 0.0, metric)
    # Both candidates are 31 lattice steps away; the exact query point is inactive.
    lattice.activate(1, 5)
    lattice.activate(0, 5)
    label, point = lattice.nearest(2)
    assert label == 5
    np.testing.assert_array_equal(point, points[0, :])


@pytest.mark.parametrize('metric,jitter', [(1.0, 0.0005), (2.0, 1e-6), (np.inf, 0.0015)])
def test_full_8bit_grid_with_larger_supported_jitter(metric: float, jitter: float):
    rng = np.random.default_rng(912)
    cells = np.array([[0, 0, 0], [1, 1, 1], [2, 1, 1], [255, 254, 255], [254, 254, 255], [128, 128, 128]])
    points = cells / 255.0 + rng.random(cells.shape) * jitter
    labels = np.array([50, 20, -7, -1, 10, -100], dtype=np.int64)
    lattice = _make_lattice(points, 256, jitter, metric)
    active = [0, 2, 3]
    for row in active:
        lattice.activate(row, at1(labels, row))
    for query_row in (1, 4, 5):
        _assert_nearest(lattice, points, active, labels, query_row, metric)


def test_membership_and_query_errors_preserve_state(int_type: StandardIntType):
    points = _palette(2)
    lattice = _make_lattice(points, 2, 0.0, 2.0, int_type)
    with pytest.raises(ValueError, match='no active'):
        lattice.nearest(0)
    for row in (-1, len(points)):
        with pytest.raises(IndexError, match='Point index'):
            lattice.activate(row, 1)
        with pytest.raises(IndexError, match='Point index'):
            lattice.nearest(row)
    lattice.activate(2, 30)
    assigned = lattice.assigned.copy()
    with pytest.raises(ValueError, match='already active'):
        lattice.activate(2, 10)
    assert len(lattice) == 1
    assert lattice.nearest(2)[0] == 30
    np.testing.assert_array_equal(lattice.assigned, assigned)


@pytest.mark.parametrize('label_type', [np.int32, np.int64])
def test_label_dtype_is_independent_of_point_index_dtype(label_type: StandardIntType):
    count_type = np.int64 if label_type == np.int32 else np.int32
    points = _palette(2)
    lattice = _make_lattice(points, 2, 0.0, 2.0, count_type, label_type)
    for row, label in enumerate((np.iinfo(label_type).min, np.iinfo(label_type).max)):
        lattice.activate(row, label)
        assert lattice.nearest(row)[0] == label


def test_out_of_range_labels_do_not_activate_points():
    lattice = _make_lattice(_palette(2), 2, 0.0, 2.0)
    for label in (np.iinfo(np.int32).min - 1, np.iinfo(np.int32).max + 1):
        with pytest.raises(IndexError, match='Label'):
            lattice.activate(0, label)
        assert len(lattice) == 0


@pytest.mark.parametrize(
    'points',
    [
        np.zeros(3),
        np.zeros((2, 2)),
        np.zeros((1, 3), dtype=np.float32),
        np.zeros((9, 3)),
        np.zeros((2, 3)),
        np.array([[np.nan, 0, 0]]),
        np.array([[np.inf, 0, 0]]),
        np.array([[1e308, 0, 0]]),
        np.array([[-1e308, 0, 0]]),
        np.array([[0.1, 0, 0]]),
        np.array([[-1e-5, 0, 0]]),
        np.array([[1.0, 0, 0]]),
    ],
)
def test_invalid_point_arrays_are_rejected(points: Array[np.float64]):
    with pytest.raises((TypeError, ValueError)):
        runtime_checked(_make_lattice)(points, 2, 1e-9, 2.0)


@pytest.mark.parametrize('side,jitter', [(1, 0.0), (3, 0.0), (512, 0.0), (256, -1e-9), (256, 1e-5)])
def test_constructor_rejects_unsupported_lattice_parameters(side: int, jitter: float):
    with pytest.raises(ValueError, match='side or jitter'):
        _make_lattice(np.zeros((1, 3)), side, jitter, 2.0)


def test_empty_palette_has_no_members():
    lattice = _make_lattice(np.empty((0, 3)), 2, 0.0, 2.0)
    assert len(lattice) == 0
    with pytest.raises(IndexError):
        lattice.nearest(0)


@pytest.mark.parametrize(
    'parameters',
    [
        (np.int16, np.float64, np.int32, 2.0),
        (np.int32, np.float16, np.int32, 2.0),
        (np.int32, np.float64, np.uint64, 2.0),
        (np.int32, np.float64, np.int32, 1.5),
    ],
)
def test_factory_rejects_unsupported_types_and_metrics(
    parameters: tuple[type[np.generic], type[np.generic], type[np.generic], float],
):
    count_type, coordinate_type, label_type, metric = parameters
    with pytest.raises((TypeError, ValueError)):
        get_rgb_lattice_jitclass(count_type, coordinate_type, label_type, distance_metric=metric)


@njit
def _activate_even_rows(lattice: RgbLatticeState):
    for row in range(0, len(lattice.points), 2):
        lattice.activate(row, len(lattice.points) - row)


@pytest.mark.large
def test_large_ordered_palette(metric: float):
    side = 64
    points = _palette(side)
    lattice = _make_lattice(points, side, 0.0, metric)
    _activate_even_rows(lattice)
    assert len(lattice) == len(points) // 2
    active_rows = np.arange(0, len(points), 2)
    labels = len(points) - np.arange(len(points))
    for row in (1, len(points) // 2 + 7, len(points) - 1):
        _assert_nearest(lattice, points, active_rows, labels, row, metric)


@pytest.mark.parametrize('distance_metric', [1.0, 2.0, np.inf])
def test_expanding_cube_finds_nearest_beyond_initial_ball(distance_metric: float):
    # More live rows than the next cube's volume / 8 force expansion rather than scanning.
    cells = np.indices((47, 64, 64)).reshape(3, -1).T[:5000]
    cells[:, 0] += 17
    points = np.concatenate((np.zeros((1, 3)), cells.astype(np.float64))) * (4 / 255)
    lattice = get_rgb_lattice_jitclass(np.int32, np.float64, np.int32, distance_metric=distance_metric)(points, 64, 0.0)
    for row in range(1, len(points)):
        lattice.activate(row, row)
    label, point = lattice.nearest(0)
    assert label == 1
    np.testing.assert_array_equal(point, points[1, :])


def test_float32_storage_and_precision_specific_eligibility():
    assert supports_rgb_lattice(palette_side=256, coordinate_type=np.float32, distance_metric=2, jitter=1e-9)
    assert not supports_rgb_lattice(palette_side=256, coordinate_type=np.float32, distance_metric=2, jitter=1.2e-6)
    assert supports_rgb_lattice(palette_side=256, coordinate_type=np.float64, distance_metric=2, jitter=1.2e-6)
    points = np.array([(0, 0, 0), (1, 0, 0), (0, 1, 0)], np.float32) / np.float32(255)
    lattice = get_rgb_lattice_jitclass(np.int32, np.float32, np.int32, distance_metric=2)(points, 256, 1e-9)
    lattice.activate(1, 8)
    lattice.activate(2, 3)
    assert lattice.points.dtype == np.float32
    assert lattice.nearest(0)[0] == 3
