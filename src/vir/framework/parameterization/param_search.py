from collections.abc import Iterable, Mapping, Sequence
from itertools import product
from typing import cast


def iterate_over_param_combinations_simple[T](param_grid: Mapping[str, Iterable[T]]):
    keys = list(param_grid.keys())
    values = list(param_grid.values())
    for values_tuple in product(*values):
        yield {keys[i]: values_tuple[i] for i in range(len(keys))}


def iterate_over_param_combinations(param_grid: Mapping[str | tuple[str, ...], Iterable[object]]):
    keys = list(param_grid.keys())
    values = list(param_grid.values())
    for values_tuple in product(*values):
        result: dict[str, object] = {}
        for i in range(len(keys)):
            key = keys[i]
            if isinstance(key, str):
                result[key] = values_tuple[i]
            else:
                # Grouped keys require an equally ordered, indexable group of values.
                group_values = cast(Sequence[object], values_tuple[i])
                for j, k in enumerate(key):
                    result[k] = group_values[j]
        yield result
