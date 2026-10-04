"""Fixed balanced geometry, changing membership, and exact queries over active points."""

from collections.abc import Callable
from typing import cast

import numpy as np
import pytest
from numba import njit
from numpy.typing import NDArray

from tests.typing_support import runtime_checked
from vir.core.base.misc import set_seed
from vir.core.base.numeric_types import (
    Array,
    Floating,
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
    at2,
)
from vir.core.structures.nearest_neighbor import get_kd_tree_with_active_points_jitclass
from vir.core.structures.nearest_neighbor.color_index import FixedTreeState


@pytest.fixture(params=[np.int32, np.int64])
def int_type(request: pytest.FixtureRequest):
    return cast(StandardIntType, request.param)


@pytest.fixture(params=[np.float32, np.float64])
def float_type(request: pytest.FixtureRequest):
    return cast(StandardFloatType, request.param)


@njit
def _brute_force(
    points: Matrix[StandardFloat],
    active: Vector[np.bool_],
    labels: Vector[StandardInt],
    reference: Vector[StandardFloat],
    metric: float,
    p: float,
):
    best = -1
    best_measure = np.inf
    for row in range(len(points)):
        if not at1(active, row):
            continue
        measure = 0.0
        for d in range(points.shape[1]):
            gap = abs(at2(points, row, d) - at1(reference, d))
            if metric == 0:
                measure = max(measure, gap)
            elif metric == 1:
                measure += gap
            elif metric == 2:
                measure += gap * gap
            else:
                measure += gap**p
        if (
            best == -1
            or measure < best_measure
            or (
                measure == best_measure
                and (at1(labels, row) < at1(labels, best) or (at1(labels, row) == at1(labels, best) and row < best))
            )
        ):
            best = row
            best_measure = measure
    return best


def _assert_queries(
    index: FixedTreeState, active: Vector[np.bool_], labels: Vector[StandardInt], reference: Vector[StandardFloat]
):
    for method, metric, p in (
        ('nearest_linf', 0, 0.0),
        ('nearest_l1', 1, 0.0),
        ('nearest', 2, 0.0),
        ('nearest_lp', 3, 1.0),
        ('nearest_lp', 3, 1.5),
        ('nearest_lp', 3, 2.0),
        ('nearest_lp', 3, 3.0),
    ):
        query = cast(Callable[..., tuple[Integer, Vector[StandardFloat]]], getattr(index, method))
        args = (reference, p) if metric == 3 else (reference,)
        if not active.any():
            with pytest.raises(ValueError, match='empty'):
                query(*args)
        else:
            points: Matrix[StandardFloat] = index.points
            row = _brute_force(points, active, labels, reference, metric, p)
            label, point = query(*args)
            assert label == at1(labels, row), (method, p, reference)
            np.testing.assert_array_equal(point, points[row, :])


def _assert_tree(index: FixedTreeState, active: Vector[np.bool_], labels: Vector[StandardInt]):
    seen: set[int] = set()

    def visit(node: int, parent: int) -> list[int]:
        assert node not in seen
        seen.add(node)
        assert at1(index.tree_parents, node) == parent
        children: list[list[int]] = [[], []]
        rows = [node]
        for side in (0, 1):
            child = int(at2(index.tree_children, node, side))
            if child != -1:
                children[side] = visit(child, node)
                rows.extend(children[side])
        assert abs(len(children[0]) - len(children[1])) <= 1
        # A balanced split must separate its two partitions on some coordinate.
        assert any(
            all(at2(index.points, row, d) <= at2(index.points, node, d) for row in children[0])
            and all(at2(index.points, row, d) >= at2(index.points, node, d) for row in children[1])
            for d in range(index.dim)
        )
        live_rows = [row for row in rows if at1(active, row)]
        expected_minimum = min(live_rows, key=lambda row: (at1(labels, row), row)) if live_rows else -1
        assert at1(index.tree_minimum_rows, node) == expected_minimum
        bounds = index.tree_bounds[node, :]
        if live_rows:
            np.testing.assert_array_equal(
                bounds[:, 0], cast(Vector[StandardFloat], index.points[live_rows].min(axis=0))
            )
            np.testing.assert_array_equal(
                bounds[:, 1], cast(Vector[StandardFloat], index.points[live_rows].max(axis=0))
            )
        else:
            assert np.all(cast(NDArray[np.bool_], bounds[:, 0] == np.inf))
            assert np.all(cast(NDArray[np.bool_], bounds[:, 1] == -np.inf))
        return rows

    if len(index.points):
        visit(int(index.root), -1)
    else:
        assert index.root == -1
    assert len(seen) == len(index.points)
    assert len(index) == np.count_nonzero(active)
    np.testing.assert_array_equal(index.active, active)
    np.testing.assert_array_equal(index.tree_labels[active], labels[active])
    assert len(index.query_stack) == max(1, len(index.points).bit_length())


@pytest.mark.parametrize('order', ['ascending', 'descending', 'duplicates', 'clusters'])
def test_build_balances_ordered_and_repeated_points(
    int_type: StandardIntType, float_type: StandardFloatType, order: str
):
    rng = np.random.default_rng(18)
    points = rng.normal(size=(127, 3)).astype(float_type)
    if order == 'duplicates':
        points[:] = 0
    elif order == 'clusters':
        points[:] = np.arange(len(points))[:, None] % 4
    else:
        points = points[np.argsort(points[:, 0])]
        if order == 'descending':
            points = points[::-1]
    tree = get_kd_tree_with_active_points_jitclass(int_type, float_type, int_type)
    index = tree(points)
    np.testing.assert_array_equal(index.points, points)
    _assert_tree(index, np.zeros(len(points), dtype=np.bool_), np.zeros(len(points), dtype=int_type))
    points[:] = 123
    assert not np.any(np.equal(index.points, 123))  # Caller mutations must not change the stored geometry.


def test_build_topology_is_independent_of_random_seed(int_type: StandardIntType, float_type: StandardFloatType):
    points = np.random.default_rng(18).integers(0, 4, size=(63, 3)).astype(float_type)
    tree = get_kd_tree_with_active_points_jitclass(int_type, float_type, int_type)
    set_seed(27)
    first = tree(points)
    set_seed(99)
    second = tree(points)
    assert first.root == second.root
    np.testing.assert_array_equal(first.tree_children, second.tree_children)
    np.testing.assert_array_equal(first.tree_parents, second.tree_parents)


@pytest.mark.parametrize('size', [0, 1, 8])
def test_activate_deactivate_and_reactivate(int_type: StandardIntType, float_type: StandardFloatType, size: int):
    points = np.repeat(np.arange(size, dtype=float_type), 3).reshape(size, 3)
    index = get_kd_tree_with_active_points_jitclass(int_type, float_type, int_type)(points)
    topology = index.tree_children.copy()
    parents = index.tree_parents.copy()
    active = np.zeros(size, dtype=np.bool_)
    labels = np.arange(size, dtype=int_type)[::-1].copy() * 17 + 7
    reference = np.zeros(3, dtype=float_type)
    _assert_tree(index, active, labels)
    _assert_queries(index, active, labels, reference)
    for row in range(size):
        index.activate(row, at1(labels, row))
        active[row] = True
        _assert_tree(index, active, labels)
        _assert_queries(index, active, labels, reference)
    for row in range(size):
        index.deactivate(row)
        active[row] = False
        _assert_tree(index, active, labels)
        _assert_queries(index, active, labels, reference)
    for row in reversed(range(size)):
        labels[row] += 300
        index.activate(row, at1(labels, row))
        active[row] = True
        _assert_tree(index, active, labels)
        _assert_queries(index, active, labels, reference)
    np.testing.assert_array_equal(index.tree_children, topology)
    np.testing.assert_array_equal(index.tree_parents, parents)


def test_ties_use_active_labels_and_then_input_rows(int_type: StandardIntType, float_type: StandardFloatType):
    points = np.array([[0, 8], [-1, 0], [1, 0], [-1, 0], [0, 0]], dtype=float_type)
    index = get_kd_tree_with_active_points_jitclass(int_type, float_type, int_type)(points)
    active = np.zeros(len(points), dtype=np.bool_)
    labels = np.array([100, 80, 7, 3, 0], dtype=int_type)
    reference = np.zeros(2, dtype=float_type)
    # Row 4 would be the nearest point, but it must stay invisible while inactive.
    for row in (0, 1, 2, 3):
        index.activate(row, at1(labels, row))
        active[row] = True
    _assert_queries(index, active, labels, reference)
    assert index.nearest(reference)[0] == 3
    index.deactivate(3)
    active[3] = False
    _assert_queries(index, active, labels, reference)
    assert index.nearest(reference)[0] == 7
    labels[3] = 7
    index.activate(3, at1(labels, 3))
    active[3] = True
    _assert_queries(index, active, labels, reference)
    np.testing.assert_array_equal(index.nearest(reference)[1], points[2, :])
    _assert_tree(index, active, labels)


@pytest.mark.parametrize('p', [1, 2, 3, np.float32(1.5), np.float32(2.0)])
def test_float32_lp_bounds_preserve_ties_for_integer_and_float32_exponents(p: Floating):
    points = np.tile(np.array([0.1, 0.2, 0.3], dtype=np.float32), (3, 1))
    index = get_kd_tree_with_active_points_jitclass(np.int32, np.float32, np.int32)(points)
    labels = np.array([3, 20, 7], dtype=np.int32)
    for row in range(3):
        index.activate(row, at1(labels, row))
    label, point = index.nearest_lp(np.zeros(3, dtype=np.float32), p)
    assert label == 3
    np.testing.assert_array_equal(point, points[0, :])


@pytest.mark.parametrize('dim', [1, 3, 5])
def test_random_membership_changes_match_exhaustive_search(
    int_type: StandardIntType, float_type: StandardFloatType, dim: int
):
    rng = np.random.default_rng(97)
    points = rng.normal(size=(40, dim)).astype(float_type)
    points[20:30] = points[:10]
    index = get_kd_tree_with_active_points_jitclass(int_type, float_type, int_type)(points)
    active = np.zeros(len(points), dtype=np.bool_)
    labels = np.zeros(len(points), dtype=int_type)
    for step in range(200):
        row = int(rng.integers(len(points)))
        if at1(active, row):
            index.deactivate(row)
            active[row] = False
        else:
            labels[row] = rng.integers(-100, 101)
            index.activate(row, at1(labels, row))
            active[row] = True
        reference = points[row, :] if step % 7 == 0 else rng.normal(size=dim).astype(float_type)
        _assert_queries(index, active, labels, reference)
        if step % 17 == 0:
            _assert_tree(index, active, labels)
    _assert_tree(index, active, labels)


def test_invalid_membership_operations_preserve_state(int_type: StandardIntType, float_type: StandardFloatType):
    index = get_kd_tree_with_active_points_jitclass(int_type, float_type, int_type)(np.zeros((2, 1), dtype=float_type))
    for row in (-1, 2):
        with pytest.raises(IndexError, match='index'):
            index.activate(row, 7)
        with pytest.raises(IndexError, match='index'):
            index.deactivate(row)
    with pytest.raises(KeyError, match='not active'):
        index.deactivate(0)
    index.activate(0, 7)
    with pytest.raises(ValueError, match='already active'):
        index.activate(0, 9)
    with pytest.raises(KeyError, match='not active'):
        index.deactivate(1)
    _assert_tree(index, np.array([True, False]), np.array([7, 0], dtype=int_type))


@pytest.mark.parametrize('label_type', [np.int32, np.int64])
def test_label_dtype_is_independent_of_point_index_dtype(label_type: StandardIntType):
    int_type = np.int64 if label_type == np.int32 else np.int32
    index = get_kd_tree_with_active_points_jitclass(int_type, np.float32, label_type)(np.ones((2, 1), dtype=np.float64))
    low, high = np.iinfo(label_type).min, np.iinfo(label_type).max
    index.activate(0, high)
    index.activate(1, low)
    assert index.nearest(np.zeros(1, dtype=np.float32))[0] == low
    assert index.tree_labels.dtype == label_type
    assert index.points.dtype == np.float32
    index.deactivate(1)
    assert index.nearest(np.zeros(1, dtype=np.float32))[0] == high


def test_out_of_range_labels_do_not_activate_points():
    index = get_kd_tree_with_active_points_jitclass(np.int32, np.float64, np.int32)(np.zeros((1, 1)))
    for label in (np.iinfo(np.int32).min - 1, np.iinfo(np.int32).max + 1):
        with pytest.raises(IndexError, match='Label'):
            index.activate(0, label)
        assert not index.active.any()
        assert len(index) == 0


@pytest.mark.parametrize('points', [np.empty((0, 0)), np.zeros(3), np.array([[np.nan]]), np.array([[np.inf]])])
def test_invalid_point_arrays_are_rejected(points: Array[np.float64]):
    tree = get_kd_tree_with_active_points_jitclass(np.int64, np.float64, np.int64)
    if points.ndim != 2:
        match = 'Points must be a two-dimensional array'
    elif points.shape[1] == 0:
        match = 'Points must have at least one coordinate'
    else:
        match = 'Point coordinates must be finite'
    with pytest.raises(ValueError, match=match):
        runtime_checked(tree)(points)


def test_invalid_queries_are_rejected():
    index = get_kd_tree_with_active_points_jitclass(np.int64, np.float64, np.int64)(np.zeros((1, 1)))
    index.activate(0, 0)
    for query in (index.nearest, index.nearest_l1, index.nearest_linf):
        for point in (np.zeros(2), np.array([np.nan]), np.array([np.inf])):
            match = 'incorrect dimension' if point.size != 1 else 'must be finite'
            with pytest.raises(ValueError, match=match):
                query(point)
    for p in (0.5, np.nan, np.inf):
        with pytest.raises(ValueError, match='finite p'):
            index.nearest_lp(np.zeros(1), p)


@njit
def _activate_large_subset(index: FixedTreeState):
    for row in range(0, len(index.points), 2):
        index.activate(row, len(index.points) - row)
    for row in range(0, len(index.points), 4):
        index.deactivate(row)


@pytest.mark.large
def test_large_ordered_palette():
    size = 2**18
    points = np.repeat(np.arange(size, dtype=np.float64), 3).reshape(size, 3)
    index = get_kd_tree_with_active_points_jitclass(np.int32, np.float64, np.int32)(points)
    _activate_large_subset(index)
    assert len(index) == size // 4
    assert len(index.query_stack) == size.bit_length()
    for row in range(2, size, 4096):
        for query in (index.nearest, index.nearest_l1, index.nearest_linf):
            label, point = query(points[row, :])
            assert label == size - row
            np.testing.assert_array_equal(point, points[row, :])
