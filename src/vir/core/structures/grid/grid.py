from functools import cache
from typing import Protocol, cast, override

import numpy as np
from numba.core import types

from vir.core.base.jit import from_dtype, jitclass
from vir.core.base.math import prod_njit
from vir.core.base.meta import safe_jitclass_instance_type
from vir.core.base.misc import stringify_1d_array
from vir.core.base.numeric_types import Integer, Matrix, StandardInt, StandardIntType, Vector, at1
from vir.core.structures.graph import get_graph_jitclass
from vir.core.structures.graph.graph import GraphState

type GridCoordinates = tuple[Integer, ...] | Vector[StandardInt]


class GridState(Protocol):
    @property
    def shape(self) -> tuple[int, ...]: ...
    @property
    def graph(self) -> GraphState: ...
    def flatten_index(self, multi_index: GridCoordinates) -> Integer: ...
    def unflatten_index(self, raveled_index: Integer) -> GridCoordinates: ...
    def add_connection(self, from_node: GridCoordinates, to_node: GridCoordinates) -> None: ...
    def add_bidirectional_connection(self, from_node: GridCoordinates, to_node: GridCoordinates) -> None: ...
    def is_connected(self, from_node: GridCoordinates, to_node: GridCoordinates) -> bool: ...
    def get_neighbors(self, from_node: GridCoordinates) -> Matrix[StandardInt]: ...
    def randomize_neighbors_orders(self) -> None: ...
    def randomize_neighbors_orders_with_rng(self, rng: np.random.Generator) -> None: ...


class Grid2DState(GridState, Protocol):
    @property
    @override
    def shape(self) -> tuple[int, int]: ...
    def __init__(self, shape: tuple[int, int], max_neighbors_count: int) -> None: ...
    @override
    def unflatten_index(self, raveled_index: Integer) -> tuple[Integer, Integer]: ...
    def get_coordinates(self, node: Integer) -> tuple[Integer, Integer]: ...


class Grid3DState(GridState, Protocol):
    @property
    @override
    def shape(self) -> tuple[int, int, int]: ...
    def __init__(self, shape: tuple[int, int, int], max_neighbors_count: int) -> None: ...
    @override
    def unflatten_index(self, raveled_index: Integer) -> tuple[Integer, Integer, Integer]: ...


@cache
def get_grid_jitclass_internals(count_type: StandardIntType):
    assert issubclass(count_type, np.integer)
    count_type_numba = from_dtype(count_type)
    Graph = get_graph_jitclass(count_type)
    grid_spec = (
        ('shape', count_type_numba[:]),
        ('graph', safe_jitclass_instance_type(Graph)),
    )

    class Grid:
        def __init__(self, shape: tuple[int, ...], max_neighbors_count: int) -> None:
            self.shape: tuple[int, ...] = shape
            self.graph: GraphState = Graph(int(prod_njit(self.shape)), max_neighbors_count)

        def flatten_index(self, multi_index: GridCoordinates) -> Integer:
            # return self.shape[1] * multi_index[0] + multi_index[1]
            """Convert a multi-dimensional index to a 1D index in row-major order."""
            assert len(multi_index) == len(self.shape)
            raveled_index = 0
            stride = 1
            for i in range(len(self.shape) - 1, -1, -1):
                raveled_index += multi_index[i] * stride
                stride *= self.shape[i]
            return raveled_index

        def unflatten_index(self, raveled_index: Integer) -> GridCoordinates:
            # return divmod(raveled_index, self.shape[1])
            """Convert a 1D index to a multi-dimensional index in row-major order."""
            multi_index = np.empty(len(self.shape), dtype=count_type)
            for i in range(len(self.shape) - 1, -1, -1):
                raveled_index, multi_index[i] = divmod(raveled_index, self.shape[i])
            return multi_index

        def add_bidirectional_connection(self, from_node: GridCoordinates, to_node: GridCoordinates) -> None:
            self.add_connection(from_node, to_node)
            self.add_connection(to_node, from_node)

        def add_connection(self, from_node: GridCoordinates, to_node: GridCoordinates) -> None:
            from_node1 = self.flatten_index(from_node)
            to_node1 = self.flatten_index(to_node)
            self.graph.add_connection(from_node1, to_node1)

        def is_connected(self, from_node: GridCoordinates, to_node: GridCoordinates) -> bool:
            from_node1 = self.flatten_index(from_node)
            to_node1 = self.flatten_index(to_node)
            return self.graph.is_connected(from_node1, to_node1)

        def get_neighbors(self, from_node: GridCoordinates) -> Matrix[StandardInt]:
            from_node1 = self.flatten_index(from_node)
            neighbors1 = self.graph.get_neighbors(from_node1)
            neighbors = np.empty((len(neighbors1), len(self.shape)), dtype=count_type)
            for i in range(len(neighbors1)):
                neighbors[i] = self.unflatten_index(at1(neighbors1, i))
            return neighbors

        def randomize_neighbors_orders(self):
            self.graph.randomize_neighbors_orders()

        def randomize_neighbors_orders_with_rng(self, rng: np.random.Generator) -> None:
            '''NOTE Almost 100 times slower than randomize_neighbors_orders (the API without rng parameter).'''
            self.graph.randomize_neighbors_orders_with_rng(rng)

        @override
        def __str__(self) -> str:
            nodes_str = ", ".join(
                [
                    f"{stringify_1d_array(self.unflatten_index(node))}: "
                    f"[{', '.join([stringify_1d_array(neighbor) for neighbor in self.get_neighbors(self.unflatten_index(node))])}]"
                    for node in range(self.graph.nodes_count)
                ]
            )
            return f"<Grid {stringify_1d_array(self.shape)} {{{nodes_str}}}>"

    return grid_spec, Grid


@cache
def get_grid_2d_jitclass(count_type: StandardIntType) -> type[Grid2DState]:
    count_type_numba = from_dtype(count_type)
    Graph = get_graph_jitclass(count_type)
    grid_2d_spec = (
        ('shape', types.UniTuple(count_type_numba, 2)),
        ('graph', safe_jitclass_instance_type(Graph)),
    )
    _grid_spec, Grid = get_grid_jitclass_internals(count_type)

    @jitclass(grid_2d_spec)
    class Grid2D(Grid):
        @override
        def flatten_index(self, multi_index: GridCoordinates) -> Integer:
            """Convert a 2D index (row, col) to a 1D index in row-major order."""
            return multi_index[0] * self.shape[1] + multi_index[1]

        @override
        def unflatten_index(self, raveled_index: Integer):
            """Convert a 1D index to a 2D index (row, col) in row-major order."""
            return divmod(raveled_index, self.shape[1])

        def get_coordinates(self, node: Integer):
            '''Get the (y, x) coordinates of the corresponding node in the underlying graph.'''
            return divmod(node, self.shape[1])

    # Numba fixes shape to UniTuple(..., 2); the inherited Python annotation is rank-agnostic.
    return cast(type[Grid2DState], Grid2D)


@cache
def get_grid_3d_jitclass(count_type: StandardIntType) -> type[Grid3DState]:
    count_type_numba = from_dtype(count_type)
    Graph = get_graph_jitclass(count_type)
    grid_3d_spec = (
        ('shape', types.UniTuple(count_type_numba, 3)),
        ('graph', safe_jitclass_instance_type(Graph)),
    )
    _grid_spec, Grid = get_grid_jitclass_internals(count_type)

    @jitclass(grid_3d_spec)
    class Grid3D(Grid):
        @override
        def flatten_index(self, multi_index: GridCoordinates) -> Integer:
            """Convert a 3D index (depth, row, col) to a 1D index in row-major order."""
            return multi_index[0] * self.shape[1] * self.shape[2] + multi_index[1] * self.shape[2] + multi_index[2]

        @override
        def unflatten_index(self, raveled_index: Integer):
            """Convert a 1D index to a 3D index (depth, row, col) in row-major order."""
            multi_index0, rem = divmod(raveled_index, self.shape[1] * self.shape[2])
            multi_index1, multi_index2 = divmod(rem, self.shape[2])
            return multi_index0, multi_index1, multi_index2

    # Numba fixes shape to UniTuple(..., 3); expose that specialized interface to callers.
    return cast(type[Grid3DState], Grid3D)


Grid2D = get_grid_2d_jitclass(np.int64)
Grid3D = get_grid_3d_jitclass(np.int64)
