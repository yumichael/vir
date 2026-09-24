from numba import njit

@njit  # GUARD
def increment(value: int) -> int:
    return value + 1
RESULT: int = increment(1)  # EXPECT
