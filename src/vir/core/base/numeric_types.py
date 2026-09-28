"""Array/scalar contracts for exact numeric kernels.

NumPy's scalar indexing overload returns Any. The inlined accessors narrow that
boundary using the array's declared dtype, and preserve native float32 arithmetic.
Use explicit slices such as array[i, :] for rows; NumPy types those directly.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING, TypeVar, cast

import numpy as np
from numpy.typing import NDArray

from vir.core.base.jit import njit

type Coordinate = np.float32 | np.float64
type CoordinateType = type[np.float32] | type[np.float64]
type Real = float | np.float32 | np.float64
type Integer = int | np.int8 | np.int16 | np.int32 | np.int64 | np.uint8 | np.uint16 | np.uint32 | np.uint64
type IndexType = type[np.int32] | type[np.int64]
ScalarT = TypeVar('ScalarT', int, float, np.int32, np.int64, np.float32, np.float64)
type Scalar = Integer | Real
# NumPy 2.5's NDArray uses Any for dimensions; every actual dimension is an int.
type Array[T: np.generic] = np.ndarray[tuple[int, ...], np.dtype[T]]
type Vector[T: np.generic] = np.ndarray[tuple[int], np.dtype[T]]
type Matrix[T: np.generic] = np.ndarray[tuple[int, int], np.dtype[T]]
type IndexArray = Array[np.int32 | np.int64]
type FloatArray = Array[Coordinate]
type DoubleArray = Array[np.float64]
type IntArray = Array[np.int32]
type LongArray = Array[np.int64]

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
