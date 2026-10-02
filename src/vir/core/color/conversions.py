from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numba import njit, prange

from vir.core.base import ufuncs as uf
from vir.core.base.meta import validate_instance
from vir.core.base.numeric_types import Floating, Matrix, StandardFloat, Vector, at2
from vir.core.color.arrays import ColorArray
from vir.core.color.representations import ColorRepresentation
from vir.core.color.settings import ColorConversionSettings, get_color_conversion_settings

_TAU = 2.0 * np.pi


@dataclass(frozen=True, slots=True)
class _ConversionKernels:
    serial: Callable[[Matrix[StandardFloat], Matrix[StandardFloat]], None]
    parallel: Callable[[Matrix[StandardFloat], Matrix[StandardFloat]], None]


def _compile_conversion_kernels(
    function: Callable[[Matrix[StandardFloat], Matrix[StandardFloat]], None],
) -> _ConversionKernels:
    return _ConversionKernels(
        serial=njit(error_model="numpy")(function),
        parallel=njit(parallel=True, error_model="numpy")(function),
    )


@njit(inline="always", error_model="numpy")
def _srgb_hue(r: Floating, g: Floating, b: Floating, maximum: Floating, chroma: Floating):
    if maximum == r:
        return (((g - b) / chroma) % 6.0) / 6.0
    if maximum == g:
        return ((((b - r) / chroma) + 2.0) % 6.0) / 6.0
    return ((((r - g) / chroma) + 4.0) % 6.0) / 6.0


@njit(inline="always", error_model="numpy")
def _hue_sector_to_rgb(hue: Floating, chroma: Floating, offset: Floating):
    six_hue = 6.0 * hue
    phase = six_hue % 2.0
    selector = six_hue % 6.0
    if not np.isfinite(phase) or not np.isfinite(selector):
        return np.nan, np.nan, np.nan

    x = chroma * (1.0 - abs(phase - 1.0))
    sector = int(uf.floor(selector))
    if sector == 0:
        r, g, b = chroma, x, 0.0
    elif sector == 1:
        r, g, b = x, chroma, 0.0
    elif sector == 2:
        r, g, b = 0.0, chroma, x
    elif sector == 3:
        r, g, b = 0.0, x, chroma
    elif sector == 4:
        r, g, b = x, 0.0, chroma
    else:
        r, g, b = chroma, 0.0, x
    return r + offset, g + offset, b + offset


def _srgb_to_hsv_impl(rgb: Matrix[StandardFloat], hsv: Matrix[StandardFloat]) -> None:
    for i in prange(len(rgb)):
        row: Vector[StandardFloat] = rgb[i, :]
        r, g, b = row
        if np.isnan(r) or np.isnan(g) or np.isnan(b):
            hsv[i] = np.nan
            continue

        maximum = max(r, g, b)
        minimum = min(r, g, b)
        chroma = maximum - minimum
        hue = np.nan if chroma == 0.0 else _srgb_hue(r, g, b, maximum, chroma)
        saturation = 0.0 if maximum == 0.0 else chroma / maximum
        hsv[i, 0] = hue
        hsv[i, 1] = saturation
        hsv[i, 2] = maximum


_SRGB_TO_HSV = _compile_conversion_kernels(_srgb_to_hsv_impl)


def _hsv_to_srgb_impl(hsv: Matrix[StandardFloat], rgb: Matrix[StandardFloat]) -> None:
    for i in prange(len(hsv)):
        row: Vector[StandardFloat] = hsv[i, :]
        hue, saturation, value = row
        if saturation == 0.0:
            rgb[i, 0] = value
            rgb[i, 1] = value
            rgb[i, 2] = value
            continue
        if np.isnan(hue) or np.isnan(saturation) or np.isnan(value):
            rgb[i] = np.nan
            continue

        chroma = value * saturation
        offset = value - chroma
        rgb[i] = _hue_sector_to_rgb(hue, chroma, offset)


_HSV_TO_SRGB = _compile_conversion_kernels(_hsv_to_srgb_impl)


def _srgb_cmy_complement_impl(source: Matrix[StandardFloat], target: Matrix[StandardFloat]) -> None:
    for i in prange(len(source)):
        for channel in range(3):
            target[i, channel] = 1.0 - source[i, channel]


# The complement is its own inverse, so both directions share one kernel pair.
_SRGB_CMY_COMPLEMENT = _compile_conversion_kernels(_srgb_cmy_complement_impl)


def _srgb_to_hsl_impl(rgb: Matrix[StandardFloat], hsl: Matrix[StandardFloat]) -> None:
    for i in prange(len(rgb)):
        row: Vector[StandardFloat] = rgb[i, :]
        r, g, b = row
        if np.isnan(r) or np.isnan(g) or np.isnan(b):
            hsl[i] = np.nan
            continue

        maximum = max(r, g, b)
        minimum = min(r, g, b)
        chroma = maximum - minimum
        lightness = 0.5 * (maximum + minimum)
        hue = np.nan if chroma == 0.0 else _srgb_hue(r, g, b, maximum, chroma)
        saturation = 0.0 if chroma == 0.0 else chroma / (1.0 - abs(2.0 * lightness - 1.0))
        hsl[i, 0] = hue
        hsl[i, 1] = saturation
        hsl[i, 2] = lightness


_SRGB_TO_HSL = _compile_conversion_kernels(_srgb_to_hsl_impl)


def _hsl_to_srgb_impl(hsl: Matrix[StandardFloat], rgb: Matrix[StandardFloat]) -> None:
    for i in prange(len(hsl)):
        row: Vector[StandardFloat] = hsl[i, :]
        hue, saturation, lightness = row
        if saturation == 0.0:
            rgb[i, 0] = lightness
            rgb[i, 1] = lightness
            rgb[i, 2] = lightness
            continue
        if np.isnan(hue) or np.isnan(saturation) or np.isnan(lightness):
            rgb[i] = np.nan
            continue

        chroma = (1.0 - abs(2.0 * lightness - 1.0)) * saturation
        offset = lightness - 0.5 * chroma
        rgb[i] = _hue_sector_to_rgb(hue, chroma, offset)


_HSL_TO_SRGB = _compile_conversion_kernels(_hsl_to_srgb_impl)


def _srgb_to_linear_srgb_impl(encoded: Matrix[StandardFloat], linear: Matrix[StandardFloat]) -> None:
    for i in prange(len(encoded)):
        for channel in range(3):
            value = at2(encoded, i, channel)
            if value <= 0.04045:
                linear[i, channel] = value / 12.92
            else:
                linear[i, channel] = ((value + 0.055) / 1.055) ** 2.4


_SRGB_TO_LINEAR_SRGB = _compile_conversion_kernels(_srgb_to_linear_srgb_impl)


def _linear_srgb_to_srgb_impl(linear: Matrix[StandardFloat], encoded: Matrix[StandardFloat]) -> None:
    for i in prange(len(linear)):
        for channel in range(3):
            value = at2(linear, i, channel)
            if value <= 0.0031308:
                encoded[i, channel] = 12.92 * value
            else:
                encoded[i, channel] = 1.055 * value ** (1.0 / 2.4) - 0.055


_LINEAR_SRGB_TO_SRGB = _compile_conversion_kernels(_linear_srgb_to_srgb_impl)


def _linear_srgb_to_oklab_impl(rgb: Matrix[StandardFloat], lab: Matrix[StandardFloat]) -> None:
    for i in prange(len(rgb)):
        row: Vector[StandardFloat] = rgb[i, :]
        r, g, b = row
        u = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
        v = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
        w = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

        u_ = uf.cbrt(u)
        v_ = uf.cbrt(v)
        w_ = uf.cbrt(w)

        lab[i, 0] = 0.2104542553 * u_ + 0.7936177850 * v_ - 0.0040720468 * w_
        lab[i, 1] = 1.9779984951 * u_ - 2.4285922050 * v_ + 0.4505937099 * w_
        lab[i, 2] = 0.0259040371 * u_ + 0.7827717662 * v_ - 0.8086757660 * w_


_LINEAR_SRGB_TO_OKLAB = _compile_conversion_kernels(_linear_srgb_to_oklab_impl)


def _oklab_to_linear_srgb_impl(lab: Matrix[StandardFloat], rgb: Matrix[StandardFloat]) -> None:
    for i in prange(len(lab)):
        row: Vector[StandardFloat] = lab[i, :]
        l, a, b = row
        u_ = l + 0.3963377774 * a + 0.2158037573 * b
        v_ = l - 0.1055613458 * a - 0.0638541728 * b
        w_ = l - 0.0894841775 * a - 1.2914855480 * b

        u = u_ * u_ * u_
        v = v_ * v_ * v_
        w = w_ * w_ * w_

        rgb[i, 0] = 4.0767416621 * u - 3.3077115913 * v + 0.2309699292 * w
        rgb[i, 1] = -1.2684380046 * u + 2.6097574011 * v - 0.3413193965 * w
        rgb[i, 2] = -0.0041960863 * u - 0.7034186147 * v + 1.7076147010 * w


_OKLAB_TO_LINEAR_SRGB = _compile_conversion_kernels(_oklab_to_linear_srgb_impl)


def _oklab_to_oklch_impl(lab: Matrix[StandardFloat], lch: Matrix[StandardFloat]) -> None:
    for i in prange(len(lab)):
        row: Vector[StandardFloat] = lab[i, :]
        lightness, a, b = row
        chroma = uf.hypot(a, b)
        hue = np.nan if chroma == 0.0 else (uf.arctan2(b, a) / _TAU) % 1.0
        lch[i, 0] = lightness
        lch[i, 1] = chroma
        lch[i, 2] = hue


_OKLAB_TO_OKLCH = _compile_conversion_kernels(_oklab_to_oklch_impl)


def _oklch_to_oklab_impl(lch: Matrix[StandardFloat], lab: Matrix[StandardFloat]) -> None:
    for i in prange(len(lch)):
        row: Vector[StandardFloat] = lch[i, :]
        lightness, chroma, hue = row
        lab[i, 0] = lightness
        if chroma == 0.0:
            lab[i, 1] = 0.0
            lab[i, 2] = 0.0
        else:
            lab[i, 1] = chroma * uf.cos(_TAU * hue)
            lab[i, 2] = chroma * uf.sin(_TAU * hue)


_OKLCH_TO_OKLAB = _compile_conversion_kernels(_oklch_to_oklab_impl)


_DIRECT_CONVERSIONS = {
    (ColorRepresentation.SRGB, ColorRepresentation.SRGB_CMY): _SRGB_CMY_COMPLEMENT,
    (ColorRepresentation.SRGB_CMY, ColorRepresentation.SRGB): _SRGB_CMY_COMPLEMENT,
    (ColorRepresentation.SRGB, ColorRepresentation.SRGB_HSV): _SRGB_TO_HSV,
    (ColorRepresentation.SRGB_HSV, ColorRepresentation.SRGB): _HSV_TO_SRGB,
    (ColorRepresentation.SRGB, ColorRepresentation.SRGB_HSL): _SRGB_TO_HSL,
    (ColorRepresentation.SRGB_HSL, ColorRepresentation.SRGB): _HSL_TO_SRGB,
    (ColorRepresentation.SRGB, ColorRepresentation.LINEAR_SRGB): _SRGB_TO_LINEAR_SRGB,
    (ColorRepresentation.LINEAR_SRGB, ColorRepresentation.SRGB): _LINEAR_SRGB_TO_SRGB,
    (ColorRepresentation.LINEAR_SRGB, ColorRepresentation.OKLAB): _LINEAR_SRGB_TO_OKLAB,
    (ColorRepresentation.OKLAB, ColorRepresentation.LINEAR_SRGB): _OKLAB_TO_LINEAR_SRGB,
    (ColorRepresentation.OKLAB, ColorRepresentation.OKLCH): _OKLAB_TO_OKLCH,
    (ColorRepresentation.OKLCH, ColorRepresentation.OKLAB): _OKLCH_TO_OKLAB,
}


def _build_conversion_routes():
    routes: dict[
        tuple[ColorRepresentation, ColorRepresentation], tuple[tuple[ColorRepresentation, ColorRepresentation], ...]
    ] = {}
    for source in ColorRepresentation:
        routes[source, source] = ()
        queue = deque((source,))
        while queue:
            current = queue.popleft()
            current_route = routes[source, current]
            for edge in _DIRECT_CONVERSIONS:
                edge_source, edge_target = edge
                if edge_source is not current or (source, edge_target) in routes:
                    continue
                routes[source, edge_target] = (*current_route, edge)
                queue.append(edge_target)

    expected_route_count = len(ColorRepresentation) ** 2
    if len(routes) != expected_route_count:
        raise AssertionError("color conversion graph does not connect every representation")
    return routes


_CONVERSION_ROUTES = _build_conversion_routes()


def convert_colors(
    colors: ColorArray,
    representation: ColorRepresentation,
    *,
    settings: ColorConversionSettings | None = None,
) -> ColorArray:
    validate_instance(colors, ColorArray, "colors must be a ColorArray")
    validate_instance(representation, ColorRepresentation, "representation must be a ColorRepresentation")
    if settings is None:
        settings = get_color_conversion_settings()
    validate_instance(settings, ColorConversionSettings, "settings must be a ColorConversionSettings or None")

    if colors.representation is representation:
        return ColorArray(colors.values.copy(), representation)

    parallel_threshold = settings.parallel_min_color_count
    use_parallel = parallel_threshold is not None and colors.color_count >= parallel_threshold
    values = np.ascontiguousarray(colors.values).reshape((-1, colors.representation.dimension_count))
    for edge in _CONVERSION_ROUTES[colors.representation, representation]:
        output = np.empty_like(values)
        kernels = _DIRECT_CONVERSIONS[edge]
        kernel = kernels.parallel if use_parallel else kernels.serial
        kernel(values, output)
        values = output

    converted_shape = (*colors.color_shape, representation.dimension_count)
    return ColorArray(values.reshape(converted_shape), representation)
