"""Allrgb-only comparisons of grid sizing, monitoring, and existing tree alternatives.

Reuse the frozen growth loops and indexes. Explicit image_guard variants change only the existing grid's
parameters; incumbent is the previous recommendation including the whole-image offset allowance.
"""

from pathlib import Path

import numpy as np
import runtime_adversaries_image_budget as previous

study = previous.study
ORIGINAL_ORDER = study.order_values


def order_values(indices, translations, spec, seed):
    if spec['kind'] != 'complement_blocks':
        return ORIGINAL_ORDER(indices, translations, spec, seed)
    pairs = study.previous.antipodal_pairs(indices, translations, spec, seed).reshape(-1, 2)
    block = int(spec['block'])
    if block < 1:
        raise ValueError('Complement blocks require a positive block length.')
    # Visit one end of a block of RGB-complementary pairs, then the other ends. Unequal final blocks stay whole.
    result = np.empty_like(indices)
    for begin in range(0, len(pairs), block):
        end = min(len(pairs), begin + block)
        group = pairs[begin:end]
        result[2 * begin : begin + end] = group[:, 0]
        result[begin + end : 2 * end] = group[:: -1 if spec.get('reverse_partner', False) else 1, 1]
    return result


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant == 'incumbent':
        return previous.compiled_grow(algorithm, parameters, 'image_budget', settings_json, instrument)
    if not variant.startswith('image_guard'):
        return previous.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    match = previous.base.GUARD.fullmatch(variant.removeprefix('image_'))
    if match is None or algorithm not in (0, 1) or dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('Image guards require a classic Euclidean configuration and guardN_toM_pP_fD[_plain].')
    side, fallback, budget, divisor = map(int, match.groups()[:4])

    def factory(mode, metric, **settings):
        if mode != 'grid' or metric != 2 or settings.get('merge_equal_points'):
            raise ValueError('Image guards wrap an ordinary Euclidean grid.')
        return previous.image_budget_grid_class(
            side, fallback, budget, fallback_divisor=divisor, cell_boxes=match[5] is None
        )

    original = study.previous.common.get_grid_class
    study.previous.common.get_grid_class = factory
    try:
        return previous.base.base.base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}', settings_json, False
        )
    finally:
        study.previous.common.get_grid_class = original


def hashes():
    return previous.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (
            Path(__file__),
            Path(__file__).with_name('run_allrgb_strategy.py'),
            Path(__file__).parents[1] / 'checks/test_allrgb_strategy.py',
        )
    }


def configure():
    previous.base.configure()
    study.order_values = order_values
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes


if __name__ == '__main__':
    configure()
    study.main(worker_script=Path(__file__))
