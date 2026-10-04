"""Palette visualization accepts NumPy dtypes independently of Numba support."""

import numpy as np
import pytest

from vir.core.base.numeric_types import Array
from vir.io.notebook import display


@pytest.mark.parametrize('dtype', [np.float16, object])
def test_random_colormap_accepts_numpy_only_dtypes(
    dtype: type[np.float16] | type[object], monkeypatch: pytest.MonkeyPatch
):
    images: list[Array[np.generic]] = []
    monkeypatch.setattr(display, 'view', images.append)
    values = np.array([[0, 1], [1, 0]], dtype=dtype)

    display.show_random_colormap(values, seed=19)

    colors = np.random.default_rng(19).random((2, 3))
    np.testing.assert_array_equal(images[0], colors[np.array([[0, 1], [1, 0]])])
