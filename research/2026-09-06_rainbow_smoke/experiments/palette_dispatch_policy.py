"""A training-derived selection proposal, frozen before the held-out timing comparisons.

The proposal reads public parameters and prepared-coordinate features. It recognizes only literal shuffle in the
order description. Thresholds predict cost; they are not proofs that an arbitrary input will complete quickly.
"""

from math import prod


def select_index(case, features):
    """Return the proposed backend and the rule that selected it, without inspecting recipe names."""
    algorithm, space = case['a'], case['q']
    metric = float(case['cd'])
    size = prod(case['shape'])
    full_size = size >= 4096**2
    side = 256 if full_size and space == 1 else 128
    adaptive = f'adaptive{side}_32'
    mass = features['grid32_max_mass']
    local = features['dominant_cell_covariance_eigenvalues']
    local_ratio = local[0] / local[-1] if local and local[-1] > 0 else 0
    eig = features['covariance_eigenvalues']
    line = eig[-1] > 0 and eig[1] / eig[-1] < 0.01
    monotone = max(map(abs, features['coordinate_position_correlations'])) >= 0.9
    midpoint = features['adjacent_midpoint_variance_ratio']
    duplicates = features['exact_duplicate_fraction'] > 0.01
    extreme = features['coordinate_range'] < 1e-12 or features['coordinate_range'] > 1e150
    if duplicates or extreme:
        if algorithm != 1:
            return 'spread_tie', 'computed-coordinate duplicates or extreme absolute range'
        return (adaptive if metric == 2 and not extreme else 'hierarchy'), 'duplicates or extreme absolute range'
    if metric != 2:
        if algorithm != 1:
            return 'spread', 'general metric with fixed palette membership'
        return ('hierarchy' if line or monotone else 'tight'), 'general metric with moving representatives'
    literal_shuffle = case.get('order') == {'kind': 'legacy', 'o': '~'}
    regular = case['c'] == 'allrgb' and case['cj'] == 1e-9
    if regular:
        if algorithm == 2:
            return ('lattice' if space == 0 else 'grid512' if size >= 2**21 else 'grid256'), 'regular allrgb'
        if algorithm == 1:
            if literal_shuffle and (space == 0 or case['nra'] == 'a'):
                return ('grid64' if space == 0 else 'grid128'), 'regular allrgb literal shuffle'
            return adaptive, 'regular allrgb moving representatives'
        grid_side = (64 if space == 0 else 128) * (2 if full_size and not literal_shuffle else 1)
        return f'grid{grid_side}', 'regular allrgb'
    if algorithm == 2:
        return 'spread', 'general fixed palette'
    if algorithm == 1:
        if mass > 0.05 and local_ratio > 0.01:
            return 'tight', 'concentrated locally three-dimensional palette'
        return adaptive, 'general moving representatives'
    if mass > 0.05 and local_ratio > 0.01:
        if monotone or midpoint < 0.3:
            return 'spread', 'concentrated palette with monotone or alternating order'
        return (adaptive if midpoint > 0.85 else 'tight'), 'concentrated locally three-dimensional palette'
    if line or (local is not None and local_ratio < 0.01 and (mass > 0.02 or midpoint > 0.58)):
        return adaptive, 'thin local geometry with concentration or coherent order'
    grid_side = (64 if space == 0 else 128) * (2 if full_size else 1)
    return f'grid{grid_side}', 'broad or dispersed palette'
