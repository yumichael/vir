"""Measure skipping algorithm-1 index updates when the computed representative is unchanged.

Keep the original representative calculation and RNG calls. Read the existing index coordinates before removal,
and omit the remove/set pair only when all three computed coordinates compare equal. No extra point cache is used.
"""

import inspect
from pathlib import Path
from types import SimpleNamespace

import allrgb_strategy as base
from numba import njit

study = base.study


@njit(inline='always')
def read_direct(index, label):
    return index.points[label]


@njit(inline='always')
def read_guarded(index, label):
    grid = index.grid
    if grid is not None:
        return grid.points[label]
    backup = index.backup
    if backup is None:
        raise RuntimeError('No active index.')
    return backup.points[label]


@njit(inline='always')
def read_kd(index, label):
    return index.points[index.label_to_index_map[label]]


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if not variant.startswith('skip_'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if algorithm != 1:
        raise ValueError('Unchanged-representative updates apply to algorithm 1.')
    underlying = variant.removeprefix('skip_')
    effective = base.previous.base.base.CURRENT['selected'] if underlying == 'incumbent' else underlying
    if effective.startswith(('guard', 'image_guard')):
        reader = read_guarded
    elif effective.startswith(('grid', 'adaptive')) or effective == 'hierarchy':
        reader = read_direct
    elif effective in ('tight', 'rebuild', 'baseline'):
        reader = read_kd
    else:
        raise ValueError(f'No representative reader for {effective}.')
    common = study.previous.common
    modules = common.MODULES
    module = modules[1]
    source = common.previous.replace(
        inspect.getsource(module.make_grow),
        '''                    if boundary_nodes_count > 1:
                        frontier.remove(neighbor)
                    boundary_colors = boundary_colors_buffer[:boundary_nodes_count]
                    compute_representative_color(rng, boundary_colors, representative_color_buffer)
                    frontier[neighbor] = representative_color_buffer''',
        '''                    boundary_colors = boundary_colors_buffer[:boundary_nodes_count]
                    compute_representative_color(rng, boundary_colors, representative_color_buffer)
                    changed = boundary_nodes_count == 1
                    if not changed:
                        current = read_representative(frontier, neighbor)
                        for d in range(colors.shape[1]):
                            if current[d] != representative_color_buffer[d]:
                                changed = True
                                break
                    if changed:
                        if boundary_nodes_count > 1:
                            frontier.remove(neighbor)
                        frontier[neighbor] = representative_color_buffer''',
    )
    namespace = common.previous.compile_source(
        source, dict(vars(module), read_representative=reader), 'skip_unchanged_representatives'
    )
    common.MODULES = (*modules[:1], SimpleNamespace(**namespace), *modules[2:])
    try:
        # Distinguish generated code in the inherited factory caches, including multi-variant check processes.
        parameters = (*parameters, ('research_skip_unchanged', True))
        return base.compiled_grow(algorithm, parameters, underlying, settings_json, instrument)
    finally:
        common.MODULES = modules


def hashes():
    return base.hashes() | {
        str(path.relative_to(study.previous.ROOT)): study.previous.common.digest(path.read_bytes())
        for path in (Path(__file__), Path(__file__).with_name('run_allrgb_followups.py'))
    }


if __name__ == '__main__':
    base.configure()
    study.previous.compiled_grow = compiled_grow
    study.hashes = hashes
    study.main(worker_script=Path(__file__))
