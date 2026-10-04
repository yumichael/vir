from collections.abc import Callable
from typing import Protocol, cast

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Colormap
from matplotlib.figure import Figure
from matplotlib.image import AxesImage

from vir.core.base.numeric_types import Array


class _ImageViewer(Protocol):
    figsize: tuple[float, float]

    def __call__(
        self,
        image: Array[np.generic],
        *,
        cmap: str | Colormap | None = None,
        figsize: tuple[float, float] | None = None,
    ) -> None: ...


def _configure_view(function: Callable[..., None]) -> _ImageViewer:
    viewer = cast(_ImageViewer, function)
    viewer.figsize = (10, 10)
    return viewer


@_configure_view
def view(
    image: Array[np.generic], *, cmap: str | Colormap | None = None, figsize: tuple[float, float] | None = None
) -> None:
    # Matplotlib's arbitrary artist keyword arguments are untyped; this adapter uses only documented arguments.
    figure = cast(Callable[..., Figure], plt.figure)
    imshow = cast(Callable[..., AxesImage], plt.imshow)
    axis = cast(Callable[..., tuple[float, float, float, float]], plt.axis)
    figure(figsize=view.figsize if figsize is None else figsize)
    imshow(image, cmap=cmap)
    axis('off')


def show_random_colormap(A: Array[np.generic], seed: int | None = None):
    array = np.asarray(A)
    values = np.unique(array)
    rng = np.random.default_rng(seed)
    colors = rng.random((len(values), 3))
    h, w = array.shape
    img = np.zeros((h, w, 3), dtype=float)
    for i in range(len(values)):
        img[np.equal(values[i], array)] = colors[i, :]  # pyright: ignore[reportAny] -- NumPy scalar/object values pass directly to the ufunc.
    view(img)
