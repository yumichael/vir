import numpy as np
from numba import njit

from vir.core.base.numeric_types import Integer
from vir.core.structures.graph.graph import GraphState


@njit
def get_hamiltonian_cycle_walk(graph: GraphState):
    n = graph.nodes_count
    order = np.empty(n, dtype=np.int64)
    order[0] = 0
    current: Integer = 0
    prev: Integer = -1  # no previous node for the start
    for i in range(1, n):
        # Since the graph is a cycle, current has exactly two neighbors.
        # Choose the one that is not equal to prev.
        assert graph.neighbor_counts[current] == 2
        for neighbor in graph.get_neighbors(current):
            if neighbor != prev:
                order[i] = neighbor
                prev = current
                current = neighbor
                break
    return order
