"""Translate Rainbow Smoke's growth priorities to minimum-label index keys."""

import numpy as np
from numba import njit

from vir.core.base.numeric_types import Integer, StandardInt, StandardIntType, Vector, at1
from vir.systems.rainbow_smoke_runtime.canvas import GrowthGraph


@njit
def random_labels(size: int, int_type: StandardIntType, rng: np.random.Generator):
    nodes_by_label = np.arange(size, dtype=int_type)
    rng.shuffle(nodes_by_label)
    labels_by_node = np.empty(size, dtype=int_type)
    for label in range(size):
        labels_by_node[at1(nodes_by_label, label)] = label
    return labels_by_node, nodes_by_label


@njit(inline='always')
def temporal_label(order: Integer, size: int, latest: bool) -> Integer:
    return size - 1 - order if latest else order


@njit
def discover_frontier(
    graph: GrowthGraph,
    node: Integer,
    paint: Vector[StandardInt],
    labels_by_node: Vector[StandardInt],
    nodes_by_label: Vector[StandardInt],
    discovered: int,
    latest: bool,
    rng: np.random.Generator,
) -> int:
    """Assign the next discovery labels, uniformly shuffling this placement's new pixels."""
    end = discovered
    size = len(paint)
    for neighbor in graph.get_neighbors(node):
        if paint[neighbor] == -1 and labels_by_node[neighbor] == -1:
            nodes_by_label[temporal_label(end, size, latest)] = neighbor
            end += 1
    # Fisher-Yates in discovery order, so earliest and latest use the same
    # random ordering when they discover the same neighbors from the same RNG state.
    for order in range(end - 1, discovered, -1):
        label = temporal_label(order, size, latest)
        other = temporal_label(rng.integers(discovered, order + 1), size, latest)
        nodes_by_label[label], nodes_by_label[other] = at1(nodes_by_label, other), at1(nodes_by_label, label)
    for order in range(discovered, end):
        label = temporal_label(order, size, latest)
        labels_by_node[at1(nodes_by_label, label)] = label
    return end
