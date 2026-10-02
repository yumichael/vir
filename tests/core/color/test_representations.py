import pytest

from vir.core.color import ColorCoordinateSystem, ColorRepresentation, ColorVectorSpace


@pytest.mark.parametrize(
    ("representation", "vector_space", "coordinate_system", "is_base"),
    [
        (ColorRepresentation.SRGB, ColorVectorSpace.SRGB, ColorCoordinateSystem.RGB, True),
        (ColorRepresentation.SRGB_CMY, ColorVectorSpace.SRGB, ColorCoordinateSystem.CMY, False),
        (ColorRepresentation.SRGB_HSV, ColorVectorSpace.SRGB, ColorCoordinateSystem.HSV, False),
        (ColorRepresentation.SRGB_HSL, ColorVectorSpace.SRGB, ColorCoordinateSystem.HSL, False),
        (ColorRepresentation.LINEAR_SRGB, ColorVectorSpace.LINEAR_SRGB, ColorCoordinateSystem.RGB, True),
        (ColorRepresentation.OKLAB, ColorVectorSpace.OKLAB, ColorCoordinateSystem.LAB, True),
        (ColorRepresentation.OKLCH, ColorVectorSpace.OKLAB, ColorCoordinateSystem.LCH, False),
    ],
)
def test_color_representation_identifies_complete_storage_format(
    representation: ColorRepresentation,
    vector_space: ColorVectorSpace,
    coordinate_system: ColorCoordinateSystem,
    is_base: bool,
):
    assert representation.vector_space is vector_space
    assert representation.coordinate_system is coordinate_system
    assert representation.channel_names == coordinate_system.channel_names
    assert representation.dimension_count == 3
    assert representation.is_base is is_base


def test_color_coordinate_system_channel_names_follow_storage_order():
    assert ColorCoordinateSystem.RGB.channel_names == ("r", "g", "b")
    assert ColorCoordinateSystem.CMY.channel_names == ("c", "m", "y")
    assert ColorCoordinateSystem.HSV.channel_names == ("h", "s", "v")
    assert ColorCoordinateSystem.HSL.channel_names == ("h", "s", "l")
    assert ColorCoordinateSystem.LAB.channel_names == ("l", "a", "b")
    assert ColorCoordinateSystem.LCH.channel_names == ("l", "c", "h")


def test_color_tag_kinds_remain_distinct_despite_shared_display_names():
    assert ColorRepresentation.SRGB != ColorVectorSpace.SRGB
    assert ColorRepresentation.SRGB != "srgb"
    assert str(ColorRepresentation.SRGB) == "srgb"
