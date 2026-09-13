"""Check dynamic indexes against exhaustive search through mixed mutations."""

from pathlib import Path

import numpy as np
from boundary_benchmark import sand, source_hashes
from boundary_indexes import get_index


def check_subtrees(index, node, *, counts, exact_bounds):
    if node == -1:
        return np.empty((0, 3))
    left, right, _, valid = index.tree_data[node]
    points = np.concatenate(
        (
            check_subtrees(index, int(left), counts=counts, exact_bounds=exact_bounds),
            check_subtrees(index, int(right), counts=counts, exact_bounds=exact_bounds),
            index.points[node : node + 1] if valid else np.empty((0, 3)),
        )
    )
    if counts:
        assert index.live_counts[node] == len(points)
    if exact_bounds:
        low = points.min(axis=0) if len(points) else np.full(3, np.inf)
        high = points.max(axis=0) if len(points) else np.full(3, -np.inf)
        assert np.array_equal(index.tree_bounds[node, :, 0], low)
        assert np.array_equal(index.tree_bounds[node, :, 1], high)
    return points


def main():
    variants = (
        'baseline',
        'no_map_reset',
        'hinted',
        'live_counts',
        'refit',
        'refit_inplace',
        'refit_inplace_adaptive',
        'hinted_refit_inplace_adaptive',
    )
    paths = [
        Path(__file__),
        Path(__file__).with_name('boundary_indexes.py'),
        Path(__file__).with_name('boundary_benchmark.py'),
    ]
    sand.emit(
        dict(
            event='verification_setup',
            seed=47,
            mutations=2000,
            metrics=[1, 2, 'inf'],
            source_sha256=source_hashes(paths),
        )
    )
    for variant in variants:
        index = get_index(variant)(count_type=np.int64, coordinate_type=np.float64, label_type=np.int64)(256, 3, 128)
        live = {}
        rng = np.random.default_rng(47)
        queries = 0
        for step in range(2000):
            label = int(rng.integers(128))
            if label in live and rng.random() < 0.35:
                index.remove(label)
                del live[label]
            else:
                point = np.array([0.25, 0.0, 0.5]) if step % 13 == 0 else rng.normal(size=3)
                index[label] = point
                live[label] = point.copy()
            assert len(index) == len(live)
            if live and step % 4 == 0:
                labels = np.array(sorted(live))
                points = np.array([live[int(i)] for i in labels])
                query = np.array([0.25, 0.0, 0.5]) if step % 12 == 0 else rng.normal(size=3)
                delta = points - query
                measures = (np.sum(np.abs(delta), axis=1), np.sum(delta * delta, axis=1), np.max(np.abs(delta), axis=1))
                for nearest, distances in zip(
                    (index.nearest_l1, index.nearest, index.nearest_linf), measures, strict=True
                ):
                    actual, point = nearest(query)
                    expected = int(labels[np.argmin(distances)])
                    assert actual == expected, (variant, step, actual, expected)
                    assert np.array_equal(point, live[expected])
                    queries += 1
            if step % 100 == 0:
                assert np.count_nonzero(index.tree_data[: index.next_free_idx, 3]) == len(live)
                for key, value in live.items():
                    idx = index.label_to_index_map[key]
                    assert idx >= 0 and index.tree_labels[idx] == key and index.tree_data[idx, 3] == 1
                    assert np.array_equal(index.points[idx], value)
                check_subtrees(index, int(index.root), counts=variant == 'live_counts', exact_bounds='refit' in variant)
        sand.emit(
            dict(
                event='index_verified',
                variant=variant,
                mutations=2000,
                queries=queries,
                all_equal=True,
                active=len(live),
                invariants=True,
            )
        )


if __name__ == '__main__':
    main()
