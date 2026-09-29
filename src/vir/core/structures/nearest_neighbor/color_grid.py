"""Exact 3D color buckets with occupied-cell pruning and optional work guards.

Points and queries must lie inside the initial palette's coordinate bounds.
The four-subcell templates order conservative bounds; stored points retain their
original precision. A guarded query returns a private -1 label on budget exhaustion
so the owning migration wrapper can retry with its fallback.
"""

from functools import cache
from typing import cast, final

import numba as nb
import numpy as np

from vir.core.base import ufuncs as uf
from vir.core.base.jit import from_dtype, jitclass, njit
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
from vir.core.structures.nearest_neighbor.color_index import ColorGridState
from vir.core.structures.nearest_neighbor.rgb_lattice import get_lattice_offsets


@cache
def _templates(phases: int, metric: float):
    radius = 16
    offsets = np.indices((2 * radius + 1,) * 3).reshape(3, -1).T - radius
    deltas = np.empty((phases**3, len(offsets), 3), dtype=np.int8)
    norms = np.empty((phases**3, len(offsets)), dtype=np.float64)
    for number, cell_tuple in enumerate(np.ndindex((phases,) * 3)):
        cell = np.asarray(cell_tuple)
        gap = np.maximum(0, np.maximum(offsets * phases - cell - 1, cell - (offsets + 1) * phases))
        if metric == 2:
            lower = cast(Vector[np.int64], np.sum(gap * gap, axis=1)).astype(np.float64)
        elif metric == 1:
            lower = cast(Vector[np.int64], np.sum(gap, axis=1)).astype(np.float64)
        else:
            lower = cast(Vector[np.int64], np.max(gap, axis=1)).astype(np.float64)
        center = cast(Vector[np.float64], np.sum((phases * (offsets + 0.5) - (cell + 0.5)) ** 2, axis=1))
        order = cast(Vector[np.int64], np.lexsort((center, lower)))
        deltas[number] = offsets[order]
        norms[number] = (uf.sqrt(lower[order]) if metric == 2 else lower[order]) / phases
    return (deltas, norms)


@cache
def _make_query(
    metric: float,
    coordinate_type: StandardFloatType,
    phases: int,
    guarded: bool,
    image_offset_budget: int,
    local_offset_guard: bool,
    point_budget: int,
    window_queries: int,
    grace_queries: int,
    offset_factor: int,
    fallback_divisor: int,
):
    rounding_padding = 1e-06 if coordinate_type == np.float32 else 1e-12
    if phases:
        offset_tables, norm_tables = _templates(phases, metric)
        shells = np.arange(offset_tables.shape[1], dtype=np.int32)
        beyond = 16.0
    else:
        offsets, shells = get_lattice_offsets(metric)
        norms = uf.sqrt(shells.astype(np.float64)) if metric == 2 else shells.astype(np.float64)
        offset_tables, norm_tables = (offsets[None, :, :], norms[None, :])
        beyond = uf.sqrt(257.0) if metric == 2 else 17.0

    @njit(inline='always')
    def measure(points: Matrix[StandardFloat], label: Integer, query: Vector[StandardFloat]):
        # Match the shared tree metrics' scalar promotion with and without JIT.
        result: Floating = 0.0
        for d in range(3):
            diff = abs(at2(points, label, d) - at1(query, d))
            if metric == 1.0:
                result += diff
            elif metric == 2.0:
                result += diff * diff
            else:
                result = max(result, diff)
        return result

    @njit(inline='always')
    def lower_measure(norm: Floating, width: Floating, error: Floating):
        gap = max(0.0, norm * width - error - rounding_padding)
        return gap * gap if metric == 2.0 else gap

    @njit(inline='always')
    def reason(index: ColorGridState, local: Integer, fallback: Integer, offsets: Integer):
        if not guarded:
            return 0
        charged = at1(index.stats, 10) + local
        if at1(index.stats, 0) > grace_queries:
            charged += (at1(index.stats, 11) + fallback) // fallback_divisor
        if charged > point_budget * window_queries:
            return 1
        if image_offset_budget and at1(index.stats, 1) + offsets > image_offset_budget * len(index.points):
            return 2
        if local_offset_guard and at1(index.stats, 12) + offsets > at1(index.stats, 13):
            return 2
        return 0

    @njit(inline='always')
    def record(
        index: ColorGridState,
        local: Integer,
        fallback: Integer,
        offsets: Integer,
        fallback_groups: Integer,
        cause: Integer,
    ):
        index.stats[1] += offsets
        index.stats[2] += local + fallback
        index.stats[3] += fallback_groups
        index.stats[4] += fallback
        index.stats[10] += local
        index.stats[11] += fallback
        index.stats[12] += offsets
        index.stats[14] = cause

    @njit
    def query(index: ColorGridState, point: Vector[StandardFloat]):
        if index.num_active == 0:
            raise ValueError('Index is empty.')
        if at1(index.stats, 0) % window_queries == 0:
            index.stats[10] = 0
            index.stats[11] = 0
            index.stats[12] = 0
            index.stats[13] = window_queries * (128 + offset_factor * index.side**3 // max(1, index.num_active))
        index.stats[0] += 1
        local = fallback = offsets = fallback_groups = 0
        best = -1
        best_distance = np.inf
        side = index.side
        width = index.width
        if phases:
            r = g = b = phase = 0
            for d in range(3):
                relative = (at1(point, d) - at1(index.origin, d)) / width
                coordinate = min(side - 1, max(0, int(uf.floor(relative))))
                part = min(phases - 1, max(0, int(uf.floor(np.float64((relative - coordinate) * phases)))))
                phase = phase * phases + part
                if d == 0:
                    r = coordinate
                elif d == 1:
                    g = coordinate
                else:
                    b = coordinate
            delta = offset_tables[phase, :]
            norms = norm_tables[phase, :]
            error = 8e-12 * (
                1.0
                + side * width
                + max(abs(at1(point, 0)), abs(at1(point, 1)), abs(at1(point, 2)))
                + max(abs(at1(index.origin, 0)), abs(at1(index.origin, 1)), abs(at1(index.origin, 2)))
            )
        else:
            r = g = b = 0
            error = np.float64(0.0)
            for d in range(3):
                relative = at1(point, d) - at1(index.origin, d)
                coordinate = min(side - 1, max(0, int(uf.floor(relative / width))))
                fraction = relative - coordinate * width
                component_error = max(abs(fraction), abs(width - fraction))
                if d == 0:
                    r = coordinate
                elif d == 1:
                    g = coordinate
                else:
                    b = coordinate
                if metric == 1.0:
                    error += component_error
                elif metric == 2.0:
                    error += component_error * component_error
                else:
                    error = max(error, component_error)
            if metric == 2.0:
                error = uf.sqrt(error)
            delta, norms = (offset_tables[0, :], norm_tables[0, :])
        q0 = at1(point, 0) - at1(index.origin, 0)
        q1 = at1(point, 1) - at1(index.origin, 1)
        q2 = at1(point, 2) - at1(index.origin, 2)
        padding = rounding_padding * (
            1.0
            + side * width
            + max(abs(at1(point, 0)), abs(at1(point, 1)), abs(at1(point, 2)))
            + max(abs(at1(index.origin, 0)), abs(at1(index.origin, 1)), abs(at1(index.origin, 2)))
        )
        last_shell = -1
        certified = False
        for k in range(len(delta)):
            if at1(shells, k) != last_shell:
                if lower_measure(at1(norms, k), width, error) > best_distance:
                    certified = not phases or lower_measure(beyond, width, error) > best_distance
                    break
                last_shell = at1(shells, k)
            offsets += 1
            if offsets & 255 == 0:
                cause = reason(index, local, fallback, offsets)
                if cause:
                    record(index, local, fallback, offsets, fallback_groups, cause)
                    return (-1, point)
            x, y, z = (r + np.int64(at2(delta, k, 0)), g + np.int64(at2(delta, k, 1)), b + np.int64(at2(delta, k, 2)))
            if not (0 <= x < side and 0 <= y < side and (0 <= z < side)):
                continue
            label = at1(index.heads, (x * side + y) * side + z)
            if label != -1 and best != -1:
                d0 = max(0.0, x * width - q0 - padding, q0 - (x + 1) * width - padding)
                d1 = max(0.0, y * width - q1 - padding, q1 - (y + 1) * width - padding)
                d2 = max(0.0, z * width - q2 - padding, q2 - (z + 1) * width - padding)
                lower = (
                    d0 * d0 + d1 * d1 + d2 * d2 if metric == 2.0 else d0 + d1 + d2 if metric == 1.0 else max(d0, d1, d2)
                )
                if lower > best_distance:
                    continue
            while label != -1:
                distance = measure(index.points, label, point)
                local += 1
                if local + fallback & 255 == 0:
                    cause = reason(index, local, fallback, offsets)
                    if cause:
                        record(index, local, fallback, offsets, fallback_groups, cause)
                        return (-1, point)
                if best == -1 or distance < best_distance or (distance == best_distance and label < best):
                    best, best_distance = (label, distance)
                label = at1(index.next, label)
        if not certified and lower_measure(beyond, width, error) <= best_distance:
            fallback_groups += 1
            for i in range(index.num_active):
                label = at1(index.active_labels, i)
                distance = measure(index.points, label, point)
                fallback += 1
                if local + fallback & 255 == 0:
                    cause = reason(index, local, fallback, offsets)
                    if cause:
                        record(index, local, fallback, offsets, fallback_groups, cause)
                        return (-1, point)
                if best == -1 or distance < best_distance or (distance == best_distance and label < best):
                    best, best_distance = (label, distance)
        cause = reason(index, local, fallback, offsets)
        record(index, local, fallback, offsets, fallback_groups, cause)
        if cause:
            return (-1, point)
        return (best, index.points[best, :])

    return query


@cache
def get_color_grid_class(
    metric: float = 2.0,
    grid_side: int = 64,
    coordinate_type: StandardFloatType = np.float64,
    *,
    count_type: StandardIntType = np.int32,
    phases: int = 0,
    guarded: bool = False,
    image_offset_budget: int = 0,
    local_offset_guard: bool = True,
    point_budget: int = 512,
    window_queries: int = 4096,
    grace_queries: int = 65536,
    offset_factor: int = 8,
    fallback_divisor: int = 64,
    merge_equal_points: bool = False,
):
    """Keep exact coordinates in cubic buckets with constant-time removal.

    Queries use conservative bounds on unvisited cells. Optional compaction keeps
    the minimum label at each exact coordinate; it requires fresh labels and no removals.
    """
    if metric not in (1.0, 2.0, np.inf) or grid_side < 1 or phases not in (0, 4):
        raise ValueError('Unsupported grid configuration.')
    if window_queries < 1 or fallback_divisor < 1 or point_budget < 0:
        raise ValueError('Invalid grid work budget.')
    max_capacity = index_capacity(count_type)
    count_numba = from_dtype(count_type)
    coordinate_numba = from_dtype(coordinate_type)
    rounding_padding = 1e-06 if coordinate_type == np.float32 else 1e-12
    if grid_side**3 > max_capacity:
        raise ValueError('Cell addresses exceed index storage range.')
    query = _make_query(
        float(metric),
        coordinate_type,
        phases,
        guarded,
        image_offset_budget,
        local_offset_guard,
        point_budget,
        window_queries,
        grace_queries,
        offset_factor,
        fallback_divisor,
    )
    spec = [
        ('points', coordinate_numba[:, :]),
        ('heads', count_numba[:]),
        ('next', count_numba[:]),
        ('previous', count_numba[:]),
        ('cells', count_numba[:]),
        ('active_labels', count_numba[:]),
        ('positions', count_numba[:]),
        ('origin', nb.float64[:]),
        ('width', nb.float64),
        ('side', nb.int64),
        ('num_active', nb.int64),
        ('stats', nb.int64[:]),
    ]

    @final
    @jitclass(spec)
    class MutableColorGrid:
        def __init__(self, palette: Matrix[StandardFloat], max_labels: Integer) -> None:
            validate_capacity(max_labels, max_capacity)
            self.points: Matrix[StandardFloat] = np.empty((max_labels, 3), dtype=coordinate_type)
            self.heads: Vector[StandardInt] = np.full(grid_side**3, -1, dtype=count_type)
            self.next: Vector[StandardInt] = np.empty(max_labels, dtype=count_type)
            self.previous: Vector[StandardInt] = np.empty(max_labels, dtype=count_type)
            self.cells: Vector[StandardInt] = np.empty(max_labels, dtype=count_type)
            self.active_labels: Vector[StandardInt] = np.empty(max_labels, dtype=count_type)
            self.positions: Vector[StandardInt] = np.full(max_labels, -1, dtype=count_type)
            self.origin: Vector[np.float64] = np.zeros(3, dtype=np.float64)
            self.num_active: Integer = 0
            # Counter positions retain the experiment's layout for trace comparison:
            # 0 queries, 1 offsets, 2 comparisons, 3 scans, 4 scan comparisons;
            # 5-9 reserved; 10-12 window work, 13 offset allowance, 14 migration cause.
            self.stats: Vector[np.int64] = np.zeros(15, dtype=np.int64)
            extent = 0.0
            for d in range(3):
                low, high = (np.inf, -np.inf)
                for row in range(len(palette)):
                    low = min(low, at2(palette, row, d))
                    high = max(high, at2(palette, row, d))
                self.origin[d] = low
                extent = max(extent, high - low)
            self.width: Floating = np.float64(max(extent, rounding_padding) / grid_side)
            self.side = grid_side

        def __len__(self) -> int:
            return int(self.num_active)

        def remove(self, label: Integer):
            if merge_equal_points:
                raise ValueError('The compacting grid is additive; labels cannot be removed.')
            if label < 0 or label >= len(self.positions) or at1(self.positions, label) == -1:
                raise KeyError('Label is inactive.')
            previous, following = (at1(self.previous, label), at1(self.next, label))
            if previous == -1:
                self.heads[at1(self.cells, label)] = following
            else:
                self.next[previous] = following
            if following != -1:
                self.previous[following] = previous
            slot = at1(self.positions, label)
            last = at1(self.active_labels, self.num_active - 1)
            self.active_labels[slot] = last
            self.positions[last] = slot
            self.positions[label] = -1
            self.num_active -= 1

        def __setitem__(self, label: Integer, point: Vector[StandardFloat]):
            if label < 0 or label >= len(self.positions):
                raise IndexError('Label out of range.')
            if at1(self.positions, label) != -1:
                if merge_equal_points:
                    raise KeyError('Label has already been inserted.')
                self.remove(label)
            side = self.side
            cell = 0
            for d in range(3):
                relative = at1(point, d) - at1(self.origin, d)
                coordinate = min(side - 1, max(0, int(uf.floor(relative / self.width))))
                cell = cell * side + coordinate
            if merge_equal_points:
                representative = at1(self.heads, cell)
                while representative != -1:
                    if (
                        at2(self.points, representative, 0) == at1(point, 0)
                        and at2(self.points, representative, 1) == at1(point, 1)
                        and (at2(self.points, representative, 2) == at1(point, 2))
                    ):
                        self.positions[label] = -2
                        if label < representative:
                            before, after = (at1(self.previous, representative), at1(self.next, representative))
                            self.previous[label], self.next[label] = (before, after)
                            if before == -1:
                                self.heads[cell] = label
                            else:
                                self.next[before] = label
                            if after != -1:
                                self.previous[after] = label
                            slot = at1(self.positions, representative)
                            self.active_labels[slot] = label
                            self.positions[label], self.positions[representative] = (slot, -2)
                            self.cells[label] = cell
                            self.points[label] = point
                        return
                    representative = at1(self.next, representative)
            following = at1(self.heads, cell)
            self.next[label] = following
            self.previous[label] = -1
            if following != -1:
                self.previous[following] = label
            self.heads[cell] = label
            self.cells[label] = cell
            self.points[label] = point
            self.active_labels[self.num_active] = label
            self.positions[label] = self.num_active
            self.num_active += 1

        def put(self, label: Integer, point: Vector[StandardFloat], _row: Integer):
            self[label] = point

        def nearest(self, point: Vector[StandardFloat]):
            return query(self, point)

    return MutableColorGrid
