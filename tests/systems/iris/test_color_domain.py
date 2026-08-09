import numpy as np
import pytest

from tori.core.color import ColorArray, ColorProperty, ColorRepresentation, convert_colors
from tori.systems.iris import ColorDomain, ColorVectorSpace, DigitsDomain, VectorArray


@pytest.mark.parametrize(
    ("vector_space", "coordinate_systems", "base_representation"),
    [
        (
            ColorVectorSpace.SRGB,
            ("rgb", "hsv", "htl"),
            ColorRepresentation.SRGB,
        ),
        (
            ColorVectorSpace.LINEAR_RGB,
            ("rgb",),
            ColorRepresentation.LINEAR_SRGB,
        ),
        (
            ColorVectorSpace.OKLAB,
            ("lab", "lch"),
            ColorRepresentation.OKLAB,
        ),
    ],
)
def test_color_domain_exposes_ordered_coordinate_bindings(vector_space, coordinate_systems, base_representation):
    assert ColorDomain.coordinate_system_names(vector_space) == coordinate_systems
    assert ColorDomain.base_coordinate_system_name(vector_space) == coordinate_systems[0]
    assert ColorDomain.representation(vector_space, coordinate_systems[0]) is base_representation


def test_color_domain_binds_iris_specific_htl_and_derived_chroma_names():
    assert ColorDomain.representation(ColorVectorSpace.SRGB, "htl") is ColorRepresentation.SRGB_HSL
    assert ColorDomain.derived_property(ColorVectorSpace.SRGB, "o") is ColorProperty.SRGB_CHROMA


@pytest.mark.parametrize(
    ("representation", "vector_space", "base_representation"),
    [
        (ColorRepresentation.SRGB, ColorVectorSpace.SRGB, ColorRepresentation.SRGB),
        (ColorRepresentation.SRGB_HSV, ColorVectorSpace.SRGB, ColorRepresentation.SRGB),
        (ColorRepresentation.SRGB_HSL, ColorVectorSpace.SRGB, ColorRepresentation.SRGB),
        (
            ColorRepresentation.LINEAR_SRGB,
            ColorVectorSpace.LINEAR_RGB,
            ColorRepresentation.LINEAR_SRGB,
        ),
        (ColorRepresentation.OKLAB, ColorVectorSpace.OKLAB, ColorRepresentation.OKLAB),
        (ColorRepresentation.OKLCH, ColorVectorSpace.OKLAB, ColorRepresentation.OKLAB),
    ],
)
def test_color_array_to_vector_array_maps_every_representation_to_iris_base_coordinates(
    representation, vector_space, base_representation
):
    srgb = ColorArray(
        np.array([[0.1, 0.3, 0.8], [0.9, 0.2, 0.4]], dtype=np.float32),
        ColorRepresentation.SRGB,
    )
    represented = convert_colors(srgb, representation)

    vectors = ColorDomain.to_vector_array(represented)
    expected = convert_colors(represented, base_representation)
    restored_colors = ColorDomain.to_color_array(vectors)

    assert vectors.vector_space is vector_space
    assert vectors.values.dtype == represented.dtype
    np.testing.assert_allclose(vectors.values, expected.values, rtol=2e-5, atol=2e-6)
    assert restored_colors.representation is base_representation
    assert np.shares_memory(restored_colors.values, vectors.values)
    assert np.shares_memory(vectors.values, represented.values) is representation.is_base


@pytest.mark.parametrize("target_vector_space", list(ColorVectorSpace))
def test_color_domain_converts_vector_arrays_between_base_vector_spaces(target_vector_space):
    values = np.array([[0.1, 0.3, 0.8], [0.9, 0.2, 0.4]], dtype=np.float64)
    vectors = VectorArray(values, ColorVectorSpace.SRGB)

    converted = ColorDomain.convert_vector_array(vectors, target_vector_space)
    target_representation = ColorDomain.representation(
        target_vector_space,
        ColorDomain.base_coordinate_system_name(target_vector_space),
    )
    expected = convert_colors(ColorArray(values, ColorRepresentation.SRGB), target_representation)

    assert converted.vector_space is target_vector_space
    np.testing.assert_allclose(converted.values, expected.values, rtol=1e-10, atol=1e-10)
    assert not np.shares_memory(converted.values, vectors.values)


def test_color_domain_reuses_core_alternate_coordinates_and_derived_properties():
    values = np.array([[0.1, 0.3, 0.8], [0.9, 0.2, 0.4]], dtype=np.float64)
    vectors = VectorArray(values, ColorVectorSpace.SRGB)

    htl = ColorDomain.to_color_representation(vectors, "htl")
    chroma = ColorDomain.get_derived_coordinate(vectors, "o")

    expected_htl = convert_colors(ColorArray(values, ColorRepresentation.SRGB), ColorRepresentation.SRGB_HSL)
    assert htl.representation is ColorRepresentation.SRGB_HSL
    np.testing.assert_allclose(htl.values, expected_htl.values, rtol=1e-14, atol=1e-14)
    np.testing.assert_allclose(chroma, np.max(values, axis=-1) - np.min(values, axis=-1))


def test_color_domain_boundary_rejects_ambiguous_shapes_domains_and_names():
    image = ColorArray(np.zeros((2, 2, 3), dtype=np.float64), ColorRepresentation.SRGB)
    digits = VectorArray(np.zeros((2, 3), dtype=np.float64), DigitsDomain.VectorSpace.TEN)
    float16_vectors = VectorArray(np.zeros((2, 3), dtype=np.float16), ColorVectorSpace.SRGB)

    with pytest.raises(TypeError, match="ColorArray"):
        ColorDomain.to_vector_array(image.values)
    with pytest.raises(ValueError, match="entry_count"):
        ColorDomain.to_vector_array(image)
    with pytest.raises(TypeError, match="VectorArray"):
        ColorDomain.to_color_array(image)
    with pytest.raises(ValueError, match="Color-domain"):
        ColorDomain.to_color_array(digits)
    with pytest.raises(TypeError, match="float32 or float64"):
        ColorDomain.to_color_array(float16_vectors)
    with pytest.raises(TypeError, match="Color-domain vector space"):
        ColorDomain.coordinate_system_names(DigitsDomain.VectorSpace.TEN)
    with pytest.raises(ValueError, match="unknown coordinate system"):
        ColorDomain.representation(ColorVectorSpace.SRGB, "hsl")
    with pytest.raises(ValueError, match="unknown derived coordinate"):
        ColorDomain.derived_property(ColorVectorSpace.OKLAB, "c")
