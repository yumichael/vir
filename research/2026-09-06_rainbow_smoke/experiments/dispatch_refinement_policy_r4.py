"""Fourth proposal: guarded moving representatives and separate treatment of weak exact repeats.

Freeze before preparing the new validation inputs. Retain R3's measured decisions outside these refinements.
All thresholds remain empirical cost predictors.
"""

from math import prod

from dispatch_refinement_policy import regular_allrgb
from dispatch_refinement_policy_r3 import select_index as third_revision


def select_index(case, features):
    selected, reason = third_revision(case, features)
    if float(case['cd']) != 2 or not 1e-9 <= features['coordinate_range'] <= 1e150:
        return selected, reason
    regular = regular_allrgb(case)
    if case['a'] == 1 and regular:
        side = 64 if case['q'] == 0 else 128
        fallback = 256 if case['q'] and prod(case['shape']) >= 4096**2 else 128
        return f'guard{side}_to{fallback}_p512_f16', 'regular allrgb moving representatives with guarded box queries'
    if case['a'] != 2:
        return selected, reason
    duplicates = features['exact_duplicate_fraction']
    if selected.startswith('guard'):
        if not regular and 0.001 < duplicates <= 0.01:
            eigenvalues = features['support']['unique_covariance_eigenvalues']
            if eigenvalues[-1] > 0 and eigenvalues[0] / eigenvalues[-1] > 0.01:
                return 'grid512_unique_box', 'weak exact repeats on broad support already admitted to an ordinary grid'
        return selected.replace('_f16', '_f64'), reason + '; larger full-scan allowance'
    if selected.startswith('adaptive') and 0 < duplicates <= 0.01:
        return 'spread', 'sparse exact repeats in costly buckets do not justify adaptive promotion'
    return selected, reason
