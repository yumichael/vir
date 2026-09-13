"""Exact mutable bucket octrees for the color-order study, using implicit regular cells."""

from functools import cache

import numba as nb
import numpy as np
from numba.experimental import jitclass

STAT_NAMES = (
    'queries',
    'visited_nodes',
    'visited_leaves',
    'point_comparisons',
    'pushes',
    'peak_query_queue',
    'sets',
    'removes',
    'mask_steps',
    'peak_active',
    'largest_queried_bucket',
)


@cache
def get_octree_class(side=64, best_first=False, instrument=False):
    """Retain float64 points and smallest-label ties; use DFS or a minimum-distance heap.

    Leaves are fixed cubic buckets. A byte per internal node records its occupied children;
    membership changes propagate only while ancestors change between empty and nonempty.
    """
    if side not in (8, 16, 32, 64, 128, 256):
        raise ValueError('Octree side must be a supported power of two.')
    depth = side.bit_length() - 1
    leaf_start = (side**3 - 1) // 7
    spec = [
        ('points', nb.float64[:, :]),
        ('heads', nb.int32[:]),
        ('next', nb.int32[:]),
        ('previous', nb.int32[:]),
        ('cells', nb.int32[:]),
        ('masks', nb.uint8[:]),
        ('origin', nb.float64[:]),
        ('widths', nb.float64[:]),
        ('num_active', nb.int64),
        ('query_nodes', nb.int32[:]),
        ('query_depths', nb.int32[:]),
        ('query_origins', nb.float64[:, :]),
        ('query_distances', nb.float64[:]),
        ('query_count', nb.int64),
        ('stats', nb.int64[:]),
    ]

    @jitclass(spec)
    class BucketOctree:
        def __init__(self, palette, max_labels):
            self.points = np.empty((max_labels, 3), dtype=np.float64)
            self.heads = np.full(side**3, -1, dtype=np.int32)
            self.next = np.empty(max_labels, dtype=np.int32)
            self.previous = np.empty(max_labels, dtype=np.int32)
            self.cells = np.full(max_labels, -1, dtype=np.int32)
            self.masks = np.zeros(leaf_start, dtype=np.uint8)
            self.origin = np.empty(3, dtype=np.float64)
            extent = 0.0
            for d in range(3):
                low, high = np.inf, -np.inf
                for i in range(len(palette)):
                    low = min(low, palette[i, d])
                    high = max(high, palette[i, d])
                self.origin[d] = low
                extent = max(extent, high - low)
            self.widths = np.empty(depth + 1, dtype=np.float64)
            for level in range(depth + 1):
                self.widths[level] = max(extent, 1e-12) / (2**level)
            self.num_active = 0
            self.query_nodes = np.empty(64, dtype=np.int32)
            self.query_depths = np.empty(64, dtype=np.int32)
            self.query_origins = np.empty((64, 3), dtype=np.float64)
            self.query_distances = np.empty(64, dtype=np.float64)
            self.query_count = 0
            self.stats = np.zeros(11, dtype=np.int64)

        def __len__(self):
            return self.num_active

        def remove(self, label):
            if label < 0 or label >= len(self.cells) or self.cells[label] == -1:
                raise KeyError('Label is inactive.')
            cell = self.cells[label]
            before, after = self.previous[label], self.next[label]
            if before == -1:
                self.heads[cell] = after
            else:
                self.next[before] = after
            if after != -1:
                self.previous[after] = before
            self.cells[label] = -1
            self.num_active -= 1
            if self.heads[cell] == -1:
                node = leaf_start + cell
                while node:
                    parent, child = (node - 1) // 8, (node - 1) % 8
                    self.masks[parent] &= 255 ^ (1 << child)
                    if instrument:
                        self.stats[8] += 1
                    if self.masks[parent]:
                        break
                    node = parent
            if instrument:
                self.stats[7] += 1

        def __setitem__(self, label, point):
            if label < 0 or label >= len(self.cells):
                raise IndexError('Label out of range.')
            if self.cells[label] != -1:
                self.remove(label)
            x = min(side - 1, max(0, int(np.floor((point[0] - self.origin[0]) / self.widths[depth]))))
            y = min(side - 1, max(0, int(np.floor((point[1] - self.origin[1]) / self.widths[depth]))))
            z = min(side - 1, max(0, int(np.floor((point[2] - self.origin[2]) / self.widths[depth]))))
            cell = 0
            for bit in range(depth - 1, -1, -1):
                cell = cell * 8 + (((x >> bit) & 1) * 4 + ((y >> bit) & 1) * 2 + ((z >> bit) & 1))
            after = self.heads[cell]
            self.next[label] = after
            self.previous[label] = -1
            if after != -1:
                self.previous[after] = label
            else:
                node = leaf_start + cell
                while node:
                    parent, child = (node - 1) // 8, (node - 1) % 8
                    old_mask = self.masks[parent]
                    self.masks[parent] = old_mask | (1 << child)
                    if instrument:
                        self.stats[8] += 1
                    if old_mask:
                        break
                    node = parent
            self.heads[cell] = label
            self.cells[label] = cell
            self.points[label] = point
            self.num_active += 1
            if instrument:
                self.stats[6] += 1
                self.stats[9] = max(self.stats[9], self.num_active)

        def _copy_entry(self, destination, source):
            self.query_nodes[destination] = self.query_nodes[source]
            self.query_depths[destination] = self.query_depths[source]
            self.query_distances[destination] = self.query_distances[source]
            for d in range(3):
                self.query_origins[destination, d] = self.query_origins[source, d]

        def _push(self, node, level, x, y, z, distance):
            count = self.query_count
            if count == len(self.query_nodes):
                nodes = np.empty(count * 2, dtype=np.int32)
                levels = np.empty(count * 2, dtype=np.int32)
                origins = np.empty((count * 2, 3), dtype=np.float64)
                distances = np.empty(count * 2, dtype=np.float64)
                nodes[:count] = self.query_nodes
                levels[:count] = self.query_depths
                origins[:count] = self.query_origins
                distances[:count] = self.query_distances
                self.query_nodes, self.query_depths = nodes, levels
                self.query_origins, self.query_distances = origins, distances
            slot = count
            if best_first:
                while slot:
                    parent = (slot - 1) // 2
                    if self.query_distances[parent] <= distance:
                        break
                    self._copy_entry(slot, parent)
                    slot = parent
            self.query_nodes[slot] = node
            self.query_depths[slot] = level
            self.query_origins[slot, 0] = x
            self.query_origins[slot, 1] = y
            self.query_origins[slot, 2] = z
            self.query_distances[slot] = distance
            self.query_count = count + 1
            if instrument:
                self.stats[4] += 1
                self.stats[5] = max(self.stats[5], self.query_count)

        def nearest(self, point):
            if self.num_active == 0:
                raise ValueError('Index is empty.')
            if instrument:
                self.stats[0] += 1
            best = -1
            best_distance = np.inf
            self.query_count = 0
            self._push(0, 0, self.origin[0], self.origin[1], self.origin[2], 0.0)
            while self.query_count:
                slot = 0 if best_first else self.query_count - 1
                node, level = self.query_nodes[slot], self.query_depths[slot]
                distance = self.query_distances[slot]
                x, y, z = self.query_origins[slot, 0], self.query_origins[slot, 1], self.query_origins[slot, 2]
                self.query_count -= 1
                if best_first and self.query_count:
                    last = self.query_count
                    last_node, last_level = self.query_nodes[last], self.query_depths[last]
                    last_distance = self.query_distances[last]
                    lx, ly, lz = self.query_origins[last, 0], self.query_origins[last, 1], self.query_origins[last, 2]
                    destination = 0
                    while 2 * destination + 1 < self.query_count:
                        child = 2 * destination + 1
                        if (
                            child + 1 < self.query_count
                            and self.query_distances[child + 1] < self.query_distances[child]
                        ):
                            child += 1
                        if self.query_distances[child] >= last_distance:
                            break
                        self._copy_entry(destination, child)
                        destination = child
                    self.query_nodes[destination], self.query_depths[destination] = last_node, last_level
                    self.query_distances[destination] = last_distance
                    self.query_origins[destination, 0] = lx
                    self.query_origins[destination, 1] = ly
                    self.query_origins[destination, 2] = lz
                if distance > best_distance:
                    if best_first:
                        break
                    continue
                if instrument:
                    self.stats[1] += 1
                if level == depth:
                    label = self.heads[node - leaf_start]
                    count = 0
                    while label != -1:
                        measure = 0.0
                        for d in range(3):
                            diff = self.points[label, d] - point[d]
                            measure += diff * diff
                        if best == -1 or measure < best_distance or (measure == best_distance and label < best):
                            best, best_distance = label, measure
                        label = self.next[label]
                        count += 1
                    if instrument:
                        self.stats[2] += 1
                        self.stats[3] += count
                        self.stats[10] = max(self.stats[10], count)
                else:
                    width = self.widths[level + 1]
                    first = self.query_count
                    mask = self.masks[node]
                    for child in range(8):
                        if not mask & (1 << child):
                            continue
                        cx, cy, cz = (
                            x + ((child >> 2) & 1) * width,
                            y + ((child >> 1) & 1) * width,
                            z + (child & 1) * width,
                        )
                        dx = max(0.0, cx - point[0], point[0] - (cx + width))
                        dy = max(0.0, cy - point[1], point[1] - (cy + width))
                        dz = max(0.0, cz - point[2], point[2] - (cz + width))
                        # A small downward guard covers arithmetic at shared cell faces.
                        bound = max(0.0, dx - 1e-12) ** 2 + max(0.0, dy - 1e-12) ** 2 + max(0.0, dz - 1e-12) ** 2
                        if bound <= best_distance:
                            self._push(8 * node + 1 + child, level + 1, cx, cy, cz, bound)
                    if not best_first:
                        # Sort at most eight siblings so the nearest is popped first.
                        for i in range(first + 1, self.query_count):
                            sn, sl, sd = self.query_nodes[i], self.query_depths[i], self.query_distances[i]
                            sx, sy, sz = self.query_origins[i, 0], self.query_origins[i, 1], self.query_origins[i, 2]
                            j = i
                            while j > first and self.query_distances[j - 1] < sd:
                                self._copy_entry(j, j - 1)
                                j -= 1
                            self.query_nodes[j], self.query_depths[j], self.query_distances[j] = sn, sl, sd
                            self.query_origins[j, 0], self.query_origins[j, 1], self.query_origins[j, 2] = sx, sy, sz
            return best, self.points[best]

    return BucketOctree
