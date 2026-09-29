"""Storage limits for compact nearest-neighbor indexes.

Capacity includes counters as well as addresses. A binary leaf hierarchy needs
up to 2 * capacity - 1 nodes, including its internal nodes.
"""

import numpy as np

from vir.core.base.jit import njit
from vir.core.base.numeric_types import Integer, StandardIntType

INT32_CAPACITY = (1 << 31) - 1
HIERARCHY_CAPACITY = (INT32_CAPACITY + 1) // 2


def index_capacity(count_type: StandardIntType, *, hierarchy: bool = False) -> int:
    """Capacity for signed index storage, reserving internal hierarchy nodes."""
    if count_type not in (np.int32, np.int64):
        raise TypeError('Index storage requires np.int32 or np.int64.')
    maximum = int(np.iinfo(count_type).max)
    return (maximum + 1) // 2 if hierarchy else maximum


@njit(inline='always')
def validate_capacity(capacity: Integer, maximum: int) -> None:
    """Reject unsupported capacities before allocating any backing arrays."""
    if capacity < 0 or capacity > maximum:
        raise ValueError('Index capacity exceeds its integer storage range.')
