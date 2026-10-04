import random
from collections.abc import Iterable
from typing import TYPE_CHECKING, cast

import numpy as np
from numba import njit
from numba.extending import register_jitable

from vir.core.base.numeric_types import Real, RealSequence


def get_human_readable_time_delta(seconds: float) -> str:
    minutes, seconds = divmod(seconds, 60)
    return f'{int(minutes)}m{seconds:.1f}s'


@njit(inline='always')
def stringify_1d_array(array: Iterable[object]) -> str:
    return '[' + ', '.join([str(entry) for entry in array]) + ']'


@register_jitable(inline="always")
def lexicographic_is_less(a: RealSequence, b: RealSequence) -> bool:
    assert len(a) == len(b)

    for i in range(len(a)):
        if TYPE_CHECKING:
            left = cast(Real, a[i])
            right = cast(Real, b[i])
        else:
            left = a[i]
            right = b[i]

        if left < right:
            return True
        if left > right:
            return False

    return False


@njit
def _set_seed_njit(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)


def set_seed(seed: int) -> None:
    _set_seed_njit(seed)
    np.random.seed(seed)
    random.seed(seed)
