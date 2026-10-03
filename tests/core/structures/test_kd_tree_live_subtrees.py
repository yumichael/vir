"""Compact live-subtree tracking without changing hyperplane query results."""

from collections.abc import Callable, Iterable
from typing import cast

import numpy as np
import pytest

from tests.core.structures.index_contracts import ExpectedPoints, HyperplaneIndex, Point
from vir.core.base.numeric_types import Integer, StandardFloatType, StandardInt, StandardIntType, at1
from vir.core.structures.nearest_neighbor.kd_tree_with_labeled_points_hyperplane import (
    get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass,
)


@pytest.fixture(params=[np.int32, np.int64])
def int_type(request: pytest.FixtureRequest):
    return cast(StandardIntType, request.param)


@pytest.fixture(params=[np.float32, np.float64])
def float_type(request: pytest.FixtureRequest):
    return cast(StandardFloatType, request.param)


def _make_index(
    int_type: StandardIntType,
    float_type: StandardFloatType,
    *,
    capacity: int = 40,
    dim: int = 3,
    prune_empty_subtrees: bool = True,
):
    tree = get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass(
        int_type, float_type, int_type, prune_empty_subtrees=prune_empty_subtrees
    )
    return tree(capacity, dim, 1024)


def _assert_live_subtrees(index: HyperplaneIndex, expected: ExpectedPoints):
    seen: set[Integer] = set()

    def visit(node: Integer, parent: Integer) -> set[int]:
        assert node not in seen
        seen.add(node)
        assert at1(index.tree_parents, node) == parent
        # NumPy's iteration stub loses the scalar type even for an explicitly sliced row.
        left, right, _, valid = cast(Iterable[StandardInt], index.tree_data[node, :])
        labels: set[int] = set()
        if valid:
            label = int(at1(index.tree_labels, node))
            assert at1(index.label_to_index_map, label) == node
            np.testing.assert_array_equal(index.points[node, :], expected[label])
            labels.add(label)
        for child in (left, right):
            if child != -1:
                child_labels = visit(child, node)
                assert labels.isdisjoint(child_labels)
                labels.update(child_labels)
        assert at1(index.subtree_has_live_points, node) == bool(labels)
        return labels

    live_labels: set[int] = set() if index.root == -1 else visit(index.root, -1)
    assert live_labels == expected.keys()
    assert len(live_labels) == len(index)
    assert len(seen) == index.next_free_idx
    np.testing.assert_array_equal(np.flatnonzero(index.label_to_index_map >= 0), sorted(expected))


def _assert_same_queries(index: HyperplaneIndex, original: HyperplaneIndex, reference: Point):
    for method, args in (
        ('nearest', ()),
        ('nearest_l1', ()),
        ('nearest_linf', ()),
        ('nearest_lp', (1.5,)),
        ('nearest_lp', (3.0,)),
    ):
        if len(original) == 0:
            with pytest.raises(ValueError, match='empty'):
                cast(Callable[..., tuple[Integer, Point]], getattr(index, method))(reference, *args)
        else:
            expected_label, expected_point = cast(Callable[..., tuple[Integer, Point]], getattr(original, method))(
                reference, *args
            )
            label, point = cast(Callable[..., tuple[Integer, Point]], getattr(index, method))(reference, *args)
            assert label == expected_label, (method, args, reference)
            np.testing.assert_array_equal(point, expected_point)


def test_tracking_storage_is_compact_and_optional(int_type: StandardIntType, float_type: StandardFloatType):
    default_tree = get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass(int_type, float_type, int_type)
    default = default_tree(8, 3, 1024)
    tracked = _make_index(int_type, float_type, capacity=8)
    assert default.tree_parents.nbytes == 0
    assert default.subtree_has_live_points.nbytes == 0
    assert tracked.tree_parents.nbytes == 8 * np.dtype(int_type).itemsize
    assert tracked.subtree_has_live_points.nbytes == 8
    for index in (default, tracked):
        assert not hasattr(index, 'tree_bounds')


def test_deletion_and_reinsertion_revive_empty_ancestors(int_type: StandardIntType, float_type: StandardFloatType):
    index = _make_index(int_type, float_type, capacity=16, dim=2)
    expected = {
        50: np.array([0.0, 0.0], dtype=float_type),
        20: np.array([-4.0, 0.0], dtype=float_type),
        3: np.array([-3.0, 1.0], dtype=float_type),
        90: np.array([4.0, 0.0], dtype=float_type),
    }
    for label, point in expected.items():
        index[label] = point
    root = index.root
    left = at1(index.label_to_index_map, 20)

    index.remove(20)
    del expected[20]
    assert at1(index.subtree_has_live_points, left)
    _assert_live_subtrees(index, expected)

    index.remove(3)
    del expected[3]
    assert not at1(index.subtree_has_live_points, left)
    _assert_live_subtrees(index, expected)

    expected[7] = np.array([-2.0, 2.0], dtype=float_type)
    index[7] = expected[7]
    assert index.root == root
    assert index.next_free_idx == 5  # Insertion revives the existing branch without rebuilding.
    assert at1(index.subtree_has_live_points, left)
    _assert_live_subtrees(index, expected)
    assert index.nearest(expected[7])[0] == 7

    expected[100] = np.array([6.0, 2.0], dtype=float_type)
    index[100] = expected[100]
    # Replacing this leaf on the opposite side makes its old branch empty again.
    expected[7] = np.array([2.0, 2.0], dtype=float_type)
    index[7] = expected[7]
    assert index.root == root
    assert index.next_free_idx == 7
    assert not at1(index.subtree_has_live_points, left)
    _assert_live_subtrees(index, expected)
    assert index.nearest(expected[7])[0] == 7

    index._rebuild()  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
    assert index.next_free_idx == len(expected)
    _assert_live_subtrees(index, expected)
    for label in list(expected):
        index.remove(label)
        del expected[label]
        _assert_live_subtrees(index, expected)
    assert not at1(index.subtree_has_live_points, index.root)
    index._rebuild()  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
    _assert_live_subtrees(index, expected)
    expected[997] = np.ones(2, dtype=float_type)
    index[997] = expected[997]
    _assert_live_subtrees(index, expected)
    assert index.nearest(expected[997])[0] == 997


def test_tolerance_and_tie_queries_with_empty_branches(int_type: StandardIntType, float_type: StandardFloatType):
    index = _make_index(int_type, float_type, capacity=16, dim=2)
    for label, point in ((50, [0, 8]), (20, [1, 0]), (3, [-1, 0]), (7, [-1, 0]), (90, [-3, 0])):
        index[label] = np.array(point, dtype=float_type)
    for label in (50, 3, 90):
        index.remove(label)
    reference = np.zeros(2, dtype=float_type)
    buffer = np.empty(16, dtype=int_type)
    for expected in ({7, 20}, {20}, set[int]()):
        if expected:
            assert index.nearest_with_tolerance(reference)[0] == min(expected)
        else:
            with pytest.raises(ValueError, match='empty'):
                index.nearest_with_tolerance(reference)
        for query in (index.nearest_ties_labels_assign, index.nearest_ties_labels_assign_two_pass):
            count = query(reference, buffer)
            assert count == len(expected)
            assert set(buffer[:count]) == expected
        if expected:
            index.remove(min(expected))


@pytest.mark.parametrize('dim', [1, 3])
def test_random_mutations_preserve_live_subtrees_and_query_results(
    int_type: StandardIntType, float_type: StandardFloatType, dim: int
):
    rng = np.random.default_rng(27)
    index = _make_index(int_type, float_type, dim=dim)
    original = _make_index(int_type, float_type, dim=dim, prune_empty_subtrees=False)
    expected: dict[int, Point] = {}
    for step in range(300):
        if expected and rng.random() < 0.3:
            label = int(rng.choice(list(expected)))
            index.remove(label)
            original.remove(label)
            del expected[label]
        else:
            label = 7 + 17 * int(rng.integers(32))
            point = rng.integers(-16, 17, size=dim).astype(float_type) / 4
            index[label] = point
            original[label] = point
            expected[label] = point
        if step % 43 == 0:
            index._rebuild()  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
            original._rebuild()  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
        _assert_live_subtrees(index, expected)
        reference = rng.integers(-20, 21, size=dim).astype(float_type) / 4
        _assert_same_queries(index, original, reference)
