"""Control for internal integer width without changing float64 colors or int64 growth buffers."""

import inspect
from functools import cache
from pathlib import Path

import compare_boundary_lattice as previous
import compare_boundary_orders as study
import numpy as np

ORIGINAL_SETTINGS = study.settings_for
ORIGINAL_GROW = study.compiled_grow
NAMES = {'baseline32': 'baseline', 'tight32': 'tight', 'balanced32': 'balanced'}


def settings_for(case, captured, variant):
    return ORIGINAL_SETTINGS(case, captured, NAMES.get(variant, variant))


@cache
def compiled_grow(algorithm, parameters, variant, settings, instrument):
    if variant not in NAMES:
        return ORIGINAL_GROW(algorithm, parameters, variant, settings, instrument)
    if instrument:
        raise ValueError('Integer-width controls do not implement counters.')
    parameters = dict(parameters)
    module = previous.MODULES[algorithm]
    source = inspect.getsource(module.make_grow)
    name = 'boundary' if algorithm == 0 else 'frontier'
    source = previous.replace(source, '        return paint', f'        return paint, {name}')
    namespace = dict(vars(module))
    if variant == 'balanced32':
        cls = previous.get_kd_tree_with_active_points_jitclass(np.int32, np.float64, np.int32)
        source = previous.replace(
            source,
            f'{name} = NearestNeighborIndex(len(graph), colors.shape[1], len(graph))',
            f'{name} = NearestNeighborIndex(colors)',
        )
        source = previous.replace(source, 'boundary.remove(neighbor)', 'boundary.deactivate(paint[neighbor])')
        source = previous.replace(source, 'boundary[node] = color', 'boundary.activate(paint[node], node)')
    else:
        cls = previous.aabb.get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
            np.int32, np.float64, np.int32, maintain_tight_bounds=variant == 'tight32'
        )
    namespace['get_nearest_neighbor_index_jitclass'] = lambda **kwargs: cls
    namespace = previous.compile_source(source, namespace, f'grow_{algorithm}_{variant}')
    names = inspect.signature(module.make_grow).parameters
    return namespace['make_grow'](**{name: parameters[name] for name in names})


if __name__ == '__main__':
    study.EXTRA_SOURCES.append(Path(__file__))
    study.settings_for = settings_for
    study.compiled_grow = compiled_grow
    study.main()
