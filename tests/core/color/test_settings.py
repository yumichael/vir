import pytest

from tests.typing_support import runtime_checked
from vir.core.color import (
    DEFAULT_COLOR_CONVERSION_SETTINGS,
    ColorConversionSettings,
    configure_color_conversion,
    get_color_conversion_settings,
    reset_color_conversion_settings,
)


def test_color_conversion_settings_have_a_validated_parallel_threshold():
    assert DEFAULT_COLOR_CONVERSION_SETTINGS.parallel_min_color_count == 1 << 16
    assert ColorConversionSettings(parallel_min_color_count=None).parallel_min_color_count is None
    assert ColorConversionSettings(parallel_min_color_count=1).parallel_min_color_count == 1

    for invalid in (True, 1.5, "65536"):
        with pytest.raises(TypeError, match="integer or None"):
            _ = runtime_checked(ColorConversionSettings)(parallel_min_color_count=invalid)
    for invalid in (0, -1):
        with pytest.raises(ValueError, match="positive"):
            _ = ColorConversionSettings(parallel_min_color_count=invalid)


def test_color_conversion_process_settings_can_be_configured_and_reset():
    _ = reset_color_conversion_settings()
    try:
        configured = configure_color_conversion(parallel_min_color_count=None)

        assert configured == ColorConversionSettings(parallel_min_color_count=None)
        assert get_color_conversion_settings() is configured
    finally:
        reset = reset_color_conversion_settings()

    assert reset is DEFAULT_COLOR_CONVERSION_SETTINGS
    assert get_color_conversion_settings() is DEFAULT_COLOR_CONVERSION_SETTINGS
