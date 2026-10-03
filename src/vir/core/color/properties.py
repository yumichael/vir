from enum import Enum
from typing import override

import numpy as np
from numba import njit

from vir.core.base.meta import validate_instance
from vir.core.base.numeric_types import Array, Matrix, StandardFloat, Vector, at2
from vir.core.color.arrays import ColorArray
from vir.core.color.conversions import convert_colors
from vir.core.color.representations import ColorRepresentation, ColorVectorSpace

type ColorPropertyValues = Array[StandardFloat]


class ColorProperty(Enum):
    SRGB_CHROMA = "srgb_chroma"

    @override
    def __str__(self) -> str:
        return str(self.value)

    @property
    def vector_space(self) -> ColorVectorSpace:
        return _PROPERTY_DEFINITIONS[self][0]

    @property
    def canonical_representation(self) -> ColorRepresentation:
        return _PROPERTY_DEFINITIONS[self][1]


_PROPERTY_DEFINITIONS = {
    ColorProperty.SRGB_CHROMA: (ColorVectorSpace.SRGB, ColorRepresentation.SRGB),
}


@njit
def _get_srgb_chroma(rgb: Matrix[StandardFloat], output: Vector[StandardFloat]) -> None:
    for i in range(len(rgb)):
        r, g, b = at2(rgb, i, 0), at2(rgb, i, 1), at2(rgb, i, 2)
        if np.isnan(r) or np.isnan(g) or np.isnan(b):
            output[i] = np.nan
            continue

        maximum = max(r, g, b)
        minimum = min(r, g, b)
        output[i] = maximum - minimum


def get_color_property(colors: ColorArray, color_property: ColorProperty) -> ColorPropertyValues:
    validate_instance(colors, ColorArray, "colors must be a ColorArray")
    validate_instance(color_property, ColorProperty, "color_property must be a ColorProperty")

    canonical_colors = colors
    if colors.representation is not color_property.canonical_representation:
        canonical_colors = convert_colors(colors, color_property.canonical_representation)

    values = np.ascontiguousarray(canonical_colors.values).reshape(
        (-1, color_property.canonical_representation.dimension_count)
    )
    output = np.empty(colors.color_count, dtype=colors.dtype)

    if color_property is ColorProperty.SRGB_CHROMA:
        _get_srgb_chroma(values, output)
    else:  # pragma: no cover - every enum member must be dispatched above
        raise AssertionError(f"unhandled color property: {color_property}")  # pyright: ignore[reportUnreachable] -- Keep the runtime dispatch guard.

    return output.reshape(colors.color_shape)
