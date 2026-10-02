from dataclasses import dataclass


def _is_int(value: object) -> bool:
    return isinstance(value, int)


@dataclass(frozen=True, slots=True)
class ColorConversionSettings:
    parallel_min_color_count: int | None = 1 << 16

    def __post_init__(self) -> None:
        threshold: object = self.parallel_min_color_count
        if threshold is not None and (not _is_int(threshold) or isinstance(threshold, bool)):
            raise TypeError("parallel_min_color_count must be an integer or None")
        if threshold is not None and threshold < 1:
            raise ValueError("parallel_min_color_count must be positive")


DEFAULT_COLOR_CONVERSION_SETTINGS = ColorConversionSettings()

_color_conversion_settings = DEFAULT_COLOR_CONVERSION_SETTINGS


def get_color_conversion_settings() -> ColorConversionSettings:
    return _color_conversion_settings


def configure_color_conversion(*, parallel_min_color_count: int | None) -> ColorConversionSettings:
    global _color_conversion_settings
    _color_conversion_settings = ColorConversionSettings(parallel_min_color_count=parallel_min_color_count)
    return _color_conversion_settings


def reset_color_conversion_settings() -> ColorConversionSettings:
    global _color_conversion_settings
    _color_conversion_settings = DEFAULT_COLOR_CONVERSION_SETTINGS
    return _color_conversion_settings
