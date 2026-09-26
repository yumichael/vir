"""Revisit unresolved tails using the accumulated recommendation and existing candidates.

The selected route combines the final allrgb rule with the previously proposed general-palette safeguards.
Recipe names never participate in selection. The direct randomized KD is an explicit comparison, not a policy.
"""

import re
from pathlib import Path

import allrgb_selected_strategy as allrgb
import runtime_adversaries as context
import runtime_adversaries_lifted_bounds as lifted
import runtime_adversaries_random_equal_kd as randomized
import runtime_adversaries_spread_migration as spread

study = allrgb.study
previous = study.previous
common = previous.common
COMPACT = re.compile(r'compactguard(\d+)_to\d+_p(\d+)_f64')


def selected_variant(case, prior):
    """Combine published recommendations without adding coordinate thresholds."""
    chosen, reason = allrgb.select_index(case)
    if chosen != 'incumbent':
        return chosen, reason
    if prior == 'spread':
        return 'spread_tie', 'Retain the existing tree selection with unconditional minimum-label protection.'
    if case['a'] == 2 and COMPACT.fullmatch(prior):
        return 'spreadguard', 'Retain selected compaction with the previously tested protected fixed-tree backup.'
    return 'incumbent', 'Retain the image-wide allowance and established coordinate-based selection.'


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    case = context.CURRENT['case']
    prior = spread.base.base.CURRENT['selected']
    if variant == 'selected':
        variant, reason = selected_variant(case, prior)
        common.previous.emit(
            dict(
                event='resolved_selection',
                case_id=case['id'],
                variant='selected',
                resolved_variant=variant,
                reason=reason,
            )
        )
    if variant == 'spreadguard':
        match = COMPACT.fullmatch(prior)
        if match:
            context.CURRENT['case'] = case | dict(spread_guard_side=int(match[1]), spread_guard_budget=int(match[2]))
        try:
            return spread.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
        finally:
            context.CURRENT['case'] = case
    if variant == 'lifted_hierarchy':
        return lifted.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if variant == 'image_budget_random_equal':
        return randomized.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if variant == 'random_equal_direct':
        if algorithm not in (0, 1) or dict(parameters)['color_distance_metric'] != 2:
            raise ValueError('The protected randomized KD comparison is for classic Euclidean growth.')
        factory = common.previous.adaptive_tree_factory
        common.previous.adaptive_tree_factory = randomized.random_equal_factory
        try:
            return context.guards.boxes.ORIGINAL_GROW.__wrapped__(
                algorithm, parameters, 'rebuild', settings_json, instrument
            )
        finally:
            common.previous.adaptive_tree_factory = factory
    return allrgb.compiled_grow(algorithm, parameters, variant, settings_json, instrument)


def storage(index):
    result = lifted.storage(index)
    if hasattr(index, 'label_rows'):
        result['arrays']['label_rows'] = index.label_rows.nbytes
        result['array_bytes'] += index.label_rows.nbytes
    return result


def hashes():
    path = Path(__file__)
    return (
        allrgb.hashes()
        | lifted.hashes()
        | randomized.hashes()
        | spread.hashes()
        | {str(path.relative_to(previous.ROOT)): common.digest(path.read_bytes())}
    )


def configure():
    allrgb.base.base.base.configure()
    previous.compiled_grow = compiled_grow
    previous.storage = storage
    study.hashes = hashes


if __name__ == '__main__':
    configure()
    study.main(worker_script=Path(__file__))
