"""Exact square-grid pixel occupancy prototypes for the spatial-frontier study."""

import importlib
import sys
from functools import cache
from pathlib import Path

import numba as nb
import numpy as np
from numba import njit
from numba.cpython.unsafe.numbers import trailing_zeros
from numba.experimental import jitclass

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
get_kd_tree_with_active_points_jitclass = importlib.import_module(
    'implementations.nearest_neighbor'
).get_kd_tree_with_active_points_jitclass


def _python_trailing_zeros(value):
    value = int(value)
    return 64 if value == 0 else (value & -value).bit_length() - 1


# Numba's intrinsic has no Python implementation. Keep the compiled path unchanged.
if nb.config.DISABLE_JIT:
    trailing_zeros = _python_trailing_zeros


STAT_NAMES = (
    'regions',
    'leaves',
    'points',
    'empty_leaves',
    'queries',
    'ancestors',
    'adds',
    'removes',
    'scan_fallbacks',
)


@cache
def packed_scan_class(metric):
    """Keep live pixels contiguous; reduce exact integer (distance, label) keys.

    Square-grid coordinates through 4095 keep squared distances within int32.
    Shifting by the label width then preserves the exact tie rule in one int64 key.
    """
    assert metric in (1, 2, np.inf)

    @jitclass(
        [
            ('ys', nb.int32[::1]),
            ('xs', nb.int32[::1]),
            ('active_labels', nb.int32[::1]),
            ('positions', nb.int32[::1]),
            ('num_active', nb.int64),
            ('width', nb.int64),
            ('label_bits', nb.int64),
        ]
    )
    class PackedPixels:
        def __init__(self, height, width):
            assert 0 < height <= 4096 and 0 < width <= 4096
            count = height * width
            self.ys = np.empty(count, np.int32)
            self.xs = np.empty(count, np.int32)
            self.active_labels = np.empty(count, np.int32)
            self.positions = np.full(count, -1, np.int32)
            self.num_active, self.width, self.label_bits = 0, width, 0
            while (1 << self.label_bits) < count:
                self.label_bits += 1

        def __bool__(self):
            return self.num_active != 0

        def __setitem__(self, label, coordinates):
            assert self.positions[label] == -1
            i = self.num_active
            self.ys[i], self.xs[i], self.active_labels[i] = coordinates[0], coordinates[1], label
            self.positions[label] = i
            self.num_active += 1

        def remove(self, label):
            i = self.positions[label]
            assert i >= 0
            self.num_active -= 1
            last = self.num_active
            if i != last:
                moved = self.active_labels[last]
                self.ys[i], self.xs[i], self.active_labels[i] = self.ys[last], self.xs[last], moved
                self.positions[moved] = i
            self.positions[label] = -1

        def nearest(self, point):
            assert self.num_active > 0
            best = np.int64(2**62)
            shift = self.label_bits
            for i in range(self.num_active):
                dy, dx = np.int32(self.ys[i] - point[0]), np.int32(self.xs[i] - point[1])
                if metric == 2:
                    distance = np.int32(dy * dy + dx * dx)
                elif metric == 1:
                    distance = np.int32(abs(dy) + abs(dx))
                else:
                    distance = np.int32(max(abs(dy), abs(dx)))
                key = (np.int64(distance) << shift) | self.active_labels[i]
                best = min(best, key)
            label = best & ((np.int64(1) << shift) - 1)
            return label, (label // self.width, label % self.width)

        def nearest_l1(self, point):
            return self.nearest(point)

        def nearest_linf(self, point):
            return self.nearest(point)

    return PackedPixels


@cache
def fixed_tree_class():
    """Adapt the existing fixed-point tree to pixel labels without changing its implementation."""
    Tree = get_kd_tree_with_active_points_jitclass(np.int32, np.float64, np.int32)

    @jitclass([('tree', nb.types.pyobject if nb.config.DISABLE_JIT else Tree.class_type.instance_type)])
    class FixedPixelTree:
        def __init__(self, height, width):
            points = np.empty((height * width, 2), np.float64)
            for label in range(height * width):
                points[label] = divmod(label, width)
            self.tree = Tree(points)

        @property
        def num_active(self):
            return self.tree.num_active

        def __bool__(self):
            return self.tree.num_active > 0

        def __setitem__(self, label, coordinates):
            self.tree.activate(label, label)

        def remove(self, label):
            self.tree.deactivate(label)

        def nearest(self, point):
            return self.tree.nearest(point)

        def nearest_l1(self, point):
            return self.tree.nearest_l1(point)

        def nearest_linf(self, point):
            return self.tree.nearest_linf(point)

    return FixedPixelTree


@njit(inline='always')
def measure(dy, dx, metric):
    if metric == 2:
        return dy * dy + dx * dx
    if metric == 1:
        return abs(dy) + abs(dx)
    return max(abs(dy), abs(dx))


@njit(inline='always')
def box_measure(qy, qx, y, x, side, metric):
    return measure(max(y - qy, 0, qy - (y + side - 1)), max(x - qx, 0, qx - (x + side - 1)), metric)


@cache
def occupancy_class(metric=2, *, tile=8, flat=False, local=False, scan_factor=0, instrument=False):
    """Use uint64 tile masks, with either flat rings or an implicit occupancy quadtree.

    The quadtree stores one byte per internal node, encoding its nonempty children.
    Coordinates and labels are implicit. Both query paths retain smallest-label ties.
    """
    assert metric in (1, 2, np.inf) and tile in (1, 2, 4, 8)
    full_mask = np.uint64((1 << (tile * tile)) - 1)
    Scan = packed_scan_class(metric)

    @jitclass(
        [
            ('height', nb.int64),
            ('width', nb.int64),
            ('side', nb.int64),
            ('internal_count', nb.int64),
            ('num_active', nb.int64),
            ('bits', nb.uint64[:]),
            ('masks', nb.uint8[:]),
            ('ycodes', nb.int32[:]),
            ('xcodes', nb.int32[:]),
            ('stack', nb.int64[:, :]),
            ('children', nb.int64[:, :]),
            ('stats', nb.int64[:]),
            ('packed', nb.types.pyobject if nb.config.DISABLE_JIT else Scan.class_type.instance_type),
        ]
    )
    class PixelOccupancy:
        def __init__(self, height, width, initially_full=False):
            assert not (scan_factor and initially_full)
            self.height, self.width = height, width
            # Disabled variants retain only a one-slot dummy, not full canvas buffers.
            self.packed = Scan(height, width) if scan_factor else Scan(1, 1)
            self.side = tile
            while self.side < max(height, width):
                self.side *= 2
            tiles_side = self.side // tile
            self.internal_count = (tiles_side * tiles_side - 1) // 3
            self.bits = np.zeros(tiles_side * tiles_side, np.uint64)
            self.masks = np.zeros(self.internal_count, np.uint8)
            self.ycodes = np.empty(tiles_side, np.int32)
            self.xcodes = np.empty(tiles_side, np.int32)
            for coordinate in range(tiles_side):
                code, value, shift = 0, coordinate, 0
                while value:
                    code |= (value & 1) << shift
                    value >>= 1
                    shift += 2
                self.xcodes[coordinate] = code
                self.ycodes[coordinate] = code << 1
            # A depth-first traversal has at most three pending siblings per level.
            self.stack = np.empty((128, 5), np.int64)
            self.children = np.empty((4, 5), np.int64)
            self.stats = np.zeros(len(STAT_NAMES), np.int64)
            self.num_active = 0
            if initially_full:
                for ty in range((height + tile - 1) // tile):
                    for tx in range((width + tile - 1) // tile):
                        mask = np.uint64(0)
                        for y in range(min(tile, height - ty * tile)):
                            for x in range(min(tile, width - tx * tile)):
                                mask |= np.uint64(1) << np.uint64(y * tile + x)
                        self.bits[self.ycodes[ty] | self.xcodes[tx]] = mask
                self.num_active = height * width
                if not flat:
                    for node in range(self.internal_count - 1, -1, -1):
                        for quadrant in range(4):
                            child = 4 * node + 1 + quadrant
                            occupied = (
                                self.bits[child - self.internal_count] != 0
                                if child >= self.internal_count
                                else self.masks[child] != 0
                            )
                            if occupied:
                                self.masks[node] |= np.uint8(1 << quadrant)

        def __bool__(self):
            return self.num_active > 0

        def change(self, label, adding):
            y, x = divmod(label, self.width)
            leaf = self.ycodes[y // tile] | self.xcodes[x // tile]
            flag = np.uint64(1) << np.uint64((y % tile) * tile + x % tile)
            before = self.bits[leaf]
            after = before | flag if adding else before & ~flag
            if before == after:
                return
            self.bits[leaf] = after
            self.num_active += 1 if adding else -1
            if scan_factor:
                if adding:
                    self.packed[label] = (y, x)
                else:
                    self.packed.remove(label)
            if instrument:
                self.stats[6 if adding else 7] += 1
            if flat or (before != 0) == (after != 0):
                return
            occupied = after != 0
            child = self.internal_count + leaf
            while child:
                node = (child - 1) // 4
                flag8 = np.uint8(1 << ((child - 1) % 4))
                old_mask = self.masks[node]
                new_mask = old_mask | flag8 if occupied else old_mask & ~flag8
                self.masks[node] = new_mask
                if instrument:
                    self.stats[5] += 1
                if (old_mask != 0) == (new_mask != 0):
                    break
                child = node

        def __setitem__(self, label, coordinates):
            self.change(label, True)

        def remove(self, label):
            self.change(label, False)

        def scan_leaf(self, leaf, y, x, qy, qx, best, label):
            mask = self.bits[leaf]
            if instrument:
                self.stats[1] += 1
                self.stats[3] += int(mask == 0)
            if mask == full_mask:
                cy = min(max(qy, y), y + tile - 1)
                cx = min(max(qx, x), x + tile - 1)
                distance = measure(cy - qy, cx - qx, metric)
                if metric == np.inf:
                    cy, cx = max(y, qy - distance), max(x, qx - distance)
                candidate = cy * self.width + cx
                if distance < best or (distance == best and candidate < label):
                    best, label = distance, candidate
                if instrument:
                    self.stats[2] += 1
                return best, label
            while mask:
                bit = np.int64(trailing_zeros(mask))
                mask &= mask - np.uint64(1)
                cy, cx = y + bit // tile, x + bit % tile
                distance = measure(cy - qy, cx - qx, metric)
                candidate = cy * self.width + cx
                if distance < best or (distance == best and candidate < label):
                    best, label = distance, candidate
                if instrument:
                    self.stats[2] += 1
            return best, label

        def scan_tile(self, ty, tx, qy, qx, best, label):
            if ty < 0 or tx < 0 or ty * tile >= self.height or tx * tile >= self.width:
                return best, label
            if instrument:
                self.stats[0] += 1
            distance = box_measure(qy, qx, ty * tile, tx * tile, tile, metric)
            if distance > best or (distance == best and ty * tile * self.width + tx * tile >= label):
                return best, label
            return self.scan_leaf(self.ycodes[ty] | self.xcodes[tx], ty * tile, tx * tile, qy, qx, best, label)

        def nearest(self, point):
            if not self.num_active:
                raise ValueError('Empty pixel occupancy index.')
            qy, qx = point
            best, label = np.int64(2**62), np.int64(2**62)
            if instrument:
                self.stats[4] += 1
            if flat or local:
                ty, tx = qy // tile, qx // tile
                rows, cols = (self.height + tile - 1) // tile, (self.width + tile - 1) // tile
                for radius in range(max(rows, cols) if flat else 2):
                    low_y, high_y, low_x, high_x = ty - radius, ty + radius, tx - radius, tx + radius
                    for ix in range(max(0, low_x), min(cols - 1, high_x) + 1):
                        best, label = self.scan_tile(low_y, ix, qy, qx, best, label)
                        if radius:
                            best, label = self.scan_tile(high_y, ix, qy, qx, best, label)
                    for iy in range(max(0, low_y + 1), min(rows - 1, high_y - 1) + 1):
                        best, label = self.scan_tile(iy, low_x, qy, qx, best, label)
                        best, label = self.scan_tile(iy, high_x, qy, qx, best, label)
                    gap = np.int64(2**30)
                    if low_y > 0:
                        gap = min(gap, qy - (low_y * tile - 1))
                    if high_y < rows - 1:
                        gap = min(gap, (high_y + 1) * tile - qy)
                    if low_x > 0:
                        gap = min(gap, qx - (low_x * tile - 1))
                    if high_x < cols - 1:
                        gap = min(gap, (high_x + 1) * tile - qx)
                    if measure(gap, 0, metric) > best:
                        return label, (label // self.width, label % self.width)
            if not flat:
                self.stack[0] = (0, 0, 0, self.side, 0)
                top = 1
                visited = 0
                while top:
                    top -= 1
                    node, y, x, side, distance = self.stack[top]
                    if instrument:
                        self.stats[0] += 1
                    if scan_factor:
                        visited += 1
                        if visited > max(4, self.num_active // scan_factor):
                            if instrument:
                                self.stats[8] += 1
                                self.stats[2] += self.num_active
                            return self.packed.nearest(point)
                    if distance > best or (distance == best and y * self.width + x >= label):
                        continue
                    if node >= self.internal_count:
                        best, label = self.scan_leaf(node - self.internal_count, y, x, qy, qx, best, label)
                        continue
                    half, count = side // 2, 0
                    for quadrant in range(4):
                        if self.masks[node] & (1 << quadrant):
                            cy, cx = y + (quadrant // 2) * half, x + (quadrant % 2) * half
                            distance = box_measure(qy, qx, cy, cx, half, metric)
                            if distance <= best:
                                position = count
                                while position and self.children[position - 1, 4] < distance:
                                    self.children[position] = self.children[position - 1]
                                    position -= 1
                                self.children[position] = (4 * node + 1 + quadrant, cy, cx, half, distance)
                                count += 1
                    for child in range(count):
                        self.stack[top] = self.children[child]
                        top += 1
            return label, (label // self.width, label % self.width)

        def nearest_l1(self, point):
            return self.nearest(point)

        def nearest_linf(self, point):
            return self.nearest(point)

    return PixelOccupancy
