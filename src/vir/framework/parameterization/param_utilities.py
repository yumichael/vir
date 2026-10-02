from typing import Protocol, cast


class _NamedCallable(Protocol):
    __name__: str


def get_float_alias(value: float) -> str:
    for num, den in [(1, 3), (2, 3), (1, 6), (5, 6), (1, 9), (2, 9), (4, 9), (5, 9), (7, 9), (8, 9)] + [
        (num, 7) for num in range(1, 7)
    ]:
        if value == num / den:
            return f'{num}@{den}'
    return repr(value)


def _long_list(value: object) -> bool:
    return isinstance(value, list) and len(cast(list[object], value)) > 1


def get_param_string(**param_values: object) -> str:
    builder: list[str] = []
    for key, value in param_values.items():
        if value is None:
            continue
        if key in ['seed', 'downsample', 'grid_zoom']:
            builder.append(f'{key}={value:04}')
        elif _long_list(value):
            builder.append(f'{key}=[<{len(cast(list[object], value))} values>]')
        elif callable(value):
            builder.append(f'{key}={cast(_NamedCallable, value).__name__}')
        else:
            builder.append(f'{key}={repr(value).replace(" ", "")}')
    return f'({','.join(builder)})'


def get_param_string_new(**param_values: object) -> str:
    builder: list[str] = []
    for key, value in param_values.items():
        if value is None:
            continue
        elif isinstance(value, float):
            value_str = get_float_alias(value)
        elif callable(value):
            value_str = cast(_NamedCallable, value).__name__
        else:
            value_str = repr(value).replace(' ', '')
        builder.append(f'{key}={value_str}')
    return f'({','.join(builder)})'


def clean_param_string(value: object) -> str:
    """Remove backtick escapes used to handle macOS case-insensitive filenames."""
    assert isinstance(value, str)
    for i in range(len(value)):
        if value[i] == '`':
            assert i != len(value) - 1 and value[i + 1].isupper()
    for i in range(len(value)):
        if value[i].isupper():
            assert i != 0 and value[i - 1] == '`'
    return value.replace('`', '')
