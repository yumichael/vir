"""Use the portable pixel AABB for metrics unsupported by the square-grid specialization."""

from pathlib import Path

import selection_tail_followup as base

ORIGINAL_PIXEL_FACTORY = base.previous.pixel_factory


def pixel_factory(variant, metric, instrument=False):
    if float(metric) not in (1, 2, float('inf')):
        variant = 'aabb_tight'
    return ORIGINAL_PIXEL_FACTORY(variant, metric, instrument)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    original = base.previous.pixel_factory
    base.previous.pixel_factory = pixel_factory
    try:
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    finally:
        base.previous.pixel_factory = original


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_selection_tail_carryover.py']
    return base.hashes() | {
        str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.configure()
    base.previous.compiled_grow = compiled_grow
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
