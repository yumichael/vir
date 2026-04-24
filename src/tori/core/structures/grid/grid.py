from functools import cache

import numba as nb
import numpy as np
from hilbert import decode
from numba import njit, prange
from numba.experimental import jitclass

from tori.core.base.math import prod_njit
from tori.core.base.misc import stringify_1d_array
from tori.core.structures.graph import get_graph_jitclass
from tori.core.vector.vector_2d import (
    add_2d,
    eq_2d,
    floordivscalar_2d,
    mulscalar_2d,
    sub_2d,
    subscalar_2d,
)


@cache
def get_grid_jitclass_internals(count_type):
    assert issubclass(count_type, np.integer)
    count_type_numba = nb.from_dtype(count_type)
    Graph = get_graph_jitclass(count_type)
    grid_spec = (
        ('shape', count_type_numba[:]),
        ('graph', Graph.class_type.instance_type),
    )

    class Grid:
        def __init__(self, shape, max_neighbors_count):
            self.shape = shape
            self.graph = Graph(prod_njit(self.shape), max_neighbors_count)

        def flatten_index(self, multi_index):
            # return self.shape[1] * multi_index[0] + multi_index[1]
            """Convert a multi-dimensional index to a 1D index in row-major order."""
            assert len(multi_index) == len(self.shape)
            raveled_index = 0
            stride = 1
            for i in range(len(self.shape) - 1, -1, -1):
                raveled_index += multi_index[i] * stride
                stride *= self.shape[i]
            return raveled_index

        def unflatten_index(self, raveled_index):
            # return divmod(raveled_index, self.shape[1])
            """Convert a 1D index to a multi-dimensional index in row-major order."""
            multi_index = np.empty(len(self.shape), dtype=count_type)
            for i in range(len(self.shape) - 1, -1, -1):
                raveled_index, multi_index[i] = divmod(raveled_index, self.shape[i])
            return multi_index

        def add_bidirectional_connection(self, from_node, to_node):
            self.add_connection(from_node, to_node)
            self.add_connection(to_node, from_node)

        def add_connection(self, from_node, to_node):
            from_node1 = self.flatten_index(from_node)
            to_node1 = self.flatten_index(to_node)
            self.graph.add_connection(from_node1, to_node1)

        def is_connected(self, from_node, to_node):
            from_node1 = self.flatten_index(from_node)
            to_node1 = self.flatten_index(to_node)
            return self.graph.is_connected(from_node1, to_node1)

        def get_neighbors(self, from_node):
            from_node1 = self.flatten_index(from_node)
            neighbors1 = self.graph.get_neighbors(from_node1)
            neighbors = np.empty((len(neighbors1), len(self.shape)), dtype=count_type)
            for i in range(len(neighbors1)):
                neighbors[i] = self.unflatten_index(neighbors1[i])
            return neighbors

        def randomize_neighbors_orders(self):
            self.graph.randomize_neighbors_orders()

        def randomize_neighbors_orders_with_rng(self, rng):
            '''NOTE Almost 100 times slower than randomize_neighbors_orders (the API without rng parameter).'''
            self.graph.randomize_neighbors_orders_with_rng(rng)

        def __str__(self):
            nodes_str = ", ".join(
                [
                    f"{stringify_1d_array(self.unflatten_index(node))}: "
                    + f"[{', '.join([stringify_1d_array(neighbor) for neighbor in self.get_neighbors(self.unflatten_index(node))])}]"
                    for node in range(self.graph.nodes_count)
                ]
            )
            return f"<Grid {stringify_1d_array(self.shape)} {{{nodes_str}}}>"

    return grid_spec, Grid


@cache
def get_grid_2d_jitclass(count_type):
    count_type_numba = nb.from_dtype(count_type)
    Graph = get_graph_jitclass(count_type)
    grid_2d_spec = (
        ('shape', nb.types.UniTuple(count_type_numba, 2)),
        ('graph', Graph.class_type.instance_type),
    )
    grid_spec, Grid = get_grid_jitclass_internals(count_type)

    @jitclass(grid_2d_spec)
    class Grid2D(Grid):
        def flatten_index(self, multi_index):
            """Convert a 2D index (row, col) to a 1D index in row-major order."""
            return multi_index[0] * self.shape[1] + multi_index[1]

        def unflatten_index(self, raveled_index):
            """Convert a 1D index to a 2D index (row, col) in row-major order."""
            return divmod(raveled_index, self.shape[1])

        def get_coordinates(self, node):
            '''Get the (y, x) coordinates of the corresponding node in the underlying graph.'''
            return divmod(node, self.shape[1])

    return Grid2D


@cache
def get_grid_3d_jitclass(count_type):
    count_type_numba = nb.from_dtype(count_type)
    Graph = get_graph_jitclass(count_type)
    grid_2d_spec = (
        ('shape', nb.types.UniTuple(count_type_numba, 3)),
        ('graph', Graph.class_type.instance_type),
    )
    grid_spec, Grid = get_grid_jitclass_internals(count_type)

    class Grid3D(Grid):
        def flatten_index(self, multi_index):
            """Convert a 3D index (depth, row, col) to a 1D index in row-major order."""
            return multi_index[0] * self.shape[1] * self.shape[2] + multi_index[1] * self.shape[2] + multi_index[2]

        def unflatten_index(self, raveled_index):
            """Convert a 1D index to a 3D index (depth, row, col) in row-major order."""
            multi_index0, rem = divmod(raveled_index, self.shape[1] * self.shape[2])
            multi_index1, multi_index2 = divmod(rem, self.shape[2])
            return multi_index0, multi_index1, multi_index2

    return Grid3D


Grid2D = get_grid_2d_jitclass(np.int64)
Grid3D = get_grid_3d_jitclass(np.int64)
