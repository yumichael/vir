"""Exercise the L3 constructor through a compiled caller, as used by growth."""

import numba as nb
import numpy as np
import pytest


@pytest.mark.parametrize('scan_factor', [0, 32])
def test_compiled_constructor(scan_factor):
    from allrgb_pixel_l3_growth import pixel_factory

    create = pixel_factory(scan_factor)

    @nb.njit
    def query():
        index = create(16, 16)
        index[154] = np.array([9, 10], np.int32)
        index[28] = np.array([1, 12], np.int32)
        first = index.nearest_lp(np.zeros(2, np.int32), 3.0)[0]
        index.remove(first)
        second = index.nearest_lp(np.zeros(2, np.int32), 3.0)[0]
        return first, second

    assert query() == (28, 154)
