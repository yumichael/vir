"""Shared randomized quickselect for k-d tree construction."""

import numpy as np
from numba import njit


@njit(inline='always')
def _less_than(v1, l1, v2, l2):
    """Lexicographical comparison for stable partitioning in clusters."""
    if v1 < v2:
        return True
    if v1 == v2:
        return l1 < l2
    return False


@njit
def _partition(indices, vals, labels, left, right, pivot_idx):
    pivot_val = vals[pivot_idx]
    pivot_label = labels[indices[pivot_idx]]

    # Move pivot to end
    indices[pivot_idx], indices[right] = indices[right], indices[pivot_idx]
    vals[pivot_idx], vals[right] = vals[right], vals[pivot_idx]

    store_idx = left
    for i in range(left, right):
        if _less_than(vals[i], labels[indices[i]], pivot_val, pivot_label):
            indices[i], indices[store_idx] = indices[store_idx], indices[i]
            vals[i], vals[store_idx] = vals[store_idx], vals[i]
            store_idx += 1

    indices[store_idx], indices[right] = indices[right], indices[store_idx]
    vals[store_idx], vals[right] = vals[right], vals[store_idx]
    return store_idx


@njit
def quickselect_indices(indices, vals, labels, k):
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
