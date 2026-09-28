from numba import njit
from numba.core.types import Type as NumbaType

from vir.core.base.jit import instance_type


def null(*args, **kwargs):
    return None


@njit
def null_njit(*args):
    return None


def closure(f):
    """Decorator: immediately calls the decorated callable with no arguments."""
    return f()


def inside(cls, name=None):
    """Decorator: sets the decorated object as an attribute of cls."""

    def put_inside(a):
        nonlocal name
        name = name if name is not None else a.__name__
        setattr(cls, name, a)
        return a

    return put_inside


class Singleton(type):
    _instances = {}  # noqa: RUF012

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class Stop(BaseException):
    """Raise to interrupt interactive notebook work."""

    pass


def safe_jitclass_instance_type(cls: object) -> NumbaType:
    """Get the compiled instance type or the Python-mode placeholder."""
    return instance_type(cls)
