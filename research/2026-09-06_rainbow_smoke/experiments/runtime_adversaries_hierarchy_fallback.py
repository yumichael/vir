"""Test the existing balanced live hierarchy behind the image-budget grid for algorithm 0.

The hierarchy already maintains live subtree minimum labels and height rotations. This adapter changes only the
fallback constructor; palette selection and every query-work budget retain their frozen values.
"""

import inspect
from functools import cache
from pathlib import Path

import grid_migration
import runtime_adversaries_image_budget_rebuild as previous
from adaptive_color_indexes import hierarchy_class

image = previous.image
study = previous.study


@cache
def hierarchy_grid_class(*args, **kwargs):
    factory = study.previous.common.previous.compile_source(
        inspect.getsource(grid_migration.migrating_grid_class),
        dict(
            vars(grid_migration),
            counted_query=image.image_budget_query,
            adaptive_octree_class=lambda side, threshold: hierarchy_class(2.0),
        ),
        'image_offset_hierarchy_factory',
    )['migrating_grid_class']
    return factory(*args, **kwargs)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'image_budget_hierarchy':
        return previous.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if algorithm != 0:
        raise ValueError('This fallback comparison is declared for algorithm 0 only.')
    case = image.base.base.base.CURRENT['case']
    original_factory = image.image_budget_grid_class
    original_selected = image.base.base.CURRENT['selected']
    if case.get('force_migration_pilot', False):
        image.base.base.CURRENT['selected'] = 'guard8_to8_p0_f16'
    selected = image.base.base.CURRENT['selected']
    image.image_budget_grid_class = hierarchy_grid_class
    try:
        grow = image.compiled_grow(algorithm, parameters, 'image_budget', settings_json, instrument)
    finally:
        image.image_budget_grid_class = original_factory
        image.base.base.CURRENT['selected'] = original_selected
    study.previous.common.previous.emit(
        dict(
            event='resolved_selection',
            case_id=case['id'],
            variant=variant,
            resolved_variant=('image_offset_hierarchy_' if image.base.GUARD.fullmatch(selected) else '') + selected,
        )
    )
    return grow


def hashes():
    path = Path(__file__)
    return previous.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
    }


if __name__ == '__main__':
    image.base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
