"""Exact mutable AABB hierarchy with balanced update depth and minimum-label pruning.

Ported from the Rainbow Smoke geometry and precision studies. Points occupy leaves;
internal boxes and minimum labels are refitted after updates and rotations.
"""

from functools import cache
from typing import final

import numba as nb
import numpy as np

from vir.core.base.jit import from_dtype, jitclass, njit
from vir.core.base.numeric_types import (
    Array3D,
    Coordinate,
    CoordinateType,
    Floating,
    Integer,
    Matrix,
    Vector,
    at1,
    at2,
    at3,
)
from vir.core.structures.nearest_neighbor.capacity import HIERARCHY_CAPACITY, validate_capacity


@cache
def get_live_hierarchy_class(
    metric: float = 2.0, coordinate_type: CoordinateType = np.float64, instrument: bool = False
):
    """Exact 3D index with one leaf per label and AVL-style height rotations."""
    if metric not in (1, 2, np.inf):
        raise ValueError('Hierarchy supports L1, L2, and Linf.')

    @njit(inline='always')
    def box_distance(bounds: Array3D[Coordinate], node: Integer, reference: Vector[Coordinate]):
        value: Floating = 0.0
        for d in range(3):
            gap = coordinate_type(
                max(at3(bounds, node, d, 0) - at1(reference, d), at1(reference, d) - at3(bounds, node, d, 1), 0.0)
            )
            if metric == 2:
                value += gap * gap
            elif metric == 1:
                value += gap
            else:
                value = max(value, gap)
        return value

    coordinate_numba = from_dtype(coordinate_type)
    spec = [
        ('points', coordinate_numba[:, :]),
        ('label_to_leaf', nb.int32[:]),
        ('children', nb.int32[:, :]),
        ('parents', nb.int32[:]),
        ('heights', nb.int32[:]),
        ('minimum_labels', nb.int32[:]),
        ('bounds', coordinate_numba[:, :, :]),
        ('free_next', nb.int32[:]),
        ('root', nb.int32),
        ('free_head', nb.int32),
        ('next_unused', nb.int32),
        ('num_active', nb.int32),
        ('stack', nb.int32[:]),
        ('measures', nb.float64[:]),
        ('stats', nb.int64[:]),
    ]

    @final
    @jitclass(spec)
    class Hierarchy:
        def __init__(self, colors: Matrix[Coordinate], capacity: Integer) -> None:
            validate_capacity(capacity, HIERARCHY_CAPACITY)
            if colors.shape[1] != 3:
                raise ValueError('Expected three color coordinates.')
            self.points: Matrix[Coordinate] = np.empty((capacity, 3), coordinate_type)
            self.label_to_leaf: Vector[np.int32] = np.full(capacity, -1, np.int32)
            size = min(1024, max(1, 2 * capacity - 1))
            self.children: Matrix[np.int32] = np.empty((size, 2), np.int32)
            self.parents: Vector[np.int32] = np.empty(size, np.int32)
            self.heights: Vector[np.int32] = np.empty(size, np.int32)
            self.minimum_labels: Vector[np.int32] = np.empty(size, np.int32)
            self.bounds: Array3D[Coordinate] = np.empty((size, 3, 2), coordinate_type)
            self.free_next: Vector[np.int32] = np.empty(size, np.int32)
            self.root = self.free_head = -1
            self.next_unused = self.num_active = 0
            self.stack: Vector[np.int32] = np.empty(128, np.int32)
            self.measures: Vector[np.float64] = np.empty(128, np.float64)
            self.stats: Vector[np.int64] = np.zeros(8, np.int64)

        def __len__(self) -> int:
            return int(self.num_active)

        def allocate(self):
            if self.free_head != -1:
                node = self.free_head
                self.free_head: Integer = at1(self.free_next, node)
                return node
            node = self.next_unused
            if node == len(self.parents):
                size = min(2 * len(self.parents), 2 * len(self.points) - 1)
                if size <= node:
                    raise ValueError('Hierarchy capacity exceeded.')
                children = np.empty((size, 2), np.int32)
                parents = np.empty(size, np.int32)
                heights = np.empty(size, np.int32)
                labels = np.empty(size, np.int32)
                bounds = np.empty((size, 3, 2), coordinate_type)
                free_next = np.empty(size, np.int32)
                children[:node] = self.children
                parents[:node] = self.parents
                heights[:node] = self.heights
                labels[:node] = self.minimum_labels
                bounds[:node] = self.bounds
                free_next[:node] = self.free_next
                self.children, self.parents, self.heights = (children, parents, heights)
                self.minimum_labels, self.bounds, self.free_next = (labels, bounds, free_next)
                if instrument:
                    self.stats[6] += 1
            self.next_unused += 1
            return node

        def release(self, node: Integer):
            self.free_next[node] = self.free_head
            self.free_head = node

        def refit(self, node: Integer):
            left, right = (at2(self.children, node, 0), at2(self.children, node, 1))
            self.heights[node] = 1 + max(at1(self.heights, left), at1(self.heights, right))
            self.minimum_labels[node] = min(at1(self.minimum_labels, left), at1(self.minimum_labels, right))
            for d in range(3):
                self.bounds[node, d, 0] = min(at3(self.bounds, left, d, 0), at3(self.bounds, right, d, 0))
                self.bounds[node, d, 1] = max(at3(self.bounds, left, d, 1), at3(self.bounds, right, d, 1))

        def relink(self, parent: Integer, old: Integer, new: Integer):
            if parent == -1:
                self.root: Integer = new
            elif at2(self.children, parent, 0) == old:
                self.children[parent, 0] = new
            else:
                self.children[parent, 1] = new
            self.parents[new] = parent

        def balance(self, node: Integer):
            self.refit(node)
            left, right = (at2(self.children, node, 0), at2(self.children, node, 1))
            difference = at1(self.heights, right) - at1(self.heights, left)
            if -1 <= difference <= 1:
                return node
            side = 1 if difference > 1 else 0
            promoted = at2(self.children, node, side)
            first, second = (at2(self.children, promoted, 0), at2(self.children, promoted, 1))
            if at1(self.heights, first) > at1(self.heights, second):
                taller, shorter = (first, second)
            else:
                taller, shorter = (second, first)
            self.relink(at1(self.parents, node), node, promoted)
            self.children[promoted, 1 - side] = node
            self.parents[node] = promoted
            self.children[promoted, side] = taller
            self.parents[taller] = promoted
            self.children[node, side] = shorter
            self.parents[shorter] = node
            self.refit(node)
            self.refit(promoted)
            if instrument:
                self.stats[5] += 1
            return promoted

        def repair(self, node: Integer):
            while node != -1:
                node = self.balance(node)
                node = at1(self.parents, node)

        def enlargement(self, node: Integer, point: Vector[Coordinate]):
            before, after = (0.0, 0.0)
            for d in range(3):
                lo, hi = (at3(self.bounds, node, d, 0), at3(self.bounds, node, d, 1))
                before += hi - lo
                after += max(hi, at1(point, d)) - min(lo, at1(point, d))
            return (after - before, after, at1(self.heights, node))

        def put(self, label: Integer, point: Vector[Coordinate], _row: Integer):
            self[label] = point

        def __setitem__(self, label: Integer, point: Vector[Coordinate]):
            if at1(self.label_to_leaf, label) != -1:
                self.remove(label)
            leaf = self.allocate()
            self.label_to_leaf[label] = leaf
            self.points[label] = point
            self.children[leaf, 0] = self.children[leaf, 1] = -1
            self.heights[leaf] = 0
            self.minimum_labels[leaf] = label
            for d in range(3):
                self.bounds[leaf, d, 0] = self.bounds[leaf, d, 1] = at1(point, d)
            if self.root == -1:
                self.root = leaf
                self.parents[leaf] = -1
            else:
                sibling = self.root
                while at2(self.children, sibling, 0) != -1:
                    left, right = (at2(self.children, sibling, 0), at2(self.children, sibling, 1))
                    if self.enlargement(left, point) <= self.enlargement(right, point):
                        sibling = left
                    else:
                        sibling = right
                parent = self.allocate()
                self.relink(at1(self.parents, sibling), sibling, parent)
                self.children[parent, 0], self.children[parent, 1] = (sibling, leaf)
                self.parents[sibling] = self.parents[leaf] = parent
                self.repair(parent)
            self.num_active += 1
            if instrument:
                self.stats[3] += 1
                self.stats[7] = max(at1(self.stats, 7), self.num_active)

        def remove(self, label: Integer):
            leaf = at1(self.label_to_leaf, label)
            if leaf == -1:
                raise ValueError('Inactive label.')
            if leaf == self.root:
                self.root = -1
            else:
                parent = at1(self.parents, leaf)
                grandparent = at1(self.parents, parent)
                sibling = (
                    at2(self.children, parent, 1)
                    if at2(self.children, parent, 0) == leaf
                    else at2(self.children, parent, 0)
                )
                self.relink(grandparent, parent, sibling)
                self.release(parent)
                self.repair(grandparent)
            self.release(leaf)
            self.label_to_leaf[label] = -1
            self.num_active -= 1
            if instrument:
                self.stats[4] += 1

        def nearest(self, reference: Vector[Coordinate]):
            if self.root == -1:
                raise ValueError('Empty hierarchy.')
            best, best_label = (np.inf, np.int32(2147483647))
            self.stack[0], self.measures[0] = (self.root, 0.0)
            top = 1
            if instrument:
                self.stats[0] += 1
            while top:
                top -= 1
                node, bound = (at1(self.stack, top), at1(self.measures, top))
                if bound > best or (bound == best and at1(self.minimum_labels, node) >= best_label):
                    continue
                if instrument:
                    self.stats[1] += 1
                left, right = (at2(self.children, node, 0), at2(self.children, node, 1))
                if left == -1:
                    label = at1(self.minimum_labels, node)
                    value: Floating = 0.0
                    for d in range(3):
                        delta = abs(at2(self.points, label, d) - at1(reference, d))
                        if metric == 2:
                            value += delta * delta
                        elif metric == 1:
                            value += delta
                        else:
                            value = max(value, delta)
                    if (value, label) < (best, best_label):
                        best, best_label = (value, label)
                    if instrument:
                        self.stats[2] += 1
                    continue
                ld = box_distance(self.bounds, left, reference)
                rd = box_distance(self.bounds, right, reference)
                if (rd, at1(self.minimum_labels, right)) < (ld, at1(self.minimum_labels, left)):
                    left, right, ld, rd = (right, left, rd, ld)
                if rd <= best:
                    self.stack[top], self.measures[top] = (right, rd)
                    top += 1
                if ld <= best:
                    self.stack[top], self.measures[top] = (left, ld)
                    top += 1
            return (best_label, self.points[best_label, :])

    return Hierarchy
