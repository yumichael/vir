"""Numeric contracts for exact kernels.

Compose array rank and element type: Vector[StandardInt], Matrix[StandardFloat],
or Array3D[StandardFloat]. Use a concrete NumPy scalar such as np.float64 when
precision is fixed. Reserve Array[T] for APIs that support arbitrary ranks.

StandardInt and StandardFloat describe 32/64-bit signed integer and floating-point
NumPy scalars. Their Type counterparts are scalar classes passed as dtype
arguments or to kernel factories. Integer, Floating, and Real describe arithmetic
values that can also be Python scalars.

NumPy's scalar indexing overload returns Any. The at1/at2/at3 accessors infer
scalar types from array dtypes while preserving ordinary NumPy indexing in Python.
Numba inlines them inside compiled callers; boxing occurs only when the outer
compiled caller returns to Python. Use explicit slices such as array[i, :] for rows.
at1 also accepts ordinary Python sequences and infers their element type.
Object-dtype arrays yield their stored Python objects, so their result type is object.
"""

from collections.abc import Iterable, Iterator, Sequence
from typing import TYPE_CHECKING, TypeGuard, TypeVar, cast, overload

import numpy as np
from numpy.typing import ArrayLike

from vir.core.base.jit import register_jitable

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

# Scalar dtype families whose indexing returns a NumPy scalar. Object dtype returns
# arbitrary stored Python objects and uses the conservative accessor overloads.
type NumpyScalar = np.number | np.bool_ | np.flexible | np.datetime64 | np.timedelta64

# Rank contracts: prefer Vector/Matrix/Array3D whenever the rank is known.
# Elements must be NumPy scalar types; shapes carry integer dimensions rather than Any.
type Array[T: np.generic] = np.ndarray[tuple[int, ...], np.dtype[T]]
type Vector[T: np.generic] = np.ndarray[tuple[int], np.dtype[T]]
type RealSequence = tuple[Real, ...] | list[Real] | Vector[StandardInt | StandardFloat]

type Matrix[T: np.generic] = np.ndarray[tuple[int, int], np.dtype[T]]
type Array3D[T: np.generic] = np.ndarray[tuple[int, int, int], np.dtype[T]]


def has_shape[S: tuple[int, ...], T: np.generic](array: Array[T], shape: S) -> TypeGuard[np.ndarray[S, np.dtype[T]]]:
    """Check exact dimensions and narrow shape while preserving the inferred dtype.

    A mismatch does not exclude the same rank with different dimension lengths,
    so only successful checks narrow the type.
    """
    return array.shape == shape


@overload
def at1[T: NumpyScalar](array: Vector[T], i: Integer) -> T: ...


@overload
def at1[T](array: Sequence[T], i: Integer) -> T: ...


@overload
def at1(array: Vector[np.generic], i: Integer) -> object: ...


@register_jitable(inline='always')
def at1(array: Vector[np.generic] | Sequence[object], i: Integer) -> object:
    if TYPE_CHECKING:
        # Sequence stubs require int; NumPy integers implement Python's indexing protocol.
        return cast(object, array[cast(int, i)])
    else:
        return array[i]


@overload
def at2[T: NumpyScalar](array: Matrix[T], i: Integer, j: Integer) -> T: ...


@overload
def at2(array: Matrix[np.generic], i: Integer, j: Integer) -> object: ...


@register_jitable(inline='always')
def at2(array: Matrix[np.generic], i: Integer, j: Integer) -> object:
    if TYPE_CHECKING:
        return cast(object, array[i, j])
    else:
        return array[i, j]


@overload
def at3[T: NumpyScalar](array: Array3D[T], i: Integer, j: Integer, k: Integer) -> T: ...


@overload
def at3(array: Array3D[np.generic], i: Integer, j: Integer, k: Integer) -> object: ...


@register_jitable(inline='always')
def at3(array: Array3D[np.generic], i: Integer, j: Integer, k: Integer) -> object:
    if TYPE_CHECKING:
        return cast(object, array[i, j, k])
    else:
        return array[i, j, k]


@register_jitable(inline='always')
def array_value(value: RealSequence) -> ArrayLike:
    """Expose numeric rows to NumPy setters, including mixed Python/NumPy scalars."""
    if TYPE_CHECKING:
        # ArrayLike's nested-sequence union separates Python and NumPy scalars.
        return cast(ArrayLike, value)
    else:
        return value


@overload
def iter_scalars[T: NumpyScalar](array: Vector[T]) -> Iterator[T]: ...


@overload
def iter_scalars(array: Vector[np.generic]) -> Iterator[object]: ...


# Array iterators cannot be returned through a C wrapper; compiled callers inline this function.
@register_jitable(inline="always", no_cfunc_wrapper=True)
def iter_scalars(array: Vector[np.generic]) -> Iterator[object]:
    """Preserve native iteration and infer NumPy scalar types from the dtype.

    Other dtypes yield objects: in particular, object arrays return their stored
    Python objects rather than instances of np.object_.
    """
    if TYPE_CHECKING:
        return iter(cast(Iterable[object], array))
    else:
        return iter(array)
