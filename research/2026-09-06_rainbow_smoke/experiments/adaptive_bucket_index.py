"""Promote crowded octree leaves to exact balanced AABB trees, sharing one node pool.

This research adapter preserves the existing octree's cells, occupancy masks, traversal and linked membership lists.
Only a crowded leaf's query changes. Every promoted leaf has a root in one shared hierarchy pool; label coordinates
are shared with the octree. Empty promoted leaves retain their status, avoiding repeated conversions during churn.
"""

import inspect
import json
import time
from functools import cache

import bucket_octree
import numba as nb
import numpy as np
from adaptive_color_indexes import hierarchy_class
from color_order_inputs import previous


@cache
def adaptive_octree_class(side=128, threshold=32, instrument=False):
    if threshold < 1:
        raise ValueError('Promotion threshold must be positive.')
    forest = hierarchy_class(2.0, instrument)
    namespace = dict(
        vars(bucket_octree),
        Forest=forest,
        forest_type=nb.types.pyobject if nb.config.DISABLE_JIT else forest.class_type.instance_type,
        promotion_threshold=threshold,
    )
    source = inspect.getsource(bucket_octree.get_octree_class)
    replace = previous.replace
    source = replace(
        source,
        "('points', nb.float64[:, :]),",
        "('points', nb.float64[:, :]),\n        ('forest', forest_type),\n        ('roots', nb.int32[:]),\n        ('leaf_counts', nb.int32[:]),",
    )
    source = replace(
        source,
        '            self.stats = np.zeros(11, dtype=np.int64)',
        '''            self.stats = np.zeros(11, dtype=np.int64)
            self.forest = Forest(palette, max_labels)
            self.forest.points = self.points
            self.roots = np.full(side**3, -2, np.int32)
            self.leaf_counts = np.zeros(side**3, np.int32)''',
    )
    source = replace(
        source,
        '            cell = self.cells[label]',
        '''            cell = self.cells[label]
            self.leaf_counts[cell] -= 1
            if self.roots[cell] != -2:
                self.forest.root = self.roots[cell]
                self.forest.remove(label)
                self.roots[cell] = self.forest.root''',
    )
    source = replace(
        source,
        '            self.num_active += 1',
        '''            self.num_active += 1
            self.leaf_counts[cell] += 1
            if self.roots[cell] != -2:
                self.forest.root = self.roots[cell]
                self.forest[label] = point
                self.roots[cell] = self.forest.root
            elif self.leaf_counts[cell] > promotion_threshold:
                self.forest.root = -1
                current = self.heads[cell]
                while current != -1:
                    self.forest[current] = self.points[current]
                    current = self.next[current]
                self.roots[cell] = self.forest.root''',
    )
    source = replace(
        source,
        '''                    label = self.heads[node - leaf_start]
                    count = 0''',
        '''                    cell = node - leaf_start
                    count = 0
                    if self.roots[cell] != -2:
                        self.forest.root = self.roots[cell]
                        before = self.forest.stats[2]
                        candidate, _ = self.forest.nearest(point)
                        measure = 0.0
                        for d in range(3):
                            diff = self.points[candidate, d] - point[d]
                            measure += diff * diff
                        if best == -1 or (measure, candidate) < (best_distance, best):
                            best, best_distance = candidate, measure
                        if instrument:
                            count = self.forest.stats[2] - before
                        label = -1
                    else:
                        label = self.heads[cell]''',
    )
    source = replace(
        source,
        'self.stats[10] = max(self.stats[10], count)',
        'self.stats[10] = max(self.stats[10], self.leaf_counts[cell])',
    )
    factory = previous.compile_source(source, namespace, f'adaptive_octree_{side}_{threshold}_{instrument}')[
        'get_octree_class'
    ]
    return factory(side, False, instrument)


def verify():
    """Cross-cell movement and promotion must preserve exact nearest labels and release all memberships."""
    started, queries = time.perf_counter(), 0
    for side, threshold in ((8, 4), (32, 16)):
        rng = np.random.default_rng(6791)
        capacity = 2048
        reference = np.full((capacity, 3), np.nan)
        index = adaptive_octree_class(side, threshold, True)(np.array([[0.0] * 3, [1.0] * 3]), capacity)
        for step in range(8000):
            label = rng.integers(capacity)
            if step % 7 == 0 and np.isfinite(reference[label, 0]):
                index.remove(label)
                reference[label] = np.nan
            else:
                point = rng.random(3)
                if step % 3 == 0:
                    point[:] = 0.5
                elif step % 3 == 1:
                    point = point * 1e-5 + np.where(point < 0.5, 0.1, 0.8)
                index[label] = point
                reference[label] = point
            query = np.full(3, 0.5) if step % 4 == 0 else rng.random(3)
            labels = np.flatnonzero(np.isfinite(reference[:, 0]))
            delta = reference[labels] - query
            expected = labels[np.argmin((delta * delta).sum(axis=1))]
            actual, point = index.nearest(query)
            assert actual == expected, (side, threshold, step, expected, actual)
            assert np.array_equal(point, reference[actual])
            queries += 1
            if step % 127 == 0:
                assert index.leaf_counts.sum() == len(labels) == len(index)
                forest_labels = np.flatnonzero(index.forest.label_to_leaf >= 0)
                assert len(forest_labels) == len(index.forest)
                assert np.all(index.cells[forest_labels] >= 0)
                assert np.all(index.roots[index.cells[forest_labels]] >= 0)
        assert len(index.forest) > 0
        for label in np.flatnonzero(np.isfinite(reference[:, 0])):
            index.remove(label)
        assert len(index) == len(index.forest) == 0
        assert np.all(index.heads == -1) and np.all(index.roots < 0)
        assert not np.any(index.masks) and not np.any(index.leaf_counts)
        print(
            json.dumps(dict(event='verified_adaptive_octree', side=side, threshold=threshold, queries=8000)), flush=True
        )
    print(json.dumps(dict(event='verified', queries=queries, seconds=time.perf_counter() - started)), flush=True)


if __name__ == '__main__':
    verify()
