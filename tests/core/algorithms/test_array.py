"""Walk operations preserve one-dimensional and image array shapes."""

import math

import numpy as np
import pytest

from vir.core.algorithms.array import set_walk, walk_along


@pytest.mark.parametrize('shape', [(5,), (2, 3), (2, 3, 2)])
def test_walk_operations_preserve_dimensions(shape: tuple[int, ...]):
    size = math.prod(shape[:2])
    walk = np.arange(size - 1, -1, -1, dtype=np.int64)
    source = np.arange(math.prod(shape), dtype=np.int64).reshape(shape)
    output = np.empty_like(source)
    walk_along(source, output, walk, step=1)
    expected = np.empty_like(source)
    source_rows = source.reshape((size, *shape[2:]))
    expected_rows = expected.reshape((size, *shape[2:]))
    expected_rows[walk] = source_rows[np.roll(walk, 1)]
    np.testing.assert_array_equal(output, expected)

    set_walk(output, walk)
    values = np.arange(size, dtype=np.int64).reshape((size,) + (1,) * len(shape[2:]))
    expected_rows[walk] = values
    np.testing.assert_array_equal(output, expected)
