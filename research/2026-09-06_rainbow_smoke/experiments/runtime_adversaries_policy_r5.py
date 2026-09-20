"""R5 experiment: retain R4's input selection and guard its two additive fast paths.

This revision introduces no additional sampled thresholds or recipe-dependent choices. Its full-size validation
inputs were declared before this file; measure them only after freezing this implementation and its source closure.
"""

import re
from math import prod

from dispatch_refinement_policy_r4 import select_index as fourth_revision


def refine_candidate(case, selected, reason):
    if case['a'] != 2 or float(case['cd']) != 2:
        return selected, reason
    if selected == 'lattice':
        return 'lattice_expand8', reason + '; volume-charged expanding fallback'
    grid = re.fullmatch(r'grid(\d+)_unique_box', selected)
    if grid is not None:
        fallback = 256 if case['q'] and prod(case['shape']) >= 4096**2 else 128
        return (
            f'compactguard{grid[1]}_to{fallback}_p512_f64',
            reason + '; query-work guard also charges compaction scans',
        )
    return selected, reason


def select_index(case, features):
    return refine_candidate(case, *fourth_revision(case, features))
