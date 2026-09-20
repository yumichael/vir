"""Prospective selection rule: retain R6 and use minimum-row pruning for every selected spread tree.

The existing validation pool already measures these backends. Score this declared rule using its actual selected
candidate's complete-growth result, retaining caps and missing measurements. No new nearest-neighbor code is added.
"""

from runtime_adversaries_policy_r5 import select_index as fifth_revision


def select_index(case, features):
    selected, reason = fifth_revision(case, features)
    if selected == 'spread':
        return 'spread_tie', reason + '; minimum-row pruning does not depend on sampled duplicate detection'
    if case['a'] in (0, 1) and selected.startswith('guard'):
        return 'offsetbounded_' + selected, reason + '; fixed post-startup classic offset allowance'
    return selected, reason


def measured_variant(case, features):
    """Map the prospective choice to an already declared measurement, without choosing from its timing."""
    selected, _ = fifth_revision(case, features)
    if selected == 'spread':
        return 'spread_tie'
    return 'r6' if case['a'] in (0, 1) else 'r5'
