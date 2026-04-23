from functools import cache

import numba as nb
import numpy as np
from numba import njit
from numba.experimental import jitclass

from tori.core.base import stringify_1d_array


@cache
def get_graph_jitclass(count_type):
    assert issubclass(count_type, np.integer)
    count_type_numba = nb.from_dtype(count_type)
    graph_spec = (
        ('nodes_count', count_type_numba),
        ('max_neighbors_count', count_type_numba),
        ('neighbors_array', count_type_numba[:, :]),
        ('neighbor_counts', count_type_numba[:]),
    )

    @jitclass(graph_spec)
    class Graph:
        def __init__(self, nodes_count, max_neighbors_count):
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

        def get_neighbors(self, from_node):
            return self.neighbors_array[from_node][: self.neighbor_counts[from_node]]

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

# # Old version
# @njit
# def make_undirected_tree(graph, start_node, out_graph, priority_function, data):
#     '''
#     Assume out_graph has no connections for the corresponding connected part of graph that start is in
#     '''
#     n = graph.nodes_count
#     has_been_explored = np.zeros(n, dtype=np.bool)
#     frontier = ArrayHeap1(n, 4)
#     node_iteration = 0
#     edge_iteration = 0
#     priority = priority_function(start_node, -1, -1, -1, start_node, node_iteration, edge_iteration, -1, data)
#     frontier.heappush((float(priority), float(start_node), -1.0, -1.0))
#     while frontier:
#         priority, current_node, from_node, from2_node = frontier.heappop()
#         current_node = int(current_node)
#         from_node = int(from_node)
#         from2_node = int(from2_node)
#         if has_been_explored[current_node]:
#             continue
#         has_been_explored[current_node] = True
#         node_iteration += 1
#         if from_node >= 0:
#             out_graph.add_bidirectional_connection(from_node, current_node)
#         for next_node in graph.get_neighbors(current_node):
#             if not has_been_explored[next_node]:
#                 edge_iteration += 1
#                 priority1 = priority_function(
#                     start_node,
#                     from2_node,
#                     from_node,
#                     current_node,
#                     next_node,
#                     node_iteration,
#                     edge_iteration,
#                     priority,
#                     data,
#                 )
#                 frontier.heappush((float(priority1), float(next_node), float(current_node), float(from_node)))


# tree_making_priority_parameters_spec = (
#     ('start_nodes', nb.int64[:]),
#     ('start_attributes', nb.int64[:]),
#     ('start_node', nb.int64),
#     ('start_attribute', nb.int64),
#     ('previous_nodes', nb.int64[:]),
#     ('next_node', nb.int64),
#     ('', nb.int64),
#     ('', nb.int64),
#     ('', nb.int64),
#     ('', nb.int64),
#     ('', nb.int64),
# )


# @njit
# def make_undirected_tree_generalized(
#     graph, start_nodes, start_attributes, out_graph, priority_function, history_length, data
# ):
#     '''
#     Assume out_graph has no connections for the corresponding connected part of graph that start is in
#     '''
#     assert history_length >= 2
#     n = graph.nodes_count
#     search_order = np.full(n, -1, dtype=np.int64)
#     has_been_explored = np.zeros(n, dtype=np.bool)
#     components = DisjointSetUnionSpecial(n)
#     frontier = ArrayHeap1(n, 1 + history_length)
#     node_iteration = 0
#     edge_iteration = 0
#     priority_and_previous_nodes = np.full(1 + history_length, -1.0, dtype=np.float64)
#     for start_node in start_nodes:
#         priority_and_previous_nodes[0] = priority_function(
#             start_nodes=start_nodes,
#             start_attributes=start_attributes,
#             start_node=start_node,
#             start_attribute=start_attributes[start_node],
#             previous_nodes=priority_and_previous_nodes[1:],
#             next_node=start_node,
#             node_iteration=node_iteration,
#             edge_iteration=edge_iteration,
#             previous_priority=-np.inf,
#             components=components,
#             extra_data=data,
#         )
#         frontier.heappush(priority_and_previous_nodes)
#     while frontier:
#         priority_and_previous_nodes[:] = frontier.heappop()
#         priority = priority_and_previous_nodes[0]
#         current_node = int(priority_and_previous_nodes[1])
#         previous_node = int(priority_and_previous_nodes[2])
#         if not components.union_by_first(previous_node, current_node):
#             continue
#         start_node = components.find(previous_node)
#         start_attribute = start_attributes[start_node]
#         has_been_explored[current_node] = True
#         search_order[node_iteration] = current_node
#         node_iteration += 1
#         if previous_node >= 0:
#             out_graph.add_bidirectional_connection(previous_node, current_node)
#         priority_and_previous_nodes[2:] = priority_and_previous_nodes[1:-1]
#         for next_node in graph.get_neighbors(current_node):
#             if not has_been_explored[next_node] or not components.connected(current_node, next_node):
#                 edge_iteration += 1
#                 priority_and_previous_nodes[1] = float(next_node)
#                 priority_and_previous_nodes[0] = priority_function(
#                     start_nodes=start_nodes,
#                     start_attributes=start_attributes,
#                     start_node=start_node,
#                     start_attribute=start_attribute,
#                     previous_nodes=priority_and_previous_nodes[1:],
#                     next_node=next_node,
#                     node_iteration=node_iteration,
#                     edge_iteration=edge_iteration,
#                     previous_priority=priority,
#                     components=components,
#                     extra_data=data,
#                 )
#                 frontier.heappush(priority_and_previous_nodes)
#         if node_iteration == n:
#             return


@njit
def get_hamiltonian_cycle_walk(graph):
    n = graph.nodes_count
    order = np.empty(n, dtype=np.int64)
    order[0] = 0
    current = 0
    prev = -1  # no previous node for the start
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
