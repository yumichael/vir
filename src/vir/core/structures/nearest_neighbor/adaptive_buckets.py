"""Exact occupied buckets with balanced trees for crowded leaves.

The occupancy hierarchy skips empty regions; promoted leaves share one balanced
AABB node pool. Coordinates are never replaced by bucket centers.
"""

from functools import cache
from typing import final

import numba as nb
import numpy as np

from vir.core.base import ufuncs as uf
from vir.core.base.jit import from_dtype, instance_type, jitclass, njit
from vir.core.base.numeric_types import (
    Floating,
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
    at2,
)
from vir.core.structures.nearest_neighbor.capacity import index_capacity, validate_capacity
from vir.core.structures.nearest_neighbor.live_hierarchy import get_live_hierarchy_class


@cache
def get_adaptive_bucket_class(
    metric: float = 2.0,
    side: int = 128,
    coordinate_type: StandardFloatType = np.float64,
    promotion_threshold: int = 32,
    instrument: bool = False,
    *,
    count_type: StandardIntType = np.int32,
):
    """Retain original point precision and smallest-label ties in depth-first search.

    Leaves are fixed cubic buckets. A byte per internal node records its occupied children;
    membership changes propagate only while ancestors change between empty and nonempty.
    """
    if side not in (8, 16, 32, 64, 128, 256):
        raise ValueError('Octree side must be a supported power of two.')
    if metric not in (1, 2, np.inf) or promotion_threshold < 1:
        raise ValueError('Unsupported bucket metric or promotion threshold.')
    padding = 1e-06 if coordinate_type == np.float32 else 1e-12
    Forest = get_live_hierarchy_class(metric, coordinate_type, instrument, count_type=count_type)
    forest_type = instance_type(Forest)
    max_capacity = index_capacity(count_type, hierarchy=True)
    count_numba = from_dtype(count_type)
    coordinate_numba = from_dtype(coordinate_type)

    @njit(inline='always')
    def accumulate(value: Floating, delta: Floating):
        gap = abs(delta)
        if metric == 2:
            return value + gap * gap
        if metric == 1:
            return value + gap
        return max(value, gap)

    depth = side.bit_length() - 1
    leaf_start = (side**3 - 1) // 7
    spec = [
        ('points', coordinate_numba[:, :]),
        ('forest', forest_type),
        ('roots', count_numba[:]),
        ('leaf_counts', count_numba[:]),
        ('heads', count_numba[:]),
        ('next', count_numba[:]),
        ('previous', count_numba[:]),
        ('cells', count_numba[:]),
        ('masks', nb.uint8[:]),
        ('origin', nb.float64[:]),
        ('widths', nb.float64[:]),
        ('num_active', nb.int64),
        ('query_nodes', count_numba[:]),
        ('query_depths', count_numba[:]),
        ('query_origins', nb.float64[:, :]),
        ('query_distances', nb.float64[:]),
        ('query_count', nb.int64),
        ('stats', nb.int64[:]),
    ]

    @final
    @jitclass(spec)
    class BucketOctree:
        def __init__(self, palette: Matrix[StandardFloat], max_labels: Integer) -> None:
            validate_capacity(max_labels, max_capacity)
            self.points: Matrix[StandardFloat] = np.empty((max_labels, 3), dtype=coordinate_type)
            self.heads: Vector[StandardInt] = np.full(side**3, -1, dtype=count_type)
            self.next: Vector[StandardInt] = np.empty(max_labels, dtype=count_type)
            self.previous: Vector[StandardInt] = np.empty(max_labels, dtype=count_type)
            self.cells: Vector[StandardInt] = np.full(max_labels, -1, dtype=count_type)
            self.masks: Vector[np.uint8] = np.zeros(leaf_start, dtype=np.uint8)
            self.origin: Vector[np.float64] = np.empty(3, dtype=np.float64)
            extent = np.float64(0.0)
            for d in range(3):
                low, high = (np.inf, -np.inf)
                for i in range(len(palette)):
                    low = min(low, at2(palette, i, d))
                    high = max(high, at2(palette, i, d))
                self.origin[d] = low
                extent = max(extent, high - low)
            self.widths: Vector[np.float64] = np.empty(depth + 1, dtype=np.float64)
            for level in range(depth + 1):
                self.widths[level] = max(extent, padding) / 2**level
            self.num_active: Integer = 0
            self.query_nodes: Vector[StandardInt] = np.empty(64, dtype=count_type)
            self.query_depths: Vector[StandardInt] = np.empty(64, dtype=count_type)
            self.query_origins: Matrix[np.float64] = np.empty((64, 3), dtype=np.float64)
            self.query_distances: Vector[np.float64] = np.empty(64, dtype=np.float64)
            self.query_count: Integer = 0
            self.stats: Vector[np.int64] = np.zeros(11, dtype=np.int64)
            self.forest = Forest(palette, max_labels)
            self.forest.points = self.points
            self.roots: Vector[StandardInt] = np.full(side**3, -2, count_type)
            self.leaf_counts: Vector[StandardInt] = np.zeros(side**3, count_type)

        def __len__(self) -> int:
            return int(self.num_active)

        def remove(self, label: Integer):
            if label < 0 or label >= len(self.cells) or at1(self.cells, label) == -1:
                raise KeyError('Label is inactive.')
            cell = at1(self.cells, label)
            self.leaf_counts[cell] -= 1
            if at1(self.roots, cell) != -2:
                self.forest.root = at1(self.roots, cell)
                self.forest.remove(label)
                self.roots[cell] = self.forest.root
            before, after = (at1(self.previous, label), at1(self.next, label))
            if before == -1:
                self.heads[cell] = after
            else:
                self.next[before] = after
            if after != -1:
                self.previous[after] = before
            self.cells[label] = -1
            self.num_active -= 1
            if at1(self.heads, cell) == -1:
                node = leaf_start + cell
                while node:
                    parent, child = ((node - 1) // 8, (node - 1) % 8)
                    self.masks[parent] &= 255 ^ 1 << child
                    if instrument:
                        self.stats[8] += 1
                    if at1(self.masks, parent):
                        break
                    node = parent
            if instrument:
                self.stats[7] += 1

        def put(self, label: Integer, point: Vector[StandardFloat], _row: Integer):
            self[label] = point

        def __setitem__(self, label: Integer, point: Vector[StandardFloat]):
            if label < 0 or label >= len(self.cells):
                raise IndexError('Label out of range.')
            if at1(self.cells, label) != -1:
                self.remove(label)
            x = min(side - 1, max(0, int(uf.floor((at1(point, 0) - at1(self.origin, 0)) / at1(self.widths, depth)))))
            y = min(side - 1, max(0, int(uf.floor((at1(point, 1) - at1(self.origin, 1)) / at1(self.widths, depth)))))
            z = min(side - 1, max(0, int(uf.floor((at1(point, 2) - at1(self.origin, 2)) / at1(self.widths, depth)))))
            cell = 0
            for bit in range(depth - 1, -1, -1):
                cell = cell * 8 + ((x >> bit & 1) * 4 + (y >> bit & 1) * 2 + (z >> bit & 1))
            after = at1(self.heads, cell)
            self.next[label] = after
            self.previous[label] = -1
            if after != -1:
                self.previous[after] = label
            else:
                node = leaf_start + cell
                while node:
                    parent, child = ((node - 1) // 8, (node - 1) % 8)
                    old_mask = at1(self.masks, parent)
                    self.masks[parent] = old_mask | 1 << child
                    if instrument:
                        self.stats[8] += 1
                    if old_mask:
                        break
                    node = parent
            self.heads[cell] = label
            self.cells[label] = cell
            self.points[label] = point
            self.num_active += 1
            self.leaf_counts[cell] += 1
            if at1(self.roots, cell) != -2:
                self.forest.root = at1(self.roots, cell)
                self.forest[label] = point
                self.roots[cell] = self.forest.root
            elif at1(self.leaf_counts, cell) > promotion_threshold:
                self.forest.root = -1
                current = at1(self.heads, cell)
                while current != -1:
                    self.forest[current] = self.points[current, :]
                    current = at1(self.next, current)
                self.roots[cell] = self.forest.root
            if instrument:
                self.stats[6] += 1
                self.stats[9] = max(at1(self.stats, 9), self.num_active)

        def _copy_entry(self, destination: Integer, source: Integer):
            self.query_nodes[destination] = at1(self.query_nodes, source)
            self.query_depths[destination] = at1(self.query_depths, source)
            self.query_distances[destination] = at1(self.query_distances, source)
            for d in range(3):
                self.query_origins[destination, d] = at2(self.query_origins, source, d)

        def _push(self, node: Integer, level: Integer, x: Floating, y: Floating, z: Floating, distance: Floating):
            count = self.query_count
            if count == len(self.query_nodes):
                nodes = np.empty(count * 2, dtype=count_type)
                levels = np.empty(count * 2, dtype=count_type)
                origins = np.empty((count * 2, 3), dtype=np.float64)
                distances = np.empty(count * 2, dtype=np.float64)
                nodes[:count] = self.query_nodes
                levels[:count] = self.query_depths
                origins[:count] = self.query_origins
                distances[:count] = self.query_distances
                self.query_nodes, self.query_depths = (nodes, levels)
                self.query_origins, self.query_distances = (origins, distances)
            slot = count
            self.query_nodes[slot] = node
            self.query_depths[slot] = level
            self.query_origins[slot, 0] = x
            self.query_origins[slot, 1] = y
            self.query_origins[slot, 2] = z
            self.query_distances[slot] = distance
            self.query_count = count + 1
            if instrument:
                self.stats[4] += 1
                self.stats[5] = max(at1(self.stats, 5), self.query_count)

        def nearest(self, point: Vector[StandardFloat]):
            if self.num_active == 0:
                raise ValueError('Index is empty.')
            if instrument:
                self.stats[0] += 1
            best = -1
            best_distance = np.inf
            self.query_count = 0
            self._push(0, 0, at1(self.origin, 0), at1(self.origin, 1), at1(self.origin, 2), 0.0)
            while self.query_count:
                slot = self.query_count - 1
                node, level = (at1(self.query_nodes, slot), at1(self.query_depths, slot))
                distance = at1(self.query_distances, slot)
                x, y, z = (
                    at2(self.query_origins, slot, 0),
                    at2(self.query_origins, slot, 1),
                    at2(self.query_origins, slot, 2),
                )
                self.query_count -= 1
                if distance > best_distance:
                    continue
                if instrument:
                    self.stats[1] += 1
                if level == depth:
                    cell = node - leaf_start
                    count = 0
                    if at1(self.roots, cell) != -2:
                        self.forest.root = at1(self.roots, cell)
                        before = at1(self.forest.stats, 2)
                        candidate, _ = self.forest.nearest(point)
                        measure: Floating = 0.0
                        for d in range(3):
                            diff = at2(self.points, candidate, d) - at1(point, d)
                            measure = accumulate(measure, diff)
                        if best == -1 or (measure, candidate) < (best_distance, best):
                            best, best_distance = (candidate, measure)
                        if instrument:
                            count = at1(self.forest.stats, 2) - before
                        label = -1
                    else:
                        label = at1(self.heads, cell)
                    while label != -1:
                        measure = 0.0
                        for d in range(3):
                            diff = at2(self.points, label, d) - at1(point, d)
                            measure = accumulate(measure, diff)
                        if best == -1 or measure < best_distance or (measure == best_distance and label < best):
                            best, best_distance = (label, measure)
                        label = at1(self.next, label)
                        count += 1
                    if instrument:
                        self.stats[2] += 1
                        self.stats[3] += count
                        self.stats[10] = max(at1(self.stats, 10), at1(self.leaf_counts, cell))
                else:
                    width = at1(self.widths, level + 1)
                    first = self.query_count
                    mask = at1(self.masks, node)
                    for child in range(8):
                        if not mask & 1 << child:
                            continue
                        cx, cy, cz = (
                            x + (child >> 2 & 1) * width,
                            y + (child >> 1 & 1) * width,
                            z + (child & 1) * width,
                        )
                        dx = max(0.0, cx - at1(point, 0), at1(point, 0) - (cx + width))
                        dy = max(0.0, cy - at1(point, 1), at1(point, 1) - (cy + width))
                        dz = max(0.0, cz - at1(point, 2), at1(point, 2) - (cz + width))
                        bound = accumulate(0.0, max(0.0, dx - padding))
                        bound = accumulate(bound, max(0.0, dy - padding))
                        bound = accumulate(bound, max(0.0, dz - padding))
                        if bound <= best_distance:
                            self._push(8 * node + 1 + child, level + 1, cx, cy, cz, bound)
                    for i in range(first + 1, self.query_count):
                        sn, sl, sd = (at1(self.query_nodes, i), at1(self.query_depths, i), at1(self.query_distances, i))
                        sx, sy, sz = (
                            at2(self.query_origins, i, 0),
                            at2(self.query_origins, i, 1),
                            at2(self.query_origins, i, 2),
                        )
                        j = i
                        while j > first and at1(self.query_distances, j - 1) < sd:
                            self._copy_entry(j, j - 1)
                            j -= 1
                        self.query_nodes[j], self.query_depths[j], self.query_distances[j] = (sn, sl, sd)
                        self.query_origins[j, 0], self.query_origins[j, 1], self.query_origins[j, 2] = (sx, sy, sz)
            return (best, self.points[best, :])

    return BucketOctree
