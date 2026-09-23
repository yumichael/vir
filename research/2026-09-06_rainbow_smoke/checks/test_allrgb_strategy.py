"""Check the new order's permutation and complementary-block semantics, with the usual optional JIT flag."""

from types import SimpleNamespace

import numpy as np
import pytest


@pytest.mark.parametrize('block', [1, 7, 4093])
@pytest.mark.parametrize('reverse', [False, True])
def test_complement_blocks(block, reverse):
    from allrgb_strategy import order_values

    colors = np.array(np.meshgrid(*([np.arange(4) / 3] * 3))).reshape(3, -1).T
    translations = SimpleNamespace(get=lambda _: SimpleNamespace(values=colors))
    spec = dict(kind='complement_blocks', block=block, pair_order='shuffle', reverse_partner=reverse)
    order = order_values(np.random.default_rng(913).permutation(len(colors)), translations, spec, 177)
    np.testing.assert_array_equal(np.sort(order), np.arange(len(colors)))
    for begin in range(0, len(colors) // 2, block):
        end = min(len(colors) // 2, begin + block)
        left, right = order[2 * begin : begin + end], order[begin + end : 2 * end]
        np.testing.assert_allclose(colors[left] + colors[right[::-1] if reverse else right], 1, atol=1e-15)
