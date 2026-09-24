from numba import njit

@njit  # GUARD
def increment(value: int) -> int:
    return value + "oops"  # EXPECT
