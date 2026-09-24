import numpy as np
from numpy.typing import NDArray
from numba import njit

@njit  # GUARD
def total(values: NDArray[np.int64]) -> NDArray[np.int64]:
    return values
VALUES = np.array([1, 2], dtype=np.float64)
RESULT = total(VALUES)  # EXPECT
