import random

import numpy as np
from numba import njit


def get_human_readable_time_delta(seconds):
    minutes, seconds = divmod(seconds, 60)
    return f'{int(minutes)}m{seconds:.1f}s'


@njit(inline='always')
def stringify_1d_array(array):
    return '[' + ', '.join([str(entry) for entry in array]) + ']'


@njit(inline='always')
def array_is_less(a, b):
    """
    Compare two arrays element-by-element.
    Return True if 'a' is lexicographically less than 'b';
    False otherwise.
    """
    m = len(a)
    for i in range(m):
        if a[i] < b[i]:
            return True
        elif a[i] > b[i]:
            return False
    # They are equal
    return False


@njit
def _set_seed_njit(seed):
    random.seed(seed)
    np.random.seed(seed)


def set_seed(seed):
    _set_seed_njit(seed)
    np.random.seed(seed)
    random.seed(seed)
