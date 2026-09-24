import numpy as np
from numpy.typing import NDArray

def values() -> NDArray[np.int64]:
    return np.zeros(3, dtype=np.int64)  # EXPECT
