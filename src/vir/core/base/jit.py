"""Numba exports and the remaining boundary for untyped jitclass metadata."""

from collections.abc import Callable, Sequence
from importlib import import_module
from typing import Protocol, cast

from numba import njit as njit
from numba.core import types as types
from numba.core.types import Type as NumbaType
from numpy.typing import DTypeLike


class _Config(Protocol):
    DISABLE_JIT: bool


# These attributes are populated dynamically; from_dtype's upstream numeric
# overloads currently refer to missing types in numba.np.types.
config = cast(_Config, cast(object, import_module('numba.core.config')))
from_dtype = cast(Callable[[DTypeLike], NumbaType], import_module('numba').from_dtype)


class _JitClassDecorator(Protocol):
    def __call__[T](self, specification: Sequence[tuple[str, NumbaType]]) -> Callable[[type[T]], type[T]]: ...


class _ClassMetadata(Protocol):
    instance_type: NumbaType


class _CompiledClass(Protocol):
    class_type: _ClassMetadata


# Numba ships types for njit and scalar types, but jitclass is still untyped.
jitclass = cast(_JitClassDecorator, import_module('numba.experimental').jitclass)


def instance_type(cls: object, *, optional: bool = False) -> NumbaType:
    if config.DISABLE_JIT:
        return types.pyobject
    result = cast(_CompiledClass, cls).class_type.instance_type
    return types.Optional(result) if optional else result
