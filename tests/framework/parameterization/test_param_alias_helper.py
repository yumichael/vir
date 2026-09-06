import pytest

from vir.framework.parameterization.param_alias_helper import (
    AliasedValue,
    AliasedValues,
    ParamAliasHelper,
)


@pytest.fixture
def example_specs():
    # The specifications from param_alias_helper.py's executable examples.
    return dict(
        my_param=dict(
            type=str,
            values=('one_option', AliasedValue('another_option', 'an_alias')),
            default='one_option',
        ),
        another_param=dict(
            type=int | float,
            allow=lambda value: value >= 0,
            values=(AliasedValue(-1, 'invalid'),),
        ),
        final_param_canonical_name=dict(
            alias=('fp',),
            values=AliasedValues(
                ('canonical_long_value', 'clv', 0, 'zero'),
                ('canonical_very_long_possible_value', 'cvlpv', 1),
            ),
            default='canonical_long_value',
        ),
    )


@pytest.fixture
def example_helper(example_specs):
    return ParamAliasHelper(example_specs)


@pytest.fixture
def example_function(example_helper):
    @example_helper
    def function(parameters, /, *, my_param, another_param, final_param_canonical_name):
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
def test_documented_function_calls(example_function, parameters, expected):
    original, canonical = example_function(**parameters)

    assert original == parameters
    assert canonical == expected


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
def test_documented_values_convert_in_both_directions(example_helper, name, value, canonical, alias):
    assert example_helper.get_canonical_value(name, value) == canonical
    assert example_helper.get_alias_value(name, value) == alias


def test_dictionary_conversions_accept_mixed_names_and_values(example_helper):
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
def test_dictionary_conversions_do_not_require_or_fill_omitted_parameters(example_helper, method):
    convert = getattr(example_helper, method)

    assert convert() == {}
    assert convert(another_param=5) == {'another_param': 5}


@pytest.mark.parametrize('aliases', ['p', 'p other', ('p', 'other'), ['p', 'other']])
def test_parameter_alias_declarations_choose_the_first_alias(aliases):
    helper = ParamAliasHelper(dict(parameter=dict(alias=aliases)))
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
def test_invalid_values_are_rejected(example_helper, method, parameters):
    with pytest.raises(AssertionError, match='Given value not one of the allowed ones'):
        getattr(example_helper, method)(**parameters)


@pytest.mark.parametrize('method', ['convert_to_canonical', 'convert_to_alias'])
def test_unknown_parameter_names_are_rejected(example_helper, method):
    with pytest.raises(AssertionError, match='does not match any alias for a parameter name: unknown'):
        getattr(example_helper, method)(unknown=0)


def test_decorated_function_requires_parameters_without_defaults(example_function):
    with pytest.raises(AssertionError, match="'another_param' parameter is required"):
        example_function(my_param='one_option', fp='clv')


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
def test_defaults_must_be_allowed_canonical_values(example_specs, name, default):
    example_specs[name]['default'] = default

    with pytest.raises(AssertionError, match=f"is not an allowed value of parameter '{name}'"):
        ParamAliasHelper(example_specs)


@pytest.mark.parametrize('numeric_type', [int | float, (int, float)])
@pytest.mark.parametrize('default', [-1, 0, 2.5])
def test_defaults_accept_explicit_values_or_the_typed_predicate(example_specs, numeric_type, default):
    example_specs['another_param'].update(type=numeric_type, default=default)
    helper = ParamAliasHelper(example_specs)

    @helper
    def function(parameters, /, **canonical):
        return canonical['another_param']

    assert function() is default
    assert helper.get_canonical_value('another_param', 2.5) == 2.5
    with pytest.raises(AssertionError, match='Given value not one of the allowed ones'):
        helper.get_canonical_value('another_param', '2.5')


def test_default_and_explicit_values_are_passed_through_without_copying():
    default = [(0, 0)]
    helper = ParamAliasHelper(dict(points=dict(type=list, default=default)))

    @helper
    def function(parameters, /, *, points):
        return parameters, points

    original, points = function()
    assert original == {}
    assert points is default

    supplied = [(1, 2)]
    original, points = function(points=supplied)
    assert original['points'] is supplied
    assert points is supplied


def test_value_aliases_accept_subclasses_of_the_declared_value_type(example_helper):
    class OptionIndex(int):
        pass

    assert example_helper.get_canonical_value('final_param_canonical_name', OptionIndex(1)) == (
        'canonical_very_long_possible_value'
    )


def test_plain_tuple_values_remain_single_canonical_values():
    helper = ParamAliasHelper(dict(shape=dict(values=((2, 4),), default=(2, 4))))

    assert helper.convert_to_canonical(shape=(2, 4)) == {'shape': (2, 4)}
    assert helper.convert_to_alias(shape=(2, 4)) == {'shape': (2, 4)}
    with pytest.raises(AssertionError, match='Given value not one of the allowed ones'):
        helper.convert_to_canonical(shape=2)


def test_aliased_values_builds_groups_from_plain_tuples():
    groups = AliasedValues(('canonical', 'alias', 0), ('single',))

    assert groups == (AliasedValue('canonical', 'alias', 0), AliasedValue('single'))
    assert all(isinstance(group, AliasedValue) for group in groups)
    assert repr(groups[0]) == "AliasedValue('canonical', 'alias', 0)"


def test_aliased_values_rejects_explicit_aliased_value_groups():
    with pytest.raises(AssertionError, match='already implicitly denotes an AliasedValue'):
        AliasedValues(AliasedValue('canonical', 'alias'))
