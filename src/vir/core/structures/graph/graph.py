from functools import cache

import numpy as np

from vir.core.base.jit import from_dtype, jitclass
from vir.core.base.misc import stringify_1d_array
from vir.core.base.numeric_types import Integer, StandardInt, StandardIntType, Vector, at1


@cache
def get_graph_jitclass(count_type: StandardIntType):
    assert issubclass(count_type, np.integer)
    count_type_numba = from_dtype(count_type)
    graph_spec = (
        ('nodes_count', count_type_numba),
        ('max_neighbors_count', count_type_numba),
        ('neighbors_array', count_type_numba[:, :]),
        ('neighbor_counts', count_type_numba[:]),
    )

    @jitclass(graph_spec)
    class Graph:
        def __init__(self, nodes_count: int, max_neighbors_count: int):
            self.nodes_count = nodes_count
            self.max_neighbors_count = max_neighbors_count
            self.neighbors_array = np.empty((nodes_count, max_neighbors_count), dtype=count_type)
            self.neighbor_counts = np.zeros(nodes_count, dtype=count_type)

        def add_bidirectional_connection(self, from_node, to_node):
            self.add_connection(from_node, to_node)
            self.add_connection(to_node, from_node)

        def add_connection(self, from_node, to_node):
            from_neighbors_count = self.neighbor_counts[from_node]
            assert from_neighbors_count < self.max_neighbors_count
            self.neighbors_array[from_node][from_neighbors_count] = to_node
            self.neighbor_counts[from_node] += 1

        def is_connected(self, from_node, to_node):
            neighbors = self.neighbors_array[from_node]
            for i in range(self.neighbor_counts[from_node]):
                if neighbors[i] == to_node:
                    return True
            return False

        def get_neighbors(self, from_node: Integer) -> Vector[StandardInt]:
            return self.neighbors_array[from_node, : at1(self.neighbor_counts, from_node)]

        def randomize_neighbors_orders(self):
            for node in range(self.nodes_count):
                np.random.shuffle(self.neighbors_array[node][: self.neighbor_counts[node]])

        def randomize_neighbors_orders_with_rng(self, rng):
            '''NOTE Almost 100 times slower than randomize_neighbors_orders (the API without rng parameter).'''
            for node in range(self.nodes_count):
                rng.shuffle(self.neighbors_array[node][: self.neighbor_counts[node]])

        def __len__(self):
            return self.nodes_count

        def __str__(self):
            return f'<{
                ', '.join(
                    [
                        f'{node}: {stringify_1d_array(self.neighbors_array[node][: self.neighbor_counts[node]])}'
                        for node in range(self.nodes_count)
                    ]
                )
            }>'

    return Graph


Graph = get_graph_jitclass(np.int64)
