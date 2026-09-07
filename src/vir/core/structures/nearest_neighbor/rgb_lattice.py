"""Exact nearest-color lookup on a fixed RGB lattice with bounded float64 jitter.

Colors are normalized 8-bit RGB values on a power-of-two sublattice. Activation assigns a label to an input row;
queries identify another input row and return the nearest active color. Membership grows by activation only.

Float32 support is feasible but not yet implemented.
"""

from functools import cache
from operator import index

import numba as nb
import numpy as np
from numba import njit
from numba.experimental import jitclass

from vir.core.structures.nearest_neighbor.metrics import METRIC_L1, METRIC_LINF, point_distance_measure

_SEARCH_RADIUS = 16
_COORDINATE_MARGIN = 8.0 * np.finfo(np.float64).eps
_DISTANCE_MARGIN = 64.0 * np.finfo(np.float64).eps


@njit
def _supported_parameters(palette_side, distance_metric, jitter):
    if palette_side not in (2, 4, 8, 16, 32, 64, 128, 256) or not np.isfinite(jitter) or jitter < 0:
        return False
    spacing = (256 // palette_side) / 255.0
    # Validation admits a small rounding margin on each coordinate. Include both endpoints' margins in the proof.
    perturbation = jitter + 2.0 * _COORDINATE_MARGIN
    if distance_metric == 1.0:
        bound, gap = 6.0 * perturbation, spacing
    elif distance_metric == 2.0:
        bound, gap = 12.0 * perturbation + 6.0 * perturbation * perturbation, spacing * spacing
    elif distance_metric == np.inf:
        bound, gap = 2.0 * perturbation, spacing
    else:
        return False
    return bound < gap - _DISTANCE_MARGIN


def supports_rgb_lattice(*, palette_side, coordinate_type, distance_metric, jitter):
    """Check configuration eligibility; construction also validates the actual colors.

    The channel spacing is ``(256 // palette_side) / 255``. Each component may have nonnegative jitter up to ``jitter``.
    For spacing h and effective jitter J, shell order is preserved by 6J < h for L1, 12J + 6J² < h² for squared L2, or 2J < h
    for Linf. Rounding margins tighten these sufficient bounds. They also keep lattice cells recoverable by rounding.
    """
    try:
        palette_side = index(palette_side)
        coordinate_type = np.dtype(coordinate_type).type
    except (TypeError, ValueError):
        return False
    return (
        coordinate_type == np.float64
        and 2 <= palette_side <= 256
        and bool(_supported_parameters(palette_side, distance_metric, jitter))
    )


@cache
def _offsets(distance_metric):
    coordinates = np.indices((2 * _SEARCH_RADIUS + 1,) * 3).reshape(3, -1).T - _SEARCH_RADIUS
    if distance_metric == 1.0:
        shells = np.sum(np.abs(coordinates), axis=1)
    elif distance_metric == 2.0:
        shells = np.sum(coordinates * coordinates, axis=1)
    else:
        shells = np.max(np.abs(coordinates), axis=1)
    limit = _SEARCH_RADIUS**2 if distance_metric == 2.0 else _SEARCH_RADIUS
    keep = shells <= limit
    coordinates, shells = coordinates[keep], shells[keep]
    order = np.argsort(shells, kind='stable')
    coordinates = coordinates[order].astype(np.int16)
    shells = shells[order].astype(np.int32)
    coordinates.flags.writeable = False
    shells.flags.writeable = False
    return coordinates, shells


@cache
def _make_nearest_query(distance_metric):
    offsets, shells = _offsets(distance_metric)
    metric_code = METRIC_L1 if distance_metric == 1.0 else METRIC_LINF

    @njit(inline='always')
    def measure(points, row, reference):
        if distance_metric == 2.0:
            distance = 0.0
            for d in range(3):
                diff = points[row, d] - reference[d]
                distance += diff * diff
            return distance
        return point_distance_measure(points, row, reference, 3, metric_code, 0.0)

    @njit
    def nearest(lattice, point_index):
        if point_index < 0 or point_index >= len(lattice.points):
            raise IndexError('Point index out of bounds.')
        if lattice.num_active == 0:
            raise ValueError('Lattice has no active points.')
        reference = lattice.points[point_index]
        side = lattice.palette_side
        cell = lattice.cell_ids[point_index]
        r, g, b = cell // (side * side), (cell // side) % side, cell % side
        best = -1
        best_distance = np.inf
        best_shell = -1
        for k in range(len(offsets)):
            if best != -1 and shells[k] > best_shell:
                break
            x, y, z = r + offsets[k, 0], g + offsets[k, 1], b + offsets[k, 2]
            if not (0 <= x < side and 0 <= y < side and 0 <= z < side):
                continue
            row = lattice.assigned[(x * side + y) * side + z]
            if row < 0:
                continue
            best_shell = shells[k]
            distance = measure(lattice.points, row, reference)
            if (
                best == -1
                or distance < best_distance
                or (
                    distance == best_distance
                    and (
                        lattice.labels[row] < lattice.labels[best]
                        or (lattice.labels[row] == lattice.labels[best] and row < best)
                    )
                )
            ):
                best, best_distance = row, distance

        if best == -1:
            # The bounded local search can be empty early in growth. Only scan rows that have been activated.
            for i in range(lattice.num_active):
                row = lattice.active_rows[i]
                distance = measure(lattice.points, row, reference)
                if (
                    best == -1
                    or distance < best_distance
                    or (
                        distance == best_distance
                        and (
                            lattice.labels[row] < lattice.labels[best]
                            or (lattice.labels[row] == lattice.labels[best] and row < best)
                        )
                    )
                ):
                    best, best_distance = row, distance
        return lattice.labels[best], lattice.points[best]

    return nearest


@cache
def get_rgb_lattice_jitclass(count_type, coordinate_type, label_type, *, distance_metric):
    """Create an append-only index for L1, L2, or Linf queries over known RGB colors.

    Construct with ``(points, palette_side, jitter)``. The index copies the float64 ``(N, 3)`` array and validates that
    every row occupies a distinct cell with the declared jitter. Subsets of the palette are allowed. Call
    ``activate(input_row, label)`` to add a color and ``nearest(input_row)`` to query using a validated stored color.
    Queries return ``(label, point)`` and break computed-distance ties by label, then input row. Labels may repeat.

    The dense cell table and cell addresses use int32: an 8-bit RGB lattice has at most 256³ cells. Counts and labels
    support int32 and int64. Offset tables are cached by metric and search the radius-16 ball; when it is empty, queries
    scan the active rows exactly. Treat returned points and storage arrays as read-only.
    """
    count_type = np.dtype(count_type).type
    coordinate_type = np.dtype(coordinate_type).type
    label_type = np.dtype(label_type).type
    if count_type not in (np.int32, np.int64) or label_type not in (np.int32, np.int64):
        raise TypeError('Counts and labels require int32 or int64.')
    if coordinate_type != np.float64:
        raise TypeError('RGB lattice coordinates require float64.')
    if distance_metric not in (1.0, 2.0, np.inf):
        raise ValueError('RGB lattice distance requires L1, L2, or Linf.')
    distance_metric = float(distance_metric)
    count_numba = nb.from_dtype(count_type)
    label_numba = nb.from_dtype(label_type)
    min_label, max_label = np.iinfo(label_type).min, np.iinfo(label_type).max
    nearest_query = _make_nearest_query(distance_metric)
    spec = [
        ('points', nb.float64[:, :]),
        ('cell_ids', nb.int32[:]),
        ('assigned', nb.int32[:]),
        ('active_rows', count_numba[:]),
        ('labels', label_numba[:]),
        ('num_active', count_numba),
        ('palette_side', count_numba),
    ]

    @jitclass(spec)
    class RgbLattice:
        def __init__(self, points, palette_side, jitter):
            if not _supported_parameters(palette_side, distance_metric, jitter):
                raise ValueError('Unsupported RGB lattice side or jitter bound.')
            if points.ndim != 2:
                raise ValueError('RGB lattice points must have shape (N, 3).')
            if points.shape[1] != 3:
                raise ValueError('RGB lattice points must have shape (N, 3).')
            is_float64 = points.dtype == np.dtype(np.float64)
            if not is_float64:
                raise TypeError('RGB lattice coordinates require float64.')
            side = int(palette_side)
            size = len(points)
            if size > side**3:
                raise ValueError('Point count exceeds the RGB lattice size.')
            self.palette_side = side
            self.num_active = 0
            self.points = points.astype(np.float64)
            self.cell_ids = np.empty(size, dtype=np.int32)
            self.assigned = np.full(side**3, -1, dtype=np.int32)
            self.active_rows = np.empty(size, dtype=count_type)
            self.labels = np.zeros(size, dtype=label_type)
            step = 256 // side
            scale = 255.0 / step
            maximum = ((side - 1) * step) / 255.0 + jitter + _COORDINATE_MARGIN
            for row in range(size):
                cell = 0
                for d in range(3):
                    value = self.points[row, d]
                    if not np.isfinite(value):
                        raise ValueError('RGB lattice coordinates must be finite.')
                    if value < -_COORDINATE_MARGIN or value > maximum:
                        raise ValueError('Point lies outside the RGB lattice.')
                    coordinate = int(np.rint(value * scale))
                    if coordinate < 0 or coordinate >= side:
                        raise ValueError('Point lies outside the RGB lattice.')
                    base = (coordinate * step) / 255.0
                    if value < base - _COORDINATE_MARGIN or value > base + jitter + _COORDINATE_MARGIN:
                        raise ValueError('Point does not match the declared RGB lattice jitter.')
                    cell = cell * side + coordinate
                if self.assigned[cell] != -1:
                    raise ValueError('RGB lattice points must occupy distinct cells.')
                self.cell_ids[row] = cell
                # Mark a validated, inactive cell without a second full-table reset after validation.
                self.assigned[cell] = -2

        def __len__(self):
            return self.num_active

        def activate(self, point_index, label):
            if point_index < 0 or point_index >= len(self.points):
                raise IndexError('Point index out of bounds.')
            if label < min_label or label > max_label:
                raise IndexError('Label out of bounds for label_type.')
            cell = self.cell_ids[point_index]
            if self.assigned[cell] >= 0:
                raise ValueError('Point is already active.')
            self.labels[point_index] = label
            self.assigned[cell] = point_index
            self.active_rows[self.num_active] = point_index
            self.num_active += 1

        def nearest(self, point_index):
            """Find the nearest active point to the specified input row."""
            return nearest_query(self, point_index)

    return RgbLattice
