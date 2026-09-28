"""Array/scalar contracts for exact numeric kernels.

NumPy's scalar indexing overload returns Any. The inlined accessors narrow that
boundary using the array's declared dtype, and preserve native float32 arithmetic.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING, cast

import numpy as np
from numpy.typing import NDArray

from vir.core.base.jit import njit

type Coordinate = np.float32 | np.float64
type CoordinateType = type[np.float32] | type[np.float64]
type Real = float | np.float32 | np.float64
type Integer = int | np.int8 | np.int16 | np.int32 | np.int64 | np.uint8 | np.uint16 | np.uint32 | np.uint64
type IndexType = type[np.int32] | type[np.int64]
type IndexArray = NDArray[np.int32 | np.int64]
type FloatArray = NDArray[Coordinate]
type DoubleArray = NDArray[np.float64]
type IntArray = NDArray[np.int32]
type LongArray = NDArray[np.int64]

# The scalar ufunc overloads also return Any in NumPy's public stubs.
sqrt_scalar = cast(Callable[[Real], Real], np.sqrt)
rint_scalar = cast(Callable[[Real], Real], np.rint)
floor_scalar = cast(Callable[[Real], Real], np.floor)


@njit(inline='always')
def at1[T: np.generic](array: NDArray[T], i: Integer) -> T:
    if TYPE_CHECKING:
        return cast(T, array[i])
    else:
        return array[i]


@njit(inline='always')
def at2[T: np.generic](array: NDArray[T], i: Integer, j: Integer) -> T:
    if TYPE_CHECKING:
        return cast(T, array[i, j])
    else:
        return array[i, j]


@njit(inline='always')
def at3[T: np.generic](array: NDArray[T], i: Integer, j: Integer, k: Integer) -> T:
    if TYPE_CHECKING:
        return cast(T, array[i, j, k])
    else:
        return array[i, j, k]


@njit(inline='always')
def row2[T: np.generic](array: NDArray[T], i: Integer) -> NDArray[T]:
    if TYPE_CHECKING:
        return cast(NDArray[T], array[i])
    else:
        return array[i]
