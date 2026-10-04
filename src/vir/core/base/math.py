from collections.abc import Collection
from math import isqrt
from typing import TYPE_CHECKING, cast

import numpy as np
from numba import njit

from vir.core.base.jit import register_jitable
from vir.core.base.numeric_types import ArithmeticT, Array, Integer, StandardFloat, StandardInt, Vector, at1

tau = np.pi * 2


@register_jitable(inline="always")
def is_power_of_two(n: Integer) -> bool:
    assert n > 0
    return bool((n & (n - 1)) == 0)


@register_jitable(inline="always")
def highest_power_of_2_dividing[T: Integer](n: T) -> T:
    assert n > 0
    result = n & ~(n - 1)
    if TYPE_CHECKING:
        return cast(T, result)
    else:
        return result


@register_jitable(inline='always')
def identity[T](x: T) -> T:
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
def invert_permutation[T: StandardInt](permutation: Vector[T]) -> Vector[T]:
    inverse = np.empty_like(permutation)
    for i in range(len(permutation)):
        inverse[at1(permutation, i)] = i
    return inverse


def get_primes_up_to(prime_at_most: int) -> list[int]:
    prime_flags = [True] * (prime_at_most + 1)
    prime_flags[0] = prime_flags[1] = False
    for i in range(2, isqrt(prime_at_most) + 1):
        prime_flags[i * i : prime_at_most + 1 : i] = [False] * len(prime_flags[i * i : prime_at_most + 1 : i])
    return [i for i in range(prime_at_most + 1) if prime_flags[i]]


def sawtooth[T: StandardFloat](array: Array[T]) -> Array[T] | T:
    # NumPy preserves floating storage with weak Python scalar operands; a 0-D
    # input produces a scalar. Its arithmetic stubs erase this relationship.
    return cast(Array[T] | T, 1.0 - np.abs(1.0 - 2.0 * array))
