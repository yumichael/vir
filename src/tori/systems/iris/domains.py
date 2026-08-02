from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from tori.core.color import (
    ColorArray,
    ColorProperty,
    ColorPropertyValues,
    ColorRepresentation,
    convert_colors,
    get_color_property,
)

if TYPE_CHECKING:
    from tori.systems.iris.arrays import VectorArray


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


@dataclass(frozen=True, slots=True)
class _ColorVectorSpaceBinding:
    coordinate_systems: tuple[tuple[str, ColorRepresentation], ...]
    derived_coordinates: tuple[tuple[str, ColorProperty], ...] = ()

    @property
    def base_coordinate_system(self) -> tuple[str, ColorRepresentation]:
        return self.coordinate_systems[0]


_COLOR_VECTOR_SPACE_BINDINGS = {
    ColorVectorSpace.SRGB: _ColorVectorSpaceBinding(
        coordinate_systems=(
            ("rgb", ColorRepresentation.SRGB),
            ("hsv", ColorRepresentation.SRGB_HSV),
            ("htl", ColorRepresentation.SRGB_HSL),
        ),
        derived_coordinates=(("c", ColorProperty.SRGB_CHROMA),),
    ),
    ColorVectorSpace.LINEAR_RGB: _ColorVectorSpaceBinding(
        coordinate_systems=(("rgb", ColorRepresentation.LINEAR_SRGB),),
    ),
    ColorVectorSpace.OKLAB: _ColorVectorSpaceBinding(
        coordinate_systems=(
            ("lab", ColorRepresentation.OKLAB),
            ("lch", ColorRepresentation.OKLCH),
        ),
    ),
}

_COLOR_REPRESENTATION_BINDINGS = {
    representation: (vector_space, coordinate_system)
    for vector_space, binding in _COLOR_VECTOR_SPACE_BINDINGS.items()
    for coordinate_system, representation in binding.coordinate_systems
}

if len(_COLOR_REPRESENTATION_BINDINGS) != sum(
    len(binding.coordinate_systems) for binding in _COLOR_VECTOR_SPACE_BINDINGS.values()
):
    raise AssertionError("an Iris Color-domain representation is bound more than once")
if frozenset(_COLOR_REPRESENTATION_BINDINGS) != frozenset(ColorRepresentation):
    raise AssertionError("the Iris Color domain must bind every core color representation exactly once")


class DigitsVectorSpace(_ThreeDimensionalVectorSpace):
    TEN = "ten"
    STEN = "sten"


class ColorDomain:
    VectorSpace = ColorVectorSpace

    @staticmethod
    def coordinate_system_names(vector_space: ColorVectorSpace) -> tuple[str, ...]:
        binding = _get_color_vector_space_binding(vector_space)
        return tuple(name for name, _ in binding.coordinate_systems)

    @staticmethod
    def base_coordinate_system_name(vector_space: ColorVectorSpace) -> str:
        return _get_color_vector_space_binding(vector_space).base_coordinate_system[0]

    @staticmethod
    def representation(vector_space: ColorVectorSpace, coordinate_system: str) -> ColorRepresentation:
        binding = _get_color_vector_space_binding(vector_space)
        if not isinstance(coordinate_system, str):
            raise TypeError("coordinate_system must be a string")
        for name, representation in binding.coordinate_systems:
            if name == coordinate_system:
                return representation
        raise ValueError(f"unknown coordinate system {coordinate_system!r} for Iris color space {vector_space}")

    @staticmethod
    def derived_property(vector_space: ColorVectorSpace, coordinate: str) -> ColorProperty:
        binding = _get_color_vector_space_binding(vector_space)
        if not isinstance(coordinate, str):
            raise TypeError("coordinate must be a string")
        for name, color_property in binding.derived_coordinates:
            if name == coordinate:
                return color_property
        raise ValueError(f"unknown derived coordinate {coordinate!r} for Iris color space {vector_space}")

    @staticmethod
    def to_vector_array(colors: ColorArray) -> VectorArray:
        from tori.systems.iris.arrays import VectorArray

        if not isinstance(colors, ColorArray):
            raise TypeError("colors must be a ColorArray")
        if colors.values.ndim != 2:
            raise ValueError("colors must have shape (entry_count, 3) at the Iris boundary")

        vector_space, _ = _COLOR_REPRESENTATION_BINDINGS[colors.representation]
        base_representation = _COLOR_VECTOR_SPACE_BINDINGS[vector_space].base_coordinate_system[1]
        base_colors = (
            colors if colors.representation is base_representation else convert_colors(colors, base_representation)
        )
        return VectorArray(base_colors.values, vector_space)

    @staticmethod
    def to_color_array(vectors: VectorArray) -> ColorArray:
        from tori.systems.iris.arrays import VectorArray

        if not isinstance(vectors, VectorArray):
            raise TypeError("vectors must be a VectorArray")
        if not isinstance(vectors.vector_space, ColorVectorSpace):
            raise ValueError("vectors must use an Iris Color-domain vector space")
        representation = _COLOR_VECTOR_SPACE_BINDINGS[vectors.vector_space].base_coordinate_system[1]
        return ColorArray(vectors.values, representation)

    @staticmethod
    def convert_vector_array(vectors: VectorArray, vector_space: ColorVectorSpace) -> VectorArray:
        from tori.systems.iris.arrays import VectorArray

        target_representation = _get_color_vector_space_binding(vector_space).base_coordinate_system[1]
        source_colors = ColorDomain.to_color_array(vectors)
        converted = convert_colors(source_colors, target_representation)
        return VectorArray(converted.values, vector_space)

    @staticmethod
    def to_color_representation(vectors: VectorArray, coordinate_system: str) -> ColorArray:
        source_colors = ColorDomain.to_color_array(vectors)
        target_representation = ColorDomain.representation(vectors.vector_space, coordinate_system)
        return convert_colors(source_colors, target_representation)

    @staticmethod
    def get_derived_coordinate(vectors: VectorArray, coordinate: str) -> ColorPropertyValues:
        source_colors = ColorDomain.to_color_array(vectors)
        color_property = ColorDomain.derived_property(vectors.vector_space, coordinate)
        return get_color_property(source_colors, color_property)


class DigitsDomain:
    VectorSpace = DigitsVectorSpace


def _get_color_vector_space_binding(vector_space: ColorVectorSpace) -> _ColorVectorSpaceBinding:
    if not isinstance(vector_space, ColorVectorSpace):
        raise TypeError("vector_space must be an Iris Color-domain vector space")
    return _COLOR_VECTOR_SPACE_BINDINGS[vector_space]
