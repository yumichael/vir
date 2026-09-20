"""Check the lifted lower bound against actual descendants and exact mutable-index answers."""

import numpy as np


def test_lifted_bounds_and_queries_during_updates():
    from runtime_adversaries_lifted_bounds import lifted_box_distance, lifted_hierarchy_class

    rng = np.random.default_rng(941)
    index = lifted_hierarchy_class()(np.array([[-1.9] * 3, [1.9] * 3]), 48)
    active = {}
    for step in range(180):
        label = int(rng.integers(48))
        if step % 5 == 0 and label in active and len(active) > 1:
            index.remove(label)
            del active[label]
        else:
            point = rng.uniform(-1.8, 1.8, 3)
            if step % 7 == 0:
                point = np.array([3.0, 0.0, 0.0])
            elif step % 3 == 0:
                point /= np.linalg.norm(point)
            index[label] = point
            active[label] = point
        query = rng.uniform(-1e-3, 1e-3, 3) if step % 2 else rng.uniform(-3, 3, 3)
        expected = min(active, key=lambda item: (sum((active[item] - query) ** 2), item))
        actual, coordinates = index.nearest(query)
        assert actual == expected
        np.testing.assert_array_equal(coordinates, active[expected])

        def visit(node, query=query):
            left, right = index.children[node]
            labels = [int(index.minimum_labels[node])] if left == -1 else visit(left) + visit(right)
            lower = lifted_box_distance(index.bounds, node, query, index.anchor)
            assert lower <= min(sum((active[item] - query) ** 2) for item in labels)
            return labels

        visit(index.root)


def test_extreme_palette_disables_the_extra_bound():
    from runtime_adversaries_lifted_bounds import lifted_hierarchy_class

    index = lifted_hierarchy_class()(np.array([[1e100] * 3, [-1e100] * 3]), 8)
    assert np.isnan(index.anchor).all()
    for label, value in ((5, 1e100), (2, 1e100), (7, -1e100)):
        index[label] = np.full(3, value)
    assert index.nearest(np.zeros(3))[0] == 2
    assert index.nearest(np.full(3, -1e100))[0] == 7
