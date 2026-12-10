"""Integer frontier search under updates, sparse scans, and exact label ties."""

import numpy as np
import pytest

from vir.core.base.numeric_types import StandardIntType, at1
from vir.core.structures.nearest_neighbor.pixel_frontier import get_pixel_frontier_class


@pytest.mark.parametrize('metric', [1.0, 2.0, 3.0, np.inf])
@pytest.mark.parametrize('shape', [(1, 1), (7, 11), (32, 45)])
@pytest.mark.parametrize('count_type', [np.int32, np.int64])
def test_pixel_frontier_matches_exhaustive_search(
    metric: float, shape: tuple[int, int], count_type: StandardIntType
) -> None:
    height, width = shape
    index = get_pixel_frontier_class(metric, count_type=count_type)(height, width)
    assert index.packed.positions.dtype == np.dtype(count_type)
    assert index.packed.ys.dtype == np.dtype(count_type)
    assert index.ycodes.dtype == np.dtype(count_type)
    # Traversal entries include L3 distances; masks are fixed-width bitsets.
    assert index.stack.dtype == np.dtype(np.int64)
    assert index.bits.dtype == np.dtype(np.uint64)
    rng = np.random.default_rng(592)
    live: set[int] = set()
    for _ in range(min(90, height * width * 3)):
        label = int(rng.integers(height * width))
        if label in live:
            index.remove(label)
            live.remove(label)
        else:
            index[label] = divmod(label, width)
            live.add(label)
        assert bool(index) == bool(live)
        if not live:
            with pytest.raises(ValueError, match='Empty'):
                index.nearest((0, 0))
            continue
        qy, qx = int(rng.integers(height)), int(rng.integers(width))

        def key(candidate: int, query_y: int = qy, query_x: int = qx) -> tuple[float, int]:
            y, x = divmod(candidate, width)
            dy, dx = abs(y - query_y), abs(x - query_x)
            return (max(dy, dx) if metric == np.inf else dy**metric + dx**metric, candidate)

        expected = min(live, key=key)
        answer, coordinates = index.nearest((qy, qx))
        assert answer == expected and coordinates == divmod(expected, width)


@pytest.mark.parametrize('metric', [1.0, 2.0, 3.0, np.inf])
@pytest.mark.parametrize('count_type', [np.int32, np.int64])
def test_full_tile_ties_and_distant_sparse_pixels(metric: float, count_type: StandardIntType) -> None:
    index = get_pixel_frontier_class(metric, instrument=True, count_type=count_type)(4096, 4096)
    for y in range(8):
        for x in range(8):
            index[y * 4096 + x] = (y, x)
    answer, _ = index.nearest((100, 100))
    assert answer == 7 * 4096 + 7
    for y in range(8):
        for x in range(8):
            index.remove(y * 4096 + x)
    index[0] = (0, 0)
    index[4096**2 - 1] = (4095, 4095)
    answer, _ = index.nearest((4095, 0))
    assert answer == 0


@pytest.mark.parametrize('metric', [1.0, 2.0, 3.0, np.inf])
@pytest.mark.parametrize('scan_factor', [0, 4096], ids=['tiles', 'packed'])
def test_ranked_spatial_search_matches_exhaustive_search(metric: float, scan_factor: int) -> None:
    height, width = 48, 48
    size = height * width
    nodes_by_rank = np.random.default_rng(893).permutation(size).astype(np.int32)
    ranks = np.argsort(nodes_by_rank).astype(np.int32)
    index = get_pixel_frontier_class(metric, ranked=True, scan_factor=scan_factor, instrument=True)(height, width)
    index.set_priorities(ranks, nodes_by_rank)
    # Two full tiles, an empty middle, and pixels tied across tile boundaries.
    live = {y * width + x for y in range(8) for x in (*range(8), *range(16, 24))} | {17 * width + 7, 17 * width + 9}
    for node in live:
        index[node] = divmod(node, width)

    def check(query: tuple[int, int]) -> int:
        def key(node: int) -> tuple[float, int]:
            y, x = divmod(node, width)
            dy, dx = abs(y - query[0]), abs(x - query[1])
            return (max(dy, dx) if metric == np.inf else dy**metric + dx**metric, int(at1(ranks, node)))

        expected = min(live, key=key)
        assert index.nearest(query) == (expected, divmod(expected, width))
        return expected

    for query in ((7, 8), (17, 8), (12, 11), (45, 45), (30, 2), (5, 13)):
        winner = check(query)
        index.remove(winner)
        live.remove(winner)
        check(query)
    if scan_factor:
        assert index.stats[8] > 0
    else:
        assert index.stats[8] == 0
