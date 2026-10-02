from collections.abc import Callable
from types import UnionType
from typing import cast

import pytest

from vir.framework.parameterization.param_alias_helper import (
    AliasedValue,
    AliasedValues,
    ParamAliasHelper,
    ParameterSpec,
)


@pytest.fixture
def example_specs() -> dict[str, ParameterSpec]:
    def nonnegative(value: object) -> bool:
        return isinstance(value, (int, float)) and value >= 0

    # The specifications from param_alias_helper.py's executable examples.
    return dict(
        my_param=ParameterSpec(
            type=str,
            values=('one_option', AliasedValue('another_option', 'an_alias')),
            default='one_option',
        ),
        another_param=ParameterSpec(
            type=int | float,
            allow=nonnegative,
            values=(AliasedValue(-1, 'invalid'),),
        ),
        final_param_canonical_name=ParameterSpec(
            alias=('fp',),
            values=AliasedValues(
                ('canonical_long_value', 'clv', 0, 'zero'),
                ('canonical_very_long_possible_value', 'cvlpv', 1),
            ),
            default='canonical_long_value',
        ),
    )


@pytest.fixture
def example_helper(example_specs: dict[str, ParameterSpec]):
    return ParamAliasHelper(example_specs)


@pytest.fixture
def example_function(example_helper: ParamAliasHelper):
    @example_helper
    def function(
        parameters: dict[str, object], /, *, my_param: object, another_param: object, final_param_canonical_name: object
    ):
        return parameters, dict(
            my_param=my_param,
            another_param=another_param,
            final_param_canonical_name=final_param_canonical_name,
        )

    return function


@pytest.mark.parametrize(
    ('parameters', 'expected'),
    [
        (
            dict(my_param='one_option', another_param=5, fp='clv'),
            dict(my_param='one_option', another_param=5, final_param_canonical_name='canonical_long_value'),
        ),
        (
            dict(another_param='invalid'),
            dict(my_param='one_option', another_param=-1, final_param_canonical_name='canonical_long_value'),
        ),
        (
            dict(my_param='an_alias', another_param=-1),
            dict(my_param='another_option', another_param=-1, final_param_canonical_name='canonical_long_value'),
        ),
    ],
)
def test_documented_function_calls(
    example_helper: ParamAliasHelper,
    example_function: Callable[..., tuple[dict[str, object], dict[str, object]]],
    parameters: dict[str, object],
    expected: dict[str, object],
):
    original, canonical = example_function(**parameters)

    assert original == parameters
    assert canonical == expected
    assert example_helper.resolve(**parameters) == expected


@pytest.mark.parametrize(
    ('name', 'value', 'canonical', 'alias'),
    [
        ('my_param', 'one_option', 'one_option', 'one_option'),
        ('my_param', 'another_option', 'another_option', 'an_alias'),
        ('my_param', 'an_alias', 'another_option', 'an_alias'),
        ('another_param', -1, -1, 'invalid'),
        ('another_param', 'invalid', -1, 'invalid'),
        ('another_param', 0, 0, 0),
        ('another_param', 2.5, 2.5, 2.5),
        ('final_param_canonical_name', 'canonical_long_value', 'canonical_long_value', 'clv'),
        ('final_param_canonical_name', 'clv', 'canonical_long_value', 'clv'),
        ('final_param_canonical_name', 0, 'canonical_long_value', 'clv'),
        ('final_param_canonical_name', 'zero', 'canonical_long_value', 'clv'),
        (
            'final_param_canonical_name',
            'canonical_very_long_possible_value',
            'canonical_very_long_possible_value',
            'cvlpv',
        ),
        ('final_param_canonical_name', 'cvlpv', 'canonical_very_long_possible_value', 'cvlpv'),
        ('final_param_canonical_name', 1, 'canonical_very_long_possible_value', 'cvlpv'),
    ],
)
def test_documented_values_convert_in_both_directions(
    example_helper: ParamAliasHelper,
    name: str,
    value: str | int | float,
    canonical: str | int | float,
    alias: str | int | float,
):
    assert example_helper.get_canonical_value(name, value) == canonical
    assert example_helper.get_alias_value(name, value) == alias


def test_dictionary_conversions_accept_mixed_names_and_values(example_helper: ParamAliasHelper):
    parameters = dict(my_param='an_alias', another_param='invalid', fp=1)
    canonical = dict(
        my_param='another_option', another_param=-1, final_param_canonical_name='canonical_very_long_possible_value'
    )
    aliased = dict(my_param='an_alias', another_param='invalid', fp='cvlpv')

    assert example_helper.convert_to_canonical(**parameters) == canonical
    assert example_helper.convert_to_alias(**parameters) == aliased
    assert example_helper.convert_to_canonical(**aliased) == canonical
    assert example_helper.convert_to_alias(**canonical) == aliased


@pytest.mark.parametrize('method', ['convert_to_canonical', 'convert_to_alias'])
def test_dictionary_conversions_do_not_require_or_fill_omitted_parameters(
    example_helper: ParamAliasHelper, method: str
):
    convert = cast(Callable[..., dict[str, object]], getattr(example_helper, method))

    assert convert() == {}
    assert convert(another_param=5) == {'another_param': 5}


@pytest.mark.parametrize('aliases', ['p', 'p other', ('p', 'other'), ['p', 'other']])
def test_parameter_alias_declarations_choose_the_first_alias(aliases: str | tuple[str, str] | list[str]):
    helper = ParamAliasHelper(dict(parameter=ParameterSpec(alias=aliases)))
    names = aliases.split() if isinstance(aliases, str) else aliases

    for name in ['parameter', *names]:
        assert helper.get_canonical_name(name) == 'parameter'
        assert helper.get_alias_name(name) == 'p'
        assert helper.convert_to_canonical(**{name: 42}) == {'parameter': 42}
        assert helper.convert_to_alias(**{name: 42}) == {'p': 42}


@pytest.mark.parametrize('method', ['convert_to_canonical', 'convert_to_alias'])
@pytest.mark.parametrize(
    'parameters',
    [
        dict(my_param='unknown'),
        dict(my_param=1),
        dict(another_param=-2),
        dict(another_param=-1.0),
        dict(another_param='5'),
        dict(fp=0.0),
        dict(fp=2),
    ],
)
def test_invalid_values_are_rejected(example_helper: ParamAliasHelper, method: str, parameters: dict[str, object]):
    with pytest.raises(AssertionError, match='Given value not one of the allowed ones'):
        _ = cast(Callable[..., dict[str, object]], getattr(example_helper, method))(**parameters)


@pytest.mark.parametrize('method', ['convert_to_canonical', 'convert_to_alias'])
def test_unknown_parameter_names_are_rejected(example_helper: ParamAliasHelper, method: str):
    with pytest.raises(AssertionError, match='does not match any alias for a parameter name: unknown'):
        _ = cast(Callable[..., dict[str, object]], getattr(example_helper, method))(unknown=0)


def test_decorated_function_requires_parameters_without_defaults(
    example_function: Callable[..., tuple[dict[str, object], dict[str, object]]],
):
    with pytest.raises(AssertionError, match="'another_param' parameter is required"):
        _ = example_function(my_param='one_option', fp='clv')


@pytest.mark.parametrize(
    ('name', 'default'),
    [
        ('my_param', 'an_alias'),
        ('another_param', 'invalid'),
        ('another_param', -1.0),
        ('another_param', -2),
        ('final_param_canonical_name', 'clv'),
        ('final_param_canonical_name', 0),
    ],
)
def test_defaults_must_be_allowed_canonical_values(
    example_specs: dict[str, ParameterSpec], name: str, default: str | float | int
):
    example_specs[name]['default'] = default

    with pytest.raises(AssertionError, match=f"is not an allowed value of parameter '{name}'"):
        _ = ParamAliasHelper(example_specs)


@pytest.mark.parametrize('numeric_type', [int | float, (int, float)])
@pytest.mark.parametrize('default', [-1, 0, 2.5])
def test_defaults_accept_explicit_values_or_the_typed_predicate(
    example_specs: dict[str, ParameterSpec],
    numeric_type: UnionType | tuple[type[int], type[float]],
    default: int | float,
):
    example_specs['another_param'].update(type=numeric_type, default=default)
    helper = ParamAliasHelper(example_specs)

    @helper
    def function(parameters: dict[str, object], /, **canonical: object):
        _ = parameters
        return canonical['another_param']

    assert function() is default
    assert helper.get_canonical_value('another_param', 2.5) == 2.5
    with pytest.raises(AssertionError, match='Given value not one of the allowed ones'):
        _ = helper.get_canonical_value('another_param', '2.5')


def test_default_and_explicit_values_are_passed_through_without_copying():
    default = [(0, 0)]
    helper = ParamAliasHelper(dict(points=ParameterSpec(type=list, default=default)))

    @helper
    def function(parameters: dict[str, object], /, *, points: object):
        return parameters, points

    original, points = function()
    assert original == {}
    assert points is default

    supplied = [(1, 2)]
    original, points = function(points=supplied)
    assert original['points'] is supplied
    assert points is supplied


def test_value_aliases_accept_subclasses_of_the_declared_value_type(example_helper: ParamAliasHelper):
    class OptionIndex(int):
        pass

    assert example_helper.get_canonical_value('final_param_canonical_name', OptionIndex(1)) == (
        'canonical_very_long_possible_value'
    )


def test_plain_tuple_values_remain_single_canonical_values():
    helper = ParamAliasHelper(dict(shape=ParameterSpec(values=((2, 4),), default=(2, 4))))

    assert helper.convert_to_canonical(shape=(2, 4)) == {'shape': (2, 4)}
    assert helper.convert_to_alias(shape=(2, 4)) == {'shape': (2, 4)}
    with pytest.raises(AssertionError, match='Given value not one of the allowed ones'):
        _ = helper.convert_to_canonical(shape=2)


def test_aliased_values_builds_groups_from_plain_tuples():
    groups = AliasedValues(('canonical', 'alias', 0), ('single',))

    assert groups == (AliasedValue('canonical', 'alias', 0), AliasedValue('single'))
    assert all(isinstance(group, AliasedValue) for group in groups)
    assert repr(groups[0]) == "AliasedValue('canonical', 'alias', 0)"


def test_aliased_values_rejects_explicit_aliased_value_groups():
    with pytest.raises(AssertionError, match='already implicitly denotes an AliasedValue'):
        _ = AliasedValues(AliasedValue('canonical', 'alias'))


@pytest.fixture
def conditional_helper():
    def validate_offset(values: dict[str, object], supplied: frozenset[str]):
        if values['mode'] == 'automatic' and 'offset' in supplied:
            raise ValueError("'offset' must not be supplied in automatic mode")

    return ParamAliasHelper(
        dict(
            mode=ParameterSpec(
                alias='m',
                values=AliasedValues(('automatic', 'a'), ('manual', 'm')),
                default='automatic',
            ),
            offset=ParameterSpec(alias='o', type=int | None, default=None),
        ),
        validators=[validate_offset],
    )


def test_validators_receive_canonical_values_with_defaults_and_explicit_names(example_specs: dict[str, ParameterSpec]):
    calls: list[tuple[str, dict[str, object], frozenset[str]]] = []

    def first(values: dict[str, object], supplied: frozenset[str]):
        calls.append(('first', values.copy(), supplied))

    def second(values: dict[str, object], supplied: frozenset[str]):
        calls.append(('second', values.copy(), supplied))

    helper = ParamAliasHelper(example_specs, validators=[first, second])
    expected = dict(my_param='one_option', another_param=-1, final_param_canonical_name='canonical_long_value')

    assert helper.resolve(another_param='invalid', fp='zero') == expected
    assert calls == [
        ('first', expected, frozenset({'another_param', 'final_param_canonical_name'})),
        ('second', expected, frozenset({'another_param', 'final_param_canonical_name'})),
    ]
    assert all(isinstance(supplied, frozenset) for _, _, supplied in calls)


def test_conditional_validation_uses_defaults_and_tracks_presence_per_call(conditional_helper: ParamAliasHelper):
    assert conditional_helper.resolve(m='m', o=5) == dict(mode='manual', offset=5)
    assert conditional_helper.resolve() == dict(mode='automatic', offset=None)
    assert conditional_helper.resolve(mode='manual', offset=None) == dict(mode='manual', offset=None)


@pytest.mark.parametrize('parameters', [dict(offset=0), dict(o=None), dict(m='a', o=5)])
def test_conditions_reject_explicit_values_including_defaults(
    conditional_helper: ParamAliasHelper, parameters: dict[str, object]
):
    with pytest.raises(ValueError, match="'offset' must not be supplied in automatic mode"):
        _ = conditional_helper.resolve(**parameters)


def test_decorator_validates_and_preserves_original_parameters(conditional_helper: ParamAliasHelper):
    @conditional_helper
    def function(parameters: dict[str, object], /, *, mode: object, offset: object):
        return parameters, mode, offset

    assert function(m='m', o=5) == (dict(m='m', o=5), 'manual', 5)
    with pytest.raises(ValueError, match="'offset' must not be supplied in automatic mode"):
        _ = function(o=None)


def test_validator_errors_stop_later_validators_and_the_decorated_function():
    error = ValueError('invalid parameter combination')
    calls: list[str] = []

    def first(values: dict[str, object], supplied: frozenset[str]):
        _ = values, supplied
        calls.append('first')

    def reject(values: dict[str, object], supplied: frozenset[str]):
        _ = values, supplied
        calls.append('reject')
        raise error

    def last(values: dict[str, object], supplied: frozenset[str]):
        _ = values, supplied
        pytest.fail('Validators after a failed condition must not run')

    helper = ParamAliasHelper({}, validators=[first, reject, last])

    @helper
    def function(parameters: dict[str, object], /):
        _ = parameters
        pytest.fail('The decorated function must not run after validation fails')

    with pytest.raises(ValueError, match='invalid parameter combination') as caught:
        function()

    assert caught.value is error
    assert calls == ['first', 'reject']


@pytest.mark.parametrize(
    ('parameters', 'message'),
    [
        ({}, "'another_param' parameter is required"),
        (dict(another_param='unknown'), 'Given value not one of the allowed ones'),
        (dict(unknown=0), 'does not match any alias for a parameter name: unknown'),
    ],
)
def test_resolution_checks_individual_parameters_before_running_validators(
    example_specs: dict[str, ParameterSpec], parameters: dict[str, object], message: str
):
    def validator(values: dict[str, object], supplied: frozenset[str]):
        _ = values, supplied
        pytest.fail('Validators require valid, complete parameters')

    helper = ParamAliasHelper(example_specs, validators=[validator])

    with pytest.raises(AssertionError, match=message):
        _ = helper.resolve(**parameters)


def test_converters_allow_partial_parameters_and_skip_cross_parameter_conditions(conditional_helper: ParamAliasHelper):
    assert conditional_helper.convert_to_canonical(o=0) == dict(offset=0)
    assert conditional_helper.convert_to_alias(offset=None) == dict(o=None)
    assert conditional_helper.convert_to_canonical(m='a', o=5) == dict(mode='automatic', offset=5)
    assert conditional_helper.convert_to_alias(mode='automatic', offset=5) == dict(m='a', o=5)
