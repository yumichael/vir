from numba import njit

@njit  # GUARD
def increment(value: int) -> int:
    return value + 1
RESULT = increment("oops")  # EXPECT
