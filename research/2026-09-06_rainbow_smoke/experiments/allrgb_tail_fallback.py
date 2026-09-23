"""Compare classic backup trees after an identical monitored-grid prefix.

Reuse the prior tree-migration adapter, replacing its offset query with this round's incumbent image budget.
This separates migration-target performance from the already measured trees initialized at the start of growth.
"""

import inspect
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import allrgb_strategy as base
import runtime_adversaries_tree_fallback as trees

study = base.study


@cache
def grid_class(side, fallback, kind, budget=512):
    namespace = dict(vars(trees))
    namespace.update(
        base=SimpleNamespace(bounded_query=base.previous.image_budget_query),
        ORIGINAL_GRID_CLASS=base.previous.image_budget_grid_class,
    )
    factory = study.previous.common.previous.compile_source(
        inspect.getsource(trees.tree_grid_class), namespace, f'allrgb_tail_factory_{kind}'
    )['tree_grid_class']
    return factory(side, fallback, budget, kind=kind)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('tail_'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    kind = variant.removeprefix('tail_')
    if kind not in trees.KINDS or algorithm != 1 or dict(parameters)['color_distance_metric'] != 2:
        raise ValueError('This comparison uses algorithm 1, Euclidean distance, and the existing backup trees.')
    case = base.previous.base.base.base.CURRENT['case']
    side = case.get('tail_grid_side', 128 if case['q'] else 64)
    fallback = case.get('tail_fallback_side', 256 if case['q'] else 128)
    cls = grid_class(side, fallback, kind, case.get('tail_point_budget', 512))
    common = study.previous.common
    original = common.get_grid_class
    common.get_grid_class = lambda *args, **kwargs: cls
    try:
        return base.previous.base.base.base.guards.boxes.ORIGINAL_GROW.__wrapped__(
            algorithm, parameters, f'grid{side}', settings_json, False
        )
    finally:
        common.get_grid_class = original


def hashes():
    root = study.previous.ROOT
    return base.hashes() | {
        str(path.relative_to(root)): study.previous.common.digest(path.read_bytes())
        for path in (Path(__file__), Path(trees.__file__))
    }


if __name__ == '__main__':
    base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
