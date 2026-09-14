"""Small additive-grid oracles, including representative replacement and computed-distance ties."""

import numpy as np
import pytest


def distance(point, query, metric):
    differences = [abs(float(a) - float(b)) for a, b in zip(point, query, strict=True)]
    if metric == np.inf:
        return max(differences)
    # Match the kernels' sequential accumulation; Python 3.12 sum compensates rounding.
    total = 0.0
    for value in differences:
        total += value * value if metric == 2 else value
    return total


def check_query(index, supplied, query, metric):
    expected = min(supplied, key=lambda label: (distance(supplied[label], query, metric), label))
    actual, point = index.nearest(query)
    assert actual == expected
    np.testing.assert_array_equal(point, supplied[expected])


@pytest.mark.parametrize('metric', (1.0, 2.0, np.inf))
@pytest.mark.parametrize('replaced', (9, 11, 13), ids=('tail', 'middle', 'head'))
def test_compacting_representative_replacement(metric, replaced):
    from lattice_boundary_indexes import get_grid_class

    palette = np.array([[0, 0, 0], [1, 1, 1]], dtype=np.float64)
    index = get_grid_class('grid', metric, grid_side=4, instrument=True, merge_equal_points=True)(palette, 32)
    supplied = {label: np.full(3, value) for label, value in ((9, 0.11), (11, 0.12), (13, 0.13))}
    for label, point in supplied.items():
        index[label] = point
    supplied[15] = supplied[replaced].copy()
    index[15] = supplied[15]
    supplied[1] = supplied[replaced].copy()
    index[1] = supplied[1]
    assert len(index) == 3
    assert index.group_counts[0] == 3
    assert index.positions[15] == index.positions[replaced] == -2
    assert index.stats[5] == 5
    assert index.stats[9] > 0
    for query in (supplied[1], np.full(3, 0.115), np.full(3, 0.5)):
        check_query(index, supplied, query, metric)
    represented = set(map(int, index.active_labels[: len(index)]))
    chained = set()
    for head in index.heads:
        before = -1
        label = int(head)
        while label != -1:
            assert label not in chained
            assert index.previous[label] == before
            assert index.active_labels[index.positions[label]] == label
            chained.add(label)
            before, label = label, int(index.next[label])
    assert chained == represented
    for label in (1, 15, replaced):
        with pytest.raises(KeyError, match='already been inserted'):
            index[label] = np.zeros(3)
    with pytest.raises(ValueError, match='additive'):
        index.remove(1)


def test_compaction_keeps_distinct_coordinates_with_zero_computed_distance():
    from lattice_boundary_indexes import get_grid_class

    palette = np.array([[0, 0, 0], [1e-200, 0, 0], [2e-200, 0, 0]])
    index = get_grid_class('grid', 2.0, grid_side=4, merge_equal_points=True)(palette, 16)
    supplied = dict(zip((12, 8, 3), palette, strict=True))
    for label, point in supplied.items():
        index[label] = point
    assert len(index) == 3
    # All squared distances underflow to zero: the minimum label need not lie at the query coordinate.
    check_query(index, supplied, palette[0], 2.0)
    supplied[1] = palette[1].copy()
    index[1] = supplied[1]
    assert len(index) == 3
    check_query(index, supplied, palette[0], 2.0)


def test_compacting_grid_requires_additive_algorithm():
    from lattice_boundary_indexes import get_grid_class
    from palette_dispatch import compiled_grow

    with pytest.raises(ValueError, match='general bucket grid'):
        get_grid_class('lattice', 2.0, merge_equal_points=True)
    for algorithm in (0, 1):
        with pytest.raises(ValueError, match='algorithm 2'):
            compiled_grow(algorithm, (('color_distance_metric', 2.0),), 'grid8_unique', '{}', False)
