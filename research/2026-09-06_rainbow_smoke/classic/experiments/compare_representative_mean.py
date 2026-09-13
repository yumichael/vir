"""Avoid neighborhood-color copies while preserving mean summation order."""

import argparse
from pathlib import Path

from boundary_benchmark import capture_inputs, make_grow, run_grow, sand, source_hashes
from boundary_indexes import get_index


def direct_mean_transform(part):
    old = '''                    boundary_colors_buffer[0, :] = colors[paint[node]]
                    for neighbor in graph.get_neighbors(node):
                        if paint[neighbor] == UNFILLED:
                            boundary_nodes_count = 1
                            for neighbor_neighbor in graph.get_neighbors(neighbor):
                                if paint[neighbor_neighbor] != UNFILLED and neighbor_neighbor != node:
                                    boundary_colors_buffer[boundary_nodes_count, :] = colors[paint[neighbor_neighbor]]
                                    boundary_nodes_count += 1
                            if boundary_nodes_count > 1:
                                frontier.remove(neighbor)
                            boundary_colors = boundary_colors_buffer[:boundary_nodes_count]
                            compute_representative_color(rng, boundary_colors, representative_color_buffer)
                            frontier[neighbor] = representative_color_buffer'''
    new = '''                    for neighbor in graph.get_neighbors(node):
                        if paint[neighbor] == UNFILLED:
                            boundary_nodes_count = 1
                            for d in range(colors.shape[1]):
                                representative_color_buffer[d] = 0.0 + colors[paint[node], d]
                            for neighbor_neighbor in graph.get_neighbors(neighbor):
                                if paint[neighbor_neighbor] != UNFILLED and neighbor_neighbor != node:
                                    for d in range(colors.shape[1]):
                                        representative_color_buffer[d] += colors[paint[neighbor_neighbor], d]
                                    boundary_nodes_count += 1
                            if boundary_nodes_count > 1:
                                frontier.remove(neighbor)
                            for d in range(colors.shape[1]):
                                representative_color_buffer[d] /= boundary_nodes_count
                            frontier[neighbor] = representative_color_buffer'''
    assert part.count(old) == 1
    return part.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shape', nargs=2, type=int, default=(512, 512))
    parser.add_argument('--orders', nargs='+', default=('~', '_h~', 'ok_a'))
    parser.add_argument('--q', type=int, default=0)
    parser.add_argument('--connectivity', default='f')
    parser.add_argument('--repeats', type=int, default=3)
    args = parser.parse_args()
    paths = [Path(__file__)] + [
        Path(__file__).with_name(name) for name in ('boundary_benchmark.py', 'boundary_indexes.py')
    ]
    config = dict(vars(args), cd=2, jitter=1e-9, seed=0, start='center', nra='arithmetic_mean')
    sand.emit(dict(event='environment', configuration=config, source_sha256=source_hashes(paths)))
    options = dict(q=args.q, connectivity=args.connectivity)
    warm = capture_inputs((8, 8), 1, '~', **options)
    variants = []
    reference = reference_rng = None
    for variant in ('baseline', 'no_map_reset', 'mean_no_map_reset', 'refit', 'mean_refit'):
        direct = variant.startswith('mean_')
        name = variant.removeprefix('mean_')
        grow = make_grow(1, warm['factory'], get_index(name), direct_mean_transform if direct else None)
        paint, index, final_rng, seconds, checks = run_grow(grow, warm, reference, reference_rng)
        if reference is None:
            reference, reference_rng = paint.copy(), final_rng
        sand.emit(dict(event='compiled', variant=variant, seconds=seconds, **checks))
        del index
        variants.append((variant, grow))
    for order in args.orders:
        case = capture_inputs(args.shape, 1, order, **options)
        reference = reference_rng = None
        for repeat in range(args.repeats):
            for variant, grow in variants[:: 1 if repeat % 2 == 0 else -1]:
                paint, index, final_rng, elapsed, checks = run_grow(grow, case, reference, reference_rng)
                if reference is None:
                    reference, reference_rng = paint.copy(), final_rng
                sand.emit(
                    dict(
                        event='growth',
                        algorithm=1,
                        order=order,
                        variant=variant,
                        repeat=repeat,
                        seconds=elapsed,
                        **checks,
                    )
                )
                del index


if __name__ == '__main__':
    main()
