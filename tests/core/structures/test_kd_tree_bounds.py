"""Deletion-aware AABB maintenance and exact nearest-neighbor queries."""

from collections.abc import Callable
from typing import cast

import numpy as np
import pytest
from numba import njit

from tests.core.structures.index_contracts import AabbIndex, Coordinate, ExpectedPoints, Point
from vir.core.base.misc import set_seed
from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
    at2,
)
from vir.core.structures.nearest_neighbor.kd_tree_with_labeled_points_aabb import (
    IDX_LEFT,
    IDX_RIGHT,
    IDX_VALID,
    get_kd_tree_with_labeled_points_aabb_pruning_jitclass,
)


@pytest.fixture(params=[np.int32, np.int64])
def int_type(request: pytest.FixtureRequest):
    return cast(StandardIntType, request.param)


@pytest.fixture(params=[np.float32, np.float64])
def float_type(request: pytest.FixtureRequest):
    return cast(StandardFloatType, request.param)


def _make_index(
    int_type: StandardIntType,
    float_type: StandardFloatType | StandardIntType,
    *,
    capacity: int = 40,
    dim: int = 3,
    maintain_tight_bounds: bool = True,
):
    tree = get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
        int_type, float_type, int_type, maintain_tight_bounds=maintain_tight_bounds
    )
    return tree(capacity, dim, 1024)


def _assert_tight_bounds(index: AabbIndex, expected: ExpectedPoints):
    seen: set[Integer] = set()

    def visit(node: Integer, parent: Integer) -> list[Point]:
        assert node not in seen
        seen.add(node)
        assert at1(index.tree_parents, node) == parent
        points: list[Point] = []
        if at2(index.tree_data, node, IDX_VALID):
            label = int(at1(index.tree_labels, node))
            assert at1(index.label_to_index_map, label) == node
            np.testing.assert_array_equal(index.points[node, :], expected[int(label)])
            points.append(index.points[node, :].copy())
        for side in (IDX_LEFT, IDX_RIGHT):
            child = at2(index.tree_data, node, side)
            if child != -1:
                points.extend(visit(child, node))
        if points:
            np.testing.assert_array_equal(index.tree_bounds[node, :, 0], np.min(points, axis=0))
            np.testing.assert_array_equal(index.tree_bounds[node, :, 1], np.max(points, axis=0))
        else:
            assert np.all(np.equal(index.tree_bounds[node, :, 0], np.inf))
            assert np.all(np.equal(index.tree_bounds[node, :, 1], -np.inf))
        return points

    live_points = [] if index.root == -1 else visit(index.root, -1)
    assert len(live_points) == len(expected) == len(index)
    assert len(seen) == index.next_free_idx
    np.testing.assert_array_equal(np.flatnonzero(index.label_to_index_map >= 0), sorted(expected))


@njit
def _nearest_label(points: Matrix[Coordinate], labels: Vector[StandardInt], reference: Point, p: float):
    """Exhaustive search using the same measure and accumulation order as the tree."""
    best_label = at1(labels, 0)
    best_measure = np.inf
    for i in range(len(labels)):
        measure = 0.0
        for d in range(points.shape[1]):
            gap = abs(at2(points, i, d) - at1(reference, d))
            if p == np.inf:
                measure = max(measure, gap)
            elif p == 1.0:
                measure += gap
            elif p == 2.0:
                measure += gap * gap
            else:
                measure += gap**p
        if measure < best_measure or (measure == best_measure and at1(labels, i) < best_label):
            best_measure = measure
            best_label = at1(labels, i)
    return best_label


def _assert_queries(index: AabbIndex, expected: ExpectedPoints, reference: Point):
    labels = np.array(sorted(expected), dtype=index.tree_labels.dtype)
    points = np.array([expected[label] for label in sorted(expected)], dtype=index.points.dtype)
    query: Callable[[Point], tuple[Integer, Point]]
    for p in (1.0, 1.5, 2.0, 3.0, np.inf):
        if p == 1.0:
            query = index.nearest_l1
        elif p == 2.0:
            query = index.nearest
        elif p == np.inf:
            query = index.nearest_linf
        else:

            def query_lp(point: Point, p: float = p):
                return index.nearest_lp(point, p)

            query = query_lp

        if not expected:
            with pytest.raises(ValueError, match='empty'):
                _ = query(reference)
        else:
            expected_label = _nearest_label(points, labels, reference, p)
            label, point = query(reference)
            assert label == expected_label, (p, reference)
            np.testing.assert_array_equal(point, expected[int(label)])


def test_bound_maintenance_is_optional(int_type: StandardIntType, float_type: StandardFloatType):
    default_tree = get_kd_tree_with_labeled_points_aabb_pruning_jitclass(int_type, float_type, int_type)
    default = default_tree(8, 2, 1024)
    tight = _make_index(int_type, float_type, capacity=8, dim=2)
    assert default.tree_parents.nbytes == 0
    assert tight.tree_parents.nbytes == 8 * np.dtype(int_type).itemsize
    for index in (default, tight):
        index[5] = np.array([0.0, 0.0], dtype=float_type)
        index[9] = np.array([8.0, 8.0], dtype=float_type)
        index.remove(9)
    np.testing.assert_array_equal(default.tree_bounds[default.root, :, 1], [8.0, 8.0])
    np.testing.assert_array_equal(tight.tree_bounds[tight.root, :, 1], [0.0, 0.0])
    _assert_tight_bounds(tight, {5: np.zeros(2, dtype=float_type)})


@pytest.mark.parametrize('coordinate_type', [np.int32, np.int64])
def test_integer_coordinates_preserve_extreme_bounds(coordinate_type: StandardIntType):
    index = _make_index(np.int32, coordinate_type, capacity=8, dim=2)
    limits = np.iinfo(coordinate_type)
    low = np.array([limits.min, 0], dtype=coordinate_type)
    high = np.array([limits.max, 1], dtype=coordinate_type)
    index[3] = low
    index[7] = high
    index.remove(3)
    np.testing.assert_array_equal(index.tree_bounds[index.root, :, 0], high)
    np.testing.assert_array_equal(index.tree_bounds[index.root, :, 1], high)
    index.remove(7)
    assert np.all(index.tree_bounds[index.root, :, 0] > index.tree_bounds[index.root, :, 1])
    index[9] = np.zeros(2, dtype=coordinate_type)
    np.testing.assert_array_equal(index.tree_bounds[index.root, :, :], np.zeros((2, 2), dtype=coordinate_type))


def test_deletion_replacement_and_rebuild_refit_every_subtree(int_type: StandardIntType, float_type: StandardFloatType):
    index = _make_index(int_type, float_type, capacity=16, dim=2)
    expected = {
        51: np.array([0.0, 0.0], dtype=float_type),
        997: np.array([8.0, 8.0], dtype=float_type),
        3: np.array([-8.0, -8.0], dtype=float_type),
        700: np.array([2.0, 2.0], dtype=float_type),
        20: np.array([-2.0, -2.0], dtype=float_type),
    }
    for label, point in expected.items():
        index[label] = point
    _assert_tight_bounds(index, expected)

    for label in (997, 51):  # Remove a subtree's outermost point, then the root's point.
        index.remove(label)
        del expected[label]
        _assert_tight_bounds(index, expected)
        _assert_queries(index, expected, np.zeros(2, dtype=float_type))

    # Move an existing label across the root's split, using the normal remove/reinsert behavior.
    expected[3] = np.array([6.0, 6.0], dtype=float_type)
    index[3] = expected[3]
    _assert_tight_bounds(index, expected)
    _assert_queries(index, expected, np.zeros(2, dtype=float_type))

    index._rebuild()  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
    assert index.next_free_idx == len(expected)
    _assert_tight_bounds(index, expected)
    for label in list(expected):
        index.remove(label)
        del expected[label]
        _assert_tight_bounds(index, expected)
    _assert_queries(index, expected, np.zeros(2, dtype=float_type))

    index._rebuild()  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
    _assert_tight_bounds(index, expected)
    expected[997] = np.array([1.0, 1.0], dtype=float_type)
    index[997] = expected[997]
    _assert_tight_bounds(index, expected)
    _assert_queries(index, expected, expected[997])


def test_unchanged_boxes_and_equal_distance_children_preserve_ties(
    int_type: StandardIntType, float_type: StandardFloatType
):
    index = _make_index(int_type, float_type, capacity=16, dim=2)
    expected = {
        50: np.array([0.0, 8.0], dtype=float_type),
        20: np.array([1.0, 0.0], dtype=float_type),
        3: np.array([-1.0, 0.0], dtype=float_type),
        7: np.array([-1.0, 0.0], dtype=float_type),
    }
    for label, point in expected.items():
        index[label] = point
    original_bounds = index.tree_bounds.copy()
    index.remove(3)
    del expected[3]
    # The duplicate still defines the same extent, so propagation should stop at the unchanged box.
    np.testing.assert_array_equal(index.tree_bounds, original_bounds)
    _assert_tight_bounds(index, expected)
    _assert_queries(index, expected, np.zeros(2, dtype=float_type))
    index.remove(7)
    del expected[7]
    _assert_tight_bounds(index, expected)
    _assert_queries(index, expected, np.zeros(2, dtype=float_type))


@pytest.mark.parametrize('dim', [1, 3])
def test_mutations_keep_bounds_tight_and_queries_exact(
    int_type: StandardIntType, float_type: StandardFloatType, dim: int
):
    set_seed(27)
    rng = np.random.default_rng(27)
    index = _make_index(int_type, float_type, dim=dim)
    expected: dict[int, Point] = {}
    for step in range(300):
        if expected and rng.random() < 0.3:
            label = int(rng.choice(list(expected)))
            index.remove(label)
            del expected[label]
        else:
            label = 7 + 17 * int(rng.integers(32))
            point = rng.integers(-16, 17, size=dim).astype(float_type) / 4
            index[label] = point
            expected[label] = point
        if step % 43 == 0:
            index._rebuild()  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
        _assert_tight_bounds(index, expected)
        reference = rng.integers(-20, 21, size=dim).astype(float_type) / 4
        _assert_queries(index, expected, reference)
