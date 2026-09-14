"""Coordinate-based dispatch refinement; freeze before the independent complete-growth comparisons.

These thresholds predict cost. Exact bucket counts resolve sampling errors in one part of algorithm 2's work;
they do not bound empty-cell traversal, tree queries, or the evolving classic boundary.
"""

from math import prod

from palette_dispatch_policy import select_index as previous_selection

GRID_WORK_LIMIT = 256


def regular_allrgb(case):
    return case['c'] == 'allrgb' and case['cj'] == 1e-9


def grid_side(case):
    return 256 if case['q'] == 0 and prod(case['shape']) < 4096**2 else 512


def estimated_grid_work(case, features):
    sample = features['sample_size']
    mass = features['support']['grids'][str(grid_side(case))]['pair_mass']
    probability = max(0, (sample * mass - 1) / (sample - 1))
    return (prod(case['shape']) - 1) * probability / 2


def needs_exact_population(case, features):
    """Count complete populations only when an ordinary algorithm-2 grid could otherwise be selected."""
    return (
        case['a'] == 2
        and float(case['cd']) == 2
        and not regular_allrgb(case)
        and 1e-9 <= features['coordinate_range'] <= 1e150
        and estimated_grid_work(case, features) <= GRID_WORK_LIMIT
    )


def select_index(case, features):
    algorithm, space = case['a'], case['q']
    size = prod(case['shape'])
    full_size = size >= 4096**2
    adaptive = f'adaptive{256 if full_size and space else 128}_32'
    extent = features['coordinate_range']
    duplicate_fraction = features['exact_duplicate_fraction']
    adjacent_repeats = features['jump_quantiles'][1] == 0
    mass = features['grid32_max_mass']
    eig = features['covariance_eigenvalues']
    ratio = eig[0] / eig[-1] if eig[-1] > 0 else 0
    correlation = max(map(abs, features['coordinate_position_correlations']))
    midpoint = features['adjacent_midpoint_variance_ratio']
    if float(case['cd']) != 2:
        return previous_selection(case, features)
    if extent < 1e-150 or extent > 1e150:
        return ('hierarchy' if algorithm == 1 else 'spread_tie'), 'computed-distance degeneracy'
    if extent < 1e-9:
        if algorithm == 2:
            return 'spread_tie', 'absolute range is small relative to bucket padding'
        if duplicate_fraction > 0.01 or adjacent_repeats:
            return ('hierarchy' if algorithm == 1 else 'spread_tie'), 'narrow range with exact repeats'
        return 'tight', 'narrow range with distinct coordinates'
    if algorithm == 1:
        if (
            case['nra'] == 'a'
            and duplicate_fraction <= 0.01
            and mass < 0.02
            and ratio > 0.01
            and correlation < 0.1
            and 0.45 < midpoint < 0.9
        ):
            return ('grid64' if space == 0 else 'grid128'), 'broad means with weak global order correlation'
        return previous_selection(case, features)
    if regular_allrgb(case):
        return previous_selection(case, features)
    if algorithm == 0:
        if adjacent_repeats and duplicate_fraction < 0.01:
            return adaptive, 'adjacent exact repeats absent from the stratified support sample'
        if duplicate_fraction > 0.01:
            support = features['support']['unique_covariance_eigenvalues']
            support_ratio = support[0] / support[-1] if support[-1] > 0 else 0
            if duplicate_fraction <= 0.2 and mass <= 0.2 and support_ratio > 0.01:
                side = (64 if space == 0 else 128) * (2 if full_size else 1)
                return f'grid{side}', 'broad boundary palette with modest duplicate mass'
            return adaptive, 'substantial repeats in an eroding boundary'
        local = features['dominant_cell_covariance_eigenvalues']
        local_ratio = local[0] / local[-1] if local and local[-1] > 0 else 0
        if mass > 0.05 and local_ratio > 0.01 and correlation < 0.9 and midpoint >= 0.3:
            return ('tight' if mass > 0.95 else adaptive), 'locally three-dimensional concentration'
        return previous_selection(case, features)
    work = (
        features['grid_population']['comparisons_per_color']
        if 'grid_population' in features
        else estimated_grid_work(case, features)
    )
    if work <= GRID_WORK_LIMIT:
        return f'grid{grid_side(case)}', 'manageable own-bucket work at this image size'
    if duplicate_fraction > 0 or adjacent_repeats:
        return (
            'spread_tie' if duplicate_fraction >= 0.8 or (adjacent_repeats and duplicate_fraction < 0.01) else adaptive
        ), 'expensive buckets with computed-coordinate repeats'
    return 'spread', 'expensive buckets with distinct coordinates'
