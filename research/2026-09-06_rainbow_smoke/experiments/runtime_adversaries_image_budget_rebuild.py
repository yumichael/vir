"""Pair the declared image-wide grid allowance with the previously tested rebuilt KD fallback for a=0."""

import inspect
from functools import cache
from pathlib import Path

import runtime_adversaries_image_budget as image
import runtime_adversaries_tree_fallback as trees

study = image.study


@cache
def rebuilt_grid_class(*args, **kwargs):
    previous = study.previous.common.previous
    source = previous.replace(
        inspect.getsource(trees.tree_grid_class),
        'counted_query=base.bounded_query',
        'counted_query=image_budget_query',
    )
    factory = previous.compile_source(
        source,
        dict(vars(trees), image_budget_query=image.image_budget_query),
        'image_budget_rebuilt_fallback',
    )['tree_grid_class']
    return factory(*args, **kwargs, kind='rebuild')


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'image_budget_rebuild':
        return image.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if algorithm != 0:
        raise ValueError('The rebuilt-fallback combination is declared for algorithm 0 only.')
    case = image.base.base.base.CURRENT['case']
    original_factory = image.image_budget_grid_class
    original_selected = image.base.base.CURRENT['selected']
    if case.get('force_migration_pilot', False):
        image.base.base.CURRENT['selected'] = 'guard8_to8_p0_f16'
    selected = image.base.base.CURRENT['selected']
    image.image_budget_grid_class = rebuilt_grid_class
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
            resolved_variant=('image_offset_rebuilt_' if image.base.GUARD.fullmatch(selected) else '') + selected,
        )
    )
    return grow


def hashes():
    path = Path(__file__)
    return (
        image.hashes()
        | trees.hashes()
        | {str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())}
    )


if __name__ == '__main__':
    image.base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
