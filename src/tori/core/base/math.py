import random

import numpy as np
from numba import njit

tau = np.pi * 2

cardinal_directions = np.asarray(((1, 0), (0, 1), (-1, 0), (0, -1)))
ordinal_directions = np.asarray(((1, 1), (1, -1), (-1, 1), (-1, -1)))
all_directions = np.concatenate((cardinal_directions, ordinal_directions))

null_njit = njit(lambda *args: None)


@njit(inline='always')
def is_power_of_two(n):
    return (n & (n - 1)) == 0 and n > 0


@njit(inline='always')
def highest_power_of_2_dividing(n):
    return n & (~(n - 1))


@njit(inline='always')
def identity(x):
    return x


@njit(inline='always')
def prod_njit(a):
    assert len(a) >= 1
    out = a[0]
    for i in range(1, len(a)):
        out *= a[i]
    return out


@njit
def invert_permutation(permutation):
    inverse = np.empty_like(permutation)
    for i in range(len(permutation)):
        inverse[permutation[i]] = i
    return inverse


def get_primes_up_to(prime_at_most):
    prime_flags = [True] * (prime_at_most + 1)
    prime_flags[0] = prime_flags[1] = False
    for i in range(2, int(prime_at_most**0.5) + 1):
        prime_flags[i * i : prime_at_most + 1 : i] = [False] * len(
            prime_flags[i * i : prime_at_most + 1 : i]
        )
    return [i for i in range(prime_at_most + 1) if prime_flags[i]]


def get_human_readable_time_delta(seconds):
    minutes, seconds = divmod(seconds, 60)
    return f'{int(minutes)}m{seconds:.1f}s'


def sawtooth(array):
    return 1.0 - np.abs(1.0 - 2.0 * array)


@njit(inline='always')
def stringify_1d_array(array):
    return '[' + ', '.join([str(entry) for entry in array]) + ']'


@njit
def _set_seed_njit(seed):
    random.seed(seed)
    np.random.seed(seed)


def set_seed(seed):
    _set_seed_njit(seed)
    np.random.seed(seed)
    random.seed(seed)
