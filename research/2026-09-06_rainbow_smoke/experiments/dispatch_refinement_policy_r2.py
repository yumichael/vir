"""Second dispatch proposal, fitted to the first revision's observed full-size failures.

Keep R1 unchanged for reproduction. This proposal awaits separate new-parameter measurements; its thresholds
predict cost and do not bound every nearest-query workload. Duplicate-compacting indexes are evaluated separately.
"""

from math import prod

from dispatch_refinement_policy import estimated_grid_work, regular_allrgb
from dispatch_refinement_policy import select_index as first_revision

GRID_WORK_LIMIT = 64


def select_index(case, features):
    selected, reason = first_revision(case, features)
    if float(case['cd']) != 2 or regular_allrgb(case) or not selected.startswith('grid'):
        return selected, reason
    full_size = prod(case['shape']) >= 4096**2
    adaptive = f'adaptive{256 if full_size and case["q"] else 128}_32'
    duplicates = features['exact_duplicate_fraction']
    if case['a'] == 0 and full_size and case['q'] == 1:
        if duplicates > 0.01:
            if min(phase['duplicate_fraction'] for phase in features['phases']) >= 0.04:
                return adaptive, 'modest duplicate mass throughout the ordered boundary palette'
        elif max(map(abs, features['coordinate_position_correlations'])) >= 0.5:
            return adaptive, 'coherent full-size Oklab order on an arbitrary palette'
    if case['a'] == 2:
        work = (
            features['grid_population']['comparisons_per_color']
            if 'grid_population' in features
            else estimated_grid_work(case, features)
        )
        if work > GRID_WORK_LIMIT:
            adjacent_repeats = features['jump_quantiles'][1] == 0
            if duplicates > 0 or adjacent_repeats:
                fallback = 'spread_tie' if duplicates >= 0.8 or (adjacent_repeats and duplicates < 0.01) else adaptive
            else:
                fallback = 'spread'
            return fallback, 'own-bucket work exceeds the tighter ordinary-grid budget'
    return selected, reason
