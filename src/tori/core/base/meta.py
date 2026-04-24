import collections
from functools import reduce, wraps
from itertools import chain

from numba import njit

# ── Simple sentinels and primitives ─────────────────────────────────────────

null = lambda *args, **kwargs: None
null_njit = njit(lambda *args: None)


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
    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]


class Stop(BaseException):
    """Raise to interrupt interactive notebook work."""

    pass
