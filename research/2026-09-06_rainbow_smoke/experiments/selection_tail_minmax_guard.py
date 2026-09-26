"""Test the guarded KD substitution for general-palette minimum/maximum representatives too.

The a0 guard and ordinary allrgb selection stay unchanged. Only Euclidean a1 coordinate minima/maxima with
an existing direct adaptive choice gain the same guarded KD route. Means and other representatives
retain their selection. This public-parameter proposal is frozen separately before RGB validation.
"""

from pathlib import Path

import selection_tail_depth_guard as depth

policy = depth.base
ORIGINAL_SELECTION = policy.proposed_variant
MINMAX = ('mn', 'mx', 'coordinate_minimum', 'coordinate_maximum')


def proposed_variant(case, prior):
    if (
        case['a'] == 1
        and case.get('nra', 'a') in MINMAX
        and float(case['cd']) == 2
        and policy.base.allrgb.select_index(case)[0] == 'incumbent'
    ):
        if policy.ADAPTIVE.fullmatch(prior):
            return 'random_equal_direct'
    return ORIGINAL_SELECTION(case, prior)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'minmax_guard':
        return depth.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    original = policy.proposed_variant
    policy.proposed_variant = proposed_variant
    try:
        return depth.compiled_grow(algorithm, parameters, 'depth_guard', settings_json, instrument)
    finally:
        policy.proposed_variant = original


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_selection_tail_minmax_guard.py']
    return depth.hashes() | {
        str(path.relative_to(policy.base.previous.ROOT)): policy.base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    policy.base.configure()
    policy.base.previous.compiled_grow = compiled_grow
    policy.base.previous.storage = depth.storage
    policy.base.study.hashes = hashes
    policy.base.study.main(worker_script=Path(__file__))
