from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from vir.core.base.meta import validate_instance
from vir.core.color.arrays import ColorArray
from vir.core.color.color_utilities import format_image_255
from vir.core.color.conversions import convert_colors
from vir.core.color.representations import ColorRepresentation


@dataclass
class ColorTranslations:
    colors: ColorArray
    rgb_uint8: NDArray[np.uint8] | None = None
    _representations: dict[ColorRepresentation, ColorArray] = field(init=False, repr=False)

    def __post_init__(self):
        validate_instance(self.colors, ColorArray, "colors must be a ColorArray")
        srgb = (
            self.colors
            if self.colors.representation is ColorRepresentation.SRGB
            else convert_colors(self.colors, ColorRepresentation.SRGB)
        )
        if self.rgb_uint8 is None:
            self.rgb_uint8 = format_image_255(srgb.values)
        validate_instance(self.rgb_uint8, np.ndarray, "rgb_uint8 must be a uint8 NumPy array")
        if self.rgb_uint8.dtype != np.dtype(np.uint8):
            raise TypeError("rgb_uint8 must be a uint8 NumPy array")
        if self.rgb_uint8.shape != self.colors.values.shape:
            raise ValueError("rgb_uint8 and colors must have the same shape")
        self._representations = {
            self.colors.representation: self.colors,
            ColorRepresentation.SRGB: srgb,
        }

    @property
    def srgb(self) -> ColorArray:
        return self.get(ColorRepresentation.SRGB)

    def get(self, representation: ColorRepresentation) -> ColorArray:
        colors = self._representations.get(representation)
        if colors is None:
            colors = convert_colors(self.colors, representation)
            self._representations[representation] = colors
        return colors
