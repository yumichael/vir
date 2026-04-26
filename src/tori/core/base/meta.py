import numba as nb
from numba import njit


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


def safe_jitclass_instance_type(cls):
    """Safely get the Numba instance type, bypassing when JIT is disabled."""
    if nb.config.DISABLE_JIT:
        # When JIT is disabled, the spec is ignored anyway, so just return None.
        return None
    return cls.class_type.instance_type
