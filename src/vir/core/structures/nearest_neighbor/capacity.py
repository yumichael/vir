"""Storage limits for compact nearest-neighbor indexes.

Capacity includes counters as well as addresses. A binary leaf hierarchy needs
up to 2 * capacity - 1 nodes, including its internal nodes.
"""

from vir.core.base.jit import njit
from vir.core.base.numeric_types import Integer

INT32_CAPACITY = (1 << 31) - 1
HIERARCHY_CAPACITY = (INT32_CAPACITY + 1) // 2


@njit(inline='always')
def validate_capacity(capacity: Integer, maximum: int) -> None:
    """Reject unsupported capacities before allocating any backing arrays."""
    if capacity < 0 or capacity > maximum:
        raise ValueError('Index capacity exceeds its integer storage range.')
