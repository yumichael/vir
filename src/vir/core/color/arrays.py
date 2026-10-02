from dataclasses import dataclass
from math import prod

import numpy as np

from vir.core.base.meta import validate_instance
from vir.core.base.numeric_types import Array, StandardFloat
from vir.core.color.representations import ColorCoordinateSystem, ColorRepresentation, ColorVectorSpace

type ColorValues = Array[StandardFloat]

_COLOR_DTYPES = frozenset((np.dtype(np.float32), np.dtype(np.float64)))


@dataclass(frozen=True, slots=True, eq=False)
class ColorArray:
    values: ColorValues
    representation: ColorRepresentation

    def __post_init__(self) -> None:
        validate_instance(self.values, np.ndarray, "values must be a NumPy array")
        if self.values.ndim == 0 or self.values.shape[-1] != 3:
            raise ValueError("values must have shape (..., 3)")
        if self.values.dtype not in _COLOR_DTYPES:
            raise TypeError(f"values must have dtype float32 or float64, got {self.values.dtype}")
        validate_instance(self.representation, ColorRepresentation, "representation must be a ColorRepresentation")

    @property
    def color_shape(self) -> tuple[int, ...]:
        return self.values.shape[:-1]

    @property
    def color_count(self) -> int:
        return prod(self.color_shape)

    @property
    def dtype(self) -> np.dtype[StandardFloat]:
        return self.values.dtype

    @property
    def vector_space(self) -> ColorVectorSpace:
        return self.representation.vector_space

    @property
    def coordinate_system(self) -> ColorCoordinateSystem:
        return self.representation.coordinate_system
