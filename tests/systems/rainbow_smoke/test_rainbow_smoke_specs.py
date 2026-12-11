from typing import Protocol, cast

import numpy as np
import pytest

from vir.systems.rainbow_smoke import rainbow_smoke_specs


def test_notebook_parameters_convert_to_canonical_values_and_preferred_aliases():
    # The first rainbow_smoke call in studio/yumichael/play_rainbow_smoke.py.
    parameters = dict(
        canvas_shape=(512, 512),
        algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
        color_permuter='_c~',
        colorspace='rgb',
        color_distance_metric=2,
        connectivity='knight',
        growth_priority='earliest',
        neighborhood_representative_algorithm='mn',
        starts=[(256, 256)],
        color_jitter=1e-9,
        seed=0,
    )
    canonical = parameters | dict(
        color_distance_metric=2.0,
        neighborhood_representative_algorithm='coordinate_minimum',
    )
    aliased = dict(z=(512, 512), a=1, o='_c~', q=0, cd=2, g='k', go=0, nra='mn', ss=[(256, 256)], cj=1e-9, x=0)

    result = rainbow_smoke_specs.convert_to_canonical(**parameters)

    assert result == canonical
    assert type(result['color_distance_metric']) is float
    assert rainbow_smoke_specs.convert_to_alias(**parameters) == aliased
    assert rainbow_smoke_specs.convert_to_canonical(**aliased) == canonical
    assert rainbow_smoke_specs.convert_to_alias(**canonical) == aliased


def test_required_aliases_and_defaults_are_passed_to_the_decorated_function():
    @rainbow_smoke_specs
    def function(parameters: dict[str, object], /, **canonical: object):
        return parameters, canonical

    original, canonical = function(x=0, z=(2, 4), a=0, q=0)

    assert original == dict(x=0, z=(2, 4), a=0, q=0)
    assert canonical == dict(
        seed=0,
        canvas_shape=(2, 4),
        algorithm='grow_by_best_neighbor_from_ordered_colors',
        legacy_algorithm=None,
        growth_priority='earliest',
        connectivity='four',
        color_generator='allrgb',
        frontier_choice_power=np.inf,
        neighborhood_representative_algorithm='arithmetic_mean',
        color_distance_metric=2.0,
        pixel_distance_metric=2.0,
        color_permuter=None,
        colorspace='rgb',
        hue_offset=0.0,
        start='',
        starts=None,
        starts_count=None,
        color_jitter=0.0,
        int_type=np.int32,
        float_type=np.float64,
    )


@pytest.mark.parametrize(
    ('parameters', 'canonical', 'aliased'),
    [
        (
            dict(a='minimum_neighbor_ordered_colors'),
            dict(algorithm='grow_by_best_neighbor_from_ordered_colors'),
            dict(a=0),
        ),
        (
            dict(a='average_neighbors_ordered_colors'),
            dict(algorithm='grow_by_best_neighborhood_representative_from_ordered_colors'),
            dict(a=1),
        ),
        (dict(a=2), dict(algorithm='grow_by_closest_pixel_to_best_from_ordered_colors'), dict(a=2)),
        (dict(go=-1), dict(growth_priority='node'), dict(go=-1)),
        (dict(go=0), dict(growth_priority='earliest'), dict(go=0)),
        (dict(go=1), dict(growth_priority='latest'), dict(go=1)),
        (dict(growth_priority='random'), dict(growth_priority='random'), dict(go=2)),
        (dict(color_set='s<J'), dict(color_generator='s<J'), dict(c='s<J')),
        (dict(color_order="<[1':]"), dict(color_permuter="<[1':]"), dict(o="<[1':]")),
        (dict(co='_rgb'), dict(color_permuter='_rgb'), dict(o='_rgb')),
        (dict(cs=1), dict(colorspace='oklab'), dict(q=1)),
        (dict(g='k32'), dict(connectivity='knight_3_2'), dict(g='k32')),
        (
            dict(o=None, ss=None, sn=None),
            dict(color_permuter=None, starts=None, starts_count=None),
            dict(o=None, ss=None, sn=None),
        ),
        (
            dict(int=np.int32, float=np.float32),
            dict(int_type=np.int32, float_type=np.float32),
            dict(int=32, float=32),
        ),
    ],
)
def test_rainbow_smoke_aliases_and_pass_through_values(
    parameters: dict[str, object], canonical: dict[str, object], aliased: dict[str, object]
):
    assert rainbow_smoke_specs.convert_to_canonical(**parameters) == canonical
    assert rainbow_smoke_specs.convert_to_alias(**parameters) == aliased


@pytest.mark.parametrize('name', ['cd', 'pd'])
@pytest.mark.parametrize(
    ('value', 'canonical', 'aliased'),
    [(1, 1.0, 1), (2.0, 2.0, 2), (8, 8.0, 8), (1.5, 1.5, 1.5), (9, 9, 9), (np.inf, np.inf, np.inf)],
)
def test_distance_metrics_prefer_explicit_numeric_aliases_over_the_allow_predicate(
    name: str, value: int | float, canonical: int | float, aliased: int | float
):
    canonical_name = rainbow_smoke_specs.get_canonical_name(name)
    result = rainbow_smoke_specs.convert_to_canonical(**{name: value})[canonical_name]
    alias_result = rainbow_smoke_specs.convert_to_alias(**{name: value})[name]

    assert result == canonical
    assert type(result) is type(canonical)
    assert alias_result == aliased
    assert type(alias_result) is type(aliased)


@pytest.mark.parametrize('name', ['fcp', 'cj'])
@pytest.mark.parametrize('value', [0, 0.0])
def test_float_parameters_accept_the_explicit_integer_zero_alias(name: str, value: int | float):
    canonical_name = rainbow_smoke_specs.get_canonical_name(name)
    canonical = rainbow_smoke_specs.convert_to_canonical(**{name: value})[canonical_name]
    aliased = rainbow_smoke_specs.convert_to_alias(**{name: value})[name]

    assert canonical == 0.0
    assert type(canonical) is float
    assert aliased == 0
    assert type(aliased) is int


@pytest.mark.parametrize(
    'parameters',
    [
        dict(x=-1),
        dict(x=0.0),
        dict(z=(2.0, 4)),
        dict(z=(2,)),
        dict(a=1.0),
        dict(a=3),
        dict(go=-2),
        dict(go=3),
        dict(go='newest'),
        dict(q=2),
        dict(cd=0.5),
        dict(pd='2'),
        dict(fcp=1),
        dict(cj=1),
        dict(cj=-0.1),
        dict(h=360),
        dict(h=1.0),
        dict(o=0),
        dict(ss=[]),
        dict(ss=[(0, 0.0)]),
        dict(sn=0),
        dict(int=np.int16),
        dict(float=np.float16),
    ],
)
@pytest.mark.parametrize('method', ['convert_to_canonical', 'convert_to_alias'])
def test_invalid_rainbow_smoke_parameters_are_rejected(method: str, parameters: dict[str, object]):
    with pytest.raises(AssertionError, match='Given value not one of the allowed ones'):
        getattr(rainbow_smoke_specs, method)(**parameters)


@pytest.mark.parametrize('algorithm', [0, 1, 2])
def test_each_algorithm_accepts_defaults_for_omitted_options(algorithm: int):
    values = rainbow_smoke_specs.resolve(x=0, z=(2, 4), a=algorithm, q=0)

    assert values['frontier_choice_power'] == np.inf
    assert values['neighborhood_representative_algorithm'] == 'arithmetic_mean'
    assert values['pixel_distance_metric'] == 2.0


@pytest.mark.parametrize('algorithm', [0, 1, 2])
@pytest.mark.parametrize(
    ('allowed_algorithm', 'name', 'value'),
    [
        (0, 'frontier_choice_power', np.inf),
        (0, 'fcp', 0),
        (1, 'neighborhood_representative_algorithm', 'arithmetic_mean'),
        (1, 'nra', 'mn'),
        (2, 'pixel_distance_metric', 2.0),
        (2, 'pd', 1),
    ],
)
def test_explicit_algorithm_options_are_only_allowed_for_the_matching_algorithm(
    algorithm: int, allowed_algorithm: int, name: str, value: object
):
    parameters = dict(x=0, z=(2, 4), a=algorithm, q=0) | {name: value}
    canonical_name = rainbow_smoke_specs.get_canonical_name(name)

    if algorithm == allowed_algorithm:
        result = rainbow_smoke_specs.resolve(**parameters)
        assert result[canonical_name] == rainbow_smoke_specs.get_canonical_value(canonical_name, value)
    else:
        with pytest.raises(ValueError, match=f"'{canonical_name}' may only be supplied for algorithm"):
            rainbow_smoke_specs.resolve(**parameters)


class _VersionSpecs(Protocol):
    def resolve(self, **parameters: object) -> dict[str, object]: ...
    def convert_to_alias(self, **parameters: object) -> dict[str, object]: ...


# The parameterization framework's heterogeneous dictionaries predate its typed consumers.
_version_specs = cast(_VersionSpecs, cast(object, rainbow_smoke_specs))


@pytest.mark.parametrize('algorithm', [0, 1, 2])
@pytest.mark.parametrize('version', [None, 0, 1])
def test_legacy_algorithm_alias_and_independent_version_resolution(algorithm: int, version: int | None):
    values = _version_specs.resolve(x=0, z=(2, 4), a=algorithm, q=0, la=version)
    assert values['legacy_algorithm'] == version
    assert _version_specs.convert_to_alias(legacy_algorithm=version) == {'la': version}


@pytest.mark.parametrize('version', [-1, 2, True])
def test_unavailable_algorithm_versions_fail_before_execution(version: int):
    with pytest.raises(ValueError, match='legacy_algorithm'):
        _version_specs.resolve(x=0, z=(2, 4), a=0, q=0, la=version)
