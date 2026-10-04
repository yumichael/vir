"""Specialized grid interfaces match their fixed-rank Numba storage."""

from typing import assert_type

import numpy as np
import pytest

from vir.core.base.numeric_types import StandardIntType
from vir.core.structures.grid.grid import get_grid_2d_jitclass, get_grid_3d_jitclass
from vir.systems.rainbow_smoke_runtime.canvas import GrowthCanvas


def canvas_shape(canvas: GrowthCanvas) -> tuple[int, int]:
    return canvas.shape


@pytest.mark.parametrize('dtype', [np.int32, np.int64])
def test_specialized_grid_shape_interfaces(dtype: StandardIntType):
    grid2 = get_grid_2d_jitclass(dtype)((2, 3), 4)
    assert_type(grid2.shape, tuple[int, int])
    assert canvas_shape(grid2) == (2, 3)
    assert grid2.get_coordinates(5) == (1, 2)
    assert grid2.flatten_index((1, 2)) == 5

    grid3 = get_grid_3d_jitclass(dtype)((2, 3, 4), 6)
    assert_type(grid3.shape, tuple[int, int, int])
    assert grid3.shape == (2, 3, 4)
    assert grid3.unflatten_index(23) == (1, 2, 3)
    assert grid3.flatten_index((1, 2, 3)) == 23
