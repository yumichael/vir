from collections.abc import Iterable
from math import ceil, floor
from typing import TYPE_CHECKING, SupportsAbs, cast

import numpy as np
from numba import njit

from vir.core.base.numeric_types import Scalar, ScalarT

type Pair[T] = tuple[T, T]


@njit(inline='always')
def add_2d(a: Iterable[ScalarT], b: Iterable[ScalarT]) -> Pair[ScalarT]:
    a0, a1 = a
    b0, b1 = b
    return a0 + b0, a1 + b1


@njit(inline='always')
def sub_2d(a: Iterable[ScalarT], b: Iterable[ScalarT]) -> Pair[ScalarT]:
    a0, a1 = a
    b0, b1 = b
    return a0 - b0, a1 - b1


@njit(inline='always')
def mul_2d(a: Iterable[ScalarT], b: Iterable[ScalarT]) -> Pair[ScalarT]:
    a0, a1 = a
    b0, b1 = b
    return a0 * b0, a1 * b1


@njit(inline='always')
def div_2d(a: Iterable[ScalarT], b: Iterable[ScalarT]) -> Pair[ScalarT | float]:
    a0, a1 = a
    b0, b1 = b
    return a0 / b0, a1 / b1


@njit(inline='always')
def powscalar_2d(a: Iterable[ScalarT], p: ScalarT | int | float) -> Pair[ScalarT | float | complex]:
    a0, a1 = a
    if TYPE_CHECKING:
        # Python's power overloads return Any for variable exponents.
        return cast(Pair[ScalarT | float | complex], (a0**p, a1**p))
    else:
        return a0**p, a1**p


@njit(inline='always')
def floordivscalar_2d(a: Iterable[ScalarT], s: ScalarT) -> Pair[ScalarT]:
    a0, a1 = a
    return a0 // s, a1 // s


@njit(inline='always')
def divscalar_2d(a: Iterable[ScalarT], s: ScalarT) -> Pair[ScalarT | float]:
    a0, a1 = a
    return a0 / s, a1 / s


@njit(inline='always')
def mod_2d(a: Iterable[ScalarT], b: Iterable[ScalarT]) -> Pair[ScalarT]:
    a0, a1 = a
    b0, b1 = b
    return a0 % b0, a1 % b1


@njit(inline='always')
def neg_2d(a: Iterable[ScalarT]) -> Pair[ScalarT]:
    a0, a1 = a
    return -a0, -a1


@njit(inline='always')
def mulscalar_2d(a: Iterable[ScalarT], s: ScalarT) -> Pair[ScalarT]:
    a0, a1 = a
    return a0 * s, a1 * s


@njit(inline='always')
def addscalar_2d(a: Iterable[ScalarT], c: ScalarT) -> Pair[ScalarT]:
    a0, a1 = a
    return a0 + c, a1 + c


@njit(inline='always')
def subscalar_2d(a: Iterable[ScalarT], c: ScalarT) -> Pair[ScalarT]:
    a0, a1 = a
    return a0 - c, a1 - c


@njit(inline='always')
def abs_2d[T](a: Iterable[SupportsAbs[T]]) -> Pair[T]:
    a0, a1 = a
    return abs(a0), abs(a1)


@njit(inline='always')
def floor_2d(a: Iterable[Scalar]) -> Pair[int]:
    a0, a1 = a
    return floor(a0), floor(a1)


@njit(inline='always')
def ceil_2d(a: Iterable[Scalar]) -> Pair[int]:
    a0, a1 = a
    return ceil(a0), ceil(a1)


@njit(inline='always')
def round_2d(a: Iterable[Scalar]) -> Pair[int]:
    a0, a1 = a
    return round(a0), round(a1)


@njit(inline='always')
def int_2d(a: Iterable[Scalar]) -> Pair[int]:
    a0, a1 = a
    return int(a0), int(a1)


@njit(inline='always')
def float_2d(a: Iterable[Scalar]) -> Pair[float]:
    a0, a1 = a
    return float(a0), float(a1)


@njit(inline='always')
def bool_2d(a: Iterable[Scalar]) -> Pair[bool]:
    a0, a1 = a
    return bool(a0), bool(a1)


@njit(inline='always')
def eq_2d(a: Iterable[ScalarT], b: Iterable[ScalarT]) -> bool | np.bool_:
    a0, a1 = a
    b0, b1 = b
    return a0 == b0 and a1 == b1
