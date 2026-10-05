from collections.abc import Callable, Iterable, Mapping
from functools import wraps
from types import UnionType
from typing import TypedDict, override

type ParameterType = type | UnionType | tuple[type | UnionType, ...]
type Validator = Callable[[dict[str, object], frozenset[str]], None]


class ParameterSpec(TypedDict, total=False):
    alias: str | Iterable[str]
    values: Iterable[object]
    type: ParameterType
    allow: Callable[[object], bool] | None
    default: object


class _ResolvedSpec(TypedDict):
    aliases: tuple[str, ...]
    values: tuple[AliasedValue, ...]
    type: ParameterType
    allow: Callable[[object], bool] | None
    default: object


class AliasedValue(tuple[object, ...]):
    __slots__: tuple[()] = ()

    def __new__(cls, *args: object):
        return super().__new__(cls, args)

    @override
    def __repr__(self) -> str:
        return type(self).__name__ + super().__repr__()


def AliasedValues(*args: Iterable[object]) -> tuple[AliasedValue, ...]:
    def iter_():
        for value in args:
            assert not isinstance(value, AliasedValue), (
                'A value tuple inside AliasedValues already implicitly denotes an AliasedValue, no need to express that it is an AliasedValue explicitly'
            )
            yield AliasedValue(*value)

    return tuple(iter_())


class _NoDefault:
    pass


def _valid_aliases(aliases: Iterable[object]) -> bool:
    return all(isinstance(alias, str) for alias in aliases)


class ParamAliasHelper:
    def __init__(self, specs: Mapping[str, ParameterSpec], *, validators: Iterable[Validator] = ()) -> None:
        '''Configure parameter aliases, defaults, and validators; see the examples in this file.

        Validators run in order as validator(values, supplied). Values contains canonical names and values with defaults filled; supplied is a frozenset of canonical names explicitly passed by the caller. Validators must leave their inputs unchanged and raise ValueError when a condition fails.
        '''
        self.validators: tuple[Validator, ...] = tuple(validators)
        self.alias_to_parameter_names: dict[str, str] = {}
        self.specs: dict[str, _ResolvedSpec] = {}
        for name, data in specs.items():
            self.alias_to_parameter_names[name] = name

            raw_alias = data.get('alias', ())
            if isinstance(raw_alias, str):
                aliases = tuple(raw_alias.split())
            else:
                aliases = tuple(raw_alias)
                assert _valid_aliases(aliases)
            for alias in aliases:
                assert alias not in self.alias_to_parameter_names
                self.alias_to_parameter_names[alias] = name

            raw_values = data.get('values', ())
            value_list: list[AliasedValue] = []
            for value in raw_values:
                if isinstance(value, AliasedValue):
                    value_list.append(value)
                else:
                    value_list.append(AliasedValue(value))
            values = tuple(value_list)

            type_ = data.get('type', object)

            allow = data.get('allow', None)

            default = data.get('default', _NoDefault)
            # Default actually has to strictly be a canonical allowed value; it is helpful to avoid mistakes
            if default is not _NoDefault:
                flag = False
                if not values and not allow:
                    flag = isinstance(default, type_)
                for value in values:
                    if default == value[0] and issubclass(type(default), type(value[0])):
                        flag = True
                        break
                else:
                    if isinstance(default, type_) and allow and allow(default):
                        flag = True
                assert flag, f"Provided default {default!r} is not an allowed value of parameter '{name}'"

            self.specs[name] = _ResolvedSpec(
                aliases=aliases,
                values=values,
                type=type_,
                allow=allow,
                default=default,
            )

    def __call__[T](self, function: Callable[..., T]) -> Callable[..., T]:
        '''Wrap a function to specify and handle its parameters.'''

        @wraps(function)
        def wrapper(**parameters: object) -> T:
            canonical = self.resolve(**parameters)
            return function(parameters, **canonical)

        return wrapper

    def resolve(self, **parameters: object) -> dict[str, object]:
        '''Canonicalize parameters, fill defaults, check required parameters, and run validators.'''
        canonical = self.convert_to_canonical(**parameters)
        supplied = frozenset(canonical)
        for name, data in self.specs.items():
            if name not in canonical:
                assert data['default'] is not _NoDefault, f"'{name}' parameter is required"
                canonical[name] = data['default']
        for validator in self.validators:
            validator(canonical, supplied)
        return canonical

    def convert_to_canonical(self, **parameters: object) -> dict[str, object]:
        '''Convert supplied names and values without filling defaults or running validators.'''
        return {
            self.get_canonical_name(name): self.get_canonical_value(self.get_canonical_name(name), value)
            for name, value in parameters.items()
        }

    def convert_to_alias(self, **parameters: object) -> dict[str, object]:
        '''Convert supplied names and values to preferred aliases without filling defaults or running validators.'''
        return {
            self.get_alias_name(name): self.get_alias_value(self.get_canonical_name(name), value)
            for name, value in parameters.items()
        }

    def get_canonical_name(self, parameter_alias: str) -> str:
        assert parameter_alias in self.alias_to_parameter_names, (
            f'Given parameter_alias does not match any alias for a parameter name: {parameter_alias}'
        )
        return self.alias_to_parameter_names[parameter_alias]

    def get_alias_name(self, parameter_alias: str) -> str:
        assert parameter_alias in self.alias_to_parameter_names, (
            f'Given parameter_alias does not match any alias for a parameter name: {parameter_alias}'
        )
        name = self.alias_to_parameter_names[parameter_alias]
        data = self.specs[name]
        return data['aliases'][0] if data['aliases'] else name

    def get_canonical_value(self, parameter_name: str, value: object) -> object:
        data = self.specs[parameter_name]
        if not data['values'] and not data['allow'] and isinstance(value, data['type']):
            return value
        for aliases in data['values']:
            if any(value == alias and issubclass(type(value), type(alias)) for alias in aliases):
                return aliases[0]
        if isinstance(value, data['type']) and data['allow'] and data['allow'](value):
            return value
        assert False, f'Given value not one of the allowed ones: {parameter_name}: {value}'

    def get_alias_value(self, parameter_name: str, value: object) -> object:
        data = self.specs[parameter_name]
        if not data['values'] and not data['allow'] and isinstance(value, data['type']):
            return value
        for aliases in data['values']:
            if any(value == alias and issubclass(type(value), type(alias)) for alias in aliases):
                return aliases[1] if len(aliases) >= 2 else aliases[0]
        if isinstance(value, data['type']) and data['allow'] and data['allow'](value):
            return value
        assert False, f'Given value not one of the allowed ones: {parameter_name}: {value}'


if __name__ == '__main__':

    def nonnegative(value: object) -> bool:
        return isinstance(value, (int, float)) and value >= 0

    specs: dict[str, ParameterSpec] = dict(
        my_param=ParameterSpec(
            type=str,
            values=('one_option', AliasedValue('another_option', 'an_alias')),
            default='one_option',  # Must be an allowed canonical value
        ),
        another_param=ParameterSpec(
            type=int | float,  # tuple of types works as well as union
            allow=nonnegative,
            values=(
                AliasedValue(-1, 'invalid'),  # Input type has to be subclass of the given value here too to match
            ),  # The values are allowed in addition to what's allowed by allow setting
            # No default means it is required
        ),
        final_param_canonical_name=ParameterSpec(
            alias=('fp',),  # Can also be just one string, or a space separated string
            values=AliasedValues(
                ('canonical_long_value', 'clv', 0, 'zero'),
                ('canonical_very_long_possible_value', 'cvlpv', 1),
            ),
            default='canonical_long_value',  # The default value is used exactly as is if parameter is not provided
        ),
    )

    def validate_parameters(values: dict[str, object], supplied: frozenset[str]) -> None:
        if values['another_param'] == -1 and 'final_param_canonical_name' in supplied:
            raise ValueError("'final_param_canonical_name' must not be supplied when 'another_param' is -1")

    parameter_helper = ParamAliasHelper(specs, validators=[validate_parameters])

    @parameter_helper
    def function(
        parameters: dict[str, object], /, *, my_param: object, another_param: object, final_param_canonical_name: object
    ) -> None:
        print(f'{parameters=}')
        print(f'{my_param=}')
        print(f'{another_param=}')
        print(f'{final_param_canonical_name=}')

    print(f'{function(my_param='one_option', another_param=5, fp='clv') = }')

    print(f'{function(another_param='invalid') = }')

    print(f'{function(my_param='an_alias', another_param=-1) = }')
