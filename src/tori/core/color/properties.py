from enum import Enum
from typing import Any

import numpy as np
from numba import njit
from numpy.typing import NDArray

from tori.core.color.arrays import ColorArray
from tori.core.color.conversions import convert_colors
from tori.core.color.representations import ColorRepresentation, ColorVectorSpace

type ColorPropertyValues = NDArray[np.floating[Any]]


class ColorProperty(Enum):
    SRGB_CHROMA = "srgb_chroma"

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
def _get_srgb_chroma(rgb, output):
    for i in range(len(rgb)):
        r, g, b = rgb[i]
        if np.isnan(r) or np.isnan(g) or np.isnan(b):
            output[i] = np.nan
            continue

        maximum = max(r, g, b)
        minimum = min(r, g, b)
        output[i] = maximum - minimum


def get_color_property(colors: ColorArray, color_property: ColorProperty) -> ColorPropertyValues:
    if not isinstance(colors, ColorArray):
        raise TypeError("colors must be a ColorArray")
    if not isinstance(color_property, ColorProperty):
        raise TypeError("color_property must be a ColorProperty")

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
        raise AssertionError(f"unhandled color property: {color_property}")

    return output.reshape(colors.color_shape)
