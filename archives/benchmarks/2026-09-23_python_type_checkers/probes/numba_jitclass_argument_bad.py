from numba import int64
from numba.experimental import jitclass

@jitclass([("count", int64)])  # GUARD
class Counter:
    count: int
    def __init__(self, count: int) -> None:
        self.count = count
RESULT = Counter("oops")  # EXPECT
