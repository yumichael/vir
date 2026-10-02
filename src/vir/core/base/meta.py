from collections.abc import Callable
from functools import cache as _cache
from typing import ClassVar, Protocol, cast, override

from numba import njit
from numba.core.types import Type as NumbaType

from vir.core.base.jit import instance_type


def cache[F: Callable[..., object]](function: F) -> F:
    """Cache calls while retaining a generic factory's full callable signature."""
    return cast(F, _cache(function))


def null(*_args: object, **_kwargs: object) -> None:
    return None


@njit
def null_njit(*_args: object) -> None:
    return None


def closure[T](f: Callable[[], T]) -> T:
    """Decorator: immediately calls the decorated callable with no arguments."""
    return f()


class _Named(Protocol):
    __name__: str


def inside[T: _Named](cls: object, name: str | None = None) -> Callable[[T], T]:
    """Decorator: sets the decorated object as an attribute of cls."""

    def put_inside(a: T) -> T:
        nonlocal name
        name = name if name is not None else a.__name__
        setattr(cls, name, a)
        return a

    return put_inside


class Singleton(type):
    _instances: ClassVar[dict[Singleton, object]] = {}

    @override
    def __call__(cls, *args: object, **kwargs: object) -> object:
        if cls not in cls._instances:
            cls._instances[cls] = cast(object, super().__call__(*args, **kwargs))
        return cls._instances[cls]


class Stop(BaseException):
    """Raise to interrupt interactive notebook work."""

    pass


def validate_instance(value: object, expected: type | tuple[type, ...], message: str) -> None:
    """Validate public inputs at runtime, including calls from untyped Python."""
    if not isinstance(value, expected):
        raise TypeError(message)


def safe_jitclass_instance_type(cls: object) -> NumbaType:
    """Get the compiled instance type or the Python-mode placeholder."""
    return instance_type(cls)
