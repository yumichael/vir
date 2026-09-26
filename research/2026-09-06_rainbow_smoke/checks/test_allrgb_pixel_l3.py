"""Check cubed-distance ordering, exact ties, mutations and the largest supported coordinates."""

import numpy as np
import pytest


@pytest.mark.parametrize('scan_factor', [0, 32])
@pytest.mark.parametrize('shape', [(17, 31), (4096, 4096)])
def test_cubed_canvas_queries(scan_factor, shape):
    from allrgb_pixel_l3 import pixel_class

    height, width = shape
    index = pixel_class(scan_factor)(height, width)
    rng = np.random.default_rng(991)
    labels = set(rng.choice(height * width, size=80, replace=False).tolist())
    labels.update((0, width - 1, (height - 1) * width, height * width - 1))
    for label in labels:
        index[label] = np.array(divmod(label, width), np.int32)
    for step in range(32):
        query = np.array([rng.integers(height), rng.integers(width)], np.int32)

        def key(label, query=query):
            y, x = divmod(label, width)
            return abs(y - int(query[0])) ** 3 + abs(x - int(query[1])) ** 3, label

        actual, point = index.nearest_lp(query, 3.0)
        assert actual == min(labels, key=key)
        assert tuple(point) == divmod(actual, width)
        if step % 2:
            index.remove(actual)
            labels.remove(actual)


@pytest.mark.parametrize('scan_factor', [0, 32])
def test_equal_cubes_and_local_search_sentinel(scan_factor):
    from allrgb_pixel_l3 import pixel_class

    index = pixel_class(scan_factor)(16, 16)
    # 1**3 + 12**3 == 9**3 + 10**3: different coordinate pairs must retain the smallest-label tie.
    index[154] = np.array([9, 10], np.int32)
    index[28] = np.array([1, 12], np.int32)
    assert index.nearest_lp(np.zeros(2, np.int32), 3.0)[0] == 28
    index.remove(28)
    assert index.nearest_lp(np.zeros(2, np.int32), 3.0)[0] == 154

    # One fully occupied tile exercises the direct full-mask answer and the no-remaining-region sentinel.
    tile = pixel_class(scan_factor)(8, 8)
    for label in range(64):
        tile[label] = np.array(divmod(label, 8), np.int32)
    assert tile.nearest_lp(np.array([7, 7], np.int32), 3.0)[0] == 63
    assert (2 * 4095**3 << 24) + 4096**2 - 1 < 2**62
