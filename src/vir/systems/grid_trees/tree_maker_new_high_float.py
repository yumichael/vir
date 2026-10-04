import math
import numbers
import struct
from collections.abc import Callable, Iterable
from functools import cache, lru_cache
from itertools import product
from numbers import Number
from typing import TYPE_CHECKING, Protocol, Required, SupportsFloat, SupportsIndex, Unpack, cast, override

import numba as nb
import numpy as np
from numba import njit
from numba.core.types import Type as NumbaType
from numba.core.typing.templates import Signature
from numba.extending import intrinsic, overload
from typing_extensions import TypedDict

from vir.core.base import ufuncs as uf
from vir.core.base.jit import jitclass
from vir.core.base.math import identity, tau
from vir.core.base.meta import closure, null, safe_jitclass_instance_type
from vir.core.base.misc import set_seed, stringify_1d_array
from vir.core.base.numeric_types import ArithmeticT, Floating, Integer, Matrix, Real, StandardInt, Vector, at1, at2
from vir.core.structures.disjoint_set_union import (
    get_disjoint_set_union_special_jitclass,
)
from vir.core.structures.graph import get_hamiltonian_cycle_walk
from vir.core.structures.graph.graph import GraphState
from vir.core.structures.grid import (
    Grid2D,
    create_connected_2d_grid,
    create_hamiltonian_cycle_grid_from_tree_grid,
    create_not_connected_2d_grid,
    stringify_grid,
)
from vir.core.structures.grid.grid import GridState
from vir.core.structures.priority_queue import get_array_heap_1d_items_jitclass
from vir.core.structures.sorted_sequence import get_array_treap_1d_items_jitclass
from vir.core.vector.vector_2d import (
    abs_2d,
    divscalar_2d,
    eq_2d,
    float_2d,
    powscalar_2d,
    sub_2d,
)
from vir.systems.grid_trees.helper import get_rectangle_perimeter_coordinates

floor = math.floor


ArrayHeap1 = get_array_heap_1d_items_jitclass(np.float64)
ArrayTreap1 = get_array_treap_1d_items_jitclass(np.float64)
DisjointSetUnionSpecial = get_disjoint_set_union_special_jitclass()


def bitcast_float64_to_int64(val: SupportsFloat) -> int:
    """Pure Python fallback: Packs a 64-bit float and unpacks as a signed 64-bit int."""
    return struct.unpack('q', struct.pack('d', val))[0]


class _LoweringContext(Protocol):
    def get_value_type(self, numba_type: NumbaType, /) -> object: ...


class _BitcastBuilder(Protocol):
    def bitcast(self, value: object, target_type: object, /) -> object: ...


# Numba's lowering context and llvmlite builder have no complete public annotations.
def _bitcast_codegen(target_type: NumbaType):
    def codegen(
        context: _LoweringContext, builder: _BitcastBuilder, _signature: Signature, args: tuple[object, ...]
    ) -> object:
        return builder.bitcast(args[0], context.get_value_type(target_type))

    return codegen


@intrinsic
def bitcast_float64_to_int64_numba(typingctx: object, x: NumbaType):
    return nb.int64(x), _bitcast_codegen(nb.int64)


# Compiler arguments are Numba types; implementation arguments are runtime scalars.
# Numba strict signature comparison incorrectly treats their annotations as mismatched.
@overload(bitcast_float64_to_int64, strict=False)
def bitcast_float64_to_int64_overload(x: NumbaType):
    intrinsic_call = cast(Callable[[float], int], cast(object, bitcast_float64_to_int64_numba))

    def impl(x: float) -> int:
        return intrinsic_call(x)

    return impl


def bitcast_int64_to_float64(val: SupportsIndex) -> float:
    """Pure Python fallback: Packs a signed 64-bit int and unpacks as a 64-bit float."""
    return struct.unpack('d', struct.pack('q', val))[0]


@intrinsic
def bitcast_int64_to_float64_numba(typingctx: object, x: NumbaType):
    return nb.float64(x), _bitcast_codegen(nb.float64)


@overload(bitcast_int64_to_float64, strict=False)
def bitcast_int64_to_float64_overload(x: NumbaType):
    intrinsic_call = cast(Callable[[int], float], cast(object, bitcast_int64_to_float64_numba))

    def impl(x: int) -> float:
        return intrinsic_call(x)

    return impl


class _TreeGraph(Protocol):
    @property
    def nodes_count(self) -> int: ...
    @property
    def neighbor_counts(self) -> Vector[StandardInt]: ...
    def get_neighbors(self, node: Integer, /) -> Vector[StandardInt]: ...


class _Components(Protocol):
    def find(self, node: Integer, /) -> Integer: ...


tree_making_priority_parameters_spec = (
    ('extra_data', safe_jitclass_instance_type(Grid2D)),
    ('start_nodes', nb.int64[:]),
    ('node_tags', nb.float64[:, :]),
    ('each_node_start_node', nb.int64[:]),
    ('each_node_previous_node', nb.int64[:]),
    ('previous_nodes_data', nb.float64[:]),
    ('components', safe_jitclass_instance_type(DisjointSetUnionSpecial)),
    ('previous_node', nb.int64),
    ('next_node', nb.int64),
    ('next_node_data', nb.float64),
    ('node_iteration', nb.int64),
    ('edge_iteration', nb.int64),
    ('previous_priority', nb.int64),
)


@jitclass(tree_making_priority_parameters_spec)
class TreeMakingPriorityParameters:
    extra_data: GridState
    start_nodes: Vector[StandardInt]
    node_iteration: int
    edge_iteration: int
    components: _Components
    previous_priority: Real
    next_node_data: Floating
    next_node: Integer
    node_tags: Matrix[np.float64]
    previous_node: Integer
    each_node_start_node: Vector[StandardInt]
    each_node_previous_node: Vector[StandardInt]
    previous_nodes_data: Vector[np.float64]

    def __init__(
        self,
        extra_data: GridState,
        start_nodes: Vector[StandardInt],
        node_tags: Matrix[np.float64],
        each_node_start_node: Vector[StandardInt],
        each_node_previous_node: Vector[StandardInt],
        previous_nodes_data: Vector[np.float64],
        components: _Components,
        previous_node: Integer,
        next_node: Integer,
        next_node_data: Floating,
        node_iteration: int,
        edge_iteration: int,
        previous_priority: Real,
    ):
        self.extra_data = extra_data
        self.start_nodes = start_nodes
        self.node_tags = node_tags
        self.each_node_start_node = each_node_start_node
        self.each_node_previous_node = each_node_previous_node
        self.previous_nodes_data = previous_nodes_data
        self.components = components
        self.previous_node = previous_node
        self.next_node = next_node
        self.next_node_data = next_node_data
        self.node_iteration = node_iteration
        self.edge_iteration = edge_iteration
        self.previous_priority = previous_priority

    @override
    def __str__(self) -> str:
        return (
            f"TreeMakingPriorityParameters("
            f"extra_data={self.extra_data})"
            f"start_nodes={stringify_1d_array(self.start_nodes)}, "
            f"node_tags={self.node_tags}, "
            f"each_node_start_node={stringify_1d_array(self.each_node_start_node)}, "
            f"each_node_previous_node={stringify_1d_array(self.each_node_previous_node)}, "
            f"previous_nodes_data={stringify_1d_array(self.previous_nodes_data)}, "
            f"components={self.components}, "
            f"previous_node={self.previous_node}, "
            f"next_node={self.next_node}, "
            f"next_node_data={self.next_node_data}, "
            f"node_iteration={self.node_iteration}, "
            f"edge_iteration={self.edge_iteration}, "
            f"previous_priority={self.previous_priority}, "
        )


@njit
def make_undirected_tree_generalized_special(
    *,
    graph: _TreeGraph,
    start_nodes: Vector[StandardInt],
    node_tags: Matrix[np.float64],
    out_graph: GraphState,
    node_data_function: Callable[[TreeMakingPriorityParameters], Floating],
    priority_function: Callable[[TreeMakingPriorityParameters], tuple[Floating, Floating]],
    select_priority: int | float,
    extra_data: GridState,
    update_graph: bool,
    all_start: bool,
):
    '''
    Assume out_graph has no connections for the corresponding connected part of graph that start is in
    '''

    n = graph.nodes_count
    each_node_start_node = np.full(n, -1, dtype=np.int64)
    each_node_previous_node = np.full(n, -1, dtype=np.int64)
    previous_nodes_data = np.full(n, np.nan, dtype=np.float64)
    search_order = np.full(n, -1, dtype=np.int64)
    has_been_explored = np.zeros(n, dtype=np.bool_)
    components = DisjointSetUnionSpecial(n)
    use_heap = isinstance(select_priority, int) and select_priority == 0
    if use_heap:
        frontier_heap = ArrayHeap1(len(start_nodes) + int(graph.neighbor_counts.sum()), 4)
        frontier_treap = None
    else:
        frontier_treap = ArrayTreap1(len(start_nodes) + int(graph.neighbor_counts.sum()), 4)
        frontier_heap = None
    node_iteration = 0
    edge_iteration = -1
    connections_count = 0

    # Numba isn't accepting keyword arguments below for some reason, so here it is in comments for reference.
    # priority_parameters = TreeMakingPriorityParameters(
    #     extra_data=extra_data,
    #     start_nodes=start_nodes,
    #     node_tags=node_tags,
    #     each_node_start_node=each_node_start_node,
    #     each_node_previous_node=each_node_previous_node,
    #     previous_nodes_data=previous_nodes_data,
    #     components=components,
    #     previous_node=-1,
    #     next_node=-1,
    #     next_node_data=np.nan,
    #     node_iteration=node_iteration,
    #     edge_iteration=edge_iteration,
    #     previous_priority=0,
    # )
    priority_parameters = TreeMakingPriorityParameters(
        extra_data,
        start_nodes,
        node_tags,
        each_node_start_node,
        each_node_previous_node,
        previous_nodes_data,
        components,
        -1,
        -1,
        np.nan,
        node_iteration,
        edge_iteration,
        0,
    )
    negative_one_float = bitcast_int64_to_float64(-1)
    for start_node in start_nodes:
        each_node_start_node[start_node] = start_node
        priority_parameters.next_node = start_node
        next_node_data = node_data_function(priority_parameters)
        previous_nodes_data[start_node] = next_node_data
        priority_parameters.next_node_data = next_node_data
        priority0, priority1 = priority_function(priority_parameters)
        start_node_float = bitcast_int64_to_float64(start_node)
        if use_heap:
            assert frontier_heap is not None
            frontier_heap.heappush((priority0, priority1, start_node_float, negative_one_float))
        else:
            assert frontier_treap is not None
            frontier_treap.insert((priority0, priority1, start_node_float, negative_one_float))
    while (use_heap and frontier_heap) or (not use_heap and frontier_treap):
        if use_heap:
            assert frontier_heap is not None
            popped_priority0, _popped_priority1, current_node_float, previous_node_float = frontier_heap.heappop()
        else:
            assert frontier_treap is not None
            if isinstance(select_priority, float):
                next_index = int(select_priority * (len(frontier_treap) - 1))
            elif isinstance(select_priority, int):  # pyright: ignore[reportUnnecessaryIsInstance] -- Retain runtime validation.
                if select_priority >= len(frontier_treap):
                    next_index = len(frontier_treap) - 1
                elif select_priority < -len(frontier_treap):
                    next_index = -len(frontier_treap)
                else:
                    next_index = select_priority
            else:
                assert False  # pyright: ignore[reportUnreachable] -- Keep the runtime type guard.
            popped_priority0, _popped_priority1, current_node_float, previous_node_float = frontier_treap.pop(
                next_index
            )
        current_node = bitcast_float64_to_int64(current_node_float)
        previous_node = bitcast_float64_to_int64(previous_node_float)
        if (not update_graph and has_been_explored[current_node]) or (
            update_graph
            and (
                (previous_node == -1 and has_been_explored[current_node])
                or (previous_node != -1 and not components.union_by_first(previous_node, current_node))
            )
        ):
            continue
        expand = True
        if has_been_explored[current_node]:
            expand = False
        else:
            has_been_explored[current_node] = True
            search_order[node_iteration] = current_node
            node_iteration += 1
        if not update_graph and node_iteration == n:
            break
        if update_graph and previous_node != -1:
            out_graph.add_bidirectional_connection(previous_node, current_node)
            # print(previous_node, 'connect', current_node, has_been_explored, components.parent)
            connections_count += 1
            if connections_count == n - 1:
                break
        if not expand:
            continue
        if previous_node != -1:
            each_node_start_node[current_node] = each_node_start_node[previous_node]
        each_node_previous_node[current_node] = previous_node
        priority_parameters.previous_node = current_node
        priority_parameters.node_iteration = node_iteration
        priority_parameters.previous_priority = popped_priority0
        if update_graph or not all_start:
            for next_node in graph.get_neighbors(current_node):
                # print(current_node, '->', next_node, has_been_explored, components.parent)
                if not has_been_explored[next_node] or (
                    update_graph and not components.connected(current_node, next_node)
                ):
                    edge_iteration += 1
                    priority_parameters.next_node = next_node
                    priority_parameters.edge_iteration = edge_iteration
                    if np.isnan(at1(previous_nodes_data, next_node)):
                        next_node_data = node_data_function(priority_parameters)
                        previous_nodes_data[next_node] = next_node_data
                    else:
                        next_node_data = at1(previous_nodes_data, next_node)
                    priority_parameters.next_node_data = next_node_data
                    priority0, priority1 = priority_function(priority_parameters)
                    next_node_float = bitcast_int64_to_float64(next_node)
                    if use_heap:
                        assert frontier_heap is not None
                        frontier_heap.heappush((priority0, priority1, next_node_float, current_node_float))
                    else:
                        assert frontier_treap is not None
                        frontier_treap.insert((priority0, priority1, next_node_float, current_node_float))
    return search_order, each_node_previous_node, each_node_start_node, previous_nodes_data


@njit
def make_undirected_tree_generalized_general(
    *,
    graph: _TreeGraph,
    start_nodes: Vector[StandardInt],
    node_tags: Matrix[np.float64],
    out_graph: GraphState,
    node_data_function: Callable[[TreeMakingPriorityParameters], Floating],
    priority_function: Callable[[TreeMakingPriorityParameters], tuple[Floating, Floating]],
    select_priority: int | float,
    extra_data: GridState,
    update_graph: bool,
    all_start: bool,
):
    '''
    Assume out_graph has no connections for the corresponding connected part of graph that start is in
    '''

    n = graph.nodes_count
    each_node_start_node = np.full(n, -1, dtype=np.int64)
    each_node_previous_node = np.full(n, -1, dtype=np.int64)
    previous_nodes_data = np.full(n, np.nan, dtype=np.float64)
    search_order = np.full(n, -1, dtype=np.int64)
    has_been_explored = np.zeros(n, dtype=np.bool_)
    components = DisjointSetUnionSpecial(n)
    use_heap = isinstance(select_priority, int) and select_priority == 0
    if use_heap:
        frontier_heap = ArrayHeap1(len(start_nodes) + int(graph.neighbor_counts.sum()), 5)
        frontier_treap = None
    else:
        frontier_treap = ArrayTreap1(len(start_nodes) + int(graph.neighbor_counts.sum()), 5)
        frontier_heap = None
    node_iteration = 0
    edge_iteration = -1
    connections_count = 0

    # Numba isn't accepting keyword arguments below for some reason, so here it is in comments for reference.
    # priority_parameters = TreeMakingPriorityParameters(
    #     extra_data=extra_data,
    #     start_nodes=start_nodes,
    #     node_tags=node_tags,
    #     each_node_start_node=each_node_start_node,
    #     each_node_previous_node=each_node_previous_node,
    #     previous_nodes_data=previous_nodes_data,
    #     components=components,
    #     previous_node=-1,
    #     next_node=-1,
    #     next_node_data=np.nan,
    #     node_iteration=node_iteration,
    #     edge_iteration=edge_iteration,
    #     previous_priority=0,
    # )
    priority_parameters = TreeMakingPriorityParameters(
        extra_data,
        start_nodes,
        node_tags,
        each_node_start_node,
        each_node_previous_node,
        previous_nodes_data,
        components,
        -1,
        -1,
        np.nan,
        node_iteration,
        edge_iteration,
        0,
    )
    negative_one_float = bitcast_int64_to_float64(-1)
    for start_node in start_nodes:
        each_node_start_node[start_node] = start_node
        priority_parameters.next_node = start_node
        next_node_data = node_data_function(priority_parameters)
        priority_parameters.next_node_data = next_node_data
        priority0, priority1 = priority_function(priority_parameters)
        start_node_float = bitcast_int64_to_float64(start_node)
        if use_heap:
            assert frontier_heap is not None
            frontier_heap.heappush((priority0, priority1, start_node_float, negative_one_float, next_node_data))
        else:
            assert frontier_treap is not None
            frontier_treap.insert((priority0, priority1, start_node_float, negative_one_float, next_node_data))
    while (use_heap and frontier_heap) or (not use_heap and frontier_treap):
        if use_heap:
            assert frontier_heap is not None
            popped_priority0, _popped_priority1, current_node_float, previous_node_float, current_node_data = (
                frontier_heap.heappop()
            )
        else:
            assert frontier_treap is not None
            if isinstance(select_priority, float):
                next_index = int(select_priority * (len(frontier_treap) - 1))
            elif isinstance(select_priority, int):  # pyright: ignore[reportUnnecessaryIsInstance] -- Retain runtime validation.
                if select_priority >= len(frontier_treap):
                    next_index = len(frontier_treap) - 1
                elif select_priority < -len(frontier_treap):
                    next_index = -len(frontier_treap)
                else:
                    next_index = select_priority
            else:
                assert False  # pyright: ignore[reportUnreachable] -- Keep the runtime type guard.
            popped_priority0, _popped_priority1, current_node_float, previous_node_float, current_node_data = (
                frontier_treap.pop(next_index)
            )
        current_node = bitcast_float64_to_int64(current_node_float)
        previous_node = bitcast_float64_to_int64(previous_node_float)
        if (not update_graph and has_been_explored[current_node]) or (
            update_graph
            and (
                (previous_node == -1 and has_been_explored[current_node])
                or (previous_node != -1 and not components.union_by_first(previous_node, current_node))
            )
        ):
            continue
        expand = True
        if has_been_explored[current_node]:
            expand = False
        else:
            has_been_explored[current_node] = True
            search_order[node_iteration] = current_node
            node_iteration += 1
        if not update_graph and node_iteration == n:
            break
        if update_graph and previous_node != -1:
            out_graph.add_bidirectional_connection(previous_node, current_node)
            # print(previous_node, 'connect', current_node, has_been_explored, components.parent)
            connections_count += 1
            if connections_count == n - 1:
                break
        if not expand:
            continue
        if previous_node != -1:
            each_node_start_node[current_node] = each_node_start_node[previous_node]
        each_node_previous_node[current_node] = previous_node
        previous_nodes_data[current_node] = current_node_data
        priority_parameters.previous_node = current_node
        priority_parameters.node_iteration = node_iteration
        priority_parameters.previous_priority = popped_priority0
        if update_graph or not all_start:
            for next_node in graph.get_neighbors(current_node):
                # print(current_node, '->', next_node, has_been_explored, components.parent)
                if not has_been_explored[next_node] or (
                    update_graph and not components.connected(current_node, next_node)
                ):
                    edge_iteration += 1
                    priority_parameters.next_node = next_node
                    priority_parameters.edge_iteration = edge_iteration
                    next_node_data = node_data_function(priority_parameters)
                    priority_parameters.next_node_data = next_node_data
                    priority0, priority1 = priority_function(priority_parameters)
                    next_node_float = bitcast_int64_to_float64(next_node)
                    if use_heap:
                        assert frontier_heap is not None
                        frontier_heap.heappush(
                            (priority0, priority1, next_node_float, current_node_float, next_node_data)
                        )
                    else:
                        assert frontier_treap is not None
                        frontier_treap.insert(
                            (priority0, priority1, next_node_float, current_node_float, next_node_data)
                        )
    return search_order, each_node_previous_node, each_node_start_node, previous_nodes_data


@njit(inline='always')
def get_euclidean_norm2(vector: tuple[float, float]):
    return vector[0] ** 2 + vector[1] ** 2


@njit(inline='always')
def get_euclidean_norm2_mod_tau(vector: tuple[float, float]):
    return ((vector[0] % tau) ** 2 + (vector[1] % tau) ** 2) % tau


@njit(inline='always')
def get_euclidean_norm2_distance(point0: tuple[float, float], point1: tuple[float, float]):
    return get_euclidean_norm2(sub_2d(point1, point0))


@njit(inline='always')
def get_p_norm(vector: Iterable[Real], p: float) -> float:
    if p == np.inf:
        return float(max(abs_2d(vector)))
    if TYPE_CHECKING:
        # Absolute coordinates and their powered sum are nonnegative, so this power stays real.
        return cast(float, sum(powscalar_2d(float_2d(abs_2d(vector)), p)) ** (1 / p))
    else:
        return sum(powscalar_2d(float_2d(abs_2d(vector)), p)) ** (1 / p)


@cache
def make_get_p_norm(p: float):
    @njit(inline='always')
    def get_norm(vector: Iterable[Real]):
        return get_p_norm(vector, p)

    return get_norm


@njit(inline='always')
def get_p_norm_distance(point0: Iterable[ArithmeticT], point1: Iterable[ArithmeticT], p: float) -> float:
    return get_p_norm(sub_2d(point1, point0), p)


@cache
def make_get_p_norm_distance(p: float):
    @njit(inline='always')
    def get_norm_distance(point0: Iterable[ArithmeticT], point1: Iterable[ArithmeticT]):
        return get_p_norm_distance(point0, point1, p)

    return get_norm_distance


@njit(inline='always')
def get_knight_norm(vector: tuple[float, float]):
    x, y = vector
    x, y = abs(x), abs(y)
    if x + y == 1:
        return 3
    elif x == y == 2:
        return 4
    else:
        m = max((x + 1) // 2, (y + 1) // 2, (x + y + 1) // 3)
        return m + (m + x + y) % 2


@njit(inline='always')
def get_knight_norm_distance(point0: tuple[float, float], point1: tuple[float, float]):
    return get_knight_norm(sub_2d(point1, point0))


reference_direction_vectors = ((-1, 0), (0, 1), (1, 0), (0, -1))


@njit(inline='always')
def get_clockwise_direction_vector(direction_vector: tuple[Real, Real]):
    d = direction_vector
    if d[0] == -1 and d[1] == 0:
        return reference_direction_vectors[1]
    if d[0] == 0 and d[1] == 1:
        return reference_direction_vectors[2]
    if d[0] == 1 and d[1] == 0:
        return reference_direction_vectors[3]
    if d[0] == 0 and d[1] == -1:
        return reference_direction_vectors[0]
    else:
        assert False


@njit(inline='always')
def random_priority_function(a: TreeMakingPriorityParameters):
    return np.random.randint(-(2**60), 2**60)


@njit(inline='always')
def classic_priority_function(a: TreeMakingPriorityParameters):
    return 2**62 - a.edge_iteration


class _WindowpaneGrid(Protocol):
    def unflatten_index(self, index: Integer, /) -> Vector[StandardInt]: ...


class _WindowpaneParameters(Protocol):
    previous_nodes: Vector[StandardInt]
    extra_data: _WindowpaneGrid
    next_node: Integer


# Outdated, probably doesn't work.
@njit(inline='always')
def windowpane_priority_function(a: _WindowpaneParameters):
    offset = 2**20
    if at1(a.previous_nodes, 1) == -1:
        return -np.random.randint(offset)

    grid = a.extra_data
    previous1 = grid.unflatten_index(at1(a.previous_nodes, 1))
    current = grid.unflatten_index(at1(a.previous_nodes, 0))
    next_ = grid.unflatten_index(a.next_node)
    direction0 = current - previous1
    direction1 = next_ - current
    is_same_direction = eq_2d(direction1, direction0)
    is_clockwise_direction = eq_2d(direction1, get_clockwise_direction_vector((at1(direction0, 0), at1(direction0, 1))))

    return (
        2**62
        - (is_same_direction * offset * 3 + is_clockwise_direction * offset * 2 + np.random.randint(offset)) * offset
    )


@njit(inline='always')
def angle_function[T: (np.float32, np.float64)](point0: Vector[T], point1: Vector[T]):
    x, y = sub_2d(point1, point0)
    return uf.arctan2(y, x) % tau


# Distance magnitudes passed to fractional powers are nonnegative.
_power = cast(Callable[[float, float], float], pow)

spiral_functions: dict[str, Callable[[float], Floating]] = dict(
    log=lambda r: uf.log(r),
    log1p=lambda r: uf.log1p(r),
    linear=lambda r: r,
    sqrt=lambda r: uf.sqrt(r),
    square=lambda r: r**2,
    cube=lambda r: r**3,
    fourth=lambda r: r**4,
    exp=lambda r: uf.exp(r),
    invlog=lambda r: 1 / uf.log(r),
    invlog1p=lambda r: 1 / uf.log1p(r),
    invlinear=lambda r: 1 / r,
    invsqrt=lambda r: 1 / uf.sqrt(r),
    invsquare=lambda r: 1 / r**2,
    invcube=lambda r: 1 / r**3,
    invfourth=lambda r: 1 / r**4,
    invexp=lambda r: 1 / uf.exp(r),
)
spiral_functions = {name: njit(inline="always")(function) for name, function in spiral_functions.items()}


spiral_functions_on_r2: dict[str, Callable[[float], Floating]] = dict(
    log=lambda r2: uf.log(r2) * 0.5,
    log1p=lambda r2: uf.log1p(uf.sqrt(r2)),
    linear=lambda r2: uf.sqrt(r2),
    sqrt=lambda r2: uf.sqrt(uf.sqrt(r2)),
    square=lambda r2: r2,
    cube=lambda r2: _power(r2, 1.5),
    fourth=lambda r2: r2**2,
    exp=lambda r: uf.exp(uf.sqrt(r)),
    invlog=lambda r2: 1 / (uf.log(r2) * 0.5),
    invlog1p=lambda r2: 1 / uf.log1p(uf.sqrt(r2)),
    invlinear=lambda r2: 1 / uf.sqrt(r2),
    invsqrt=lambda r2: 1 / uf.sqrt(uf.sqrt(r2)),
    invsquare=lambda r2: 1 / r2,
    invcube=lambda r2: 1 / _power(r2, 1.5),
    invfourth=lambda r2: 1 / r2**2,
    invexp=lambda r2: 1 / uf.exp(uf.sqrt(r2)),
)
spiral_functions_on_r2 = {name: njit(inline="always")(function) for name, function in spiral_functions_on_r2.items()}

assert set(spiral_functions.keys()) == set(spiral_functions_on_r2.keys())

circular_bands_functions: dict[str, Callable[[float], Floating]] = dict(
    identity=identity, mod_tau=lambda r: r % tau, sin=uf.sin, cos=uf.cos
)
circular_bands_functions["mod_tau"] = njit(inline="always")(circular_bands_functions["mod_tau"])


@njit(inline='always')
def bit_count(x: int):
    # Brian Kernighan's trick
    count = 0
    while x:
        x &= x - 1  # clears the lowest set bit
        count += 1
    return count


max_two_adic_order = 60


@njit(inline='always')
def two_adic_order(n: int):
    """v2(n): highest power of 2 dividing n"""
    if n == 0:
        return max_two_adic_order
    count = 0
    while n & 1 == 0:  # lowest bit is 0
        n >>= 1
        count += 1
    return count


@njit(inline='always')
def two_adic_power(n: int):
    """2^{v2(n)}: largest power of 2 dividing n"""
    if n == 0:
        return 1 << max_two_adic_order
    return 1 << int(two_adic_order(n))


@njit(inline='always')
def two_adic_norm(n: int):
    """|n|_2: 2-adic norm"""
    if n == 0:
        return 0.0
    return 1.0 / two_adic_power(n)


altered_transform_functions: dict[str, Callable[[float], float]] = dict(
    identity=identity,
    bit_count=lambda x: bit_count(int(x)),
    two_adic_order=lambda x: two_adic_order(int(x)),
    two_adic_power=lambda x: two_adic_power(int(x)),
    two_adic_norm=lambda x: two_adic_norm(int(x)),
)
altered_transform_functions = {
    name: function if name == "identity" else njit(inline="always")(function)
    for name, function in altered_transform_functions.items()
}

altered_combiner_functions: dict[str, Callable[[float, float], float]] = {
    'sum': lambda a, b: a + b,
    'xor': lambda a, b: int(a) ^ int(b),
    'dist': lambda a, b: abs(a - b),
    'prod': lambda a, b: a * b,
    'max': lambda a, b: max(a, b),
    'min': lambda a, b: min(a, b),
    'or': lambda a, b: int(a) | int(b),
    'and': lambda a, b: int(a) & int(b),
}
altered_combiner_functions = {
    name: njit(inline="always")(function) for name, function in altered_combiner_functions.items()
}

quantize_functions: dict[str | None, Callable[[float], float]] = {
    "half_ceil": lambda x: float(floor(x + 0.5)),
    "floor": lambda x: float(floor(x)),
}
quantize_functions = {name: njit(inline="always")(function) for name, function in quantize_functions.items()}
quantize_functions[None] = identity


@closure
def _set_function_names():
    for functions_collection in (
        spiral_functions,
        spiral_functions_on_r2,
        circular_bands_functions,
        altered_transform_functions,
        altered_combiner_functions,
        quantize_functions,
    ):
        for name, function in functions_collection.items():
            if name is None:
                continue
            if function.__name__ in ['sin', 'cos']:
                continue
            function.__name__ = name


@lru_cache(maxsize=128)
def get_zoom_functions(
    *,
    p: float | str | None = None,
    force_grow: float = 0.0,
    growth_metric_p: float | None = None,
    cloudy: float | None = None,
    cloudy0: float | None = None,
    cloudy1: float | None = None,
    cloudy2: float | None = None,
    cloudy3: float | None = None,
    previous_count: int | float | None = None,
    original_start: bool = True,
    initial_behavior: str | None = None,
    invert_distance_diffs: bool = False,
    spiral_factor: float | None = None,
    spiral_function: str | None = None,
    spiral_preadd: float | None = None,
    spiral_radius_metric: Number | Real | str | None = None,
    scaling_factor: float | None = None,
    scaling_function: str | None = None,
    scaling_preadd: float | None = None,
    search_by: str = 'similarity',
    circular_bands: str | None = None,
    altered_p: float | None = None,
    altered_pretransform: str | None = None,
    pretransform: str | None = None,  # Same as above, but just reduce param name length
    altered_combiner: str | None = None,
    combiner: str | None = None,  # Same as above, but just reduce param name length
    altered_posttransform: str | None = None,
    posttransform: str | None = None,  # Same as above, but just reduce param name length
    downsample: int | None = None,
    grid_zoom: int = 1,
    quantize: str | None = None,
):
    # NOTE: radial_spiral is an old name for spiral_factor
    assert original_start is True, "False original_start has lost its original meaning"
    assert growth_metric_p is None, "I don't know if this is supported anymore"
    assert downsample is None, "Not supported anymore; use grid_zoom with quantize instead"

    assert isinstance(force_grow, float)
    assert sum(item is not None for item in (cloudy, cloudy0, cloudy1, cloudy2, cloudy3)) <= 1
    assert cloudy is None or (isinstance(cloudy, float) and cloudy >= 0.0)
    assert cloudy0 is None or (isinstance(cloudy0, float) and cloudy0 >= 0.0)
    assert cloudy1 is None or (isinstance(cloudy1, float) and cloudy1 >= 0.0)
    assert cloudy2 is None or (isinstance(cloudy2, float) and cloudy2 >= 0.0)
    assert cloudy3 is None or (isinstance(cloudy3, float) and cloudy3 >= 0.0)
    assert previous_count is None or isinstance(previous_count, int) or previous_count == np.inf
    assert isinstance(original_start, bool)
    assert isinstance(invert_distance_diffs, bool)
    assert spiral_factor is None or isinstance(spiral_factor, float)
    assert spiral_function is None or spiral_function in spiral_functions
    assert spiral_preadd is None or isinstance(spiral_preadd, float)
    assert scaling_factor is None or isinstance(scaling_factor, float)
    assert scaling_function is None or scaling_function in spiral_functions
    assert scaling_preadd is None or isinstance(scaling_preadd, float)
    assert search_by in ('similarity', 'value')
    # assert isinstance(downsample, int)

    if previous_count is None:
        previous_count = 1 if search_by == 'similarity' else 0

    if force_grow == 0.0:
        assert growth_metric_p is None

    if previous_count <= 1 and search_by == 'similarity':
        assert initial_behavior is None
    if previous_count == 0 and search_by == 'value':
        assert initial_behavior is None
    if initial_behavior is None:
        initial_behavior = 'average'
    match initial_behavior:
        case 'average':
            average_initial = True
        case 'zero':
            average_initial = False
        case _:
            assert False

    if p is None:
        assert altered_p is not None
        p = 'altered'
    if p != 'radial':
        assert spiral_factor is None
        assert spiral_function is None
        assert spiral_preadd is None
        assert spiral_radius_metric is None
    if spiral_factor == 0.0:
        assert spiral_function is None
        assert spiral_radius_metric is None
    if p != 'circular':
        assert scaling_factor is None
        assert scaling_function is None
        assert scaling_preadd is None
        assert circular_bands is None
    if circular_bands is not None:
        assert search_by == 'value'
        assert False, (
            'Not supported because it does not look good,'
            'also its semantics conflicts with when previous_count is nontrivial and previous values are added up,'
            'but need to mod some value likely tau which conflicts with range of sin or cos'
        )
    circular_bands = circular_bands if circular_bands is not None else 'mod_tau'
    if spiral_preadd is None:
        spiral_preadd = 0.0

    if p != 'altered':
        assert altered_p is None
        assert altered_pretransform is None
        assert pretransform is None
        assert altered_combiner is None
        assert combiner is None
        assert altered_posttransform is None
        assert posttransform is None

    use_circular_distance = False
    match p:
        case float():
            distance_function = make_get_p_norm_distance(p)
        case 'radial' | 'circular':
            use_circular_distance = True
            assert (search_by == 'value' and not average_initial) or search_by == 'similarity', (
                'Cannot average values if values represent circular values'
            )

            if p == 'circular':
                if scaling_factor is None:
                    scaling_factor = 1.0
                if scaling_function is None:
                    scaling_function = 'log'
                if scaling_preadd is None:
                    scaling_preadd = 0.0
                # The code with "spiral" words was already written, so we reuse that code for the similar "scaling" logic.
                spiral_factor = scaling_factor
                spiral_function = scaling_function
                spiral_preadd = scaling_preadd
            if spiral_factor is None:
                spiral_factor = 0.0
            if spiral_function is None:
                spiral_function = 'log'
            if spiral_radius_metric is None:
                spiral_radius_metric = 2.0

            # Nontrivial spiral_preadd is incompatible with the simplified computation of spiral_radius_metric==2.0, so have to special case it back to default.
            if (spiral_radius_metric == 2.0 or spiral_radius_metric == '2.0mod') and spiral_preadd == 0.0:
                spiral_callable = spiral_functions_on_r2[spiral_function]
            else:
                spiral_callable = spiral_functions[spiral_function]

            match spiral_radius_metric:
                case 2.0:
                    if spiral_preadd == 0.0:
                        spiral_radius_function = get_euclidean_norm2
                    else:
                        spiral_radius_function = make_get_p_norm(2.0)
                case Number():
                    spiral_radius_function = make_get_p_norm(spiral_radius_metric)
                case 'knight':
                    spiral_radius_function = get_knight_norm
                case '2.0mod':
                    spiral_radius_function = get_euclidean_norm2_mod_tau
                    assert spiral_function in ['square', 'fourth']
                case _:
                    assert False

            @njit(inline='always')
            def spiral_angle_function(point0: tuple[float, float], point1: tuple[float, float]):
                x, y = sub_2d(point1, point0)
                r = spiral_radius_function((x, y))
                if r == 0.0:
                    return np.nan  # DONE remember to change to np.nan when I go tree_maker_new_float
                # NOTE: the final outside `% tau` is needed to get the spirals right # TODO why? # NOTE I removed it, add back in the %tau if results show it is needed
                # return (uf.arctan2(y, x) + spiral_factor * spiral_callable(r + spiral_preadd)) % tau
                return uf.arctan2(y, x) + spiral_factor * spiral_callable(abs(r + spiral_preadd))

            # circular_bands_callable = circular_bands_functions[circular_bands]

            @njit(inline='always')
            def circular_function(point0: tuple[float, float], point1: tuple[float, float]):
                x, y = sub_2d(point1, point0)
                r = spiral_radius_function((x, y))
                # NOTE Got rid of support for circular_bands_callable, which gets rid of the final outside %tau, see above note on `% tau`
                # return circular_bands_callable(spiral_factor * spiral_callable(r + spiral_preadd))
                return spiral_factor * spiral_callable(abs(r + spiral_preadd))

            match p:
                case 'radial':
                    distance_function = spiral_angle_function
                case 'circular':
                    distance_function = circular_function
                case _:  # pyright: ignore[reportUnnecessaryComparison] -- Keep the exhaustive runtime guard.
                    assert False  # pyright: ignore[reportUnreachable] -- Keep the runtime dispatch guard.
        case 'knight':
            distance_function = get_knight_norm_distance
        case 'wall':
            assert False, 'Not supported, code outdated and not intended to function'
        case 'spike':
            assert False, 'Not supported, code outdated and broken'

        case 'altered':
            if altered_p is None:
                altered_p = 1.0
            assert isinstance(altered_p, float) and np.isfinite(altered_p)
            assert altered_pretransform is None or pretransform is None
            if altered_pretransform is None:
                altered_pretransform = pretransform or 'identity'
            assert altered_combiner is None or combiner is None
            if altered_combiner is None:
                altered_combiner = combiner
            assert altered_combiner is not None
            assert altered_posttransform is None or posttransform is None
            if altered_posttransform is None:
                altered_posttransform = posttransform or 'identity'

            pretransform_function = altered_transform_functions[altered_pretransform]
            combiner_function = altered_combiner_functions[altered_combiner]
            posttransform_function = altered_transform_functions[altered_posttransform]

            if altered_p == 1.0:

                @njit(inline='always')
                def value_function(point0: tuple[float, float], point1: tuple[float, float]):
                    x, y = sub_2d(point1, point0)
                    x1, y1 = pretransform_function(abs(x)), pretransform_function(abs(y))
                    z = combiner_function(x1, y1)
                    z1 = posttransform_function(z)
                    return float(z1)

            else:

                @njit(inline='always')
                def value_function(point0: tuple[float, float], point1: tuple[float, float]):
                    x, y = sub_2d(point1, point0)
                    x1, y1 = (
                        pretransform_function(_power(abs(x), altered_p)),
                        pretransform_function(_power(abs(y), altered_p)),
                    )
                    z = combiner_function(x1, y1)
                    z1 = posttransform_function(z)
                    return _power(z1, 1 / altered_p)

            distance_function = value_function
        case _:
            assert False

    quantize_function = quantize_functions[quantize]

    if all(item is None for item in (cloudy, cloudy0, cloudy1, cloudy2, cloudy3)):

        @njit(inline="always")
        def cloudy_function(priority: float) -> Floating:
            return priority
    elif cloudy is not None:

        @njit(inline='always')
        def cloudy_function(priority: float) -> Floating:
            cloudy_range = abs(priority * cloudy)
            return priority + np.random.uniform(-cloudy_range, cloudy_range)

    elif cloudy0 is not None:

        @njit(inline='always')
        def cloudy_function(priority: float) -> Floating:
            return priority + np.random.uniform(-cloudy0, cloudy0)

    elif cloudy1 is not None:

        @njit(inline='always')
        def cloudy_function(priority: float) -> Floating:
            return np.random.normal(priority, cloudy1)

    elif cloudy2 is not None:

        @njit(inline='always')
        def cloudy_function(priority: float) -> Floating:
            cloudy_range = abs(priority * cloudy2)
            return np.random.normal(priority, cloudy_range)

    elif cloudy3 is not None:

        @njit(inline='always')
        def cloudy_function(priority: float) -> Floating:
            if priority == 0.0:
                return 0.0
            sign = uf.sign(priority)
            log_abs_priority = float(uf.log(abs(priority)))
            return sign * np.random.lognormal(log_abs_priority, cloudy3)

    @njit
    def zoom_node_data_function(a: TreeMakingPriorityParameters):
        grid = a.extra_data
        each_node_origin = a.node_tags
        start_node_reference = a.previous_node if a.previous_node != -1 else a.next_node
        start_node = (
            at1(a.each_node_start_node, start_node_reference)
            if original_start
            else a.components.find(at1(a.each_node_start_node, start_node_reference))
        )
        next_node = a.next_node
        if use_circular_distance and start_node == next_node:
            return np.nan
        origin = (float(at2(each_node_origin, start_node, 0)), float(at2(each_node_origin, start_node, 1)))
        next_ = grid.unflatten_index(next_node)
        next_ = divscalar_2d(next_, grid_zoom)
        next_ = quantize_function(next_[0]), quantize_function(next_[1])
        # origin should come pre zoomed
        return distance_function(origin, next_)

    @njit
    def zoom_priority_function(a: TreeMakingPriorityParameters):
        # print(a)

        priority = 0.0
        start_next_distance = a.next_node_data

        previous_node = a.previous_node
        i = 0
        while i < previous_count:
            if previous_node == -1:
                break
            start_previous_distance = at1(a.previous_nodes_data, previous_node)
            if np.isnan(start_previous_distance):
                break
            if use_circular_distance:
                diff = (start_next_distance - start_previous_distance) % tau
                priority += min(diff, tau - diff)
            else:
                priority += abs(start_next_distance - start_previous_distance)
            i += 1
            previous_node = at1(a.each_node_previous_node, previous_node)
        if i:
            priority /= i if average_initial else previous_count
        if invert_distance_diffs:
            priority = -priority

        priority = cloudy_function(priority)

        if force_grow:
            growth_measure: Floating = np.nan_to_num(start_next_distance, nan=0.0)  # pyright: ignore[reportAssignmentType] -- A scalar input produces a scalar of the same dtype.
            growth = force_grow * growth_measure
            priority += growth

        return priority, np.random.random_sample()

    @njit
    def zoom_priority_function_search_by_value(a: TreeMakingPriorityParameters):
        # print(a)

        start_next_distance = a.next_node_data
        priority = start_next_distance

        previous_node = a.previous_node
        i = 0
        while i < previous_count:
            if previous_node == -1:
                break
            start_previous_distance = at1(a.previous_nodes_data, previous_node)
            if np.isnan(start_previous_distance):
                break
            priority += start_previous_distance
            i += 1
            previous_node = at1(a.each_node_previous_node, previous_node)
        if i and not use_circular_distance:
            priority /= i + 1 if average_initial else previous_count + 1
        if use_circular_distance:
            priority %= tau
        if invert_distance_diffs:
            priority = -priority

        priority = cloudy_function(priority)

        if force_grow:
            growth_measure: Floating = np.nan_to_num(start_next_distance, nan=0.0)  # pyright: ignore[reportAssignmentType] -- A scalar input produces a scalar of the same dtype.
            growth = force_grow * growth_measure
            priority += growth

        return priority, np.random.random_sample()

    match search_by:
        case 'similarity':
            return zoom_node_data_function, zoom_priority_function
        case 'value':
            return zoom_node_data_function, zoom_priority_function_search_by_value
        case _:  # pyright: ignore[reportUnnecessaryComparison] -- Keep the exhaustive runtime guard.
            assert False  # pyright: ignore[reportUnreachable] -- Keep the runtime dispatch guard.


def test_run():  # Not really tested anymore
    size = 2
    m, n = size, size
    # set_seed(0)

    empty = create_connected_2d_grid((m, n), 'four')
    empty.graph.randomize_neighbors_orders()
    tree = create_not_connected_2d_grid((m, n), 'four')

    start_nodes = np.random.randint(tree.graph.nodes_count, size=5)

    node_data_function, priority_function = get_zoom_functions(
        p=2.0,
        force_grow=1.0,
        cloudy=1.0,
        previous_count=2,
        original_start=True,
        initial_behavior='average',
    )

    search_order, *_ = make_undirected_tree_generalized_general(
        graph=empty.graph,
        start_nodes=start_nodes,
        node_tags=np.zeros((tree.graph.nodes_count, 2), dtype=np.float64),
        update_graph=True,
        all_start=False,
        out_graph=tree.graph,
        node_data_function=node_data_function,
        priority_function=priority_function,
        select_priority=0.5,
        extra_data=tree,
    )
    print('hello')
    print(stringify_grid(tree))
    cycle = create_hamiltonian_cycle_grid_from_tree_grid(tree)
    print('hello')
    print(stringify_grid(cycle))
    walk = get_hamiltonian_cycle_walk(cycle.graph)
    print(walk)
    print(search_order)


# Don't need this, only had this when I didn't njit this logic and it was slow
@cache
def create_fixed_but_random_empty_graph(shape: tuple[int, int], connectivity: str):
    set_seed(0)
    empty = create_connected_2d_grid(shape, connectivity)
    empty.graph.randomize_neighbors_orders()
    return empty


def clip(x: int, min_value: int, max_value: int) -> int:
    return max(min_value, min(max_value, x))


def get_clipper(min_value: int, max_value: int):
    def clipper(x: int):
        return clip(x, min_value, max_value)

    return clipper


@njit
def construct_start_nodes(tree: GridState, starts: Matrix[StandardInt]):
    return np.asarray([tree.flatten_index(coordinates) for coordinates in starts], dtype=np.int64)


@njit
def construct_each_node_origin(
    nodes_count: int, start_nodes: Vector[StandardInt], matching_origins: Matrix[np.float64]
) -> Matrix[np.float64]:
    each_node_origin: Matrix[np.float64] = np.empty((nodes_count, 2), dtype=np.float64)
    for i in range(len(start_nodes)):
        each_node_origin[start_nodes[i]] = matching_origins[i]
    return each_node_origin


class ZoomParameters(TypedDict, total=False):
    p: float | str | None
    force_grow: float
    growth_metric_p: float | None
    cloudy: float | None
    cloudy0: float | None
    cloudy1: float | None
    cloudy2: float | None
    cloudy3: float | None
    previous_count: int | float | None
    original_start: bool
    initial_behavior: str | None
    invert_distance_diffs: bool
    spiral_factor: float | None
    spiral_function: str | None
    spiral_preadd: float | None
    spiral_radius_metric: Number | Real | str | None
    scaling_factor: float | None
    scaling_function: str | None
    scaling_preadd: float | None
    search_by: str
    circular_bands: str | None
    altered_p: float | None
    altered_pretransform: str | None
    pretransform: str | None
    altered_combiner: str | None
    combiner: str | None
    altered_posttransform: str | None
    posttransform: str | None
    downsample: int | None
    grid_zoom: int
    quantize: str | None


class GridTreeParameters(ZoomParameters, total=False):
    """Tree construction options forwarded alongside zoom-priority parameters."""

    connectivity: str | None
    starts_count: int | None
    starts: str | list[tuple[int, int]] | None
    origins: str | list[tuple[float, float]] | None
    select_priority: int | float


class GridTreeOptions(GridTreeParameters):
    seed: Required[int]


def create_grid_tree_using_zoom_priority_new_high_previous_count_float_priority(
    *,
    tree_shape: tuple[int, int],
    seed: int,
    generate_cycle: bool,
    generate_tree: bool = True,
    connectivity: str | None = None,
    starts_count: int | None = None,
    starts: str | list[tuple[int, int]] | None = None,
    origins: str | list[tuple[float, float]] | None = None,
    select_priority: int | float = 0,
    **kwargs: Unpack[ZoomParameters],
):
    info('enter tree_maker_new_high_float')
    original_connectivity = connectivity
    if connectivity is None:
        connectivity = 'four'
    assert isinstance(tree_shape, tuple) and len(tree_shape) == 2
    assert isinstance(seed, int)
    assert isinstance(generate_cycle, bool)
    assert isinstance(generate_tree, bool)
    if generate_cycle:
        assert generate_tree
    assert isinstance(connectivity, str)
    assert starts_count is None or (isinstance(starts_count, int) and starts_count >= 1)
    assert (
        starts is None
        or starts in ['nearest', 'all', 'border']
        or (
            isinstance(starts, list)
            and all(isinstance(coordinates, tuple) for coordinates in starts)
            and all(len(coordinates) == 2 for coordinates in starts)
            and all(isinstance(x, int) and isinstance(y, int) for x, y in starts)
        )
    )
    assert (
        origins is None
        or origins in ['match', 'bounds']
        or (
            isinstance(origins, list)
            and all(isinstance(coordinates, tuple) for coordinates in origins)
            and all(len(coordinates) == 2 for coordinates in origins)
        )
    )
    assert isinstance(select_priority, (int, float))

    if starts is None and origins is None and starts_count is None:
        starts_count = 1
    if starts_count == 1:
        assert 'original_start' not in kwargs

    assert not (isinstance(select_priority, float) and select_priority in (0.0, 1.0)), (
        'Use 0 and -1 for front and back select_priority'
    )

    if connectivity != 'four':
        assert not generate_cycle

    m, n = tree_shape
    empty = create_connected_2d_grid(tree_shape, connectivity)
    tree = create_not_connected_2d_grid(tree_shape, connectivity)
    set_seed(seed + 1)
    empty.graph.randomize_neighbors_orders()

    start_coordinates: Matrix[StandardInt]
    all_start = False
    if starts_count is not None:
        set_seed(seed)
        start_nodes = np.random.randint(tree.graph.nodes_count, size=starts_count)
        each_node_origin: Matrix[np.float64] = np.empty((tree.graph.nodes_count, 2), dtype=np.float64)
        for i in range(len(start_nodes)):
            each_node_origin[start_nodes[i]] = tree.unflatten_index(at1(start_nodes, i))
        use_special_algorithm = starts_count == 1
    else:
        assert origins is not None
        if isinstance(starts, str) and starts != 'nearest':
            match starts:
                case 'all':
                    assert isinstance(origins, list) and len(origins) == 1
                    all_start = True
                    start_coordinates = np.indices((m, n)).reshape(2, -1).T
                case 'border':  # Used to be 'boundary'
                    assert (isinstance(origins, list) and len(origins) == 1) or origins == 'match'
                    start_coordinates = get_rectangle_perimeter_coordinates(m, n)
                case _:
                    assert False
            if origins == 'match':
                matching_origins = start_coordinates
            else:
                assert len(origins) == 1
                matching_origins = np.broadcast_to(origins, (len(start_coordinates), 2))
        elif starts is None or starts == 'nearest':
            if origins == 'bounds':
                origins = [(0, 0), (0, n), (m, n), (m, 0)]
            assert isinstance(origins, list)
            starts_and_origins: list[tuple[tuple[int, ...], tuple[float, float]]] = []
            for origin in origins:
                assert isinstance(origin, tuple) and len(origin) == 2
                grid_coordinates_grid: list[tuple[int, ...]] = []
                for coordinate, bound in zip(origin, (m - 1, n - 1), strict=True):
                    grid_coordinate_set: set[int] = set()
                    if isinstance(coordinate, float):
                        assert coordinate % 1.0 != 0.0, "Use int instead of float for perfectly integer coordinates"
                    grid_coordinate_set.add(clip(math.floor(coordinate), 0, bound))
                    grid_coordinate_set.add(clip(math.ceil(coordinate), 0, bound))
                    grid_coordinates_grid.append(tuple(grid_coordinate_set))
                start_grid_coordinates = list(product(*grid_coordinates_grid))
                starts_and_origins.extend(
                    zip(start_grid_coordinates, [origin] * len(start_grid_coordinates), strict=True)
                )
            resolved_starts, matching_origins = zip(*starts_and_origins, strict=True)
            # Each product chooses one coordinate per validated 2-coordinate origin; dtype is explicit.
            start_coordinates = cast(Matrix[np.int64], np.asarray(resolved_starts, dtype=np.int64))
        else:
            assert isinstance(starts, list)
            start_coordinates = np.asarray(starts, dtype=np.int64)
            if origins == 'match':
                matching_origins = starts  # NOTE not a copy
            else:
                assert isinstance(origins, list) and len(origins) == 1
                matching_origins = origins * len(starts)
        start_nodes = construct_start_nodes(tree, start_coordinates)
        # Normalize mixed integer/fractional origins before Numba indexes them.
        each_node_origin = construct_each_node_origin(
            tree.graph.nodes_count, start_nodes, np.asarray(matching_origins, dtype=np.float64)
        )
        use_special_algorithm = len(origins) == 1
    if all_start:
        assert kwargs.get('search_by') == 'value'
        assert original_connectivity is None
    info(f'{start_nodes = }')

    grid_zoom = kwargs.get('grid_zoom', 1)
    info(f'{grid_zoom = }')
    each_node_origin /= grid_zoom

    zoom_node_data_function, original_zoom_priority_function = get_zoom_functions(**kwargs)
    if isinstance(select_priority, numbers.Integral) and select_priority == -1:
        # TODO Try to make it so we don't always have to recompile this function
        @njit(inline='always')
        def inverted_zoom_priority_function(a: TreeMakingPriorityParameters):
            p0, p1 = original_zoom_priority_function(a)
            return -p0, -p1

        zoom_priority_function = inverted_zoom_priority_function
        select_priority = 0
    else:
        zoom_priority_function = original_zoom_priority_function

    # Special is used for when the node_data_function does not depend on the previous node.
    # General is used when the node_data_function depends on the previous node.
    set_seed(seed + 2)
    if use_special_algorithm:
        info('special')
        the_function = make_undirected_tree_generalized_special
    else:
        info('general')
        the_function = make_undirected_tree_generalized_general
    info(f'{generate_tree = }')
    search, each_node_previous_node, each_node_start_node, previous_nodes_data = the_function(
        graph=empty.graph,
        start_nodes=start_nodes,
        node_tags=each_node_origin,
        out_graph=tree.graph,
        node_data_function=zoom_node_data_function,
        priority_function=zoom_priority_function,
        select_priority=select_priority,
        extra_data=tree,
        update_graph=generate_tree,
        all_start=all_start,
    )
    info('done tree')
    if generate_cycle:
        info('generate cycle')
        cycle = create_hamiltonian_cycle_grid_from_tree_grid(tree)
        info('done generate cycle')
    else:
        cycle = None
    return search, tree, cycle, each_node_previous_node, each_node_start_node, previous_nodes_data


info = null
