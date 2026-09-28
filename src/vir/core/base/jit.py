"""Typed boundaries for the Numba operations used by maintained numeric indexes.

Numba 0.61 supplies no typing stubs. These protocols describe the small decorator
and type-construction surface used here; execution still uses Numba's own objects.
"""

from collections.abc import Callable, Sequence
from importlib import import_module
from typing import Protocol, cast, overload


class NumbaType(Protocol):
    def __getitem__(self, dimensions: slice | tuple[slice, ...]) -> 'NumbaType': ...


class _Config(Protocol):
    DISABLE_JIT: bool


class _Types(Protocol):
    pyobject: NumbaType


class _Numba(Protocol):
    int8: NumbaType
    int32: NumbaType
    int64: NumbaType
    uint8: NumbaType
    uint64: NumbaType
    float32: NumbaType
    float64: NumbaType
    boolean: NumbaType
    config: _Config
    types: _Types

    def from_dtype(self, dtype: object) -> NumbaType: ...
    def optional(self, value: NumbaType) -> NumbaType: ...


class _Nopython(Protocol):
    @overload
    def __call__[**P, R](self, function: Callable[P, R], /) -> Callable[P, R]: ...

    @overload
    def __call__[**P, R](self, *, inline: str = 'never') -> Callable[[Callable[P, R]], Callable[P, R]]: ...


class _JitClassDecorator(Protocol):
    def __call__[T](self, specification: Sequence[tuple[str, NumbaType]]) -> Callable[[type[T]], type[T]]: ...


class _ClassMetadata(Protocol):
    instance_type: NumbaType


class _CompiledClass(Protocol):
    class_type: _ClassMetadata


# Narrow casts at the external-library boundary preserve the signatures of decorated
# functions/classes without pretending that generated class metadata exists in Python mode.
nb = cast(_Numba, cast(object, import_module('numba')))
njit = cast(_Nopython, import_module('numba').njit)
jitclass = cast(_JitClassDecorator, import_module('numba.experimental').jitclass)


def instance_type(cls: object, *, optional: bool = False) -> NumbaType:
    if nb.config.DISABLE_JIT:
        return nb.types.pyobject
    result = cast(_CompiledClass, cls).class_type.instance_type
    return nb.optional(result) if optional else result
