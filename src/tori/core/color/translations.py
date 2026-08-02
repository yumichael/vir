from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray

from tori.core.color.arrays import ColorArray
from tori.core.color.color_utilities import format_image_255
from tori.core.color.conversions import convert_colors
from tori.core.color.representations import ColorRepresentation


@dataclass
class ColorTranslations:
    colors: ColorArray
    rgb_uint8: NDArray[np.uint8] | None = None
    _representations: dict[ColorRepresentation, ColorArray] = field(init=False, repr=False)

    def __post_init__(self):
        if not isinstance(self.colors, ColorArray):
            raise TypeError("colors must be a ColorArray")
        srgb = (
            self.colors
            if self.colors.representation is ColorRepresentation.SRGB
            else convert_colors(self.colors, ColorRepresentation.SRGB)
        )
        if self.rgb_uint8 is None:
            self.rgb_uint8 = format_image_255(srgb.values)
        elif not isinstance(self.rgb_uint8, np.ndarray) or self.rgb_uint8.dtype != np.dtype(np.uint8):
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
