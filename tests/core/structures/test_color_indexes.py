"""Exact updates, ties, and one-time migration for the researched color indexes."""

from collections.abc import Callable

import numpy as np
import pytest

from vir.core.base.jit import njit
from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardIntType,
    Vector,
    at1,
    at2,
)
from vir.core.structures.nearest_neighbor.adaptive_buckets import get_adaptive_bucket_class
from vir.core.structures.nearest_neighbor.color_grid import get_color_grid_class
from vir.core.structures.nearest_neighbor.color_index import ColorIndex, ColorIndexConstructor
from vir.core.structures.nearest_neighbor.guarded_color_index import get_guarded_color_index_class
from vir.core.structures.nearest_neighbor.live_hierarchy import get_live_hierarchy_class


@njit
def _measure(points: Matrix[StandardFloat], label: Integer, query: Vector[StandardFloat], metric: float):
    result = np.float64(0)
    for d in range(3):
        delta = abs(at2(points, label, d) - at1(query, d))
        if metric == 1:
            result += delta
        elif metric == 2:
            result += delta * delta
        else:
            result = max(result, delta)
    return result


def _assert_nearest(
    index: ColorIndex, points: Matrix[StandardFloat], live: set[int], query: Vector[StandardFloat], metric: float
) -> None:
    expected = min(live, key=lambda label: (_measure(points, label, query, metric), label))
    label, point = index.nearest(query)
    assert int(label) == expected
    np.testing.assert_array_equal(point, points[expected, :])


def _factory(
    kind: str, metric: float, dtype: StandardFloatType, count_type: StandardIntType = np.int32
) -> ColorIndexConstructor:
    if kind == 'shell':
        return get_color_grid_class(metric, 8, dtype, count_type=count_type)
    if kind == 'template':
        return get_color_grid_class(metric, 8, dtype, phases=4, count_type=count_type)
    if kind == 'adaptive':
        return get_adaptive_bucket_class(metric, 8, dtype, promotion_threshold=3, count_type=count_type)
    return get_live_hierarchy_class(metric, dtype, count_type=count_type)


@pytest.mark.parametrize('kind', ['shell', 'template', 'adaptive', 'hierarchy'])
@pytest.mark.parametrize('metric', [1.0, 2.0, np.inf])
@pytest.mark.parametrize('dtype', [np.float32, np.float64])
@pytest.mark.parametrize('count_type', [np.int32, np.int64])
def test_mutations_match_exhaustive_search(
    kind: str, metric: float, dtype: StandardFloatType, count_type: StandardIntType
) -> None:
    rng = np.random.default_rng(831)
    palette = rng.integers(0, 17, size=(64, 3)).astype(dtype) / dtype(16)
    palette[1::4] = palette[0]
    palette[-2:] = ((0, 0, 0), (1, 1, 1))
    points = palette.copy()
    index = _factory(kind, metric, dtype, count_type)(palette, len(palette))
    live: set[int] = set()
    for label in range(39, -1, -1):
        index.put(label, points[label, :], label)
        live.add(label)
    for step in range(40):
        label = int(rng.integers(0, 48))
        if label in live:
            index.remove(label)
            live.remove(label)
        if step % 3:
            points[label] = (palette[label, :] + palette[(label + 7) % 64, :]) / dtype(2)
            index.put(label, points[label, :], -1)
            live.add(label)
        assert len(index) == len(live)
        for query_row in (0, 15, 63):
            _assert_nearest(index, points, live, palette[query_row, :], metric)
    for label in sorted(live):
        index.remove(label)
    assert len(index) == 0
    with pytest.raises(ValueError, match=r'empty|Empty'):
        _ = index.nearest(palette[0, :])


@pytest.mark.parametrize('fallback', ['adaptive', 'hierarchy', 'tight', 'fixed'])
@pytest.mark.parametrize('metric', [1.0, 2.0, np.inf])
@pytest.mark.parametrize('dtype', [np.float32, np.float64])
@pytest.mark.parametrize('count_type', [np.int32, np.int64])
def test_forced_migration_preserves_rows_and_membership(
    fallback: str, metric: float, dtype: StandardFloatType, count_type: StandardIntType
) -> None:
    palette = np.random.default_rng(632).random((48, 3)).astype(dtype)
    Index = get_guarded_color_index_class(
        metric,
        dtype,
        grid_side=8,
        fallback_side=8,
        fallback=fallback,
        count_type=count_type,
        point_budget=0,
        grace_queries=0,
        fallback_divisor=1,
    )
    index = Index(palette, len(palette))
    points = np.empty_like(palette)
    live: set[int] = set()
    # Labels deliberately differ from palette rows.
    for row in range(24):
        label = 47 - row
        points[label] = palette[row]
        index.put(label, palette[row, :], row)
        live.add(label)
    _assert_nearest(index, points, live, palette[25, :], metric)
    assert index.grid is None and index.backup is not None
    assert index.switched_at == 1 and index.migrated == 24
    for row in range(8):
        label = 47 - row
        index.remove(label)
        live.remove(label)
    for row in range(24, 36):
        label = 47 - row
        points[label] = palette[row]
        index.put(label, palette[row, :], row)
        live.add(label)
    for row in range(36, 48):
        _assert_nearest(index, points, live, palette[row, :], metric)
    assert index.switched_at == 1


@pytest.mark.parametrize('count_type', [np.int32, np.int64])
def test_compaction_keeps_lowest_label_through_migration(count_type: StandardIntType) -> None:
    palette = np.array([(x, y, z) for x in (0.0, 1.0) for y in (0.0, 1.0) for z in (0.0, 1.0)])
    palette = np.repeat(palette, 4, axis=0)
    Index = get_guarded_color_index_class(
        grid_side=8,
        fallback='fixed',
        compact=True,
        point_budget=0,
        grace_queries=0,
        fallback_divisor=1,
        count_type=count_type,
    )
    index = Index(palette, len(palette))
    for row in range(len(palette) - 1, -1, -1):
        index.put(row, palette[row, :], row)
    assert len(index) == 8
    label, _ = index.nearest(palette[5, :])
    assert label == 4 and index.migrated == 8
    assert index.grid is None
    for row in range(len(palette)):
        label, _ = index.nearest(palette[row, :])
        assert label == row // 4 * 4


def test_cumulative_offset_guard_and_local_guard_are_independent() -> None:
    palette = np.array([(0.0, 0.0, 0.0), (1.0, 1.0, 1.0)])
    factory = get_color_grid_class(
        grid_side=64, guarded=True, image_offset_budget=1, local_offset_guard=False, point_budget=100000
    )
    index = factory(palette, 2)
    index.put(0, palette[0, :], 0)
    label, _ = index.nearest(palette[1, :])
    assert label == -1 and at1(index.stats, 14) == 2


def _compiled_updates(factory: ColorIndexConstructor) -> Callable[[Matrix[StandardFloat]], Integer]:
    @njit
    def run(palette: Matrix[StandardFloat]) -> Integer:
        index = factory(palette, len(palette))
        for row in range(len(palette)):
            index.put(row, palette[row, :], row)
        index.remove(0)
        return index.nearest(palette[0, :])[0]

    return run


def test_index_inside_compiled_caller() -> None:
    palette = np.zeros((8, 3), np.float64)
    for kind in ('shell', 'template', 'adaptive', 'hierarchy'):
        assert _compiled_updates(_factory(kind, 2, np.float64))(palette) == 1
