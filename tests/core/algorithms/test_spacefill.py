import numpy as np

from tori.core.algorithms._vendor.hilbert import decode
from tori.core.algorithms.spacefill import (
    get_3d_corner_walk_free,
    get_3d_moore_walk,
    get_3d_moore_walk_free,
)


def test_3d_moore_walk_correctness(bits=2):
    dims = 3
    hilbert_walk = decode(np.arange((2 ** (bits - 1)) ** dims), dims, bits - 1)
    moore_walk = get_3d_moore_walk(dims, bits, hilbert_walk)
    n = len(moore_walk)
    assert len({tuple(item) for item in moore_walk}) == n
    for i in range(len(moore_walk)):
        a = moore_walk[i]
        b = moore_walk[(i + 1) % n]
        assert np.abs(a - b).sum() == 1


def test_3d_moore_walk_free_correctness(bits=2):
    dims = 3
    hilbert_walk = decode(np.arange((2 ** (bits - 1)) ** dims), dims, bits - 1)
    for field in range(2**8):
        flips = np.array([bool((field >> i) & 1) for i in range(8)], dtype=np.bool_)
        moore_walk = get_3d_moore_walk_free(dims, bits, hilbert_walk, flips)
        n = len(moore_walk)
        assert len({tuple(item) for item in moore_walk}) == n
        for i in range(len(moore_walk)):
            a = moore_walk[i]
            b = moore_walk[(i + 1) % n]
            assert np.abs(a - b).sum() == 1, f"Failed for flips {flips.astype(np.int64)} at index {i}: {a}, {b}"


def test_3d_corner_walk_free_correctness(bits=2):
    dims = 3
    hilbert_walk = decode(np.arange((2 ** (bits - 1)) ** dims), dims, bits - 1)
    for field in range(2**8):
        flips = np.array([bool((field >> i) & 1) for i in range(8)], dtype=np.bool_)
        corner_walk = get_3d_corner_walk_free(dims, bits, hilbert_walk, flips)
        n = len(corner_walk)
        assert len({tuple(item) for item in corner_walk}) == n, f"Failed for flips {flips.astype(np.int64)}"
        assert (corner_walk[0] == np.full(dims, 0)).all(), f"Failed for flips {flips.astype(np.int64)}"
        assert (corner_walk[-1] == np.full(dims, 2**bits - 1)).all(), f"Failed for flips {flips.astype(np.int64)}"
        for i in range(len(corner_walk) - 1):
            a = corner_walk[i]
            b = corner_walk[i + 1]
            assert np.abs(a - b).sum() == 1, f"Failed for flips {flips.astype(np.int64)} at index {i}: {a}, {b}"
