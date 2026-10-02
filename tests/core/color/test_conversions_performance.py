from collections.abc import Callable
from time import perf_counter

import numpy as np
import pytest

from vir.core.base.jit import config
from vir.core.color import ColorArray, ColorRepresentation, convert_colors

_PALETTE_COLOR_COUNT = 256
_PALETTE_MAX_SECONDS = 250e-6
_IMAGE_SHAPE = (512, 512)
_IMAGE_MIN_COLORS_PER_SECOND = 5_000_000


def _best_seconds_per_call(operation: Callable[[], object], calls_per_sample: int, sample_count: int):
    best = np.inf
    for _ in range(sample_count):
        start = perf_counter()
        for _ in range(calls_per_sample):
            _ = operation()
        best = min(best, (perf_counter() - start) / calls_per_sample)
    return best


@pytest.mark.large
@pytest.mark.skipif(config.DISABLE_JIT, reason="performance targets require Numba JIT")
@pytest.mark.parametrize("representation", [ColorRepresentation.SRGB_HSV, ColorRepresentation.OKLCH])
def test_warmed_native_conversion_meets_palette_and_image_performance_targets(representation: ColorRepresentation):
    rng = np.random.default_rng(2357)
    palette = ColorArray(
        rng.random((_PALETTE_COLOR_COUNT, 3), dtype=np.float32),
        ColorRepresentation.SRGB,
    )
    image = ColorArray(
        rng.random((*_IMAGE_SHAPE, 3), dtype=np.float32),
        ColorRepresentation.SRGB,
    )

    _ = convert_colors(palette, representation)
    _ = convert_colors(image, representation)

    palette_seconds = _best_seconds_per_call(
        lambda: convert_colors(palette, representation),
        calls_per_sample=200,
        sample_count=5,
    )
    image_seconds = _best_seconds_per_call(
        lambda: convert_colors(image, representation),
        calls_per_sample=1,
        sample_count=5,
    )
    image_colors_per_second = image.color_count / image_seconds

    assert palette_seconds <= _PALETTE_MAX_SECONDS, (
        f"warmed 256-color sRGB-to-{representation} conversion took {palette_seconds * 1e6:.0f} us; "
        f"target is at most {_PALETTE_MAX_SECONDS * 1e6:.0f} us"
    )
    assert image_colors_per_second >= _IMAGE_MIN_COLORS_PER_SECOND, (
        f"warmed sRGB-to-{representation} image conversion processed {image_colors_per_second:,.0f} colors/s; "
        f"target is at least {_IMAGE_MIN_COLORS_PER_SECOND:,.0f} colors/s"
    )
