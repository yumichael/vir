from collections.abc import Collection

import numpy as np
from numba import njit

from vir.core.base.numeric_types import ArithmeticT

tau = np.pi * 2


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
def prod_njit(a: Collection[ArithmeticT]) -> ArithmeticT:
    assert len(a) >= 1
    values = iter(a)
    out = next(values)
    for value in values:
        out *= value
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
        prime_flags[i * i : prime_at_most + 1 : i] = [False] * len(prime_flags[i * i : prime_at_most + 1 : i])
    return [i for i in range(prime_at_most + 1) if prime_flags[i]]


def sawtooth(array):
    return 1.0 - np.abs(1.0 - 2.0 * array)
