"""Experimental exact RGB-lattice query for allrgb with tiny float64 jitter.

The existing allrgb palette uses equal channel spacing. With jitter 1e-9,
different integer squared-distance shells cannot change order. Evaluate every
occupied voxel on the first occupied shell using the original float64 colors
and pixel-label tie break. If the radius-16 sphere is empty, scan the placed
prefix exactly. This file does not change the repository implementation.
"""

import numpy as np
from benchmark import GROW_PATH, module_from_source, tree_factory, verify_source
from numba import njit


def offsets(radius=16):
    xyz = np.indices((2 * radius + 1,) * 3).reshape(3, -1).T - radius
    d2 = np.sum(xyz * xyz, axis=1)
    keep = d2 <= radius * radius
    xyz, d2 = xyz[keep], d2[keep]
    permutation = np.argsort(d2, kind='stable')
    return xyz[permutation].astype(np.int16), d2[permutation].astype(np.int32)


@njit
def nearest_lattice(colors, i, assigned, labels, delta, delta_d2, palette_side, scale, counters):
    query = colors[i]
    r = int(np.rint(query[0] * scale))
    g = int(np.rint(query[1] * scale))
    b = int(np.rint(query[2] * scale))
    min_dist = np.inf
    best_rank = -1
    best_shell = 2147483647
    probes = 0
    for k in range(len(delta)):
        if delta_d2[k] > best_shell:
            break
        probes += 1
        x, y, z = r + delta[k, 0], g + delta[k, 1], b + delta[k, 2]
        if 0 <= x < palette_side and 0 <= y < palette_side and 0 <= z < palette_side:
            rank = assigned[(x * palette_side + y) * palette_side + z]
            if rank >= 0:
                best_shell = delta_d2[k]
                distance = 0.0
                for d in range(3):
                    diff = colors[rank, d] - query[d]
                    distance += diff * diff
                if distance < min_dist or (distance == min_dist and labels[rank] < labels[best_rank]):
                    min_dist = distance
                    best_rank = rank
    counters[0] += probes
    if best_rank == -1:
        counters[1] += 1
        counters[2] += i
        for rank in range(i):
            distance = 0.0
            for d in range(3):
                diff = colors[rank, d] - query[d]
                distance += diff * diff
            if distance < min_dist or (distance == min_dist and labels[rank] < labels[best_rank]):
                min_dist = distance
                best_rank = rank
    return labels[best_rank]


def make_lattice_grow(map_reset=False, instrument=False):
    verify_source()
    source = GROW_PATH.read_text()
    begin = source.index("        case 'grow_by_closest_pixel_to_best_from_ordered_colors':")
    part = source[begin:]
    part = part.replace(
        '                placed = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))',
        '''                assigned = np.full(len(graph), -1, dtype=np.int32)
                labels = np.empty(len(graph), dtype=np.int32)
                counters = np.zeros(3, dtype=np.int64)
                palette_side = int(round(len(colors) ** (1.0 / 3.0)))
                scale = 255.0 / (256 // palette_side)''',
    )
    part = part.replace(
        '                    placed[node] = colors[paint[node]]',
        '''                    labels[color_index-1] = node
                    r = int(np.rint(colors[color_index-1, 0] * scale))
                    g = int(np.rint(colors[color_index-1, 1] * scale))
                    b = int(np.rint(colors[color_index-1, 2] * scale))
                    assigned[(r * palette_side + g) * palette_side + b] = color_index-1''',
    )
    part = part.replace(
        '                    closest_color_node, _ = nearest_color(placed, color)',
        '                    closest_color_node = nearest_lattice(colors, color_index, assigned, labels, DELTA, DELTA_D2, palette_side, scale, counters)',
    )
    part = part.replace('                return paint', '                return paint, counters, frontier')
    source = source[:begin] + part
    module = module_from_source(f'grow_lattice_m{int(map_reset)}_i{int(instrument)}', source)
    module.get_nearest_neighbor_index_jitclass = tree_factory(map_reset=map_reset, instrument=instrument)
    module.nearest_lattice = nearest_lattice
    module.DELTA, module.DELTA_D2 = offsets()
    return module.rainbow_smoke_internal_factory(
        int_type=np.int64,
        float_type=np.float64,
        algorithm_name='grow_by_closest_pixel_to_best_from_ordered_colors',
        color_distance_metric=2.0,
        pixel_distance_metric=2.0,
    )
