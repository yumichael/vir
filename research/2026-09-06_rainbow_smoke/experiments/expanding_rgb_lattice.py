"""Keep the frozen RGB lattice's local query and bound its fallback by expanding cell cubes.

For query-then-activate workloads, failed balls imply separated insertion sites. This makes a packing argument
available for aggregate work. The class itself also supports arbitrary query sequences, where that argument need
not apply. The declared jitter bound and exact distance/label ordering are unchanged.
"""

import importlib
import inspect
from functools import cache

import numpy as np
from color_order_inputs import previous
from numba import njit

original = importlib.import_module('implementations.nearest_neighbor.rgb_lattice')
STAT_NAMES = (
    'queries',
    'local_offsets',
    'local_points',
    'fallback_queries',
    'fallback_cells',
    'fallback_points',
    'expansions',
    'maximum_radius',
    'linear_fallbacks',
)


@cache
def fallback_query(metric, scan_divisor=8, instrument=False):
    if scan_divisor < 1:
        raise ValueError('The scan divisor must be positive.')

    @njit(inline='always')
    def measure(points, row, reference):
        value = 0.0
        for d in range(3):
            delta = abs(points[row, d] - reference[d])
            if metric == 2.0:
                value += delta * delta
            elif metric == 1.0:
                value += delta
            else:
                value = max(value, delta)
        return value

    @njit(inline='always')
    def better(lattice, row, best, value, distance):
        return (
            best == -1
            or value < distance
            or (
                value == distance
                and (
                    lattice.labels[row] < lattice.labels[best]
                    or (lattice.labels[row] == lattice.labels[best] and row < best)
                )
            )
        )

    @njit
    def fallback(lattice, point_index):
        side = lattice.palette_side
        cell = lattice.cell_ids[point_index]
        r, g, b = cell // (side * side), (cell // side) % side, cell % side
        reference = lattice.points[point_index]
        radius = min(32, side - 1)
        previous_radius = -1
        best = -1
        distance = np.inf
        best_shell = side * side * 3
        probes = comparisons = expansions = scans = 0
        while True:
            x0, x1 = max(0, r - radius), min(side - 1, r + radius)
            y0, y1 = max(0, g - radius), min(side - 1, g + radius)
            z0, z1 = max(0, b - radius), min(side - 1, b + radius)
            volume = (x1 - x0 + 1) * (y1 - y0 + 1) * (z1 - z0 + 1)
            if lattice.num_active <= volume // scan_divisor:
                # Charge the full scan to the next cube's size. Sparse startup keeps the cheap old path.
                for i in range(lattice.num_active):
                    row = lattice.active_rows[i]
                    value = measure(lattice.points, row, reference)
                    if better(lattice, row, best, value, distance):
                        best, distance = row, value
                comparisons += lattice.num_active
                scans += 1
                break
            expansions += 1
            for x in range(x0, x1 + 1):
                dx = abs(x - r)
                for y in range(y0, y1 + 1):
                    dy = abs(y - g)
                    base = (x * side + y) * side
                    for z in range(z0, z1 + 1):
                        dz = abs(z - b)
                        probes += 1
                        if max(dx, dy, dz) <= previous_radius:
                            continue
                        row = lattice.assigned[base + z]
                        if row < 0:
                            continue
                        comparisons += 1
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
        if instrument:
            lattice.stats[3] += 1
            lattice.stats[4] += probes
            lattice.stats[5] += comparisons
            lattice.stats[6] += expansions
            lattice.stats[7] = max(lattice.stats[7], radius)
            lattice.stats[8] += scans
        return lattice.labels[best], lattice.points[best]

    return fallback


@cache
def query_factory(metric, scan_divisor=8, instrument=False, expand=True):
    source = inspect.getsource(original._make_nearest_query)
    begin = source.index('        if best == -1:\n            # The bounded local search')
    end = source.index('        return lattice.labels[best], lattice.points[best]', begin)
    if expand:
        source = (
            source[:begin]
            + '        if best == -1:\n            return fallback(lattice, point_index)\n'
            + source[end:]
        )
    elif instrument:
        source = previous.replace(
            source,
            '            for i in range(lattice.num_active):',
            '            lattice.stats[3] += 1\n            lattice.stats[5] += lattice.num_active\n            lattice.stats[8] += 1\n            for i in range(lattice.num_active):',
        )
    if instrument:
        source = previous.replace(
            source,
            '        reference = lattice.points[point_index]',
            '        lattice.stats[0] += 1\n        reference = lattice.points[point_index]',
        )
        source = previous.replace(
            source,
            '        for k in range(len(offsets)):',
            '        for k in range(len(offsets)):\n            lattice.stats[1] += 1',
        )
        source = previous.replace(
            source,
            '            best_shell = shells[k]\n            distance = measure(lattice.points, row, reference)',
            '            best_shell = shells[k]\n            lattice.stats[2] += 1\n            distance = measure(lattice.points, row, reference)',
        )
    namespace = dict(vars(original), fallback=fallback_query(metric, scan_divisor, instrument))
    factory = previous.compile_source(
        source, namespace, f'expanding_lattice_query_{metric}_{scan_divisor}_{instrument}_{expand}'
    )['_make_nearest_query']
    return factory(metric)


@cache
def lattice_class(
    count_type=np.int32,
    coordinate_type=np.float64,
    label_type=np.int32,
    *,
    distance_metric=2,
    scan_divisor=8,
    instrument=False,
    expand=True,
):
    source = inspect.getsource(original.get_rgb_lattice_jitclass)
    source = previous.replace(
        source,
        "        ('num_active', count_numba),",
        "        ('stats', nb.int64[:]),\n        ('num_active', count_numba),",
    )
    source = previous.replace(
        source,
        '            self.num_active = 0',
        f'            self.stats = np.zeros({len(STAT_NAMES)}, dtype=np.int64)\n            self.num_active = 0',
    )
    namespace = dict(
        vars(original), _make_nearest_query=lambda metric: query_factory(metric, scan_divisor, instrument, expand)
    )
    factory = previous.compile_source(
        source, namespace, f'expanding_lattice_{distance_metric}_{scan_divisor}_{instrument}_{expand}'
    )['get_rgb_lattice_jitclass']
    return factory(count_type, coordinate_type, label_type, distance_metric=distance_metric)
