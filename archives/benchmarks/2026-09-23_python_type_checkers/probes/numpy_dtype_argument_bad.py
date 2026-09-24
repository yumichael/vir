import numpy as np
from numpy.typing import NDArray

def total(values: NDArray[np.int64]) -> NDArray[np.int64]:
    return values
VALUES = np.array([1, 2], dtype=np.float64)
TOTAL = total(VALUES)  # EXPECT
