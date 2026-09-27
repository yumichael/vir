"""Small exhaustive reference with native coordinate subtraction and widened accumulation."""

from functools import cache

import numba as nb
import numpy as np
from numba.experimental import jitclass


@cache
def brute_class(dtype, metric):
    coordinate = nb.from_dtype(np.dtype(dtype))

    @jitclass([('points', coordinate[:, :]), ('active', nb.boolean[:]), ('count', nb.int64)])
    class Brute:
        def __init__(self, palette, capacity):
            self.points = np.empty((capacity, 3), dtype=dtype)
            self.active = np.zeros(capacity, np.bool_)
            self.count = 0

        def __len__(self):
            return self.count

        def __setitem__(self, label, point):
            self.count += not self.active[label]
            self.points[label] = point
            self.active[label] = True

        def remove(self, label):
            self.count -= self.active[label]
            self.active[label] = False

        def nearest(self, point):
            best = -1
            distance = np.inf
            for label in range(len(self.active)):
                if not self.active[label]:
                    continue
                value = np.float64(0)
                for d in range(3):
                    delta = dtype(abs(self.points[label, d] - point[d]))
                    if metric == 2:
                        value += np.float64(dtype(delta * delta))
                    elif metric == 1:
                        value += np.float64(delta)
                    elif metric == np.inf:
                        value = max(value, np.float64(delta))
                    else:
                        value += np.float64(delta) ** metric
                if best < 0 or value < distance:
                    best, distance = label, value
            if best < 0:
                raise ValueError('Empty reference index.')
            return best, self.points[best]

        def nearest_l1(self, point):
            return self.nearest(point)

        def nearest_linf(self, point):
            return self.nearest(point)

        def nearest_lp(self, point, p):
            return self.nearest(point)

    return Brute
