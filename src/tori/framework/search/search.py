from itertools import product


def iterate_over_param_combinations_simple(param_grid):
    keys = list(param_grid.keys())
    values = list(param_grid.values())
    for values_tuple in product(*values):
        yield {keys[i]: values_tuple[i] for i in range(len(keys))}


def iterate_over_param_combinations(param_grid):
    keys = list(param_grid.keys())
    values = list(param_grid.values())
    for values_tuple in product(*values):
        result = {}
        for i in range(len(keys)):
            if isinstance(keys[i], str):
                result[keys[i]] = values_tuple[i]
            elif isinstance(keys[i], tuple):
                group_values = values_tuple[i]
                for j, k in enumerate(keys[i]):
                    result[k] = group_values[j]
        yield result
