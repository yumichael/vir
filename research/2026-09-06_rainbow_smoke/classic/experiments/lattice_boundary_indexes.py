"""Experimental mutable lattice and bucket-grid indexes; no production integration."""

import importlib
import sys
from functools import cache
from pathlib import Path

import numba as nb
import numpy as np
from numba import njit
from numba.experimental import jitclass

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
_offsets = importlib.import_module('implementations.nearest_neighbor.rgb_lattice')._offsets

STAT_NAMES = (
    'queries',
    'offsets',
    'point_comparisons',
    'fallback_groups',
    'fallback_comparisons',
    'sets',
    'removes',
    'peak_active',
    'largest_queried_bucket',
    'insertion_comparisons',
)


def lattice_jitter_supported(spacing, metric, jitter):
    if not np.isfinite(jitter) or jitter < 0:
        return False
    error = jitter + 1e-12
    if metric == 1.0:
        bound, gap = 6 * error, spacing
    elif metric == 2.0:
        bound, gap = 12 * error + 6 * error * error, spacing * spacing
    else:
        bound, gap = 2 * error, spacing
    return bound < gap - 1e-12


@cache
def _make_query(mode, metric, instrument):
    delta, shells = _offsets(metric)
    norms = np.sqrt(shells.astype(np.float64)) if metric == 2.0 else shells.astype(np.float64)
    beyond = np.sqrt(257.0) if metric == 2.0 else 17.0

    @njit(inline='always')
    def measure(points, label, query):
        result = 0.0
        for d in range(3):
            diff = abs(points[label, d] - query[d])
            if metric == 1.0:
                result += diff
            elif metric == 2.0:
                result += diff * diff
            else:
                result = max(result, diff)
        return result

    @njit(inline='always')
    def lower_measure(norm, width, error):
        gap = max(0.0, norm * width - error - 1e-12)
        return gap * gap if metric == 2.0 else gap

    @njit
    def query(index, point):
        if index.num_active == 0:
            raise ValueError('Index is empty.')
        if instrument:
            index.stats[0] += 1
        best = -1
        best_distance = np.inf
        for group in range(len(index.sides)):
            if index.group_counts[group] == 0:
                continue
            side = index.sides[group]
            width = index.widths[group]
            r = g = b = 0
            error = 0.0
            for d in range(3):
                relative = point[d] - index.origin[d]
                if mode == 'lattice':
                    coordinate = int(np.rint(relative / width))
                    component_error = index.jitter + 1e-12
                else:
                    coordinate = min(side - 1, max(0, int(np.floor(relative / width))))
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
                error = np.sqrt(error)
            first_shell = -1
            last_shell = -1
            certified = False
            for k in range(len(delta)):
                if shells[k] != last_shell:
                    if mode == 'lattice' and first_shell != -1 and shells[k] > first_shell:
                        certified = True
                        break
                    if lower_measure(norms[k], width, error) > best_distance:
                        certified = True
                        break
                    last_shell = shells[k]
                if instrument:
                    index.stats[1] += 1
                x, y, z = r + delta[k, 0], g + delta[k, 1], b + delta[k, 2]
                if not (0 <= x < side and 0 <= y < side and 0 <= z < side):
                    continue
                label = index.heads[index.group_offsets[group] + (x * side + y) * side + z]
                bucket_count = 0
                while label != -1:
                    first_shell = shells[k]
                    distance = measure(index.points, label, point)
                    if best == -1 or distance < best_distance or (distance == best_distance and label < best):
                        best, best_distance = label, distance
                    if instrument:
                        index.stats[2] += 1
                        bucket_count += 1
                    label = index.next[label]
                if instrument:
                    index.stats[8] = max(index.stats[8], bucket_count)
            if mode == 'lattice' and first_shell != -1:
                certified = True
            if not certified and lower_measure(beyond, width, error) <= best_distance:
                if instrument:
                    index.stats[3] += 1
                for i in range(index.num_active):
                    label = index.active_labels[i]
                    if index.groups[label] != group:
                        continue
                    distance = measure(index.points, label, point)
                    if instrument:
                        index.stats[2] += 1
                        index.stats[4] += 1
                    if best == -1 or distance < best_distance or (distance == best_distance and label < best):
                        best, best_distance = label, distance
        return best, index.points[best]

    return query


@cache
def get_grid_class(
    mode, metric, grid_side=16, palette_side=64, factors=(1,), jitter=1e-9, instrument=False, merge_equal_points=False
):
    """Keep multiple labels per cell, O(1) removals, and exact original float64 distances.

    Lattice groups have spacing h/factor; arithmetic means use one group per neighbor count. General bucket grids
    fit the palette's coordinate bounds and use a lower bound on all unvisited cells, rather than first-shell exit.
    Optional compaction retains the minimum label at each exact coordinate; it requires fresh labels and no removals.
    """
    if mode not in ('lattice', 'grid') or metric not in (1.0, 2.0, np.inf):
        raise ValueError('Unsupported grid configuration.')
    if merge_equal_points and mode != 'grid':
        raise ValueError('Compaction requires a general bucket grid.')
    if mode == 'lattice':
        for factor in factors:
            if not lattice_jitter_supported((256 // palette_side) / (255.0 * factor), metric, jitter):
                raise ValueError('Jitter exceeds the lattice shell bound.')
        sides = np.array([palette_side * factor for factor in factors], dtype=np.int64)
    else:
        sides = np.array([grid_side], dtype=np.int64)
    group_offsets = np.concatenate((np.array([0]), np.cumsum(sides**3))).astype(np.int64)
    if group_offsets[-1] > np.iinfo(np.int32).max:
        raise ValueError('Cell addresses exceed int32.')
    query = _make_query(mode, float(metric), instrument)
    spec = [
        ('points', nb.float64[:, :]),
        ('heads', nb.int32[:]),
        ('next', nb.int32[:]),
        ('previous', nb.int32[:]),
        ('cells', nb.int32[:]),
        ('groups', nb.int32[:]),
        ('active_labels', nb.int32[:]),
        ('positions', nb.int32[:]),
        ('origin', nb.float64[:]),
        ('widths', nb.float64[:]),
        ('sides', nb.int64[:]),
        ('group_offsets', nb.int64[:]),
        ('group_counts', nb.int64[:]),
        ('num_active', nb.int64),
        ('jitter', nb.float64),
        ('stats', nb.int64[:]),
    ]

    @jitclass(spec)
    class MutableColorGrid:
        def __init__(self, palette, max_labels):
            self.points = np.empty((max_labels, 3), dtype=np.float64)
            self.heads = np.full(group_offsets[-1], -1, dtype=np.int32)
            self.next = np.empty(max_labels, dtype=np.int32)
            self.previous = np.empty(max_labels, dtype=np.int32)
            self.cells = np.empty(max_labels, dtype=np.int32)
            self.groups = np.empty(max_labels, dtype=np.int32)
            self.active_labels = np.empty(max_labels, dtype=np.int32)
            self.positions = np.full(max_labels, -1, dtype=np.int32)
            self.sides = sides.copy()
            self.group_offsets = group_offsets.copy()
            self.group_counts = np.zeros(len(sides), dtype=np.int64)
            self.origin = np.zeros(3, dtype=np.float64)
            self.widths = np.empty(len(sides), dtype=np.float64)
            self.num_active = 0
            self.jitter = jitter
            self.stats = np.zeros(len(STAT_NAMES), dtype=np.int64)
            if mode == 'lattice':
                for group in range(len(sides)):
                    self.widths[group] = (256 // palette_side) / (255.0 * factors[group])
            else:
                extent = 0.0
                for d in range(3):
                    low, high = np.inf, -np.inf
                    for row in range(len(palette)):
                        low = min(low, palette[row, d])
                        high = max(high, palette[row, d])
                    self.origin[d] = low
                    extent = max(extent, high - low)
                self.widths[0] = max(extent, 1e-12) / grid_side

        def __len__(self):
            return self.num_active

        def remove(self, label):
            if merge_equal_points:
                raise ValueError('The compacting grid is additive; labels cannot be removed.')
            if label < 0 or label >= len(self.positions) or self.positions[label] == -1:
                raise KeyError('Label is inactive.')
            previous, following = self.previous[label], self.next[label]
            if previous == -1:
                self.heads[self.cells[label]] = following
            else:
                self.next[previous] = following
            if following != -1:
                self.previous[following] = previous
            slot = self.positions[label]
            last = self.active_labels[self.num_active - 1]
            self.active_labels[slot] = last
            self.positions[last] = slot
            self.positions[label] = -1
            self.num_active -= 1
            self.group_counts[self.groups[label]] -= 1
            if instrument:
                self.stats[6] += 1

        def set_in_group(self, label, point, group):
            if label < 0 or label >= len(self.positions) or group < 0 or group >= len(self.sides):
                raise IndexError('Label or group out of range.')
            if self.positions[label] != -1:
                if merge_equal_points:
                    raise KeyError('Label has already been inserted.')
                self.remove(label)
            side = self.sides[group]
            cell = 0
            for d in range(3):
                relative = point[d] - self.origin[d]
                if mode == 'lattice':
                    coordinate = int(np.rint(relative / self.widths[group]))
                    if coordinate < 0 or coordinate >= side:
                        raise ValueError('Point lies outside the lattice.')
                else:
                    coordinate = min(side - 1, max(0, int(np.floor(relative / self.widths[group]))))
                cell = cell * side + coordinate
            cell += self.group_offsets[group]
            if merge_equal_points:
                representative = self.heads[cell]
                while representative != -1:
                    if instrument:
                        self.stats[9] += 1
                    if (
                        self.points[representative, 0] == point[0]
                        and self.points[representative, 1] == point[1]
                        and self.points[representative, 2] == point[2]
                    ):
                        self.positions[label] = -2  # Seen, but not retained as a representative.
                        if label < representative:
                            before, after = self.previous[representative], self.next[representative]
                            self.previous[label], self.next[label] = before, after
                            if before == -1:
                                self.heads[cell] = label
                            else:
                                self.next[before] = label
                            if after != -1:
                                self.previous[after] = label
                            slot = self.positions[representative]
                            self.active_labels[slot] = label
                            self.positions[label], self.positions[representative] = slot, -2
                            self.cells[label], self.groups[label] = cell, group
                            self.points[label] = point
                        if instrument:
                            self.stats[5] += 1
                        return
                    representative = self.next[representative]
            following = self.heads[cell]
            self.next[label] = following
            self.previous[label] = -1
            if following != -1:
                self.previous[following] = label
            self.heads[cell] = label
            self.cells[label] = cell
            self.groups[label] = group
            self.points[label] = point
            self.active_labels[self.num_active] = label
            self.positions[label] = self.num_active
            self.num_active += 1
            self.group_counts[group] += 1
            if instrument:
                self.stats[5] += 1
                self.stats[7] = max(self.stats[7], self.num_active)

        def __setitem__(self, label, point):
            self.set_in_group(label, point, 0)

        def nearest(self, point):
            return query(self, point)

        def nearest_l1(self, point):
            return query(self, point)

        def nearest_linf(self, point):
            return query(self, point)

    return MutableColorGrid
