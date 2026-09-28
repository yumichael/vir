"""Growth compilation depends on executable choices, not diagnostic metadata."""

from dataclasses import replace

import numpy as np
import pytest

from tests.golden_support import invoke
from vir.systems.rainbow_smoke.rainbow_smoke import rainbow_smoke_internal_factory
from vir.systems.rainbow_smoke_runtime.selection import ALGORITHM_NAMES, ColorPlan, ImplementationPlan


@pytest.mark.parametrize('algorithm', range(3))
def test_equivalent_growth_choices_reuse_dispatcher(algorithm: int) -> None:
    plan = ImplementationPlan(1, ColorPlan('tight'), 'tight' if algorithm == 2 else None, 'First explanation')
    settings: dict[str, object] = dict(
        int_type=np.int64,
        float_type=np.float64,
        algorithm_name=ALGORITHM_NAMES[algorithm],
        color_distance_metric=2.0,
        frontier_choice_power=np.inf,
        neighborhood_representative_algorithm='arithmetic_mean',
        pixel_distance_metric=2.0,
        implementation_plan=plan,
    )
    grow = invoke(rainbow_smoke_internal_factory, **settings)
    equivalent = settings | dict(implementation_plan=replace(plan, reason='Different explanation'))
    assert invoke(rainbow_smoke_internal_factory, **equivalent) is grow
    # These public options affect other algorithms but do not change this kernel.
    unused = {'pixel_distance_metric': 3.0} if algorithm < 2 else {'frontier_choice_power': 0.0}
    assert invoke(rainbow_smoke_internal_factory, **(settings | unused)) is grow
    relevant = (
        {'frontier_choice_power': 0.0},
        {'neighborhood_representative_algorithm': 'coordinate_minimum'},
        {'pixel_distance_metric': 3.0},
    )[algorithm]
    assert invoke(rainbow_smoke_internal_factory, **(settings | relevant)) is not grow
