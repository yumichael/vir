"""Randomize equal-axis insertions in the minimum-label-protected KD fallback.

Either child is valid when the split coordinate is equal. Independent NumPy coin flips avoid systematically
placing such insertions on the right chain. This is expected balancing for ties, not a height guarantee.
"""

import inspect
from functools import cache
from pathlib import Path

import runtime_adversaries_protected_kd as previous

image = previous.image
study = previous.study
common = previous.common
ORIGINAL_PROTECTED_FACTORY = previous.protected_factory
ORIGINAL_PROTECTED_GRID = previous.protected_grid_class


@cache
def random_equal_factory():
    source = inspect.getsource(ORIGINAL_PROTECTED_FACTORY())
    source = common.replace(
        source,
        '                if point[axis] < self.points[curr, axis]:',
        '''                if point[axis] < self.points[curr, axis] or (
                    point[axis] == self.points[curr, axis] and np.random.random() < 0.5
                ):''',
    )
    return common.compile_source(source, vars(common.aabb), 'random_equal_protected_kd')[
        'get_kd_tree_with_labeled_points_aabb_pruning_jitclass'
    ]


@cache
def random_equal_grid_class(*args, **kwargs):
    factory = common.compile_source(
        inspect.getsource(ORIGINAL_PROTECTED_GRID),
        dict(vars(previous), protected_factory=random_equal_factory),
        'random_equal_grid_factory',
    )['protected_grid_class']
    return factory(*args, **kwargs)


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant != 'image_budget_random_equal':
        return previous.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    original = previous.protected_grid_class
    previous.protected_grid_class = random_equal_grid_class
    try:
        grow = previous.compiled_grow(algorithm, parameters, 'image_budget_protected_kd', settings_json, instrument)
    finally:
        previous.protected_grid_class = original
    case = image.base.base.base.CURRENT['case']
    selected = image.base.base.CURRENT['selected']
    if case.get('force_migration_pilot', False):
        selected = 'guard8_to8_p0_f16'
    common.emit(
        dict(
            event='resolved_selection',
            case_id=case['id'],
            variant=variant,
            resolved_variant=('image_offset_random_equal_' if image.base.GUARD.fullmatch(selected) else '') + selected,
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
