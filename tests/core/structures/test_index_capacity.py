"""Exercise integer limits without allocating boundary-sized arrays."""

from typing import Protocol, cast

import numpy as np
import pytest

from vir.core.base.numeric_types import StandardInt, StandardIntType, Vector
from vir.core.structures.nearest_neighbor.adaptive_buckets import get_adaptive_bucket_class
from vir.core.structures.nearest_neighbor.capacity import HIERARCHY_CAPACITY, INT32_CAPACITY, validate_capacity
from vir.core.structures.nearest_neighbor.color_grid import get_color_grid_class
from vir.core.structures.nearest_neighbor.color_index import ColorIndexConstructor, FixedTreeState
from vir.core.structures.nearest_neighbor.guarded_color_index import (
    get_guarded_color_index_class,
    get_tree_color_index_class,
)
from vir.core.structures.nearest_neighbor.live_hierarchy import get_live_hierarchy_class


class _FixedStorage(Protocol):
    rows: Vector[StandardInt]
    tree: FixedTreeState


@pytest.mark.parametrize('maximum', [INT32_CAPACITY, HIERARCHY_CAPACITY, (1 << 63) - 1])
def test_capacity_boundary(maximum: int) -> None:
    validate_capacity(maximum, maximum)
    validate_capacity(0, maximum)
    with pytest.raises(ValueError, match='capacity'):
        validate_capacity(-1, maximum)
    if maximum < (1 << 63) - 1:
        with pytest.raises(ValueError, match='capacity'):
            validate_capacity(maximum + 1, maximum)


@pytest.mark.parametrize(
    'kind', ['grid', 'adaptive', 'hierarchy', 'fixed', 'tight', 'guarded_adaptive', 'guarded_fixed']
)
def test_constructor_rejects_excess_capacity_before_allocation(kind: str) -> None:
    Index: ColorIndexConstructor
    limit = INT32_CAPACITY
    if kind == 'grid':
        Index = get_color_grid_class(grid_side=8)
    elif kind == 'adaptive':
        Index = get_adaptive_bucket_class(side=8)
        limit = HIERARCHY_CAPACITY
    elif kind == 'hierarchy':
        Index = get_live_hierarchy_class()
        limit = HIERARCHY_CAPACITY
    elif kind.startswith('guarded_'):
        fallback = kind.removeprefix('guarded_')
        Index = get_guarded_color_index_class(grid_side=8, fallback_side=8, fallback=fallback)
        limit = HIERARCHY_CAPACITY if fallback == 'adaptive' else INT32_CAPACITY
    else:
        Index = get_tree_color_index_class(fixed=kind == 'fixed')
    with pytest.raises(ValueError, match='capacity'):
        _ = Index(np.zeros((1, 3)), limit + 1)


@pytest.mark.parametrize('dtype', [np.int32, np.int64])
def test_fixed_adapter_honors_integer_dtype(dtype: StandardIntType) -> None:
    points = np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]])
    Index = get_tree_color_index_class(fixed=True, count_type=dtype)
    index = Index(points, 4)
    # The factory's union return also includes mutable trees, which have no rows.
    storage = cast(_FixedStorage, cast(object, index))
    assert storage.rows.dtype == np.dtype(dtype)
    assert storage.tree.tree_children.dtype == np.dtype(dtype)
    index.put(3, points[0, :], 0)
    index.put(1, points[1, :], 1)
    label, point = index.nearest(points[0, :])
    assert label == 3
    np.testing.assert_array_equal(point, points[0, :])
    index.remove(3)
    assert index.nearest(points[0, :])[0] == 1


@pytest.mark.parametrize('count_type', [np.int32, np.int64])
def test_storage_width_and_hierarchy_growth(count_type: StandardIntType) -> None:
    # More than 512 leaves grows the hierarchy beyond its initial node pool.
    points = np.zeros((520, 3))
    grid = get_color_grid_class(grid_side=8, count_type=count_type)(points, len(points))
    adaptive = get_adaptive_bucket_class(side=8, count_type=count_type)(points, len(points))
    hierarchy = get_live_hierarchy_class(count_type=count_type)(points, len(points))
    for label in range(len(points)):
        hierarchy.put(label, points[label, :], label)
        adaptive.put(label, points[label, :], label)
    for array in (
        grid.heads,
        grid.next,
        grid.cells,
        grid.active_labels,
        adaptive.heads,
        adaptive.roots,
        adaptive.query_nodes,
        hierarchy.parents,
        hierarchy.free_next,
        hierarchy.minimum_labels,
        adaptive.forest.parents,
    ):
        assert array.dtype == np.dtype(count_type)
    assert hierarchy.children.dtype == np.dtype(count_type)
    assert len(hierarchy.parents) > 1024
    for label in range(7):
        hierarchy.remove(label)
        adaptive.remove(label)
    assert hierarchy.nearest(points[0, :])[0] == 7
    assert adaptive.nearest(points[0, :])[0] == 7


@pytest.mark.parametrize('count_type', [np.int32, np.int64])
def test_width_dependent_capacity(count_type: StandardIntType) -> None:
    from vir.core.structures.nearest_neighbor.capacity import index_capacity

    maximum = int(np.iinfo(count_type).max)
    assert index_capacity(count_type) == maximum
    assert index_capacity(count_type, hierarchy=True) == (maximum + 1) // 2
    validate_capacity(index_capacity(count_type, hierarchy=True), index_capacity(count_type, hierarchy=True))
    with pytest.raises(ValueError, match='capacity'):
        validate_capacity(index_capacity(count_type, hierarchy=True) + 1, index_capacity(count_type, hierarchy=True))
