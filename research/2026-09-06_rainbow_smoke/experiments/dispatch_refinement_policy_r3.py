"""Third proposal: admit exact compaction and guard ordinary grids against excessive query work.

Freeze this file before observing the prospective inputs. The coordinate features predict performance; they
neither prove that a sample describes the entire palette nor bound the adaptive fallback's total runtime.
"""

from math import prod

from dispatch_refinement_policy import regular_allrgb
from dispatch_refinement_policy import select_index as first_revision
from dispatch_refinement_policy_r2 import select_index as second_revision


def compacting_side(features):
    """Choose a compacting grid only on broad support with evidence of exact repeated coordinates."""
    support = features['support']
    eigenvalues = support['unique_covariance_eigenvalues']
    if eigenvalues[-1] <= 0 or eigenvalues[0] / eigenvalues[-1] <= 0.01:
        return None
    details = features['compaction_support']
    regular_axes = all(
        2 <= axis['distinct_levels'] <= 128 and axis['relative_gap_deviation'] <= 1e-8 for axis in details['axes']
    )
    if regular_axes:
        return 256
    duplicates = features['exact_duplicate_fraction']
    largest_mass = support['largest_exact_mass']
    if largest_mass < 0.01 and (duplicates >= 0.5 or details['adjacent_exact_fraction'] >= 0.25):
        return 256
    if duplicates > 0.01 and largest_mass <= 0.2:
        return 512
    return None


def select_index(case, features):
    selected, reason = second_revision(case, features)
    if float(case['cd']) != 2 or not 1e-9 <= features['coordinate_range'] <= 1e150:
        return selected, reason
    regular = regular_allrgb(case)
    full_size = prod(case['shape']) >= 4096**2
    if case['a'] == 2 and not regular and (side := compacting_side(features)) is not None:
        return f'grid{side}_unique_box', 'broad support with sampled exact repetitions or regular coordinate levels'
    # R2 conservatively withdrew R1's grid for coherent arbitrary Oklab palettes. The work guard permits a trial
    # of that already-admitted grid while preserving R1's concentrated/thin-geometry tree choices.
    if case['a'] == 0 and full_size and case['q'] == 1 and features['exact_duplicate_fraction'] <= 0.01:
        first, _ = first_revision(case, features)
        if selected.startswith('adaptive') and first.startswith('grid'):
            selected = first
            reason = 'guarded trial of a coherent arbitrary Oklab boundary palette'
    if selected.startswith('grid'):
        side = int(selected.removeprefix('grid'))
        fallback = 256 if full_size and case['q'] else 128
        suffix = '_plain' if regular and case['q'] == 0 else ''
        return f'guard{side}_to{fallback}_p512_f16{suffix}', reason + '; work-triggered adaptive fallback'
    return selected, reason
