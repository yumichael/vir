from numba import njit

@njit(cache=True)  # GUARD
def increment(value: int) -> int:
    return value + 1
RESULT = increment("oops")  # EXPECT
