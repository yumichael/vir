from enum import Enum
from typing import Protocol, runtime_checkable


@runtime_checkable
class VectorSpaceTag(Protocol):
    @property
    def source_name(self) -> str: ...

    @property
    def dimension_count(self) -> int: ...


class _ThreeDimensionalVectorSpace(Enum):
    @property
    def source_name(self) -> str:
        return str(self.value)

    @property
    def dimension_count(self) -> int:
        return 3

    def __str__(self) -> str:
        return self.source_name


class ColorVectorSpace(_ThreeDimensionalVectorSpace):
    SRGB = "s"
    LINEAR_RGB = "lin"
    OKLAB = "ok"


class DigitsVectorSpace(_ThreeDimensionalVectorSpace):
    TEN = "ten"
    STEN = "sten"


class ColorDomain:
    VectorSpace = ColorVectorSpace


class DigitsDomain:
    VectorSpace = DigitsVectorSpace
