import numpy as np
import pytest

from tests.typing_support import runtime_checked
from vir.core.color import ColorArray, ColorProperty, ColorRepresentation, convert_colors
from vir.systems.iris import ColorDomain, ColorVectorSpace, DigitsDomain, VectorArray


@pytest.mark.parametrize(
    ("vector_space", "coordinate_systems", "base_representation"),
    [
        (
            ColorVectorSpace.SRGB,
            ("rgb", "cmy", "hsv", "htl"),
            ColorRepresentation.SRGB,
        ),
        (
            ColorVectorSpace.SUBTRACTIVE_SRGB,
            ("cmy", "rgb", "hsv", "htl"),
            ColorRepresentation.SRGB_CMY,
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
def test_color_domain_exposes_ordered_coordinate_bindings(
    vector_space: ColorVectorSpace,
    coordinate_systems: tuple[str, str, str, str] | tuple[str] | tuple[str, str],
    base_representation: ColorRepresentation,
):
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
        (
            ColorRepresentation.SRGB_CMY,
            ColorVectorSpace.SUBTRACTIVE_SRGB,
            ColorRepresentation.SRGB_CMY,
        ),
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
    representation: ColorRepresentation, vector_space: ColorVectorSpace, base_representation: ColorRepresentation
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
    # Storage passes through exactly when the representation is already the Iris space's base,
    # which is not the same question as core's `is_base`: `SRGB_CMY` is base for `ss`, not for core sRGB.
    assert np.shares_memory(vectors.values, represented.values) is (representation is base_representation)


@pytest.mark.parametrize("target_vector_space", list(ColorVectorSpace))
def test_color_domain_converts_vector_arrays_between_base_vector_spaces(target_vector_space: ColorVectorSpace):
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


def test_subtractive_space_holds_the_same_colors_and_only_rebases_the_arithmetic_triple():
    values = np.array([[0.1, 0.3, 0.8], [0.9, 0.2, 0.4]], dtype=np.float64)
    vectors = VectorArray(values, ColorVectorSpace.SRGB)

    subtractive = ColorDomain.convert_vector_array(vectors, ColorVectorSpace.SUBTRACTIVE_SRGB)
    restored = ColorDomain.convert_vector_array(subtractive, ColorVectorSpace.SRGB)

    # The base triple is complemented, so componentwise work sees cyan, magenta, and yellow.
    np.testing.assert_allclose(subtractive.values, 1.0 - values, rtol=0, atol=0)
    np.testing.assert_allclose(restored.values, values, rtol=1e-15, atol=1e-15)

    # Every coord letter still reads the same quantity of the same color in either space.
    for coordinate_system in ("rgb", "hsv", "htl"):
        np.testing.assert_allclose(
            ColorDomain.to_color_representation(subtractive, coordinate_system).values,
            ColorDomain.to_color_representation(vectors, coordinate_system).values,
            rtol=1e-15,
            atol=1e-15,
        )
    np.testing.assert_allclose(
        ColorDomain.get_derived_coordinate(subtractive, "o"),
        ColorDomain.get_derived_coordinate(vectors, "o"),
        rtol=1e-15,
        atol=1e-15,
    )


def test_cmy_coord_system_is_the_complement_of_rgb_in_both_encoded_spaces():
    values = np.array([[0.0, 0.5, 1.0]], dtype=np.float64)

    for vector_space in (ColorVectorSpace.SRGB, ColorVectorSpace.SUBTRACTIVE_SRGB):
        vectors = ColorDomain.convert_vector_array(VectorArray(values, ColorVectorSpace.SRGB), vector_space)
        cmy = ColorDomain.to_color_representation(vectors, "cmy")
        rgb = ColorDomain.to_color_representation(vectors, "rgb")

        assert cmy.representation is ColorRepresentation.SRGB_CMY
        np.testing.assert_allclose(cmy.values, 1.0 - rgb.values, rtol=1e-15, atol=1e-15)


@pytest.mark.parametrize(
    ("name", "srgb_coordinates"),
    [
        (".k", (0.0, 0.0, 0.0)),
        (".r", (1.0, 0.0, 0.0)),
        (".g", (0.0, 1.0, 0.0)),
        (".b", (0.0, 0.0, 1.0)),
        (".c", (0.0, 1.0, 1.0)),
        (".m", (1.0, 0.0, 1.0)),
        (".y", (1.0, 1.0, 0.0)),
        (".w", (1.0, 1.0, 1.0)),
        (".n", (0.5, 0.5, 0.5)),
    ],
)
def test_color_domain_scope_supplies_the_srgb_cube_corners_and_its_center(
    name: str, srgb_coordinates: tuple[float, float, float]
):
    assert name in ColorDomain.helper_value_names()

    definition = ColorDomain.helper_value(name)
    assert definition.vector_space is ColorVectorSpace.SRGB
    assert definition.coordinate_system == "rgb"
    assert definition.coordinates == srgb_coordinates

    vectors = ColorDomain.helper_value_vectors(name)
    assert vectors.vector_space is ColorVectorSpace.SRGB
    np.testing.assert_array_equal(vectors.values, np.array([srgb_coordinates], dtype=np.float64))

    # A reference from another Color space maps like any other tagged vector.
    subtractive = ColorDomain.convert_vector_array(vectors, ColorVectorSpace.SUBTRACTIVE_SRGB)
    np.testing.assert_allclose(subtractive.values, 1.0 - np.array([srgb_coordinates]), rtol=0, atol=0)


def test_color_domain_scope_names_are_dot_prefixed_and_unknown_names_are_rejected():
    names = ColorDomain.helper_value_names()

    assert len(names) == 9
    assert all(name.startswith(".") and len(name) == 2 for name in names)
    assert ColorDomain.helper_value_vectors(".n", dtype=np.float32).values.dtype == np.float32
    with pytest.raises(ValueError, match="unknown Iris Color-domain helper value"):
        _ = ColorDomain.helper_value("r")
    with pytest.raises(TypeError, match="name must be a string"):
        _ = runtime_checked(ColorDomain.helper_value)(None)


def test_color_domain_boundary_rejects_ambiguous_shapes_domains_and_names():
    image = ColorArray(np.zeros((2, 2, 3), dtype=np.float64), ColorRepresentation.SRGB)
    digits = VectorArray(np.zeros((2, 3), dtype=np.float64), DigitsDomain.VectorSpace.TEN)
    float16_vectors = VectorArray(np.zeros((2, 3), dtype=np.float16), ColorVectorSpace.SRGB)

    with pytest.raises(TypeError, match="ColorArray"):
        _ = runtime_checked(ColorDomain.to_vector_array)(image.values)
    with pytest.raises(ValueError, match="entry_count"):
        _ = ColorDomain.to_vector_array(image)
    with pytest.raises(TypeError, match="VectorArray"):
        _ = runtime_checked(ColorDomain.to_color_array)(image)
    with pytest.raises(ValueError, match="Color-domain"):
        _ = ColorDomain.to_color_array(digits)
    with pytest.raises(TypeError, match="float32 or float64"):
        _ = ColorDomain.to_color_array(float16_vectors)
    with pytest.raises(TypeError, match="Color-domain vector space"):
        _ = runtime_checked(ColorDomain.coordinate_system_names)(DigitsDomain.VectorSpace.TEN)
    with pytest.raises(ValueError, match="unknown coordinate system"):
        _ = ColorDomain.representation(ColorVectorSpace.SRGB, "hsl")
    with pytest.raises(ValueError, match="unknown derived coordinate"):
        _ = ColorDomain.derived_property(ColorVectorSpace.OKLAB, "c")
