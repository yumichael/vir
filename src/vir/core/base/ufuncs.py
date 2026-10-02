"""Typed views of NumPy ufuncs, retaining the original objects for Numba.

Use ``from vir.core.base import ufuncs as uf`` for the operations exported here.
Each alias is a trusted typing boundary; callers need no casts or runtime wrappers.
Add signatures by actual promotion behavior and verify them in test_ufuncs.py.

These contracts cover default calls on the scalar types declared below and on
plain floating/integer ndarrays. Positive array ranks are preserved, 0-D arrays
produce scalars, and unknown ranks produce an array-or-scalar union. Subclasses
with custom __array_ufunc__ behavior require their own contracts. Options such as
out, dtype, and where need explicit signatures and tests before being exposed.
"""

from typing import Protocol, cast, overload

import numpy as np

from vir.core.base.numeric_types import Array, Floating, Integer, StandardFloat, StandardInt

__all__ = ['arctan2', 'cbrt', 'cos', 'exp', 'floor', 'hypot', 'log', 'log1p', 'rint', 'sign', 'sin', 'sqrt']

# float16 is also the result of passing a Python bool to floating unary ufuncs.
type _Float = np.float16 | StandardFloat
type _Real = _Float | StandardInt | np.bool_
# Python integers can select signed/unsigned loops or object arithmetic at large magnitudes.
type _IntegerResult = Integer | np.longlong | np.ulonglong | np.bool_


class _FloatUnary(Protocol):
    """Preserve floating precision; Python int/float promote to float64.

    Python's float annotation admits int and bool. Its result therefore includes
    bool's float16 result; the NumPy-scalar overload keeps exact dtype inference.
    """

    @overload
    def __call__(self, x: np.float16, /) -> np.float16: ...

    @overload
    def __call__(self, x: np.float32, /) -> np.float32: ...

    @overload
    def __call__(self, x: np.float64, /) -> np.float64: ...

    @overload
    def __call__(self, x: bool, /) -> np.float16: ...

    @overload
    def __call__(self, x: float, /) -> np.float64 | np.float16: ...

    @overload
    def __call__[S: tuple[int, *tuple[int, ...]], T: _Float](
        self, x: np.ndarray[S, np.dtype[T]], /
    ) -> np.ndarray[S, np.dtype[T]]: ...

    @overload
    def __call__[T: _Float](self, x: np.ndarray[tuple[()], np.dtype[T]], /) -> T: ...

    @overload
    def __call__[T: _Float](self, x: Array[T], /) -> Array[T] | T: ...


class _RealUnary(Protocol):
    """Preserve real scalar/array dtypes, including integer floor and sign.

    Python float annotations also admit int and bool, so the result includes
    their types. Large Python integers may select object loops returning int.
    sign raises for boolean inputs; floor preserves them. As with invalid numeric
    domains, a declared result type describes successful calls.
    """

    @overload
    def __call__(self, x: np.float16, /) -> np.float16: ...

    @overload
    def __call__(self, x: np.float32, /) -> np.float32: ...

    @overload
    def __call__(self, x: np.float64, /) -> np.float64: ...

    @overload
    def __call__(self, x: np.int32, /) -> np.int32: ...

    @overload
    def __call__(self, x: np.int64, /) -> np.int64: ...

    @overload
    def __call__(self, x: np.bool_, /) -> np.bool_: ...

    @overload
    def __call__(self, x: bool, /) -> np.bool_: ...

    @overload
    def __call__(self, x: int, /) -> _IntegerResult: ...

    @overload
    def __call__(self, x: float, /) -> np.float64 | _IntegerResult: ...

    @overload
    def __call__[S: tuple[int, *tuple[int, ...]], T: _Real](
        self, x: np.ndarray[S, np.dtype[T]], /
    ) -> np.ndarray[S, np.dtype[T]]: ...

    @overload
    def __call__[T: _Real](self, x: np.ndarray[tuple[()], np.dtype[T]], /) -> T: ...

    @overload
    def __call__[T: _Real](self, x: Array[T], /) -> Array[T] | T: ...


class _FloatBinary(Protocol):
    """Two floating scalars, respecting NumPy's weak Python scalar promotion.

    An argument annotated float may hold np.float64, which promotes a float32
    partner. Only explicitly typed NumPy inputs can promise an exact precision.
    """

    @overload
    def __call__(self, x: np.float64, y: Floating, /) -> np.float64: ...

    @overload
    def __call__(self, x: Floating, y: np.float64, /) -> np.float64: ...

    @overload
    def __call__(self, x: np.float32, y: np.float32, /) -> np.float32: ...

    @overload
    def __call__(self, x: np.float32, y: float, /) -> StandardFloat: ...

    @overload
    def __call__(self, x: float, y: np.float32, /) -> StandardFloat: ...

    @overload
    def __call__(self, x: bool, y: bool, /) -> np.float16: ...

    @overload
    def __call__(self, x: float, y: float, /) -> np.float64 | np.float16: ...


# NumPy's broad array overloads do not express these shape/dtype relationships.
# Erase that signature to object before asserting the tested protocol; both casts
# return the original ufunc, so Numba sees the same object as a direct NumPy call.
cbrt = cast(_FloatUnary, cast(object, np.cbrt))
hypot = cast(_FloatBinary, np.hypot)
sqrt = cast(_FloatUnary, cast(object, np.sqrt))
rint = cast(_FloatUnary, cast(object, np.rint))
log = cast(_FloatUnary, cast(object, np.log))
log1p = cast(_FloatUnary, cast(object, np.log1p))
exp = cast(_FloatUnary, cast(object, np.exp))
sin = cast(_FloatUnary, cast(object, np.sin))
cos = cast(_FloatUnary, cast(object, np.cos))
floor = cast(_RealUnary, cast(object, np.floor))
sign = cast(_RealUnary, cast(object, np.sign))
arctan2 = cast(_FloatBinary, np.arctan2)
