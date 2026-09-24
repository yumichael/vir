import numpy as np
from numpy.typing import NDArray

def extent(values: NDArray[np.float64]) -> int:
    return values.size  # EXPECT
