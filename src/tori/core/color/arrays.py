from dataclasses import dataclass
from math import prod
from typing import Any

import numpy as np
from numpy.typing import NDArray

from tori.core.color.representations import ColorCoordinateSystem, ColorRepresentation, ColorVectorSpace

type ColorValues = NDArray[np.floating[Any]]

_COLOR_DTYPES = frozenset((np.dtype(np.float32), np.dtype(np.float64)))


@dataclass(frozen=True, slots=True, eq=False)
class ColorArray:
    values: ColorValues
    representation: ColorRepresentation

    def __post_init__(self) -> None:
        if not isinstance(self.values, np.ndarray):
            raise TypeError("values must be a NumPy array")
        if self.values.ndim == 0 or self.values.shape[-1] != 3:
            raise ValueError("values must have shape (..., 3)")
        if self.values.dtype not in _COLOR_DTYPES:
            raise TypeError(f"values must have dtype float32 or float64, got {self.values.dtype}")
        if not isinstance(self.representation, ColorRepresentation):
            raise TypeError("representation must be a ColorRepresentation")

    @property
    def color_shape(self) -> tuple[int, ...]:
        return self.values.shape[:-1]

    @property
    def color_count(self) -> int:
        return prod(self.color_shape)

    @property
    def dtype(self) -> np.dtype[Any]:
        return self.values.dtype

    @property
    def vector_space(self) -> ColorVectorSpace:
        return self.representation.vector_space

    @property
    def coordinate_system(self) -> ColorCoordinateSystem:
        return self.representation.coordinate_system
