"""Tests for the array-backed treap jitclass.

PYTEST_DONT_REWRITE
"""

# See test_array_heap.py for the rationale on PYTEST_DONT_REWRITE.
from collections.abc import MutableSequence
from functools import cache
from typing import TYPE_CHECKING, cast

import numba as nb
import numpy as np
import pytest

from vir.core.base.jit import from_dtype, typed_list
from vir.core.base.numeric_types import at1, at2
from vir.core.structures.sorted_sequence import (
    get_array_treap_1d_items_jitclass as get_array_treap_1d_items_jitclass,
)
from vir.core.structures.sorted_sequence.array_treap import (
    get_array_treap_1d_items_jitclass_fast,
    get_array_treap_1d_items_jitclass_slow,
)


# ---------------------------------------------------------------------
# Helpers: Create a single-element random item for each data type.
# ---------------------------------------------------------------------
@nb.njit
def make_item_int64():
    return np.array([np.random.randint(-1000, 1000)], dtype=np.int64)


@nb.njit
def make_item_float64():
    return np.array([2000.0 * np.random.random() - 1000.0], dtype=np.float64)


# ---------------------------------------------------------------------
# Helpers: Random value generators (compiled so they can be inlined).
# ---------------------------------------------------------------------
@nb.njit
def random_val_int():
    return np.random.randint(-1000, 1000)


@nb.njit
def random_val_float():
    return 2000.0 * np.random.random() - 1000.0


# ---------------------------------------------------------------------
# Factory Function for Treap Tests (only public methods)
# ---------------------------------------------------------------------
@cache
def create_treap_tests(data_type: type[np.int64] | type[np.float64]):
    """
    Factory that creates two specialized Numba-jitted functions for testing
    your treap implementation (from array_treap.py). Only public methods
    are tested (insert, __getitem__, slice, remove, and delitem). The inner
    functions do not compare data_type values.

    Returns a tuple:
       (correctness_test, benchmark_test)
    """
    # Create the specialized jitclass for the treap.
    TreapClass = get_array_treap_1d_items_jitclass(data_type)

    # Choose the proper item generator, oracle element type, random value
    # generator, and initial total value—all done outside the njit functions.
    if data_type == np.int64:
        item_generator = make_item_int64
        rand_val = random_val_int
        initial_total = 0
    elif data_type == np.float64:
        item_generator = make_item_float64
        rand_val = random_val_float
        initial_total = 0.0
    else:
        raise TypeError("Unsupported data_type; use np.int64 or np.float64")
    list_dtype = from_dtype(np.dtype(data_type))

    @nb.njit
    def correctness_test(n_ops: int) -> bool:
        """
        Executes a randomized sequence of operations on the treap,
        comparing its behavior against an oracle (a sorted typed list).
        Operations include:
          0: insert(item)
          1: remove(item)
          2: __getitem__(index)
          3: slice(start, stop)
          4: delitem(index)
        Returns True if all checks pass.
        """
        treap = TreapClass(n_ops + 10, 1)  # Use positional arguments.
        if TYPE_CHECKING:
            # The Numba element type is fixed by this factory's data_type.
            oracle = cast(MutableSequence[np.int64 | np.float64], typed_list.empty_list(list_dtype))
        else:
            oracle = typed_list.empty_list(list_dtype)

        for _ in range(n_ops):
            op = np.random.randint(0, 5)
            if op == 0:
                # INSERT operation.
                item = item_generator()
                treap.insert(item)
                # Insert item[0] into oracle in ascending order.
                inserted = False
                for i in range(len(oracle)):
                    if oracle[i] > item[0]:
                        oracle.insert(i, at1(item, 0))
                        inserted = True
                        break
                if not inserted:
                    oracle.append(at1(item, 0))

            elif op == 1:
                # REMOVE operation: generate a candidate value.
                val = rand_val()
                arr = np.array([val], dtype=data_type)
                treap.remove(arr)
                # Remove first occurrence from oracle if present.
                for i in range(len(oracle)):
                    if oracle[i] == val:
                        del oracle[i]
                        break

            elif op == 2:
                # __getitem__ test.
                if treap.size > 0:
                    idx = np.random.randint(0, treap.size)
                    item_from_treap = treap[idx]
                    if item_from_treap[0] != oracle[idx]:
                        return False

            elif op == 3:
                # slice test.
                if treap.size > 0:
                    start = np.random.randint(-treap.size, treap.size)
                    stop = np.random.randint(-treap.size, treap.size + 1)
                    sliced = treap.slice(start, stop)
                    # Emulate Python slicing on oracle.
                    n = len(oracle)
                    s = start if start >= 0 else start + n
                    e = stop if stop >= 0 else stop + n
                    if s < 0:
                        s = 0
                    if s > n:
                        s = n
                    if e < s:
                        e = s
                    if e > n:
                        e = n
                    expected_len = e - s
                    if sliced.shape[0] != expected_len:
                        return False
                    for j in range(sliced.shape[0]):
                        if sliced[j, 0] != oracle[s + j]:
                            return False

            elif op == 4:
                # delitem test.
                if treap.size > 0:
                    idx = np.random.randint(0, treap.size)
                    treap.delitem(idx)
                    del oracle[idx]

            if treap.size != len(oracle):
                return False
        return True

    @nb.njit
    def benchmark_test(n_ops: int):
        """
        Executes a randomized sequence of operations on the treap for benchmarking.
        The operations are the same as in correctness_test, but without an oracle.
        A running total is accumulated (from __getitem__ and slice operations) so that
        the work cannot be optimized away.
        Returns the accumulated total.
        """
        treap = TreapClass(n_ops + 10, 1)
        total = initial_total
        for _ in range(n_ops):
            op = np.random.randint(0, 5)
            if op == 0:
                if treap.size < (n_ops + 10):
                    treap.insert(item_generator())
            elif op == 1:
                # Remove: generate a random value.
                val = rand_val()
                arr = np.array([val], dtype=data_type)
                treap.remove(arr)
            elif op == 2:
                if treap.size > 0:
                    idx = np.random.randint(0, treap.size)
                    total += at1(treap[idx], 0)
            elif op == 3:
                if treap.size > 0:
                    start = np.random.randint(-treap.size, treap.size)
                    stop = np.random.randint(-treap.size, treap.size + 1)
                    sliced = treap.slice(start, stop)
                    if sliced.shape[0] > 0:
                        total += at2(sliced, 0, 0)
            elif op == 4:
                if treap.size > 0:
                    idx = np.random.randint(0, treap.size)
                    treap.delitem(idx)
            total += treap.size  # Prevent dead-code elimination.
        return total

    return correctness_test, benchmark_test


# ---------------------------------------------------------------------
# Pytest entry points
# ---------------------------------------------------------------------
DATA_TYPES = [
    pytest.param(np.int64, id='int64'),
    pytest.param(np.float64, id='float64'),
]


@pytest.mark.parametrize('variant', ['slow', 'fast'])
@pytest.mark.parametrize('data_type', DATA_TYPES)
def test_capacity_exceeded(variant: str, data_type: type[np.int64] | type[np.float64]):
    if variant == 'slow':
        TreapClass = get_array_treap_1d_items_jitclass_slow(data_type)
    else:
        TreapClass = get_array_treap_1d_items_jitclass_fast(data_type)
    first = np.array([1], dtype=data_type)
    second = np.array([2], dtype=data_type)

    @nb.njit
    def fill_past_capacity() -> None:
        treap = TreapClass(1, 1)
        treap.insert(first)
        treap.insert(second)

    with pytest.raises(IndexError, match='Treap capacity exceeded'):
        fill_past_capacity()


@pytest.mark.parametrize('data_type', DATA_TYPES)
def test_correctness(data_type: type[np.int64] | type[np.float64]):
    correctness, _ = create_treap_tests(data_type)
    np.random.seed(42)
    assert correctness(500)


@pytest.mark.large
@pytest.mark.parametrize('data_type', DATA_TYPES)
def test_correctness_large(data_type: type[np.int64] | type[np.float64]):
    correctness, _ = create_treap_tests(data_type)
    np.random.seed(42)
    assert correctness(50_000)


@pytest.mark.large
@pytest.mark.parametrize('data_type', DATA_TYPES)
def run_benchmark(data_type: type[np.int64] | type[np.float64]):  # Not really a test
    _, benchmark = create_treap_tests(data_type)
    np.random.seed(42)
    benchmark(200_000)


# ---------------------------------------------------------------------
# USAGE EXAMPLE
# ---------------------------------------------------------------------
if __name__ == "__main__":
    import time

    correctness_n_ops = 1000
    benchmark_n_ops = 200_000

    np.random.seed(42)

    # Generate tests for int64.
    treap_correctness_int64, treap_benchmark_int64 = create_treap_tests(np.int64)
    ok_int = treap_correctness_int64(correctness_n_ops)
    print("Treap correctness (int64):", ok_int)

    t0 = time.time()
    total_int = treap_benchmark_int64(benchmark_n_ops)
    t1 = time.time()
    print(f"Treap benchmark (int64): total={total_int}, time={t1 - t0:.4f}s")

    # Generate tests for float64.
    treap_correctness_float64, treap_benchmark_float64 = create_treap_tests(np.float64)
    ok_float = treap_correctness_float64(correctness_n_ops)
    print("Treap correctness (float64):", ok_float)

    t0 = time.time()
    total_float = treap_benchmark_float64(benchmark_n_ops)
    t1 = time.time()
    print(f"Treap benchmark (float64): total={total_float}, time={t1 - t0:.4f}s")
