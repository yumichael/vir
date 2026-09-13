"""Research candidates: spread-axis fixed tree and height-balanced live AABB hierarchy.

The hierarchy stores points only in leaves. Internal boxes and minimum labels are exact; rotations bound update
depth but do not guarantee logarithmic nearest queries. No quantization, approximation, or coordinate dropping occurs.
"""

import importlib
import inspect
import sys
from functools import cache
from pathlib import Path

import numba as nb
import numpy as np
from numba import njit
from numba.experimental import jitclass

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
fixed = importlib.import_module('implementations.nearest_neighbor.kd_tree_with_active_points')
quickselect_indices = importlib.import_module('implementations.nearest_neighbor.quickselect').quickselect_indices


@njit
def build_spread(points, children, parents, indices, row_ids, workspace, start, stop, depth, parent):
    if start == stop:
        return -1
    median = (start + stop) // 2
    if stop - start > 1:
        axis, widest = 0, -1.0
        for d in range(points.shape[1]):
            lo, hi = np.inf, -np.inf
            for i in range(start, stop):
                value = points[indices[i], d]
                lo, hi = min(lo, value), max(hi, value)
            if hi - lo > widest:
                axis, widest = d, hi - lo
        for i in range(start, stop):
            workspace[i] = points[indices[i], axis]
        quickselect_indices(indices[start:stop], workspace[start:stop], row_ids, median - start)
    node = indices[median]
    parents[node] = parent
    children[node, 0] = build_spread(
        points, children, parents, indices, row_ids, workspace, start, median, depth + 1, node
    )
    children[node, 1] = build_spread(
        points, children, parents, indices, row_ids, workspace, median + 1, stop, depth + 1, node
    )
    return node


@cache
def spread_class(instrument=False):
    """Change only the partition-axis selection in the existing fixed tree."""
    from color_order_inputs import previous

    if instrument:
        from profile_boundary_orders import fixed_factory

        factory = fixed_factory()
    else:
        factory = fixed.get_kd_tree_with_active_points_jitclass
    namespace = dict(inspect.unwrap(factory).__globals__, _build_tree=build_spread)
    source = inspect.getsource(factory)
    factory = previous.compile_source(source, namespace, f'spread_fixed_tree_{instrument}')[
        'get_kd_tree_with_active_points_jitclass'
    ]
    return factory(np.int32, np.float64, np.int32)


@cache
def tie_pruning_class(spread=False):
    """Maintain the smallest (label, input row) in each fixed-tree subtree."""
    from color_order_inputs import previous

    replace = previous.replace
    query = inspect.getsource(fixed._make_nearest_query)
    query = replace(
        query,
        "        best_idx = -1\n        best_measure = np.inf",
        """        best_idx = tree.tree_minimum_rows[tree.root]
        if metric_code == _METRIC_L2:
            best_measure = 0.0
            for d in range(tree.dim):
                diff = tree.points[best_idx, d] - reference_point[d]
                best_measure += diff * diff
        else:
            best_measure = point_distance_measure(
                tree.points, best_idx, reference_point, tree.dim, metric_code, p
            )""",
    )
    query = replace(
        query,
        "            if measures[stack_top] > best_measure:",
        """            minimum = tree.tree_minimum_rows[curr]
            if minimum == -1:
                continue
            if best_idx != -1 and measures[stack_top] == best_measure:
                if (tree.tree_labels[minimum], minimum) >= (tree.tree_labels[best_idx], best_idx):
                    continue
            if measures[stack_top] > best_measure:""",
    )
    query = replace(
        query,
        "            if far_measure < near_measure:",
        """            prefer_far = far_measure < near_measure
            if far != -1 and near != -1 and far_measure == near_measure:
                far_minimum = tree.tree_minimum_rows[far]
                near_minimum = tree.tree_minimum_rows[near]
                prefer_far = (tree.tree_labels[far_minimum], far_minimum) < (
                    tree.tree_labels[near_minimum], near_minimum
                )
            if prefer_far:""",
    )
    namespace = previous.compile_source(query, dict(vars(fixed)), f'fixed_tie_queries_{spread}')
    if spread:
        namespace['_build_tree'] = build_spread
    source = inspect.getsource(fixed.get_kd_tree_with_active_points_jitclass)
    source = replace(
        source,
        "        ('active', nb.boolean[:]),",
        "        ('active', nb.boolean[:]),\n        ('tree_minimum_rows', count_numba[:]),",
    )
    source = replace(
        source,
        "            self.active = np.zeros(size, dtype=np.bool_)",
        """            self.active = np.zeros(size, dtype=np.bool_)
            self.tree_minimum_rows = np.full(size, -1, dtype=count_type)""",
    )
    source = replace(
        source,
        "        def __len__(self):",
        """        def _refit_minimum_row(self, node):
            minimum = node if self.active[node] else -1
            for side in (0, 1):
                child = self.tree_children[node, side]
                if child != -1:
                    candidate = self.tree_minimum_rows[child]
                    if candidate != -1:
                        if minimum == -1 or (self.tree_labels[candidate], candidate) < (
                            self.tree_labels[minimum], minimum
                        ):
                            minimum = candidate
            changed = minimum != self.tree_minimum_rows[node]
            self.tree_minimum_rows[node] = minimum
            return changed

        def __len__(self):""",
    )
    anchor = '                changed = False'
    assert source.count(anchor) == 2
    source = source.replace(anchor, '                changed = self._refit_minimum_row(curr)')
    factory = previous.compile_source(source, namespace, f'fixed_tie_tree_{spread}')[
        'get_kd_tree_with_active_points_jitclass'
    ]
    return factory(np.int32, np.float64, np.int32)


def verify_tie_pruning(spread=False):
    """Check duplicate coordinates/labels, relabeling and all three metrics against exhaustive search."""
    import json
    import time

    started = time.perf_counter()
    rng = np.random.default_rng(4169)
    points = rng.integers(0, 5, (2048, 3)).astype(np.float64) / 4
    points[::5] = rng.random((len(points[::5]), 3))
    points[::7] = 0.5
    tree = tie_pruning_class(spread)(points)
    active = np.zeros(len(points), dtype=bool)
    labels = np.zeros(len(points), dtype=np.int32)
    queries = 0
    for step in range(3000):
        row = rng.integers(len(points))
        if active[row]:
            tree.deactivate(row)
            active[row] = False
        if step % 5 or not active.any():
            labels[row] = rng.integers(-100, 101)
            tree.activate(row, labels[row])
            active[row] = True
        query = rng.random(3) if step % 3 else np.full(3, 0.5)
        rows = np.flatnonzero(active)
        delta = np.abs(points[rows] - query)
        for method, distance in (
            (tree.nearest, (delta * delta).sum(axis=1)),
            (tree.nearest_l1, delta.sum(axis=1)),
            (tree.nearest_linf, delta.max(axis=1)),
        ):
            expected = rows[np.lexsort((rows, labels[rows], distance))[0]]
            label, point = method(query)
            assert label == labels[expected] and np.array_equal(point, points[expected]), (step, expected, label)
            queries += 1
        if step % 127 == 0:
            assert len(tree) == len(rows)
            expected = rows[np.lexsort((rows, labels[rows]))[0]]
            assert tree.tree_minimum_rows[tree.root] == expected
    for row in np.flatnonzero(active):
        tree.deactivate(row)
    assert len(tree) == 0 and np.all(tree.tree_minimum_rows == -1)
    print(
        json.dumps(
            dict(
                event='verified_fixed_tie_pruning',
                spread=spread,
                seeded=True,
                queries=queries,
                seconds=time.perf_counter() - started,
            )
        )
    )


@cache
def hierarchy_class(metric=2.0, instrument=False):
    """Exact 3D float64 index with one leaf per label and AVL-style height rotations."""
    if metric not in (1, 2, np.inf):
        raise ValueError('Research hierarchy supports L1, L2, and Linf.')

    @njit(inline='always')
    def box_distance(bounds, node, reference):
        value = 0.0
        for d in range(3):
            gap = max(bounds[node, d, 0] - reference[d], reference[d] - bounds[node, d, 1], 0.0)
            if metric == 2:
                value += gap * gap
            elif metric == 1:
                value += gap
            else:
                value = max(value, gap)
        return value

    spec = [
        ('points', nb.float64[:, :]),
        ('label_to_leaf', nb.int32[:]),
        ('children', nb.int32[:, :]),
        ('parents', nb.int32[:]),
        ('heights', nb.int32[:]),
        ('minimum_labels', nb.int32[:]),
        ('bounds', nb.float64[:, :, :]),
        ('free_next', nb.int32[:]),
        ('root', nb.int32),
        ('free_head', nb.int32),
        ('next_unused', nb.int32),
        ('num_active', nb.int32),
        ('stack', nb.int32[:]),
        ('measures', nb.float64[:]),
        ('stats', nb.int64[:]),
    ]

    @jitclass(spec)
    class Hierarchy:
        def __init__(self, colors, capacity):
            if colors.shape[1] != 3:
                raise ValueError('Expected three color coordinates.')
            self.points = np.empty((capacity, 3), np.float64)
            self.label_to_leaf = np.full(capacity, -1, np.int32)
            size = min(1024, max(1, 2 * capacity - 1))
            self.children = np.empty((size, 2), np.int32)
            self.parents = np.empty(size, np.int32)
            self.heights = np.empty(size, np.int32)
            self.minimum_labels = np.empty(size, np.int32)
            self.bounds = np.empty((size, 3, 2), np.float64)
            self.free_next = np.empty(size, np.int32)
            self.root = self.free_head = -1
            self.next_unused = self.num_active = 0
            self.stack = np.empty(128, np.int32)
            self.measures = np.empty(128, np.float64)
            # Queries, boxes visited, leaves tested, inserts, removals, rotations, resizes, peak active.
            self.stats = np.zeros(8, np.int64)

        def __len__(self):
            return self.num_active

        def allocate(self):
            if self.free_head != -1:
                node = self.free_head
                self.free_head = self.free_next[node]
                return node
            node = self.next_unused
            if node == len(self.parents):
                size = min(2 * len(self.parents), 2 * len(self.points) - 1)
                if size <= node:
                    raise ValueError('Hierarchy capacity exceeded.')
                children = np.empty((size, 2), np.int32)
                parents = np.empty(size, np.int32)
                heights = np.empty(size, np.int32)
                labels = np.empty(size, np.int32)
                bounds = np.empty((size, 3, 2), np.float64)
                free_next = np.empty(size, np.int32)
                children[:node] = self.children
                parents[:node] = self.parents
                heights[:node] = self.heights
                labels[:node] = self.minimum_labels
                bounds[:node] = self.bounds
                free_next[:node] = self.free_next
                self.children, self.parents, self.heights = children, parents, heights
                self.minimum_labels, self.bounds, self.free_next = labels, bounds, free_next
                if instrument:
                    self.stats[6] += 1
            self.next_unused += 1
            return node

        def release(self, node):
            self.free_next[node] = self.free_head
            self.free_head = node

        def refit(self, node):
            left, right = self.children[node, 0], self.children[node, 1]
            self.heights[node] = 1 + max(self.heights[left], self.heights[right])
            self.minimum_labels[node] = min(self.minimum_labels[left], self.minimum_labels[right])
            for d in range(3):
                self.bounds[node, d, 0] = min(self.bounds[left, d, 0], self.bounds[right, d, 0])
                self.bounds[node, d, 1] = max(self.bounds[left, d, 1], self.bounds[right, d, 1])

        def relink(self, parent, old, new):
            if parent == -1:
                self.root = new
            elif self.children[parent, 0] == old:
                self.children[parent, 0] = new
            else:
                self.children[parent, 1] = new
            self.parents[new] = parent

        def balance(self, node):
            self.refit(node)
            left, right = self.children[node, 0], self.children[node, 1]
            difference = self.heights[right] - self.heights[left]
            if -1 <= difference <= 1:
                return node
            # Promote the taller child; put its shorter grandchild under the demoted node.
            side = 1 if difference > 1 else 0
            promoted = self.children[node, side]
            first, second = self.children[promoted, 0], self.children[promoted, 1]
            if self.heights[first] > self.heights[second]:
                taller, shorter = first, second
            else:
                taller, shorter = second, first
            self.relink(self.parents[node], node, promoted)
            self.children[promoted, 1 - side] = node
            self.parents[node] = promoted
            self.children[promoted, side] = taller
            self.parents[taller] = promoted
            self.children[node, side] = shorter
            self.parents[shorter] = node
            self.refit(node)
            self.refit(promoted)
            if instrument:
                self.stats[5] += 1
            return promoted

        def repair(self, node):
            while node != -1:
                node = self.balance(node)
                node = self.parents[node]

        def enlargement(self, node, point):
            before, after = 0.0, 0.0
            for d in range(3):
                lo, hi = self.bounds[node, d, 0], self.bounds[node, d, 1]
                before += hi - lo
                after += max(hi, point[d]) - min(lo, point[d])
            return after - before, after, self.heights[node]

        def __setitem__(self, label, point):
            if self.label_to_leaf[label] != -1:
                self.remove(label)
            leaf = self.allocate()
            self.label_to_leaf[label] = leaf
            self.points[label] = point
            self.children[leaf, 0] = self.children[leaf, 1] = -1
            self.heights[leaf] = 0
            self.minimum_labels[leaf] = label
            for d in range(3):
                self.bounds[leaf, d, 0] = self.bounds[leaf, d, 1] = point[d]
            if self.root == -1:
                self.root = leaf
                self.parents[leaf] = -1
            else:
                sibling = self.root
                while self.children[sibling, 0] != -1:
                    left, right = self.children[sibling, 0], self.children[sibling, 1]
                    if self.enlargement(left, point) <= self.enlargement(right, point):
                        sibling = left
                    else:
                        sibling = right
                parent = self.allocate()
                self.relink(self.parents[sibling], sibling, parent)
                self.children[parent, 0], self.children[parent, 1] = sibling, leaf
                self.parents[sibling] = self.parents[leaf] = parent
                self.repair(parent)
            self.num_active += 1
            if instrument:
                self.stats[3] += 1
                self.stats[7] = max(self.stats[7], self.num_active)

        def remove(self, label):
            leaf = self.label_to_leaf[label]
            if leaf == -1:
                raise ValueError('Inactive label.')
            if leaf == self.root:
                self.root = -1
            else:
                parent = self.parents[leaf]
                grandparent = self.parents[parent]
                sibling = self.children[parent, 1] if self.children[parent, 0] == leaf else self.children[parent, 0]
                self.relink(grandparent, parent, sibling)
                self.release(parent)
                self.repair(grandparent)
            self.release(leaf)
            self.label_to_leaf[label] = -1
            self.num_active -= 1
            if instrument:
                self.stats[4] += 1

        def nearest(self, reference):
            if self.root == -1:
                raise ValueError('Empty hierarchy.')
            best, best_label = np.inf, np.int32(2147483647)
            self.stack[0], self.measures[0] = self.root, 0.0
            top = 1
            if instrument:
                self.stats[0] += 1
            while top:
                top -= 1
                node, bound = self.stack[top], self.measures[top]
                if bound > best or (bound == best and self.minimum_labels[node] >= best_label):
                    continue
                if instrument:
                    self.stats[1] += 1
                left, right = self.children[node, 0], self.children[node, 1]
                if left == -1:
                    label = self.minimum_labels[node]
                    value = 0.0
                    for d in range(3):
                        delta = abs(self.points[label, d] - reference[d])
                        if metric == 2:
                            value += delta * delta
                        elif metric == 1:
                            value += delta
                        else:
                            value = max(value, delta)
                    if (value, label) < (best, best_label):
                        best, best_label = value, label
                    if instrument:
                        self.stats[2] += 1
                    continue
                ld = box_distance(self.bounds, left, reference)
                rd = box_distance(self.bounds, right, reference)
                if (rd, self.minimum_labels[right]) < (ld, self.minimum_labels[left]):
                    left, right, ld, rd = right, left, rd, ld
                if rd <= best:
                    self.stack[top], self.measures[top] = right, rd
                    top += 1
                if ld <= best:
                    self.stack[top], self.measures[top] = left, ld
                    top += 1
            return best_label, self.points[best_label]

        def nearest_l1(self, reference):
            return self.nearest(reference)

        def nearest_linf(self, reference):
            return self.nearest(reference)

    return Hierarchy


def verify():
    """Exercise replacements, deletion/reuse, pool growth, duplicates, and all supported metrics."""
    import json
    import time

    started = time.perf_counter()
    checked = 0
    for metric in (1.0, 2.0, np.inf):
        rng = np.random.default_rng(91371)
        capacity = 2048
        reference = np.full((capacity, 3), np.nan)
        index = hierarchy_class(metric, True)(np.zeros((1, 3)), capacity)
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
                    point[2] = 0.5
                index[label] = point
                reference[label] = point
            query = np.full(3, 0.5) if step % 4 == 0 else rng.random(3)
            labels = np.flatnonzero(np.isfinite(reference[:, 0]))
            distances = abs(reference[labels] - query)
            distances = (
                (distances * distances).sum(axis=1)
                if metric == 2
                else distances.sum(axis=1)
                if metric == 1
                else distances.max(axis=1)
            )
            expected = labels[np.argmin(distances)]
            actual, point = index.nearest(query)
            assert actual == expected, (metric, step, expected, actual)
            assert np.array_equal(point, reference[actual])
            checked += 1
            if step % 127 == 0 or step == 7999:
                seen = set()

                def audit(node, parent, seen=seen, index=index, reference=reference):
                    assert node not in seen
                    seen.add(node)
                    assert index.parents[node] == parent
                    left, right = index.children[node]
                    if left == -1:
                        assert right == -1 and index.heights[node] == 0
                        leaf_label = index.minimum_labels[node]
                        assert index.label_to_leaf[leaf_label] == node
                        assert np.array_equal(index.bounds[node, :, 0], reference[leaf_label])
                        assert np.array_equal(index.bounds[node, :, 1], reference[leaf_label])
                        return
                    audit(left, node)
                    audit(right, node)
                    assert abs(index.heights[left] - index.heights[right]) <= 1
                    assert index.heights[node] == 1 + max(index.heights[left], index.heights[right])
                    assert index.minimum_labels[node] == min(index.minimum_labels[left], index.minimum_labels[right])
                    assert np.array_equal(
                        index.bounds[node, :, 0], np.minimum(index.bounds[left, :, 0], index.bounds[right, :, 0])
                    )
                    assert np.array_equal(
                        index.bounds[node, :, 1], np.maximum(index.bounds[left, :, 1], index.bounds[right, :, 1])
                    )

                audit(index.root, -1)
                assert len(seen) == 2 * len(labels) - 1
        for label in np.flatnonzero(np.isfinite(reference[:, 0])):
            index.remove(label)
        assert len(index) == 0 and index.root == -1
        index[7] = np.zeros(3)
        assert index.nearest(np.ones(3))[0] == 7
        print(json.dumps(dict(event='verified_metric', metric=str(metric), stats=index.stats.tolist())), flush=True)
    print(json.dumps(dict(event='verified', queries=checked, seconds=time.perf_counter() - started)), flush=True)


if __name__ == '__main__':
    verify()
