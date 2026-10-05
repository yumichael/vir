"""Tests for the labeled nearest-neighbor index jitclass.

PYTEST_DONT_REWRITE
"""

# This module contains `assert` statements inside @njit / @jitclass bodies
# (e.g. LabelSampler.sample_active, pick_operation). Pytest's assertion
# rewriter would replace those with calls to its own helper module, which
# numba's nopython backend can't compile. PYTEST_DONT_REWRITE leaves the
# source untouched so compilation still actually exercises the asserts.
import sys
import time
from collections.abc import Callable
from functools import cache, partial
from typing import Protocol

import numpy as np
import pytest
from numba import njit

from tests.core.structures.index_contracts import Coordinate, ExpectedPoints, IndexFactory, LabeledIndex, Point
from vir.core.base.jit import config, from_dtype, jitclass
from vir.core.base.misc import set_seed
from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
)
from vir.core.structures.nearest_neighbor import (
    get_kd_tree_with_labeled_points_aabb_pruning_jitclass,
    get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass,
    get_nearest_neighbor_index_jitclass,
)

# ==============================================================================
# 1. Random Sampling Data Structure for Labels
# ==============================================================================


class _LabelSampler(Protocol):
    def get_active_count(self) -> Integer: ...
    def get_active_label_at_index(self, idx: Integer) -> Integer: ...


@cache
def get_label_sampler_jitclass(label_type: StandardIntType):
    """
    Factory that creates a jitclass for efficiently sampling random labels by activity status.

    This data structure maintains labels partitioned into active and inactive sets and supports:
    - O(1) random sampling of active or inactive labels
    - O(1) toggling a label between active and inactive
    - O(1) checking if a label is active
    """

    label_type_numba = from_dtype(label_type)

    spec = [
        ('labels', label_type_numba[:]),  # Array of all labels [active_labels | inactive_labels]
        ('positions', label_type_numba[:]),  # Maps label -> position in labels array
        ('num_active', label_type_numba),  # Number of active labels (active labels are at indices [0, num_active))
        ('capacity', label_type_numba),  # Maximum number of labels
    ]

    @jitclass(spec)
    class LabelSampler:
        def __init__(self, max_labels: int):
            """Initialize with all labels as inactive."""
            self.capacity: StandardInt = label_type(max_labels)
            self.num_active: StandardInt = label_type(0)
            self.labels: Vector[StandardInt] = np.arange(max_labels, dtype=label_type)
            self.positions: Vector[StandardInt] = np.arange(max_labels, dtype=label_type)

        def sample_active(self, rng: np.random.Generator):
            """Sample a random active label. Returns -1 if none available."""
            assert self.num_active > 0

            idx = rng.integers(0, int(self.num_active))
            return at1(self.labels, idx)

        def sample_inactive(self, rng: np.random.Generator):
            """Sample a random inactive label. Returns -1 if none available."""
            num_inactive = self.capacity - self.num_active
            assert num_inactive > 0

            idx = rng.integers(int(self.num_active), int(self.capacity))
            return at1(self.labels, idx)

        def mark_active(self, label: Integer):
            """Mark a label as active (move to active partition)."""
            pos = at1(self.positions, label)
            assert pos >= self.num_active

            # Swap with first inactive label
            first_inactive_pos = self.num_active
            first_inactive_label = at1(self.labels, first_inactive_pos)

            self.labels[pos] = first_inactive_label
            self.labels[first_inactive_pos] = label

            self.positions[first_inactive_label] = pos
            self.positions[label] = first_inactive_pos

            self.num_active += 1

        def mark_inactive(self, label: Integer):
            """Mark a label as inactive (move to inactive partition)."""
            pos = at1(self.positions, label)
            assert pos < self.num_active

            # Swap with last active label
            last_active_pos = self.num_active - 1
            last_active_label = at1(self.labels, last_active_pos)

            self.labels[pos] = last_active_label
            self.labels[last_active_pos] = label

            self.positions[last_active_label] = pos
            self.positions[label] = last_active_pos

            self.num_active -= 1

        def is_active(self, label: Integer):
            """Check if a label is currently active."""
            return at1(self.positions, label) < self.num_active

        def has_active(self):
            """Check if there are any active labels available."""
            return self.num_active > 0

        def has_inactive(self):
            """Check if there are any inactive labels available."""
            return self.num_active < self.capacity

        def get_active_count(self):
            """Get the number of active labels."""
            return self.num_active

        def get_active_label_at_index(self, idx: Integer):
            """Get the active label at a specific index (0 to num_active-1)."""
            return at1(self.labels, idx)

    return LabelSampler


# ==============================================================================
# 2. Metrics Exercised By Every Nearest Query
# ==============================================================================

# Each nearest query is checked under all of these. The oracle mirrors the index's arithmetic exactly: it compares in
# the same measure space (no roots) and accumulates coordinates in the same order, so measures agree bit for bit and
# the tie sets the two derive are identical. Comparing rooted distances instead would risk two distinct measures
# rounding to one distance, inflating the oracle's tie set and failing the smallest-label check spuriously.
METRIC_L1 = 0
METRIC_L2 = 1
METRIC_LINF = 2
METRIC_LP = 3

# Lp is exercised at p = 1.0 and p = 2.0 as well, where it must agree with the specialized L1 and L2 paths.
METRIC_CODES = np.array([METRIC_L1, METRIC_L2, METRIC_LINF, METRIC_LP, METRIC_LP, METRIC_LP, METRIC_LP], dtype=np.int64)
METRIC_EXPONENTS = np.array([0.0, 0.0, 0.0, 1.0, 1.5, 2.0, 3.0], dtype=np.float64)


@njit
def metric_name(metric_code: Integer):
    if metric_code == METRIC_L1:
        return 'L1'
    if metric_code == METRIC_L2:
        return 'L2'
    if metric_code == METRIC_LINF:
        return 'Linf'
    return 'Lp'


@njit
def query_nearest(nn_index: LabeledIndex, ref_point: Point, metric_code: Integer, p: float):
    """Run the index's query for the given metric."""
    if metric_code == METRIC_L1:
        return nn_index.nearest_l1(ref_point)
    if metric_code == METRIC_L2:
        return nn_index.nearest(ref_point)
    if metric_code == METRIC_LINF:
        return nn_index.nearest_linf(ref_point)
    return nn_index.nearest_lp(ref_point, p)


@njit
def point_measure(point: Point, ref_point: Point, dim: int, metric_code: Integer, p: float):
    """Distance between two points in the index's measure space for the given metric."""
    if metric_code == METRIC_L1:
        total = 0.0
        for d in range(dim):
            total += abs(at1(point, d) - at1(ref_point, d))
        return total

    if metric_code == METRIC_L2:
        total = 0.0
        for d in range(dim):
            diff = at1(point, d) - at1(ref_point, d)
            total += diff * diff
        return total

    if metric_code == METRIC_LINF:
        largest = 0.0
        for d in range(dim):
            gap = abs(at1(point, d) - at1(ref_point, d))
            if gap > largest:
                largest = gap
        return largest

    total = 0.0
    for d in range(dim):
        total += abs(at1(point, d) - at1(ref_point, d)) ** p
    return total


# ==============================================================================
# 3. Testing & Benchmarking Module
# ==============================================================================


@cache
def get_nn_index_tests(
    index_factory: IndexFactory,
    count_type: StandardIntType,
    coord_type: StandardFloatType,
    label_type: StandardIntType,
    atol: float,
):
    """
    Factory that creates two specialized Numba-jitted functions:
    1. correctness_test(rng, n_ops, weights, target_size)
    2. benchmark_test(rng, n_ops, weights, target_size)
    """
    NNIndexClass = index_factory(
        count_type,
        coord_type,
        label_type,
    )

    LabelSampler = get_label_sampler_jitclass(label_type)

    # Constants
    DIM = 3
    MAX_CAPACITY = 2**24
    MAX_LABEL_SIZE = 2**24
    MAX_QUERY_BUFFER_SIZE = 256

    # Operation Enums
    OP_INSERT_NEW = 0
    OP_UPDATE_EXIST = 1
    OP_QUERY_NEAREST = 2
    OP_QUERY_ALL = 3
    OP_DEL_EXIST = 4
    OP_DEL_MISSING = 5

    @njit
    def make_random_point(rng: np.random.Generator):
        res = np.empty(DIM, dtype=coord_type)
        for i in range(DIM):
            res[i] = rng.random()
        return res

    @njit
    def pick_operation(rng: np.random.Generator, weights: Vector[np.float64], current_size: Integer, target_size: int):
        weights_length = len(weights)
        w = np.empty(weights_length, dtype=np.float64)
        for i in range(weights_length):
            w[i] = weights[i]

        if current_size < target_size:
            w[OP_DEL_EXIST] = 0.0
            w[OP_DEL_MISSING] = 0.0

        if current_size == 0:
            w[OP_UPDATE_EXIST] = 0.0
            w[OP_DEL_EXIST] = 0.0
            w[OP_QUERY_NEAREST] = 0.0
            w[OP_QUERY_ALL] = 0.0

        total = np.sum(w)
        if total <= 1e-12:
            assert False

        r = rng.random() * total
        cumulative = 0.0
        for i in range(weights_length):
            cumulative += at1(w, i)
            if r < cumulative:
                return i
        return weights_length - 1

    @njit
    def oracle_closest_points(
        ref_point: Point,
        oracle_points: Matrix[Coordinate],
        label_sampler: _LabelSampler,
        labels_buffer: Vector[StandardInt],
        metric_code: Integer,
        p: float,
    ):
        """Find all points at minimum distance under the given metric, using the same tolerance as the data
        structure."""
        min_measure = np.inf

        num_active = label_sampler.get_active_count()
        for i in range(num_active):
            l = label_sampler.get_active_label_at_index(i)
            min_measure = min(min_measure, point_measure(oracle_points[l, :], ref_point, DIM, metric_code, p))

        buffer_count = 0
        for i in range(num_active):
            l = label_sampler.get_active_label_at_index(i)

            if point_measure(oracle_points[l, :], ref_point, DIM, metric_code, p) <= min_measure + atol:
                labels_buffer[buffer_count] = l
                buffer_count += 1
        return buffer_count, min_measure

    @njit
    def correctness_test(
        rng: np.random.Generator, n_ops: int, weights: Vector[np.float64], target_size: int, record: Vector[np.int64]
    ) -> tuple[bool, str]:
        nn_index = NNIndexClass(MAX_CAPACITY, DIM, MAX_LABEL_SIZE)
        nn_index.set_absolute_tolerance(atol)
        label_sampler = LabelSampler(MAX_LABEL_SIZE)

        # Oracle Structures
        oracle_points = np.zeros((MAX_LABEL_SIZE, DIM), dtype=coord_type)

        query_buffer_size = MAX_QUERY_BUFFER_SIZE

        oracle_labels_buffer = np.zeros(query_buffer_size, dtype=label_type)

        for op_num in range(n_ops):
            oracle_num_active = label_sampler.get_active_count()
            op = pick_operation(rng, weights, oracle_num_active, target_size)
            record[op] += 1

            if op == OP_INSERT_NEW:
                label = label_sampler.sample_inactive(rng)

                point = make_random_point(rng)
                nn_index[label] = point

                label_sampler.mark_active(label)
                oracle_points[label] = point

            elif op == OP_UPDATE_EXIST:
                label = label_sampler.sample_active(rng)

                point = make_random_point(rng)
                nn_index[label] = point
                oracle_points[label] = point

            elif op == OP_QUERY_NEAREST:
                ref_point = make_random_point(rng)

                # One reference point, checked under every metric.
                for m in range(len(METRIC_CODES)):
                    metric_code = at1(METRIC_CODES, m)
                    p = at1(METRIC_EXPONENTS, m)
                    name = metric_name(metric_code)

                    o_count, o_min_measure = oracle_closest_points(
                        ref_point, oracle_points, label_sampler, oracle_labels_buffer, metric_code, p
                    )

                    res_label, res_point = query_nearest(nn_index, ref_point, metric_code, p)

                    # Check distance is correct
                    measure = point_measure(res_point, ref_point, DIM, metric_code, p)

                    if not measure <= o_min_measure + atol:
                        return (
                            False,
                            f"QUERY_NEAREST {name} (metric {m}) distance mismatch at op {op_num}: nn_index={measure}, oracle={o_min_measure}",
                        )

                    # Check that returned label is among the tied labels
                    found = False
                    for i in range(o_count):
                        if oracle_labels_buffer[i] == res_label:
                            found = True
                            break
                    if not found:
                        return (
                            False,
                            f"QUERY_NEAREST {name} (metric {m}) label {res_label} not among oracle closest labels at op {op_num}",
                        )

                    # Check tie-breaking: returned label should be the minimum among all tied labels
                    if o_count > 1:
                        min_label = at1(oracle_labels_buffer, 0)
                        for i in range(1, o_count):
                            if oracle_labels_buffer[i] < min_label:
                                min_label = at1(oracle_labels_buffer, i)
                        if res_label != min_label:
                            return (
                                False,
                                f"QUERY_NEAREST {name} (metric {m}) tie-breaking failed at op {op_num}: expected min label {min_label}, got {res_label}",
                            )

            elif op == OP_QUERY_ALL:
                assert False, 'Not supported anymore'

            elif op == OP_DEL_EXIST:
                label = label_sampler.sample_active(rng)

                nn_index.remove(label)
                label_sampler.mark_inactive(label)

            elif op == OP_DEL_MISSING:
                label = label_sampler.sample_inactive(rng)

                try:
                    nn_index.remove(label)
                    return False, f"DEL_MISSING should have raised exception at op {op_num} for label {label}"
                except Exception:  # noqa: BLE001 -- Numba only supports matching Exception in compiled handlers.
                    pass

            else:
                return False, f"Unknown operation {op} at op {op_num}"

            oracle_num_active = label_sampler.get_active_count()
            if len(nn_index) != oracle_num_active:
                return (
                    False,
                    f"Size mismatch at op {op_num}: nn_index size={len(nn_index)}, oracle size={oracle_num_active}",
                )

        return True, "All tests passed"

    @njit
    def benchmark_test(
        rng: np.random.Generator, n_ops: int, weights: Vector[np.float64], target_size: int, record: Vector[np.int64]
    ):
        nn_index = NNIndexClass(MAX_CAPACITY, DIM, MAX_LABEL_SIZE)
        nn_index.set_absolute_tolerance(atol)
        label_sampler = LabelSampler(MAX_LABEL_SIZE)

        for _ in range(n_ops):
            bench_num_active = label_sampler.get_active_count()
            op = pick_operation(rng, weights, bench_num_active, target_size)
            record[op] += 1

            if op == OP_INSERT_NEW:
                label = label_sampler.sample_inactive(rng)

                point = make_random_point(rng)
                nn_index[label] = point
                label_sampler.mark_active(label)

            elif op == OP_UPDATE_EXIST:
                label = label_sampler.sample_active(rng)

                point = make_random_point(rng)
                nn_index[label] = point

            elif op == OP_QUERY_NEAREST:
                ref_point = make_random_point(rng)
                _res_label, _res_point = nn_index.nearest(ref_point)

            elif op == OP_QUERY_ALL:
                assert False, 'Not supported anymore'

            elif op == OP_DEL_EXIST:
                label = label_sampler.sample_active(rng)

                nn_index.remove(label)
                label_sampler.mark_inactive(label)

            elif op == OP_DEL_MISSING:
                label = label_sampler.sample_inactive(rng)

                try:
                    nn_index.remove(label)
                except Exception:  # noqa: BLE001 -- Numba only supports matching Exception in compiled handlers.
                    pass
                else:
                    assert False, 'DEL_MISSING should have raised exception'

            else:
                assert False, 'Unknown operation'

    return correctness_test, benchmark_test


def check_tie_breaking_ordering(
    index_factory: Callable[
        [StandardIntType, StandardFloatType, StandardIntType], Callable[[int, int, int], LabeledIndex]
    ],
    count_type: StandardIntType,
    coord_type: StandardFloatType,
    label_type: StandardIntType,
    atol: float,
):
    """Specific test to verify that every nearest query returns the smallest label in case of ties."""

    NNIndexClass = index_factory(
        count_type,
        coord_type,
        label_type,
    )
    nn_index = NNIndexClass(100, 2, 100)
    nn_index.set_absolute_tolerance(atol)

    # Insert points at the same location with different labels
    # Label order: 5, 2, 8, 1, 3
    nn_index[5] = np.array([0.5, 0.5], dtype=coord_type)
    nn_index[2] = np.array([0.5, 0.5], dtype=coord_type)
    nn_index[8] = np.array([0.5, 0.5], dtype=coord_type)
    nn_index[1] = np.array([0.5, 0.5], dtype=coord_type)
    nn_index[3] = np.array([0.5, 0.5], dtype=coord_type)

    # Query from the same location - should return label 1 (smallest) under every metric
    ref_point = np.array([0.5, 0.5], dtype=coord_type)
    for m in range(len(METRIC_CODES)):
        metric_code = at1(METRIC_CODES, m)
        result_label, _ = query_nearest(nn_index, ref_point, metric_code, at1(METRIC_EXPONENTS, m))

        if result_label != 1:
            return False, f"Expected label 1 (smallest) under metric {m}, got {result_label}"

    # Add a point slightly closer
    nn_index[10] = np.array([0.500001, 0.5], dtype=coord_type)

    # Query again - should return label 10 if it's clearly closer
    result_label, _ = nn_index.nearest(ref_point)
    # Depending on tolerance, could be 1 or 10
    # Let's add a clearly different point
    nn_index[20] = np.array([0.6, 0.6], dtype=coord_type)

    # Query from near the first cluster - should still return label 1. The cluster is nearer than label 10 by two
    # orders of magnitude, so this holds under every metric.
    ref_point2 = np.array([0.50000001, 0.50000001], dtype=coord_type)
    for m in range(len(METRIC_CODES)):
        metric_code = at1(METRIC_CODES, m)
        result_label2, _ = query_nearest(nn_index, ref_point2, metric_code, at1(METRIC_EXPONENTS, m))

        if result_label2 != 1:
            return False, f"Expected label 1 from near cluster under metric {m}, got {result_label2}"

    return True, "Tie-breaking test passed"


# ---------------------------------------------------------------------
# Pytest entry points
# ---------------------------------------------------------------------
NN_TYPES = (np.int64, np.float64, np.int64)  # count_type, coord_type, label_type
NN_ATOL = 0.0
# [InsertNew, UpdateExist, QueryNearest, QueryAll, DelExist, DelMissing]
W_CORRECTNESS = np.array([0.2, 0.2, 0.2, 0.0, 0.2, 0.2], dtype=np.float64)
W_BENCHMARK = np.array([0.25, 0.25, 0.25, 0.0, 0.25, 0.0], dtype=np.float64)

# Every test below covers both pruning strategies and their optional subtree-maintenance modes.
NN_INDEX_FACTORIES = (
    get_kd_tree_with_labeled_points_aabb_pruning_jitclass,
    partial(get_kd_tree_with_labeled_points_aabb_pruning_jitclass, maintain_tight_bounds=True),
    get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass,
    partial(get_kd_tree_with_labeled_points_hyperplane_pruning_jitclass, prune_empty_subtrees=True),
)
NN_INDEX_IDS = ('aabb', 'aabb_tight', 'hyperplane', 'hyperplane_live')
parametrize_index = pytest.mark.parametrize('index_factory', NN_INDEX_FACTORIES, ids=NN_INDEX_IDS)


def _make_rng():
    set_seed(0)
    return np.random.default_rng(0)


def test_default_index_is_covered():
    """Guard against the exported default drifting to an implementation these tests never exercise."""
    assert get_nearest_neighbor_index_jitclass in NN_INDEX_FACTORIES


def _assert_index_contents(nn_index: LabeledIndex, expected: ExpectedPoints):
    assert len(nn_index) == len(expected)
    np.testing.assert_array_equal(np.flatnonzero(nn_index.label_to_index_map >= 0), sorted(expected))
    for label, point in expected.items():
        mapped_index = at1(nn_index.label_to_index_map, label)
        assert nn_index.tree_labels[mapped_index] == label
        np.testing.assert_array_equal(nn_index.points[mapped_index, :], point)
        result_label, result_point = nn_index.nearest(point)
        assert result_label == label
        np.testing.assert_array_equal(result_point, point)


@parametrize_index
@pytest.mark.parametrize('int_type', [np.int32, np.int64])
def test_rebuild_preserves_sparse_labels_and_capacity_failure(index_factory: IndexFactory, int_type: StandardIntType):
    nn_index = index_factory(int_type, np.float64, int_type)(3, 2, 1024)
    expected = {997: np.array([0.0, 0.0]), 3: np.array([1.0, 1.0]), 700: np.array([2.0, 2.0])}
    for label, point in expected.items():
        nn_index[label] = point

    nn_index.remove(997)
    del expected[997]
    expected[51] = np.array([3.0, 3.0])
    nn_index[51] = expected[51]  # Exhausted storage forces compaction of the surviving labels.
    _assert_index_contents(nn_index, expected)
    with pytest.raises(KeyError):
        nn_index.remove(997)

    with pytest.raises(IndexError, match='capacity full'):
        nn_index[901] = np.array([4.0, 4.0])
    _assert_index_contents(nn_index, expected)

    nn_index.remove(3)
    del expected[3]
    expected[997] = np.array([5.0, 5.0])
    nn_index[997] = expected[997]
    _assert_index_contents(nn_index, expected)


@parametrize_index
@pytest.mark.parametrize('int_type', [np.int32, np.int64])
@pytest.mark.parametrize('capacity', [1, 3], ids=['empty_rebuild', 'nonempty_rebuild'])
def test_replacement_rebuild_preserves_label_mappings(
    index_factory: IndexFactory, int_type: StandardIntType, capacity: int
):
    nn_index = index_factory(int_type, np.float64, int_type)(capacity, 2, 1024)
    expected = {label: np.full(2, float(i)) for i, label in enumerate((997, 3, 700)[:capacity])}
    for label, point in expected.items():
        nn_index[label] = point

    for coordinate in (10.0, 20.0, 30.0):
        expected[997] = np.full(2, coordinate)
        # Rebuild runs after invalidating the old entry, before inserting its replacement.
        nn_index[997] = expected[997]
        _assert_index_contents(nn_index, expected)

    nn_index.remove(997)
    del expected[997]
    expected[901] = np.array([40.0, 40.0])
    nn_index[901] = expected[901]
    _assert_index_contents(nn_index, expected)
    with pytest.raises(KeyError):
        nn_index.remove(997)


@parametrize_index
@pytest.mark.parametrize('int_type', [np.int32, np.int64])
def test_failed_replacement_after_rebuild_keeps_label_unmapped(index_factory: IndexFactory, int_type: StandardIntType):
    nn_index = index_factory(int_type, np.float64, int_type)(1, 2, 1024)
    nn_index[997] = np.array([1.0, 2.0])

    match = (
        r'could not broadcast input array from shape \(3,\) into shape \(2,\)'
        if config.DISABLE_JIT
        else r'cannot assign slice of shape \(2,\) from input of shape \(3,\)'
    )
    with pytest.raises(ValueError, match=match):
        nn_index[997] = np.array([3.0, 4.0, 5.0])
    _assert_index_contents(nn_index, {})
    with pytest.raises(KeyError):
        nn_index.remove(997)

    expected = {51: np.array([6.0, 7.0])}
    nn_index[51] = expected[51]
    _assert_index_contents(nn_index, expected)


@parametrize_index
@pytest.mark.parametrize('int_type', [np.int32, np.int64])
def test_empty_rebuild_keeps_deleted_labels_unmapped(index_factory: IndexFactory, int_type: StandardIntType):
    nn_index = index_factory(int_type, np.float64, int_type)(3, 2, 1024)
    for label in (3, 997):
        nn_index[label] = np.full(2, float(label))
    for label in (3, 997):
        nn_index.remove(label)

    nn_index._rebuild()  # pyright: ignore[reportPrivateUsage] -- Verify internal dispatch or rebuild invariants.
    _assert_index_contents(nn_index, {})
    with pytest.raises(ValueError, match='empty'):
        nn_index.nearest(np.zeros(2))
    for label in (3, 997):
        with pytest.raises(KeyError):
            nn_index.remove(label)

    expected = {997: np.array([1.0, 2.0]), 51: np.array([3.0, 4.0])}
    for label, point in expected.items():
        nn_index[label] = point
    _assert_index_contents(nn_index, expected)


@parametrize_index
def test_nearest_with_tolerance_returns_label_then_point(index_factory: IndexFactory):
    nn_index = index_factory(*NN_TYPES)(8, 2, 8)
    nn_index.set_absolute_tolerance(0.0)
    nn_index[5] = np.array([1.0, 0.0])
    nn_index[2] = np.array([0.0, 1.0])

    label, point = nn_index.nearest_with_tolerance(np.zeros(2))

    assert label == 2
    np.testing.assert_array_equal(point, [0.0, 1.0])


@parametrize_index
def test_tie_breaking_ordering(index_factory: IndexFactory):
    ok, message = check_tie_breaking_ordering(index_factory, *NN_TYPES, NN_ATOL)
    assert ok, message


@parametrize_index
def test_correctness(index_factory: IndexFactory):
    correctness_func, _ = get_nn_index_tests(index_factory, *NN_TYPES, NN_ATOL)
    rng = _make_rng()
    record = np.zeros(len(W_CORRECTNESS), dtype=np.int64)
    n_ops = 500
    ok, message = correctness_func(rng, n_ops, W_CORRECTNESS, 50, record)
    assert ok, message
    assert record.sum() == n_ops


@pytest.mark.large
@parametrize_index
def test_correctness_large(index_factory: IndexFactory):
    correctness_func, _ = get_nn_index_tests(index_factory, *NN_TYPES, NN_ATOL)
    rng = _make_rng()
    record = np.zeros(len(W_CORRECTNESS), dtype=np.int64)
    n_ops = 10_000
    ok, message = correctness_func(rng, n_ops, W_CORRECTNESS, 500, record)
    assert ok, message
    assert record.sum() == n_ops


@pytest.mark.large
def run_benchmark(index_factory: IndexFactory = get_nearest_neighbor_index_jitclass):  # Not really a test
    _, benchmark_func = get_nn_index_tests(index_factory, *NN_TYPES, NN_ATOL)
    rng = _make_rng()
    record = np.zeros(len(W_BENCHMARK), dtype=np.int64)
    n_ops = 2**22
    benchmark_func(rng, n_ops, W_BENCHMARK, 4096 * 4, record)
    assert record.sum() == n_ops


if __name__ == "__main__":
    count_type, coord_type, label_type = np.int64, np.float64, np.int64
    atol = 0.0

    do_benchmark_test = sys.argv[-1] == '--benchmark'

    for index_name, index_factory in zip(NN_INDEX_IDS, NN_INDEX_FACTORIES, strict=True):
        print(f"\n===== {index_name} =====")

        set_seed(0)
        rng = np.random.default_rng(0)

        correctness_func, benchmark_func = get_nn_index_tests(index_factory, count_type, coord_type, label_type, atol)

        # Weights: [InsertNew, UpdateExist, QueryNearest, QueryAll, DelExist, DelMissing]
        print("Running Correctness Test...")
        w_correctness = np.array([0.2, 0.2, 0.2, 0.0, 0.2, 0.2], dtype=np.float64)
        record = np.zeros(len(w_correctness), dtype=np.int64)
        t0 = time.time()
        correctness_func(rng, 100, w_correctness, 50, record)  # Warmup
        print(f"Compilation finished in {time.time() - t0:.4f}s")

        n_ops = 10_000
        record = np.zeros(len(w_correctness), dtype=np.int64)
        ok, message = correctness_func(rng, n_ops, w_correctness, 500, record)
        print("Operation counts:", record)
        if ok:
            assert sum(record) == n_ops
            print(f"✅ Correctness Test PASSED: {message}")
        else:
            print(f"❌ Correctness Test FAILED: {message}")
            sys.exit(1)

        # Test tie-breaking specifically
        print("\nRunning Tie-Breaking Test...")
        ok, message = check_tie_breaking_ordering(index_factory, count_type, coord_type, label_type, atol)
        if ok:
            print(f"✅ Tie-Breaking Test PASSED: {message}")
        else:
            print(f"❌ Tie-Breaking Test FAILED: {message}")
            sys.exit(1)

        if do_benchmark_test:
            print("\nRunning Benchmark Test...")
            w_benchmark = np.array([0.25, 0.25, 0.25, 0.0, 0.25, 0.0], dtype=np.float64)
            record = np.zeros(len(w_correctness), dtype=np.int64)
            benchmark_func(rng, 100, w_benchmark, 50, record)  # Warmup

            n_ops = 2**22
            t0 = time.time()
            record = np.zeros(len(w_correctness), dtype=np.int64)
            benchmark_func(rng, n_ops, w_benchmark, 4096 * 4, record)
            print("Operation counts:", record)
            assert sum(record) == n_ops
            print(f"Benchmark finished in {time.time() - t0:.4f}s")
