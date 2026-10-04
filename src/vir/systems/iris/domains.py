from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING, cast, override

import numpy as np
from numpy.typing import DTypeLike

from vir.core.base.meta import validate_instance
from vir.core.base.numeric_types import Matrix, StandardFloat
from vir.core.color import (
    ColorArray,
    ColorProperty,
    ColorPropertyValues,
    ColorRepresentation,
    convert_colors,
    get_color_property,
)
from vir.core.color.arrays import ColorValues

if TYPE_CHECKING:
    from vir.systems.iris.arrays import VectorArray


from vir.systems.iris.contracts import VectorSpaceTag as VectorSpaceTag


class _ThreeDimensionalVectorSpace(Enum):
    @property
    def source_name(self) -> str:
        return cast(str, self.value)

    @property
    def dimension_count(self) -> int:
        return 3

    @override
    def __str__(self) -> str:
        return self.source_name


class ColorVectorSpace(_ThreeDimensionalVectorSpace):
    SRGB = "s"
    SUBTRACTIVE_SRGB = "ss"
    LINEAR_RGB = "lin"
    OKLAB = "ok"


@dataclass(frozen=True, slots=True)
class _ColorVectorSpaceBinding:
    coordinate_systems: tuple[tuple[str, ColorRepresentation], ...]
    derived_coordinates: tuple[tuple[str, ColorProperty], ...] = ()

    @property
    def base_coordinate_system(self) -> tuple[str, ColorRepresentation]:
        return self.coordinate_systems[0]


@dataclass(frozen=True, slots=True)
class ColorHelperValue:
    """One constant in the Iris Color domain scope, named by its `.`-prefixed source form."""

    name: str
    vector_space: ColorVectorSpace
    coordinate_system: str
    coordinates: tuple[float, float, float]


def _rebase(
    coordinate_systems: tuple[tuple[str, ColorRepresentation], ...], base_name: str
) -> tuple[tuple[str, ColorRepresentation], ...]:
    base = next(entry for entry in coordinate_systems if entry[0] == base_name)
    return (base, *(entry for entry in coordinate_systems if entry[0] != base_name))


# `s` and `ss` hold the same colors under the same four coord systems and differ only in
# registration order, so the subtractive space rebases one shared tuple onto `cmy`.
_ENCODED_SRGB_COORDINATE_SYSTEMS = (
    ("rgb", ColorRepresentation.SRGB),
    ("cmy", ColorRepresentation.SRGB_CMY),
    ("hsv", ColorRepresentation.SRGB_HSV),
    ("htl", ColorRepresentation.SRGB_HSL),
)
_ENCODED_SRGB_DERIVED_COORDINATES = (("o", ColorProperty.SRGB_CHROMA),)

_COLOR_VECTOR_SPACE_BINDINGS = {
    ColorVectorSpace.SRGB: _ColorVectorSpaceBinding(
        coordinate_systems=_ENCODED_SRGB_COORDINATE_SYSTEMS,
        derived_coordinates=_ENCODED_SRGB_DERIVED_COORDINATES,
    ),
    ColorVectorSpace.SUBTRACTIVE_SRGB: _ColorVectorSpaceBinding(
        coordinate_systems=_rebase(_ENCODED_SRGB_COORDINATE_SYSTEMS, "cmy"),
        derived_coordinates=_ENCODED_SRGB_DERIVED_COORDINATES,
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

_COLOR_HELPER_VALUES = {
    f".{name}": ColorHelperValue(f".{name}", ColorVectorSpace.SRGB, "rgb", coordinates)
    for name, coordinates in (
        ("k", (0.0, 0.0, 0.0)),
        ("r", (1.0, 0.0, 0.0)),
        ("g", (0.0, 1.0, 0.0)),
        ("b", (0.0, 0.0, 1.0)),
        ("c", (0.0, 1.0, 1.0)),
        ("m", (1.0, 0.0, 1.0)),
        ("y", (1.0, 1.0, 0.0)),
        ("w", (1.0, 1.0, 1.0)),
        ("n", (0.5, 0.5, 0.5)),
    )
}


def _build_color_representation_bindings() -> dict[ColorRepresentation, tuple[ColorVectorSpace, str]]:
    """Map each core representation to the Iris space that owns it as a base, else to its first registrant."""
    bindings: dict[ColorRepresentation, tuple[ColorVectorSpace, str]] = {}
    for vector_space, binding in _COLOR_VECTOR_SPACE_BINDINGS.items():
        names = tuple(name for name, _ in binding.coordinate_systems)
        representations = tuple(representation for _, representation in binding.coordinate_systems)
        if len(set(names)) != len(names) or len(set(representations)) != len(representations):
            raise AssertionError(f"Iris color space {vector_space} registers a coord system more than once")
        coordinate_system, representation = binding.base_coordinate_system
        if representation in bindings:
            raise AssertionError("two Iris color spaces share a base representation")
        bindings[representation] = (vector_space, coordinate_system)
    for vector_space, binding in _COLOR_VECTOR_SPACE_BINDINGS.items():
        for coordinate_system, representation in binding.coordinate_systems:
            bindings.setdefault(representation, (vector_space, coordinate_system))
    return bindings


_COLOR_REPRESENTATION_BINDINGS = _build_color_representation_bindings()

if frozenset(_COLOR_REPRESENTATION_BINDINGS) != frozenset(ColorRepresentation):
    raise AssertionError("the Iris Color domain must bind every core color representation")


class DigitsVectorSpace(_ThreeDimensionalVectorSpace):
    TEN = "ten"
    STEN = "sten"


class ColorDomain:
    VectorSpace: type[ColorVectorSpace] = ColorVectorSpace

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
        validate_instance(coordinate_system, str, "coordinate_system must be a string")
        for name, representation in binding.coordinate_systems:
            if name == coordinate_system:
                return representation
        raise ValueError(f"unknown coordinate system {coordinate_system!r} for Iris color space {vector_space}")

    @staticmethod
    def derived_property(vector_space: ColorVectorSpace, coordinate: str) -> ColorProperty:
        binding = _get_color_vector_space_binding(vector_space)
        validate_instance(coordinate, str, "coordinate must be a string")
        for name, color_property in binding.derived_coordinates:
            if name == coordinate:
                return color_property
        raise ValueError(f"unknown derived coordinate {coordinate!r} for Iris color space {vector_space}")

    @staticmethod
    def helper_value_names() -> tuple[str, ...]:
        return tuple(_COLOR_HELPER_VALUES)

    @staticmethod
    def helper_value(name: str) -> ColorHelperValue:
        validate_instance(name, str, "name must be a string")
        try:
            return _COLOR_HELPER_VALUES[name]
        except KeyError:
            raise ValueError(f"unknown Iris Color-domain helper value {name!r}") from None

    @staticmethod
    def helper_value_vectors(name: str, *, dtype: DTypeLike = np.float64) -> VectorArray:
        """Materialize a domain-scope helper value as a one-entry array in its own space's base coords."""
        from vir.systems.iris.arrays import VectorArray

        definition = ColorDomain.helper_value(name)
        representation = ColorDomain.representation(definition.vector_space, definition.coordinate_system)
        base_representation = _get_color_vector_space_binding(definition.vector_space).base_coordinate_system[1]
        colors = ColorArray(np.array([definition.coordinates], dtype=dtype), representation)
        if representation is not base_representation:
            colors = convert_colors(colors, base_representation)
        # A single coordinate row is rank 2; ColorArray validates dtype and conversion preserves shape.
        return VectorArray(cast(Matrix[StandardFloat], colors.values), definition.vector_space)

    @staticmethod
    def to_vector_array(colors: ColorArray) -> VectorArray:
        from vir.systems.iris.arrays import VectorArray

        validate_instance(colors, ColorArray, "colors must be a ColorArray")
        if colors.values.ndim != 2:
            raise ValueError("colors must have shape (entry_count, 3) at the Iris boundary")

        vector_space, _ = _COLOR_REPRESENTATION_BINDINGS[colors.representation]
        base_representation = _COLOR_VECTOR_SPACE_BINDINGS[vector_space].base_coordinate_system[1]
        base_colors = (
            colors if colors.representation is base_representation else convert_colors(colors, base_representation)
        )
        # The boundary above checks rank 2; ColorArray validates dtype and conversion preserves shape.
        return VectorArray(cast(Matrix[StandardFloat], base_colors.values), vector_space)

    @staticmethod
    def to_color_array(vectors: VectorArray) -> ColorArray:
        from vir.systems.iris.arrays import VectorArray

        validate_instance(vectors, VectorArray, "vectors must be a VectorArray")
        if not isinstance(vectors.vector_space, ColorVectorSpace):
            raise ValueError("vectors must use an Iris Color-domain vector space")
        representation = _COLOR_VECTOR_SPACE_BINDINGS[vectors.vector_space].base_coordinate_system[1]
        # ColorArray validates the narrower float32/float64 dtype at this boundary.
        return ColorArray(cast(ColorValues, vectors.values), representation)

    @staticmethod
    def convert_vector_array(vectors: VectorArray, vector_space: ColorVectorSpace) -> VectorArray:
        from vir.systems.iris.arrays import VectorArray

        target_representation = _get_color_vector_space_binding(vector_space).base_coordinate_system[1]
        source_colors = ColorDomain.to_color_array(vectors)
        assert isinstance(vectors.vector_space, ColorVectorSpace)
        converted = convert_colors(source_colors, target_representation)
        # VectorArray is rank 2; to_color_array validates float32/float64 and conversion preserves shape.
        return VectorArray(cast(Matrix[StandardFloat], converted.values), vector_space)

    @staticmethod
    def to_color_representation(vectors: VectorArray, coordinate_system: str) -> ColorArray:
        source_colors = ColorDomain.to_color_array(vectors)
        assert isinstance(vectors.vector_space, ColorVectorSpace)
        target_representation = ColorDomain.representation(vectors.vector_space, coordinate_system)
        return convert_colors(source_colors, target_representation)

    @staticmethod
    def get_derived_coordinate(vectors: VectorArray, coordinate: str) -> ColorPropertyValues:
        source_colors = ColorDomain.to_color_array(vectors)
        assert isinstance(vectors.vector_space, ColorVectorSpace)
        color_property = ColorDomain.derived_property(vectors.vector_space, coordinate)
        return get_color_property(source_colors, color_property)


class DigitsDomain:
    VectorSpace: type[DigitsVectorSpace] = DigitsVectorSpace


def _get_color_vector_space_binding(vector_space: ColorVectorSpace) -> _ColorVectorSpaceBinding:
    validate_instance(vector_space, ColorVectorSpace, "vector_space must be an Iris Color-domain vector space")
    return _COLOR_VECTOR_SPACE_BINDINGS[vector_space]
