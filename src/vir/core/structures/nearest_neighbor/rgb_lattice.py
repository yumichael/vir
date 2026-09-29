"""Exact nearest-color lookup on a fixed RGB lattice with bounded coordinate jitter.

Colors are normalized 8-bit RGB values on a power-of-two sublattice. Activation assigns a label to an input row;
queries identify another input row and return the nearest active color. Membership grows by activation only.

Coordinates support float32 and float64 with precision-specific eligibility margins.
"""

from collections.abc import Callable
from functools import cache
from operator import index
from typing import SupportsFloat, SupportsIndex, cast, final

import numpy as np
from numpy.typing import DTypeLike, NDArray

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
from vir.core.structures.nearest_neighbor.color_index import RgbLatticeState
from vir.core.structures.nearest_neighbor.metrics import METRIC_L1, METRIC_LINF, point_distance_measure

# Existing shared Numba kernels have dynamically inferred signatures.
_point_measure = cast(
    Callable[[Matrix[StandardFloat], Integer, Vector[StandardFloat], Integer, int, float], Floating],
    cast(object, point_distance_measure),
)

_SEARCH_RADIUS = 16
_COORDINATE_MARGIN = float(8.0 * np.finfo(np.float64).eps)
_DISTANCE_MARGIN = float(64.0 * np.finfo(np.float64).eps)


@njit
def _supported_parameters(
    palette_side: Integer,
    distance_metric: float,
    jitter: float,
    coordinate_margin: float = _COORDINATE_MARGIN,
    distance_margin: float = _DISTANCE_MARGIN,
):
    if palette_side not in (2, 4, 8, 16, 32, 64, 128, 256) or not np.isfinite(jitter) or jitter < 0:
        return False
    spacing = (256 // palette_side) / 255.0
    # Validation admits a small rounding margin on each coordinate. Include both endpoints' margins in the proof.
    perturbation = jitter + 2.0 * coordinate_margin
    if distance_metric == 1.0:
        bound, gap = 6.0 * perturbation, spacing
    elif distance_metric == 2.0:
        bound, gap = 12.0 * perturbation + 6.0 * perturbation * perturbation, spacing * spacing
    elif distance_metric == np.inf:
        bound, gap = 2.0 * perturbation, spacing
    else:
        return False
    return bound < gap - distance_margin


def _rounding_margins(coordinate_type: StandardFloatType):
    if coordinate_type == np.float32:
        return float(0.5 * np.finfo(np.float32).eps + _COORDINATE_MARGIN), float(8.0 * np.finfo(np.float32).eps)
    return _COORDINATE_MARGIN, _DISTANCE_MARGIN


def supports_rgb_lattice(
    *, palette_side: object, coordinate_type: object, distance_metric: object, jitter: object
) -> bool:
    """Check sufficient shell-order bounds; construction validates actual colors.

    For spacing h and effective coordinate perturbation J, require 6J < h for
    L1, 12J + 6J² < h² for squared L2, or 2J < h for Linf, tightened by
    precision-specific rounding margins. Invalid configurations return False.
    """
    if not isinstance(palette_side, SupportsIndex):
        return False
    if not isinstance(distance_metric, SupportsFloat) or not isinstance(jitter, SupportsFloat):
        return False
    try:
        side = index(palette_side)
        # NumPy validates dtype descriptors dynamically, including strings and dtype objects.
        dtype = np.dtype(cast(DTypeLike, coordinate_type))
    except TypeError, ValueError:
        return False
    if dtype == np.dtype(np.float32):
        scalar_type = np.float32
    elif dtype == np.dtype(np.float64):
        scalar_type = np.float64
    else:
        return False
    return 2 <= side <= 256 and bool(
        _supported_parameters(side, float(distance_metric), float(jitter), *_rounding_margins(scalar_type))
    )


@cache
def get_lattice_offsets(distance_metric: float) -> tuple[Matrix[np.int16], Vector[np.int32]]:
    coordinates = np.indices((2 * _SEARCH_RADIUS + 1,) * 3).reshape(3, -1).T - _SEARCH_RADIUS
    if distance_metric == 1.0:
        shells: NDArray[np.int64] = np.sum(np.abs(coordinates), axis=1)
    elif distance_metric == 2.0:
        shells = np.sum(coordinates * coordinates, axis=1)
    else:
        shells = np.max(np.abs(coordinates), axis=1)
    limit = _SEARCH_RADIUS**2 if distance_metric == 2.0 else _SEARCH_RADIUS
    keep = shells <= limit
    coordinates, shells = coordinates[keep], shells[keep]
    order = np.argsort(shells, kind='stable')
    result_offsets = coordinates[order].astype(np.int16)
    result_shells = shells[order].astype(np.int32)
    result_offsets.flags.writeable = False
    result_shells.flags.writeable = False
    return result_offsets, result_shells


@cache
def _make_expanding_query(metric: float, scan_divisor: int = 8):
    if scan_divisor < 1:
        raise ValueError('The scan divisor must be positive.')

    @njit(inline='always')
    def measure(points: Matrix[StandardFloat], row: Integer, reference: Vector[StandardFloat]):
        value = 0.0
        for d in range(3):
            delta = abs(at2(points, row, d) - at1(reference, d))
            if metric == 2.0:
                value += delta * delta
            elif metric == 1.0:
                value += delta
            else:
                value = max(value, delta)
        return value

    @njit(inline='always')
    def better(lattice: RgbLatticeState, row: Integer, best: Integer, value: Floating, distance: Floating):
        return (
            best == -1
            or value < distance
            or (
                value == distance
                and (
                    at1(lattice.labels, row) < at1(lattice.labels, best)
                    or (at1(lattice.labels, row) == at1(lattice.labels, best) and row < best)
                )
            )
        )

    @njit
    def fallback(lattice: RgbLatticeState, point_index: Integer):
        side = lattice.palette_side
        cell = at1(lattice.cell_ids, point_index)
        r, g, b = cell // (side * side), (cell // side) % side, cell % side
        reference = lattice.points[point_index, :]
        radius = min(32, side - 1)
        previous_radius = -1
        best = -1
        distance = np.inf
        best_shell = side * side * 3
        while True:
            x0, x1 = max(0, r - radius), min(side - 1, r + radius)
            y0, y1 = max(0, g - radius), min(side - 1, g + radius)
            z0, z1 = max(0, b - radius), min(side - 1, b + radius)
            volume = (x1 - x0 + 1) * (y1 - y0 + 1) * (z1 - z0 + 1)
            if lattice.num_active <= volume // scan_divisor:
                # Charge the full scan to the next cube's size. Sparse startup keeps the cheap old path.
                active_rows: Vector[StandardInt] = lattice.active_rows[: lattice.num_active]
                for row in active_rows:
                    value = measure(lattice.points, row, reference)
                    if better(lattice, row, best, value, distance):
                        best, distance = row, value
                break
            for x in range(x0, x1 + 1):
                dx = abs(x - r)
                for y in range(y0, y1 + 1):
                    dy = abs(y - g)
                    base = (x * side + y) * side
                    for z in range(z0, z1 + 1):
                        dz = abs(z - b)
                        if max(dx, dy, dz) <= previous_radius:
                            continue
                        row = at1(lattice.assigned, base + z)
                        if row < 0:
                            continue
                        value = measure(lattice.points, row, reference)
                        if better(lattice, row, best, value, distance):
                            best, distance = row, value
                            best_shell = (
                                dx * dx + dy * dy + dz * dz
                                if metric == 2.0
                                else (dx + dy + dz if metric == 1.0 else max(dx, dy, dz))
                            )
            limit = radius * radius if metric == 2.0 else radius
            # Outside the cube, the smallest nominal shell exceeds limit. The existing jitter eligibility
            # preserves that ordering. A cube covering the entire palette needs no distance certificate.
            if best != -1 and (best_shell <= limit or radius == side - 1):
                break
            previous_radius, radius = radius, min(radius * 2, side - 1)
        return at1(lattice.labels, best), lattice.points[best, :]

    return fallback


@cache
def _make_nearest_query(distance_metric: float):
    fallback = _make_expanding_query(distance_metric)
    offsets, shells = get_lattice_offsets(distance_metric)
    metric_code = METRIC_L1 if distance_metric == 1.0 else METRIC_LINF

    @njit(inline='always')
    def measure(points: Matrix[StandardFloat], row: Integer, reference: Vector[StandardFloat]):
        if distance_metric == 2.0:
            distance = 0.0
            for d in range(3):
                diff = at2(points, row, d) - at1(reference, d)
                distance += diff * diff
            return distance
        return _point_measure(points, row, reference, 3, metric_code, 0.0)

    @njit
    def nearest(lattice: RgbLatticeState, point_index: Integer):
        if point_index < 0 or point_index >= len(lattice.points):
            raise IndexError('Point index out of bounds.')
        if lattice.num_active == 0:
            raise ValueError('Lattice has no active points.')
        reference = lattice.points[point_index, :]
        side = lattice.palette_side
        cell = at1(lattice.cell_ids, point_index)
        r, g, b = cell // (side * side), (cell // side) % side, cell % side
        best = -1
        best_distance = np.inf
        best_shell = -1
        for k in range(len(offsets)):
            if best != -1 and at1(shells, k) > best_shell:
                break
            x, y, z = r + at2(offsets, k, 0), g + at2(offsets, k, 1), b + at2(offsets, k, 2)
            if not (0 <= x < side and 0 <= y < side and 0 <= z < side):
                continue
            row = at1(lattice.assigned, (x * side + y) * side + z)
            if row < 0:
                continue
            best_shell = at1(shells, k)
            distance = measure(lattice.points, row, reference)
            if (
                best == -1
                or distance < best_distance
                or (
                    distance == best_distance
                    and (
                        at1(lattice.labels, row) < at1(lattice.labels, best)
                        or (at1(lattice.labels, row) == at1(lattice.labels, best) and row < best)
                    )
                )
            ):
                best, best_distance = row, distance

        if best == -1:
            return fallback(lattice, point_index)
        return at1(lattice.labels, best), lattice.points[best, :]

    return nearest


@cache
def get_rgb_lattice_jitclass(
    count_type: StandardIntType,
    coordinate_type: StandardFloatType,
    label_type: StandardIntType,
    *,
    distance_metric: float,
):
    """Create an append-only index for L1, L2, or Linf queries over known RGB colors.

    Construct with ``(points, palette_side, jitter)``. The index copies the ``(N, 3)`` array and validates that
    every row occupies a distinct cell with the declared jitter. Subsets of the palette are allowed. Call
    ``activate(input_row, label)`` to add a color and ``nearest(input_row)`` to query using a validated stored color.
    Queries return ``(label, point)`` and break computed-distance ties by label, then input row. Labels may repeat.

    The dense cell table, cell addresses, active rows, and counts use count_type; labels use label_type.
    Both support int32 and int64. Offset tables are cached by metric and search the radius-16 ball; when it is empty, queries
    expand the searched cube or scan active rows when that is cheaper. Treat returned points and storage arrays as read-only.
    """
    count_type = np.dtype(count_type).type
    coordinate_type = np.dtype(coordinate_type).type
    label_type = np.dtype(label_type).type
    if count_type not in (np.int32, np.int64) or label_type not in (np.int32, np.int64):
        raise TypeError('Counts and labels require int32 or int64.')
    if coordinate_type not in (np.float32, np.float64):
        raise TypeError('RGB lattice coordinates require float32 or float64.')
    if distance_metric not in (1.0, 2.0, np.inf):
        raise ValueError('RGB lattice distance requires L1, L2, or Linf.')
    distance_metric = float(distance_metric)
    coordinate_numba = from_dtype(coordinate_type)
    coordinate_margin, distance_margin = _rounding_margins(coordinate_type)
    count_numba = from_dtype(count_type)
    label_numba = from_dtype(label_type)
    min_label, max_label = np.iinfo(label_type).min, np.iinfo(label_type).max
    nearest_query = _make_nearest_query(distance_metric)
    spec = [
        ('points', coordinate_numba[:, :]),
        ('cell_ids', count_numba[:]),
        ('assigned', count_numba[:]),
        ('active_rows', count_numba[:]),
        ('labels', label_numba[:]),
        ('num_active', count_numba),
        ('palette_side', count_numba),
    ]

    @final
    @jitclass(spec)
    class RgbLattice:
        def __init__(self, points: Matrix[StandardFloat], palette_side: Integer, jitter: float) -> None:
            if not _supported_parameters(palette_side, distance_metric, jitter, coordinate_margin, distance_margin):
                raise ValueError('Unsupported RGB lattice side or jitter bound.')
            if points.ndim != 2:
                raise ValueError('RGB lattice points must have shape (N, 3).')
            if points.shape[1] != 3:
                raise ValueError('RGB lattice points must have shape (N, 3).')
            matches_coordinate_type = points.dtype == np.dtype(coordinate_type)
            if not matches_coordinate_type:
                raise TypeError('RGB lattice coordinates require float32 or float64.')
            side = int(palette_side)
            size = len(points)
            if size > side**3:
                raise ValueError('Point count exceeds the RGB lattice size.')
            self.palette_side = side
            self.num_active = 0
            self.points: Matrix[StandardFloat] = points.astype(coordinate_type)
            self.cell_ids: Vector[StandardInt] = np.empty(size, dtype=count_type)
            self.assigned: Vector[StandardInt] = np.full(side**3, -1, dtype=count_type)
            self.active_rows: Vector[StandardInt] = np.empty(size, dtype=count_type)
            self.labels: Vector[StandardInt] = np.zeros(size, dtype=label_type)
            step = 256 // side
            scale = 255.0 / step
            maximum = ((side - 1) * step) / 255.0 + jitter + coordinate_margin
            for row in range(size):
                cell = 0
                for d in range(3):
                    value = at2(self.points, row, d)
                    if not np.isfinite(value):
                        raise ValueError('RGB lattice coordinates must be finite.')
                    if value < -coordinate_margin or value > maximum:
                        raise ValueError('Point lies outside the RGB lattice.')
                    coordinate = int(uf.rint(value * scale))
                    if coordinate < 0 or coordinate >= side:
                        raise ValueError('Point lies outside the RGB lattice.')
                    base = (coordinate * step) / 255.0
                    if value < base - coordinate_margin or value > base + jitter + coordinate_margin:
                        raise ValueError('Point does not match the declared RGB lattice jitter.')
                    cell = cell * side + coordinate
                if at1(self.assigned, cell) != -1:
                    raise ValueError('RGB lattice points must occupy distinct cells.')
                self.cell_ids[row] = cell
                # Mark a validated, inactive cell without a second full-table reset after validation.
                self.assigned[cell] = -2

        def __len__(self):
            return self.num_active

        def activate(self, point_index: Integer, label: Integer):
            if point_index < 0 or point_index >= len(self.points):
                raise IndexError('Point index out of bounds.')
            if label < min_label or label > max_label:
                raise IndexError('Label out of bounds for label_type.')
            cell = at1(self.cell_ids, point_index)
            if at1(self.assigned, cell) >= 0:
                raise ValueError('Point is already active.')
            self.labels[point_index] = label
            self.assigned[cell] = point_index
            self.active_rows[self.num_active] = point_index
            self.num_active += 1

        def nearest(self, point_index: Integer):
            """Find the nearest active point to the specified input row."""
            return nearest_query(self, point_index)

    return RgbLattice
