"""Test an algorithm-0-only KD substitution for selected general-palette adaptive routes.

Retain the final allrgb path and every other algorithm's selection. For arbitrary Euclidean algorithm-0 palettes,
replace adaptive fallback or a direct adaptive choice with the existing protected, periodically rebuilt KD tree.
Its randomized equal-axis insertions do not protect against ordered distinct-coordinate insertion chains.
"""

import re
from pathlib import Path

import selection_tail_followup as base

ADAPTIVE = re.compile(r'adaptive\d+_\d+')


def proposed_variant(case, prior):
    if case['a'] != 0 or float(case['cd']) != 2 or base.allrgb.select_index(case)[0] != 'incumbent':
        return 'selected'
    if base.randomized.image.base.GUARD.fullmatch(prior):
        return 'image_budget_random_equal'
    if ADAPTIVE.fullmatch(prior):
        return 'random_equal_direct'
    return 'selected'


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant == 'proposed':
        case = base.context.CURRENT['case']
        prior = base.spread.base.base.CURRENT['selected']
        variant = proposed_variant(case, prior)
        base.common.previous.emit(
            dict(event='resolved_selection', case_id=case['id'], variant='proposed', resolved_variant=variant)
        )
    return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_selection_tail_a0_rebuild.py']
    return base.hashes() | {
        str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.configure()
    base.previous.compiled_grow = compiled_grow
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
