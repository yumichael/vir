import random
from collections.abc import Iterable
from typing import TYPE_CHECKING, cast

import numpy as np
from numba import njit

from vir.core.base.numeric_types import Real, RealSequence


def get_human_readable_time_delta(seconds: float) -> str:
    minutes, seconds = divmod(seconds, 60)
    return f'{int(minutes)}m{seconds:.1f}s'


@njit(inline='always')
def stringify_1d_array(array: Iterable[object]) -> str:
    return '[' + ', '.join([str(entry) for entry in array]) + ']'


@njit(inline='always')
def array_is_less(a: RealSequence, b: RealSequence) -> bool:
    """
    Compare two arrays element-by-element.
    Return True if 'a' is lexicographically less than 'b';
    False otherwise.
    """
    m = len(a)
    for i in range(m):
        if TYPE_CHECKING:
            # Scalar ndarray indexing erases its element type in NumPy stubs.
            left, right = cast(Real, a[i]), cast(Real, b[i])
        else:
            left, right = a[i], b[i]
        if left < right:
            return True
        elif left > right:
            return False
    # They are equal
    return False


@njit
def _set_seed_njit(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)


def set_seed(seed: int) -> None:
    _set_seed_njit(seed)
    np.random.seed(seed)
    random.seed(seed)
