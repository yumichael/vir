"""Tests for the array-backed binary heap jitclass.

PYTEST_DONT_REWRITE
"""

# pytest's assertion rewriter mangles `assert` statements in ways numba's
# nopython mode can't compile. The PYTEST_DONT_REWRITE directive above keeps
# this module's source intact so the njit closures below compile cleanly.
from collections.abc import MutableSequence
from functools import cache
from typing import TYPE_CHECKING, cast

import numba as nb
import numpy as np
import pytest

from vir.core.base.jit import from_dtype, typed_list
from vir.core.base.numeric_types import at1
from vir.core.structures.priority_queue import (
    get_array_heap_1d_items_jitclass_indirect as get_array_heap_1d_items_jitclass,
)


@nb.njit
def make_item_int64():
    """Return a 1D np.array[int64] with a random int in [-1000,1000)."""
    return np.array([np.random.randint(-1000, 1000)], dtype=np.int64)


@nb.njit
def make_item_float64():
    """Return a 1D np.array[float64] with a random float in [-1000,1000)."""
    return np.array([2000.0 * np.random.random() - 1000.0], dtype=np.float64)


@cache
def create_heap_tests(data_type: type[np.int64] | type[np.float64]):
    """
    A factory function (decorated with @cache) that:
      1) Creates a specialized heap jitclass based on `data_type`.
      2) Chooses the right random item generator and typed-list type.
      3) Defines two nopython-mode functions:
         - correctness_test(n_ops: int) -> bool
         - benchmark_test(n_ops: int) -> (int or float)
      4) Returns them as a tuple (correctness_test, benchmark_test).

    Usage:
        correctness_fn, benchmark_fn = create_heap_tests(nb.int64)
        ok = correctness_fn(2000)
        total = benchmark_fn(100_000)
        ...
    """

    # 1) Create the specialized jitclass
    HeapClass = get_array_heap_1d_items_jitclass(data_type)

    # 2) Decide which item-maker to use and what typed-list element type to use for the oracle
    if data_type == np.int64:
        make_item = make_item_int64
    elif data_type == np.float64:
        make_item = make_item_float64
    else:
        raise TypeError("Unsupported data_type; use np.int64 or np.float64")
    list_dtype = from_dtype(np.dtype(data_type))

    @nb.njit
    def correctness_test(n_ops: int) -> bool:
        """
        Performs random correctness testing by comparing each heap operation
        to a naive 'oracle' that stores items in ascending order (typed list).
        Returns True if all checks pass, otherwise False.
        """
        ds = HeapClass(n_ops + 10, 1)  # positional args
        if TYPE_CHECKING:
            # The Numba element type is fixed by this factory's data_type.
            oracle = cast(MutableSequence[np.int64 | np.float64], typed_list.empty_list(list_dtype))
        else:
            oracle = typed_list.empty_list(list_dtype)

        for _ in range(n_ops):
            op = np.random.randint(0, 3)
            if op == 0:
                # heappush
                if ds.size < ds.capacity:
                    val = make_item()
                    ds.heappush(val)
                    # Insert at1(val, 0) in ascending order in oracle
                    inserted = False
                    for i in range(len(oracle)):
                        if oracle[i] > at1(val, 0):
                            oracle.insert(i, at1(val, 0))
                            inserted = True
                            break
                    if not inserted:
                        oracle.append(at1(val, 0))

            elif op == 1:
                # heappop
                if ds.size > 0:
                    got = ds.heappop()
                    if len(oracle) == 0:
                        return False
                    ref = oracle[0]
                    del oracle[0]
                    if at1(got, 0) != ref:
                        return False

            else:
                # heappeek
                if ds.size > 0:
                    got = ds.heappeek()
                    if len(oracle) == 0:
                        return False
                    if at1(got, 0) != oracle[0]:
                        return False

        # Final length check
        return ds.size == len(oracle)

    @nb.njit
    def benchmark_test(n_ops: int):
        """
        Performs random heappush, heappop, heappeek operations in nopython mode,
        measuring performance. Returns a sum (int or float) so the compiler
        cannot optimize the loop away.
        """
        ds = HeapClass(n_ops + 5, 1)
        total = 0

        for _ in range(n_ops):
            op = np.random.randint(0, 3)
            if op == 0:
                # heappush
                if ds.size < ds.capacity:
                    val = make_item()
                    ds.heappush(val)
            elif op == 1:
                # heappop
                if ds.size > 0:
                    got = ds.heappop()
                    total += at1(got, 0)
            else:
                # heappeek
                if ds.size > 0:
                    got = ds.heappeek()
                    total += at1(got, 0)

        return total

    # Return both jitted functions from the factory
    return correctness_test, benchmark_test


# ---------------------------------------------------------------------
# Pytest entry points
# ---------------------------------------------------------------------
DATA_TYPES = [
    pytest.param(np.int64, id='int64'),
    pytest.param(np.float64, id='float64'),
]


@pytest.mark.parametrize('data_type', DATA_TYPES)
def test_correctness(data_type: type[np.int64] | type[np.float64]):
    correctness, _ = create_heap_tests(data_type)
    np.random.seed(42)
    assert correctness(500)


@pytest.mark.large
@pytest.mark.parametrize('data_type', DATA_TYPES)
def test_correctness_large(data_type: type[np.int64] | type[np.float64]):
    correctness, _ = create_heap_tests(data_type)
    np.random.seed(42)
    assert correctness(100_000)


@pytest.mark.large
@pytest.mark.parametrize('data_type', DATA_TYPES)
def run_benchmark(data_type: type[np.int64] | type[np.float64]):  # Not really a test
    _, benchmark = create_heap_tests(data_type)
    np.random.seed(42)
    _ = benchmark(1_000_000)


# ---------------------------------------------------------------------
# USAGE EXAMPLE
# ---------------------------------------------------------------------
if __name__ == "__main__":
    import time

    correctness_n_ops = 1000
    benchmark_n_ops = 1_000_000

    # Set seed for reproducibility
    np.random.seed(42)

    # 1) Get int64 test functions
    correctness_int64, benchmark_int64 = create_heap_tests(np.int64)

    # 2) Run correctness for int64
    ok_int = correctness_int64(correctness_n_ops)
    print("Heap correctness int64:", ok_int)

    # 3) Run benchmark for int64
    t0 = time.time()
    sum_int = benchmark_int64(benchmark_n_ops)
    t1 = time.time()
    print(f"Heap benchmark int64 sum={sum_int}, time={t1 - t0:.4f}s")

    # 4) Similarly for float64
    correctness_float64, benchmark_float64 = create_heap_tests(np.float64)

    ok_float = correctness_float64(correctness_n_ops)
    print("Heap correctness float64:", ok_float)

    t0 = time.time()
    sum_float = benchmark_float64(benchmark_n_ops)
    t1 = time.time()
    print(f"Heap benchmark float64 sum={sum_float}, time={t1 - t0:.4f}s")
