from enum import Enum
from typing import cast, override


class _StringEnum(Enum):
    @override
    def __str__(self) -> str:
        return cast(str, self.value)


class ColorCoordinateSystem(_StringEnum):
    RGB = "rgb"
    CMY = "cmy"
    HSV = "hsv"
    HSL = "hsl"
    LAB = "lab"
    LCH = "lch"

    @property
    def channel_names(self) -> tuple[str, str, str]:
        first, second, third = self.value
        return first, second, third

    @property
    def dimension_count(self) -> int:
        return len(self.channel_names)


class ColorVectorSpace(_StringEnum):
    SRGB = "srgb"
    LINEAR_SRGB = "linear_srgb"
    OKLAB = "oklab"

    @property
    def base_coordinate_system(self) -> ColorCoordinateSystem:
        if self is ColorVectorSpace.OKLAB:
            return ColorCoordinateSystem.LAB
        return ColorCoordinateSystem.RGB

    @property
    def dimension_count(self) -> int:
        return 3


class ColorRepresentation(_StringEnum):
    SRGB = "srgb"
    SRGB_CMY = "srgb_cmy"
    SRGB_HSV = "srgb_hsv"
    SRGB_HSL = "srgb_hsl"
    LINEAR_SRGB = "linear_srgb"
    OKLAB = "oklab"
    OKLCH = "oklch"

    @property
    def vector_space(self) -> ColorVectorSpace:
        return _REPRESENTATION_PARTS[self][0]

    @property
    def coordinate_system(self) -> ColorCoordinateSystem:
        return _REPRESENTATION_PARTS[self][1]

    @property
    def channel_names(self) -> tuple[str, str, str]:
        return self.coordinate_system.channel_names

    @property
    def dimension_count(self) -> int:
        return self.vector_space.dimension_count

    @property
    def is_base(self) -> bool:
        return self.coordinate_system is self.vector_space.base_coordinate_system


_REPRESENTATION_PARTS = {
    ColorRepresentation.SRGB: (ColorVectorSpace.SRGB, ColorCoordinateSystem.RGB),
    ColorRepresentation.SRGB_CMY: (ColorVectorSpace.SRGB, ColorCoordinateSystem.CMY),
    ColorRepresentation.SRGB_HSV: (ColorVectorSpace.SRGB, ColorCoordinateSystem.HSV),
    ColorRepresentation.SRGB_HSL: (ColorVectorSpace.SRGB, ColorCoordinateSystem.HSL),
    ColorRepresentation.LINEAR_SRGB: (ColorVectorSpace.LINEAR_SRGB, ColorCoordinateSystem.RGB),
    ColorRepresentation.OKLAB: (ColorVectorSpace.OKLAB, ColorCoordinateSystem.LAB),
    ColorRepresentation.OKLCH: (ColorVectorSpace.OKLAB, ColorCoordinateSystem.LCH),
}
