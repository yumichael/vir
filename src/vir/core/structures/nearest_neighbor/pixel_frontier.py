"""Exact integer pixel-frontier search on rectangular square-grid canvases.

Use local 8x8 tiles, occupancy-quadtree traversal, and a packed scan fallback.
The packed distance/label key supports dimensions through 4096, including L3.
"""

from collections.abc import Callable
from functools import cache
from importlib import import_module
from typing import cast, final

import numba as nb
import numpy as np

from vir.core.base.jit import config, from_dtype, instance_type, jitclass, njit
from vir.core.base.numeric_types import Integer, Matrix, StandardInt, StandardIntType, Vector, at1, at2
from vir.core.structures.nearest_neighbor.capacity import index_capacity


def _python_trailing_zeros(value: Integer):
    value = int(value)
    return 64 if value == 0 else (value & -value).bit_length() - 1


trailing_zeros = (
    _python_trailing_zeros
    if config.DISABLE_JIT
    else cast(Callable[[Integer], Integer], import_module('numba.cpython.unsafe.numbers').trailing_zeros)
)


@cache
def packed_scan_class(metric: float, *, count_type: StandardIntType = np.int32):
    """Keep live pixels contiguous; reduce exact integer (distance, label) keys.

    Square-grid coordinates through 4095 keep squared distances within int32.
    Coordinate and label storage follow count_type. Shifting by the label width preserves the exact tie rule in one int64 key.
    """
    assert metric in (1, 2, 3, np.inf)
    index_capacity(count_type)
    count_numba = from_dtype(count_type)

    @final
    @jitclass(
        [
            ('ys', count_numba[::1]),
            ('xs', count_numba[::1]),
            ('active_labels', count_numba[::1]),
            ('positions', count_numba[::1]),
            ('num_active', nb.int64),
            ('width', nb.int64),
            ('label_bits', nb.int64),
        ]
    )
    class PackedPixels:
        def __init__(self, height: Integer, width: Integer) -> None:
            assert 0 < height <= 4096 and 0 < width <= 4096
            count = height * width
            self.ys: Vector[StandardInt] = np.empty(count, count_type)
            self.xs: Vector[StandardInt] = np.empty(count, count_type)
            self.active_labels: Vector[StandardInt] = np.empty(count, count_type)
            self.positions: Vector[StandardInt] = np.full(count, -1, count_type)
            self.num_active, self.width, self.label_bits = (0, width, 0)
            while 1 << self.label_bits < count:
                self.label_bits += 1

        def __bool__(self):
            return bool(self.num_active != 0)

        def __setitem__(self, label: Integer, coordinates: tuple[Integer, Integer]):
            assert at1(self.positions, label) == -1
            i = self.num_active
            self.ys[i], self.xs[i], self.active_labels[i] = (coordinates[0], coordinates[1], label)
            self.positions[label] = i
            self.num_active += 1

        def remove(self, label: Integer):
            i = at1(self.positions, label)
            assert i >= 0
            self.num_active -= 1
            last = self.num_active
            if i != last:
                moved = at1(self.active_labels, last)
                self.ys[i], self.xs[i], self.active_labels[i] = (at1(self.ys, last), at1(self.xs, last), moved)
                self.positions[moved] = i
            self.positions[label] = -1

        def nearest_label(self, point: tuple[Integer, Integer]):
            assert self.num_active > 0
            best = np.int64(2**62)
            shift = self.label_bits
            for i in range(self.num_active):
                dy, dx = (count_type(at1(self.ys, i) - point[0]), count_type(at1(self.xs, i) - point[1]))
                if metric == 2:
                    distance = count_type(dy * dy + dx * dx)
                elif metric == 1:
                    distance = count_type(abs(dy) + abs(dx))
                elif metric == 3:
                    y, x = (np.int64(abs(dy)), np.int64(abs(dx)))
                    distance = y * y * y + x * x * x
                else:
                    distance = count_type(max(abs(dy), abs(dx)))
                key = np.int64(distance) << shift | at1(self.active_labels, i)
                best = min(best, key)
            return best & (np.int64(1) << shift) - 1

        def nearest(self, point: tuple[Integer, Integer]):
            label = self.nearest_label(point)
            return (label, (label // self.width, label % self.width))

    return PackedPixels


@njit(inline='always')
def measure(dy: Integer, dx: Integer, metric: float):
    if metric == 2:
        return dy * dy + dx * dx
    if metric == 1:
        return abs(dy) + abs(dx)
    if metric == 3:
        y, x = (np.int64(abs(dy)), np.int64(abs(dx)))
        return y * y * y + x * x * x
    return max(abs(dy), abs(dx))


@njit(inline='always')
def box_measure(qy: Integer, qx: Integer, y: Integer, x: Integer, side: Integer, metric: float):
    return measure(max(y - qy, 0, qy - (y + side - 1)), max(x - qx, 0, qx - (x + side - 1)), metric)


@cache
def get_pixel_frontier_class(
    metric: float = 2,
    *,
    scan_factor: int = 32,
    instrument: bool = False,
    count_type: StandardIntType = np.int32,
    ranked: bool = False,
):
    """Index spatial nodes, optionally ordering distance ties by attached ranks."""
    tile = 8
    assert metric in (1, 2, 3, np.inf)
    index_capacity(count_type)
    count_numba = from_dtype(count_type)
    full_mask = np.uint64((1 << tile * tile) - 1)
    Scan = packed_scan_class(metric, count_type=count_type)

    @final
    @jitclass(
        [
            ('height', nb.int64),
            ('width', nb.int64),
            ('side', nb.int64),
            ('internal_count', nb.int64),
            ('num_active', nb.int64),
            ('bits', nb.uint64[:]),
            ('masks', nb.uint8[:]),
            ('ycodes', count_numba[:]),
            ('xcodes', count_numba[:]),
            ('stack', nb.int64[:, :]),
            ('children', nb.int64[:, :]),
            ('stats', nb.int64[:]),
            ('packed', instance_type(Scan)),
        ]
        + ([('ranks', count_numba[::1]), ('nodes_by_rank', count_numba[::1])] if ranked else [])
    )
    class PixelOccupancy:
        def __init__(self, height: Integer, width: Integer) -> None:
            assert 0 < height <= 4096 and 0 < width <= 4096
            self.height, self.width = (height, width)
            if ranked:
                self.ranks: Vector[StandardInt] = np.empty(0, count_type)
                self.nodes_by_rank: Vector[StandardInt] = self.ranks
            self.packed = Scan(height, width) if scan_factor else Scan(1, 1)
            self.side: Integer = tile
            while self.side < max(height, width):
                self.side *= 2
            tiles_side = self.side // tile
            self.internal_count: Integer = (tiles_side * tiles_side - 1) // 3
            self.bits: Vector[np.uint64] = np.zeros(tiles_side * tiles_side, np.uint64)
            self.masks: Vector[np.uint8] = np.zeros(self.internal_count, np.uint8)
            self.ycodes: Vector[StandardInt] = np.empty(tiles_side, count_type)
            self.xcodes: Vector[StandardInt] = np.empty(tiles_side, count_type)
            for coordinate in range(tiles_side):
                code, value, shift = (0, coordinate, 0)
                while value:
                    code |= (value & 1) << shift
                    value >>= 1
                    shift += 2
                self.xcodes[coordinate] = code
                self.ycodes[coordinate] = code << 1
            self.stack: Matrix[np.int64] = np.empty((128, 5), np.int64)
            self.children: Matrix[np.int64] = np.empty((4, 5), np.int64)
            self.stats: Vector[np.int64] = np.zeros(9, np.int64)
            self.num_active: Integer = 0

        def __bool__(self):
            return bool(self.num_active > 0)

        def set_priorities(self, ranks: Vector[StandardInt], nodes_by_rank: Vector[StandardInt]) -> None:
            if ranked:
                self.ranks = ranks
                self.nodes_by_rank = nodes_by_rank

        def result(self, label: Integer):
            node = at1(self.nodes_by_rank, label) if ranked else label
            return (node, (node // self.width, node % self.width))

        def change(self, label: Integer, adding: bool):
            y, x = (label // self.width, label % self.width)
            leaf = at1(self.ycodes, y // tile) | at1(self.xcodes, x // tile)
            flag = np.uint64(1) << np.uint64(y % tile * tile + x % tile)
            before = at1(self.bits, leaf)
            after = before | flag if adding else before & ~flag
            if before == after:
                return
            self.bits[leaf] = after
            self.num_active += 1 if adding else -1
            if scan_factor:
                key = at1(self.ranks, label) if ranked else label
                if adding:
                    self.packed[key] = (y, x)
                else:
                    self.packed.remove(key)
            if instrument:
                self.stats[6 if adding else 7] += 1
            if (before != 0) == (after != 0):
                return
            occupied = bool(after)
            child = self.internal_count + leaf
            while child:
                node = (child - 1) // 4
                flag8 = np.uint8(1 << (child - 1) % 4)
                old_mask = at1(self.masks, node)
                new_mask = old_mask | flag8 if occupied else old_mask & ~flag8
                self.masks[node] = new_mask
                if instrument:
                    self.stats[5] += 1
                if (old_mask != 0) == (new_mask != 0):
                    break
                child = node

        def __setitem__(self, label: Integer, coordinates: tuple[Integer, Integer]):
            self.change(label, True)

        def remove(self, label: Integer):
            self.change(label, False)

        def scan_leaf(
            self, leaf: Integer, y: Integer, x: Integer, qy: Integer, qx: Integer, best: Integer, label: Integer
        ):
            mask = at1(self.bits, leaf)
            if instrument:
                self.stats[1] += 1
                self.stats[3] += int(not mask)
            if mask == full_mask:
                cy = min(max(qy, y), y + tile - 1)
                cx = min(max(qx, x), x + tile - 1)
                distance = measure(cy - qy, cx - qx, metric)
                if distance > best:
                    return (best, label)
                if ranked and metric == np.inf:
                    # The Chebyshev minimizers form a rectangle in the full tile.
                    for iy in range(max(y, qy - distance), min(y + tile - 1, qy + distance) + 1):
                        for ix in range(max(x, qx - distance), min(x + tile - 1, qx + distance) + 1):
                            candidate = at1(self.ranks, iy * self.width + ix)
                            if distance < best or (distance == best and candidate < label):
                                best, label = (distance, candidate)
                            if instrument:
                                self.stats[2] += 1
                    return (best, label)
                if metric == np.inf:
                    cy, cx = (max(y, qy - distance), max(x, qx - distance))
                node = cy * self.width + cx
                candidate = at1(self.ranks, node) if ranked else node
                if distance < best or (distance == best and candidate < label):
                    best, label = (distance, candidate)
                if instrument:
                    self.stats[2] += 1
                return (best, label)
            while mask:
                bit = np.int64(trailing_zeros(mask))
                mask &= mask - np.uint64(1)
                cy, cx = (y + bit // tile, x + bit % tile)
                distance = measure(cy - qy, cx - qx, metric)
                node = cy * self.width + cx
                candidate = at1(self.ranks, node) if ranked else node
                if distance < best or (distance == best and candidate < label):
                    best, label = (distance, candidate)
                if instrument:
                    self.stats[2] += 1
            return (best, label)

        def scan_tile(self, ty: Integer, tx: Integer, qy: Integer, qx: Integer, best: Integer, label: Integer):
            if ty < 0 or tx < 0 or ty * tile >= self.height or (tx * tile >= self.width):
                return (best, label)
            if instrument:
                self.stats[0] += 1
            distance = box_measure(qy, qx, ty * tile, tx * tile, tile, metric)
            if distance > best or (not ranked and distance == best and ty * tile * self.width + tx * tile >= label):
                return (best, label)
            return self.scan_leaf(
                at1(self.ycodes, ty) | at1(self.xcodes, tx), ty * tile, tx * tile, qy, qx, best, label
            )

        def nearest(self, point: tuple[Integer, Integer]):
            if not self.num_active:
                raise ValueError('Empty pixel occupancy index.')
            qy, qx = point
            best, label = (np.int64(2**62), np.int64(2**62))
            if instrument:
                self.stats[4] += 1
            ty, tx = (qy // tile, qx // tile)
            rows, cols = ((self.height + tile - 1) // tile, (self.width + tile - 1) // tile)
            for radius in range(2):
                low_y, high_y, low_x, high_x = (ty - radius, ty + radius, tx - radius, tx + radius)
                for ix in range(max(0, low_x), min(cols - 1, high_x) + 1):
                    best, label = self.scan_tile(low_y, ix, qy, qx, best, label)
                    if radius:
                        best, label = self.scan_tile(high_y, ix, qy, qx, best, label)
                for iy in range(max(0, low_y + 1), min(rows - 1, high_y - 1) + 1):
                    best, label = self.scan_tile(iy, low_x, qy, qx, best, label)
                    best, label = self.scan_tile(iy, high_x, qy, qx, best, label)
                gap = np.int64(2**20)
                if low_y > 0:
                    gap = min(gap, qy - (low_y * tile - 1))
                if high_y < rows - 1:
                    gap = min(gap, (high_y + 1) * tile - qy)
                if low_x > 0:
                    gap = min(gap, qx - (low_x * tile - 1))
                if high_x < cols - 1:
                    gap = min(gap, (high_x + 1) * tile - qx)
                if measure(gap, 0, metric) > best:
                    return self.result(label)
            self.stack[0] = (0, 0, 0, self.side, 0)
            top = 1
            visited = 0
            while top:
                top -= 1
                node, y, x, side, distance = (
                    at2(self.stack, top, 0),
                    at2(self.stack, top, 1),
                    at2(self.stack, top, 2),
                    at2(self.stack, top, 3),
                    at2(self.stack, top, 4),
                )
                if instrument:
                    self.stats[0] += 1
                if scan_factor:
                    visited += 1
                    if visited > max(4, self.num_active // scan_factor):
                        if instrument:
                            self.stats[8] += 1
                            self.stats[2] += self.num_active
                        return self.result(self.packed.nearest_label(point))
                if distance > best or (not ranked and distance == best and y * self.width + x >= label):
                    continue
                if node >= self.internal_count:
                    best, label = self.scan_leaf(node - self.internal_count, y, x, qy, qx, best, label)
                    continue
                half, count = (side // 2, 0)
                for quadrant in range(4):
                    if at1(self.masks, node) & 1 << quadrant:
                        cy, cx = (y + quadrant // 2 * half, x + quadrant % 2 * half)
                        distance = box_measure(qy, qx, cy, cx, half, metric)
                        if distance <= best:
                            position = count
                            while position and at2(self.children, position - 1, 4) < distance:
                                self.children[position] = self.children[position - 1, :]
                                position -= 1
                            self.children[position] = (4 * node + 1 + quadrant, cy, cx, half, distance)
                            count += 1
                for child in range(count):
                    self.stack[top] = self.children[child, :]
                    top += 1
            return self.result(label)

    return PixelOccupancy
