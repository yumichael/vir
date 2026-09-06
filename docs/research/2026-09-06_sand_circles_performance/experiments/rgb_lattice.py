"""Experimental exact RGB-lattice queries for allrgb with bounded float64 jitter.

Order offsets by the requested metric and evaluate every occupied voxel on the
first occupied shell using the original colors and pixel-label tie break. If
the radius-16 metric ball is empty, scan the placed prefix exactly. Callers must
supply allrgb/q=0 colors with component jitter in [0, cj). This file does not
change the production implementation.
"""

import numpy as np
from benchmark import GROW_PATH, module_from_source, tree_factory, verify_source
from numba import njit


def validate_jitter(cd, cj):
    """Conservative shell-order and cell-recovery guards for up to 8-bit allrgb."""
    if not np.isfinite(cj) or cj < 0:
        raise ValueError('Jitter must be finite and nonnegative.')
    spacing = 1.0 / 255.0
    if cd == 1.0:
        bound, gap = 6.0 * cj, spacing
    elif cd == 2.0:
        bound, gap = 12.0 * cj + 6.0 * cj * cj, spacing * spacing
    elif cd == np.inf:
        bound, gap = 2.0 * cj, spacing
    else:
        raise ValueError('The lattice prototype supports only cd=1, 2, or inf.')
    # Leave an absolute margin for float64 arithmetic on normalized RGB values.
    if bound >= gap - 1e-12:
        raise ValueError('Jitter exceeds the conservative first-shell bound for this metric.')


def offsets(radius=16, cd=2.0):
    xyz = np.indices((2 * radius + 1,) * 3).reshape(3, -1).T - radius
    if cd == 1.0:
        shell = np.sum(np.abs(xyz), axis=1)
    elif cd == 2.0:
        shell = np.sum(xyz * xyz, axis=1)
    elif cd == np.inf:
        shell = np.max(np.abs(xyz), axis=1)
    else:
        raise ValueError('Unsupported lattice metric.')
    keep = shell <= (radius * radius if cd == 2.0 else radius)
    xyz, shell = xyz[keep], shell[keep]
    permutation = np.argsort(shell, kind='stable')
    return xyz[permutation].astype(np.int16), shell[permutation].astype(np.int32)


def make_nearest_lattice(cd):
    @njit(inline='always')
    def measure(colors, rank, query):
        distance = 0.0
        for d in range(3):
            diff = colors[rank, d] - query[d]
            if cd == 1.0:
                distance += abs(diff)
            elif cd == 2.0:
                distance += diff * diff
            else:
                distance = max(distance, abs(diff))
        return distance

    @njit
    def nearest_lattice(colors, i, assigned, labels, delta, delta_shell, palette_side, scale, counters):
        query = colors[i]
        r = int(np.rint(query[0] * scale))
        g = int(np.rint(query[1] * scale))
        b = int(np.rint(query[2] * scale))
        min_dist = np.inf
        best_rank = -1
        best_shell = 2147483647
        probes = 0
        for k in range(len(delta)):
            if delta_shell[k] > best_shell:
                break
            probes += 1
            x, y, z = r + delta[k, 0], g + delta[k, 1], b + delta[k, 2]
            if 0 <= x < palette_side and 0 <= y < palette_side and 0 <= z < palette_side:
                rank = assigned[(x * palette_side + y) * palette_side + z]
                if rank >= 0:
                    best_shell = delta_shell[k]
                    distance = measure(colors, rank, query)
                    if distance < min_dist or (distance == min_dist and labels[rank] < labels[best_rank]):
                        min_dist = distance
                        best_rank = rank
        counters[0] += probes
        if best_rank == -1:
            counters[1] += 1
            counters[2] += i
            for rank in range(i):
                distance = measure(colors, rank, query)
                if distance < min_dist or (distance == min_dist and labels[rank] < labels[best_rank]):
                    min_dist = distance
                    best_rank = rank
        return labels[best_rank]

    return nearest_lattice


def make_lattice_grow(map_reset=False, instrument=False, cd=2.0, cj=1e-9, pop_prune=False):
    verify_source()
    validate_jitter(cd, cj)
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
        '                    closest_color_node = nearest_lattice(colors, color_index, assigned, labels, DELTA, DELTA_SHELL, palette_side, scale, counters)',
    )
    part = part.replace('                return paint', '                return paint, counters, frontier')
    source = source[:begin] + part
    module = module_from_source(f'grow_lattice_m{int(map_reset)}_i{int(instrument)}', source)
    module.get_nearest_neighbor_index_jitclass = tree_factory(
        map_reset=map_reset, instrument=instrument, pop_prune=pop_prune
    )
    module.nearest_lattice = make_nearest_lattice(float(cd))
    module.DELTA, module.DELTA_SHELL = offsets(cd=cd)
    return module.rainbow_smoke_internal_factory(
        int_type=np.int64,
        float_type=np.float64,
        algorithm_name='grow_by_closest_pixel_to_best_from_ordered_colors',
        color_distance_metric=float(cd),
        pixel_distance_metric=2.0,
    )
