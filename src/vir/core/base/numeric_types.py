"""Numeric contracts for exact kernels.

Compose array rank and element type: Vector[StandardInt], Matrix[StandardFloat],
or Array3D[StandardFloat]. Use a concrete NumPy scalar such as np.float64 when
precision is fixed. Reserve Array[T] for APIs that support arbitrary ranks.

StandardInt and StandardFloat describe 32/64-bit signed integer and floating-point
NumPy scalars. Their Type counterparts are scalar classes passed as dtype
arguments or to kernel factories. Integer, Floating, and Real describe arithmetic
values that can also be Python scalars.

NumPy's scalar indexing overload returns Any. The inlined at1/at2/at3 accessors
narrow that boundary using the declared rank and element type, preserving native
float32 arithmetic. Use explicit slices such as array[i, :] for rows.
"""

from collections.abc import Iterator
from typing import TYPE_CHECKING, TypeVar, cast

import numpy as np
from numpy.typing import ArrayLike

from vir.core.base.jit import njit

# Standard NumPy scalar families for kernels supporting either 32-bit or 64-bit storage.
type StandardInt = np.int32 | np.int64
type StandardFloat = np.float32 | np.float64
type StandardIntType = type[StandardInt]
type StandardFloatType = type[StandardFloat]

# Arithmetic parameters/results can mix Python and supported NumPy scalar values.
type Integer = int | StandardInt | np.int8 | np.int16 | np.uint8 | np.uint16 | np.uint32 | np.uint64
type Floating = float | np.float16 | StandardFloat
type Real = Integer | Floating

# Tie generic arithmetic inputs/results to one concrete scalar class. The supported
# classes cover Python int/float and the kernels' 32/64-bit signed/float arithmetic.
ArithmeticT = TypeVar('ArithmeticT', int, float, np.int32, np.int64, np.float32, np.float64)

# Rank contracts: prefer Vector/Matrix/Array3D whenever the rank is known.
# Elements must be NumPy scalar types; shapes carry integer dimensions rather than Any.
type Array[T: np.generic] = np.ndarray[tuple[int, ...], np.dtype[T]]
type Vector[T: np.generic] = np.ndarray[tuple[int], np.dtype[T]]
type RealSequence = tuple[Real, ...] | list[Real] | Vector[StandardInt | StandardFloat]

type Matrix[T: np.generic] = np.ndarray[tuple[int, int], np.dtype[T]]
type Array3D[T: np.generic] = np.ndarray[tuple[int, int, int], np.dtype[T]]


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


@njit(inline='always')
def array_value(value: RealSequence) -> ArrayLike:
    """Expose numeric rows to NumPy setters, including mixed Python/NumPy scalars."""
    if TYPE_CHECKING:
        # ArrayLike's nested-sequence union separates Python and NumPy scalars.
        return cast(ArrayLike, value)
    else:
        return value


def iter_scalars[T: np.generic](array: Vector[T]) -> Iterator[T]:
    """Iterate a vector without losing its scalar type in NumPy's iteration stubs."""
    for i in range(len(array)):
        yield at1(array, i)
