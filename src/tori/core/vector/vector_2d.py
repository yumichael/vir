from math import ceil, floor

import numba as nb
import numpy as np
from numba import njit


@njit(inline='always')
def add_2d(a, b):
    return a[0] + b[0], a[1] + b[1]


@njit(inline='always')
def sub_2d(a, b):
    return a[0] - b[0], a[1] - b[1]


@njit(inline='always')
def mul_2d(a, b):
    return a[0] * b[0], a[1] * b[1]


@njit(inline='always')
def div_2d(a, b):
    return a[0] / b[0], a[1] / b[1]


@njit(inline='always')
def powscalar_2d(a, p):
    return a[0] ** p, a[1] ** p


@njit(inline='always')
def floordivscalar_2d(a, s):
    return a[0] // s, a[1] // s


@njit(inline='always')
def divscalar_2d(a, s):
    return a[0] / s, a[1] / s


@njit(inline='always')
def mod_2d(a, b):
    return a[0] % b[0], a[1] % b[1]


@njit(inline='always')
def neg_2d(a):
    return -a[0], -a[1]


@njit(inline='always')
def mulscalar_2d(a, s):
    return a[0] * s, a[1] * s


@njit(inline='always')
def addscalar_2d(a, c):
    return a[0] + c, a[1] + c


@njit(inline='always')
def subscalar_2d(a, c):
    return a[0] - c, a[1] - c


@njit(inline='always')
def abs_2d(a):
    return abs(a[0]), abs(a[1])


@njit(inline='always')
def floor_2d(a):
    return floor(a[0]), floor(a[1])


@njit(inline='always')
def ceil_2d(a):
    return ceil(a[0]), ceil(a[1])


@njit(inline='always')
def round_2d(a):
    return round(a[0]), round(a[1])


@njit(inline='always')
def int_2d(a):
    return int(a[0]), int(a[1])


@njit(inline='always')
def float_2d(a):
    return float(a[0]), float(a[1])


@njit(inline='always')
def bool_2d(a):
    return bool(a[0]), bool(a[1])


@njit(inline='always')
def eq_2d(a, b):
    return a[0] == b[0] and a[1] == b[1]
