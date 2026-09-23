"""Prospective allrgb policy using query-position templates and an image-wide offset allowance.

The rule uses palette, colorspace, jitter, metric, and algorithm parameters. It does not inspect order recipes or
fit coordinate features. Boxed queries throughout classic growth avoid another specialization for literal shuffle.
"""

from pathlib import Path

import allrgb_template_budget as base
import runtime_adversaries as context

study = base.study


def select_index(case):
    """Select the new path only within the allrgb parameter range studied here."""
    if case['c'] != 'allrgb' or case['q'] not in (0, 1) or not 0 <= case['cj'] <= 1e-9:
        return 'incumbent', 'outside this allrgb proposal'
    metric = float(case['cd'])
    if case['a'] in (0, 1) and metric == 2:
        side = 128 if case['q'] else 64
        return f'template4_grid{side}_box_o128', 'coarse boxed query templates with a cumulative offset allowance'
    if case['a'] == 2 and case['q'] == 0 and metric in (1, 2, float('inf')):
        return 'lattice_expand8', 'RGB allrgb lattice, including zero jitter and non-Euclidean supported metrics'
    return 'incumbent', 'retain the previous selection outside the changed cases'


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant == 'proposed':
        case = context.CURRENT['case']
        selected, reason = select_index(case)
        study.previous.common.previous.emit(
            dict(
                event='resolved_selection',
                case_id=case['id'],
                variant=variant,
                resolved_variant=selected,
                reason=reason,
            )
        )
        variant = selected
    return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)


def hashes():
    return base.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (
            Path(__file__),
            Path(__file__).with_name('run_allrgb_validation.py'),
            Path(__file__).parents[1] / 'checks/test_allrgb_selection.py',
        )
    }


if __name__ == '__main__':
    base.base.base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
