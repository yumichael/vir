"""Shared randomized quickselect for k-d tree construction."""

import numpy as np
from numba import njit

from vir.core.base.numeric_types import Integer, Real, StandardFloat, StandardInt, Vector, at1


@njit(inline='always')
def _less_than(v1: Real, l1: Integer, v2: Real, l2: Integer):
    """Lexicographical comparison for stable partitioning in clusters."""
    if v1 < v2:
        return True
    if v1 == v2:
        return l1 < l2
    return False


@njit
def _partition(
    indices: Vector[StandardInt],
    vals: Vector[StandardFloat | StandardInt],
    labels: Vector[StandardInt],
    left: Integer,
    right: Integer,
    pivot_idx: Integer,
) -> Integer:
    pivot_val = at1(vals, pivot_idx)
    pivot_label = at1(labels, at1(indices, pivot_idx))

    # Move pivot to end
    indices[pivot_idx], indices[right] = indices[right], indices[pivot_idx]
    vals[pivot_idx], vals[right] = vals[right], vals[pivot_idx]

    store_idx = left
    for i in range(left, right):
        if _less_than(at1(vals, i), at1(labels, at1(indices, i)), pivot_val, pivot_label):
            indices[i], indices[store_idx] = indices[store_idx], indices[i]
            vals[i], vals[store_idx] = vals[store_idx], vals[i]
            store_idx += 1

    indices[store_idx], indices[right] = indices[right], indices[store_idx]
    vals[store_idx], vals[right] = vals[right], vals[store_idx]
    return store_idx


@njit
def quickselect_indices(
    indices: Vector[StandardInt], vals: Vector[StandardFloat | StandardInt], labels: Vector[StandardInt], k: Integer
) -> None:
    """Partition indices and corresponding values in place, breaking ties by labels[indices]."""
    left, right = 0, len(indices) - 1
    while True:
        if left == right:
            return
        # TODO Use a Generator for rng when a future numba version supports it better with jitclass use
        pivot_idx = np.random.randint(left, right + 1)
        pivot_idx = _partition(indices, vals, labels, left, right, pivot_idx)
        if k == pivot_idx:
            return
        elif k < pivot_idx:
            right = pivot_idx - 1
        else:
            left = pivot_idx + 1
