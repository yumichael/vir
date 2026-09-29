"""Numeric contracts for exact kernels.

Compose array rank and element type: Vector[Index], Matrix[Coordinate], or
Array3D[Coordinate]. Use a concrete NumPy scalar such as np.float64 when precision
is fixed. Reserve Array[T] for APIs that support arbitrary ranks.

Index and Coordinate describe stored NumPy scalars; their Type counterparts are
scalar classes passed as dtype arguments or to kernel factories. Integer,
Floating, and Real describe arithmetic values that can also be Python scalars.

NumPy's scalar indexing overload returns Any. The inlined at1/at2/at3 accessors
narrow that boundary using the declared rank and element type, preserving native
float32 arithmetic. Use explicit slices such as array[i, :] for rows.
"""

from collections.abc import Callable
from typing import TYPE_CHECKING, TypeVar, cast

import numpy as np

from vir.core.base.jit import njit

# Kernel storage: indices/labels use signed integers; coordinates use floating point.
type Index = np.int32 | np.int64
type Coordinate = np.float32 | np.float64
type IndexType = type[Index]
type CoordinateType = type[Coordinate]

# Arithmetic parameters/results can mix Python and supported NumPy scalar values.
type Integer = int | Index | np.int8 | np.int16 | np.uint8 | np.uint16 | np.uint32 | np.uint64
type Floating = float | Coordinate
type Real = Integer | Floating

# Tie generic arithmetic inputs/results to one concrete scalar class. The supported
# classes cover Python int/float and the kernels' 32/64-bit signed/float arithmetic.
ArithmeticT = TypeVar('ArithmeticT', int, float, np.int32, np.int64, np.float32, np.float64)

# Rank contracts: prefer Vector/Matrix/Array3D whenever the rank is known.
# Elements must be NumPy scalar types; shapes carry integer dimensions rather than Any.
type Array[T: np.generic] = np.ndarray[tuple[int, ...], np.dtype[T]]
type Vector[T: np.generic] = np.ndarray[tuple[int], np.dtype[T]]
type Matrix[T: np.generic] = np.ndarray[tuple[int, int], np.dtype[T]]
type Array3D[T: np.generic] = np.ndarray[tuple[int, int, int], np.dtype[T]]

# The scalar ufunc overloads also return Any in NumPy's public stubs.
sqrt_scalar = cast(Callable[[Floating], Floating], np.sqrt)
rint_scalar = cast(Callable[[Floating], Floating], np.rint)
floor_scalar = cast(Callable[[Floating], Floating], np.floor)


@njit(inline='always')
def at1[T: np.generic](array: Vector[T], i: Integer) -> T:
    if TYPE_CHECKING:
        return cast(T, array[i])
    else:
        return array[i]


@njit(inline='always')
def at2[T: np.generic](array: Matrix[T], i: Integer, j: Integer) -> T:
    if TYPE_CHECKING:
        return cast(T, array[i, j])
    else:
        return array[i, j]


@njit(inline='always')
def at3[T: np.generic](array: Array3D[T], i: Integer, j: Integer, k: Integer) -> T:
    if TYPE_CHECKING:
        return cast(T, array[i, j, k])
    else:
        return array[i, j, k]
