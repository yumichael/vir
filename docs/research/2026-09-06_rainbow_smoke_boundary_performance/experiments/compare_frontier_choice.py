"""Compare algorithm-0 frontier selection while preserving random draws."""

import argparse
from pathlib import Path

import numpy as np
from boundary_benchmark import ORDERS, capture_inputs, make_grow, run_grow, sand, source_hashes
from boundary_indexes import get_index

DIRECT_CHOICE = '''
@njit(inline='always')
def choose_frontier_node(rng, canvas, paint, neighbor_counts, boundary_node,
                         frontier_nodes_buffer, frontier_neighbor_counts_buffer, frontier_choice_power):
    if np.isfinite(frontier_choice_power):
        return choose_frontier_node_original(rng, canvas, paint, neighbor_counts, boundary_node,
                                             frontier_nodes_buffer, frontier_neighbor_counts_buffer, frontier_choice_power)
    maximum = frontier_choice_power > 0
    target = -1 if maximum else canvas.graph.max_neighbors_count + 1
    eligible = 0
    for neighbor in canvas.graph.get_neighbors(boundary_node):
        if paint[neighbor] == UNFILLED:
            weight = neighbor_counts[neighbor]
            if (maximum and weight > target) or (not maximum and weight < target):
                target = weight
                eligible = 1
            elif weight == target:
                eligible += 1
    threshold = rng.random() * eligible
    cumulative = 0
    for neighbor in canvas.graph.get_neighbors(boundary_node):
        if paint[neighbor] == UNFILLED and neighbor_counts[neighbor] == target:
            cumulative += 1
            if threshold < cumulative:
                return neighbor
    raise RuntimeError('No frontier neighbor selected.')


'''


def specialized_grow(parameters, variant):
    source = sand.GROW_PATH.read_text()
    for function in ('weighted_random_index', 'custom_weighted_random_index', 'choose_frontier_node'):
        old = f'@njit\ndef {function}('
        assert source.count(old) == 1
        source = source.replace(old, f"@njit(inline='always')\ndef {function}(")
    if variant == 'direct_choice':
        source = source.replace('def choose_frontier_node(', 'def choose_frontier_node_original(', 1)
        source = source.replace(
            '@cache\ndef get_neighborhood_representative_algorithm',
            DIRECT_CHOICE + '@cache\ndef get_neighborhood_representative_algorithm',
            1,
        )
    begin = source.index("        case 'grow_by_best_neighbor_from_ordered_colors':")
    end = source.index('\n        case ', begin + 1)
    source = (
        source[:begin]
        + source[begin:end].replace('                return paint', '                return paint, boundary')
        + source[end:]
    )
    module = sand.module_from_source(f'choice_{variant}', source)
    module.get_nearest_neighbor_index_jitclass = get_index('no_map_reset')
    return module.rainbow_smoke_internal_factory(**parameters)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shape', nargs=2, type=int, default=(512, 512))
    parser.add_argument('--orders', nargs='+', default=ORDERS)
    parser.add_argument('--fcp', type=float, default=np.inf)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--start', default='center')
    parser.add_argument('--connectivity', default='f')
    parser.add_argument('--jitter', type=float, default=1e-9)
    parser.add_argument('--seed', type=int, default=0)
    args = parser.parse_args()
    paths = [
        Path(__file__),
        Path(__file__).with_name('boundary_benchmark.py'),
        Path(__file__).with_name('boundary_indexes.py'),
    ]
    config = dict(vars(args))
    config['fcp'] = str(args.fcp) if not np.isfinite(args.fcp) else args.fcp
    sand.emit(dict(event='environment', configuration=config, source_sha256=source_hashes(paths)))
    options = dict(fcp=args.fcp, start=args.start, connectivity=args.connectivity, jitter=args.jitter, seed=args.seed)
    warm = capture_inputs((8, 8), 0, '~', **options)
    variants = [
        ('baseline', make_grow(0, warm['factory'], get_index('baseline'))),
        ('no_map_reset', make_grow(0, warm['factory'], get_index('no_map_reset'))),
        ('inline_choice', specialized_grow(warm['factory'], 'inline_choice')),
        ('direct_choice', specialized_grow(warm['factory'], 'direct_choice')),
    ]
    reference = reference_rng = None
    for name, grow in variants:
        paint, index, final_rng, elapsed, checks = run_grow(grow, warm, reference, reference_rng)
        if reference is None:
            reference, reference_rng = paint.copy(), final_rng
        sand.emit(dict(event='compiled', variant=name, seconds=elapsed, **checks))
        del index
    for order in args.orders:
        case = capture_inputs(args.shape, 0, order, **options)
        reference = reference_rng = None
        for repeat in range(args.repeats):
            for name, grow in variants[:: 1 if repeat % 2 == 0 else -1]:
                paint, index, final_rng, elapsed, checks = run_grow(grow, case, reference, reference_rng)
                if reference is None:
                    reference, reference_rng = paint.copy(), final_rng
                sand.emit(
                    dict(
                        event='growth',
                        algorithm=0,
                        order=order,
                        variant=name,
                        repeat=repeat,
                        seconds=elapsed,
                        prep_seconds=case['prep_seconds'],
                        **checks,
                    )
                )
                del index


if __name__ == '__main__':
    main()
