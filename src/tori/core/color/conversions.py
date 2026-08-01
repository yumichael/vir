from collections import deque

import numpy as np
from numba import njit

from tori.core.color.arrays import ColorArray
from tori.core.color.representations import ColorRepresentation

_TAU = 2.0 * np.pi


@njit(inline="always", error_model="numpy")
def _srgb_hue(r, g, b, maximum, chroma):
    if maximum == r:
        return (((g - b) / chroma) % 6.0) / 6.0
    if maximum == g:
        return ((((b - r) / chroma) + 2.0) % 6.0) / 6.0
    return ((((r - g) / chroma) + 4.0) % 6.0) / 6.0


@njit(inline="always", error_model="numpy")
def _hue_sector_to_rgb(hue, chroma, offset):
    six_hue = 6.0 * hue
    phase = six_hue % 2.0
    selector = six_hue % 6.0
    if not np.isfinite(phase) or not np.isfinite(selector):
        return np.nan, np.nan, np.nan

    x = chroma * (1.0 - abs(phase - 1.0))
    sector = int(np.floor(selector))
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


@njit(error_model="numpy")
def _srgb_to_hsv(rgb, hsv):
    for i in range(len(rgb)):
        r, g, b = rgb[i]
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


@njit(error_model="numpy")
def _hsv_to_srgb(hsv, rgb):
    for i in range(len(hsv)):
        hue, saturation, value = hsv[i]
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


@njit(error_model="numpy")
def _srgb_to_hsl(rgb, hsl):
    for i in range(len(rgb)):
        r, g, b = rgb[i]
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


@njit(error_model="numpy")
def _hsl_to_srgb(hsl, rgb):
    for i in range(len(hsl)):
        hue, saturation, lightness = hsl[i]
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


@njit(error_model="numpy")
def _srgb_to_linear_srgb(encoded, linear):
    for i in range(len(encoded)):
        for channel in range(3):
            value = encoded[i, channel]
            if value <= 0.04045:
                linear[i, channel] = value / 12.92
            else:
                linear[i, channel] = ((value + 0.055) / 1.055) ** 2.4


@njit(error_model="numpy")
def _linear_srgb_to_srgb(linear, encoded):
    for i in range(len(linear)):
        for channel in range(3):
            value = linear[i, channel]
            if value <= 0.0031308:
                encoded[i, channel] = 12.92 * value
            else:
                encoded[i, channel] = 1.055 * value ** (1.0 / 2.4) - 0.055


@njit(error_model="numpy")
def _linear_srgb_to_oklab(rgb, lab):
    for i in range(len(rgb)):
        r, g, b = rgb[i]
        u = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
        v = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
        w = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

        u_ = np.cbrt(u)
        v_ = np.cbrt(v)
        w_ = np.cbrt(w)

        lab[i, 0] = 0.2104542553 * u_ + 0.7936177850 * v_ - 0.0040720468 * w_
        lab[i, 1] = 1.9779984951 * u_ - 2.4285922050 * v_ + 0.4505937099 * w_
        lab[i, 2] = 0.0259040371 * u_ + 0.7827717662 * v_ - 0.8086757660 * w_


@njit(error_model="numpy")
def _oklab_to_linear_srgb(lab, rgb):
    for i in range(len(lab)):
        l, a, b = lab[i]
        u_ = l + 0.3963377774 * a + 0.2158037573 * b
        v_ = l - 0.1055613458 * a - 0.0638541728 * b
        w_ = l - 0.0894841775 * a - 1.2914855480 * b

        u = u_ * u_ * u_
        v = v_ * v_ * v_
        w = w_ * w_ * w_

        rgb[i, 0] = 4.0767416621 * u - 3.3077115913 * v + 0.2309699292 * w
        rgb[i, 1] = -1.2684380046 * u + 2.6097574011 * v - 0.3413193965 * w
        rgb[i, 2] = -0.0041960863 * u - 0.7034186147 * v + 1.7076147010 * w


@njit(error_model="numpy")
def _oklab_to_oklch(lab, lch):
    for i in range(len(lab)):
        lightness, a, b = lab[i]
        chroma = np.hypot(a, b)
        hue = np.nan if chroma == 0.0 else (np.arctan2(b, a) / _TAU) % 1.0
        lch[i, 0] = lightness
        lch[i, 1] = chroma
        lch[i, 2] = hue


@njit(error_model="numpy")
def _oklch_to_oklab(lch, lab):
    for i in range(len(lch)):
        lightness, chroma, hue = lch[i]
        lab[i, 0] = lightness
        if chroma == 0.0:
            lab[i, 1] = 0.0
            lab[i, 2] = 0.0
        else:
            lab[i, 1] = chroma * np.cos(_TAU * hue)
            lab[i, 2] = chroma * np.sin(_TAU * hue)


_DIRECT_CONVERSIONS = {
    (ColorRepresentation.SRGB, ColorRepresentation.SRGB_HSV): _srgb_to_hsv,
    (ColorRepresentation.SRGB_HSV, ColorRepresentation.SRGB): _hsv_to_srgb,
    (ColorRepresentation.SRGB, ColorRepresentation.SRGB_HSL): _srgb_to_hsl,
    (ColorRepresentation.SRGB_HSL, ColorRepresentation.SRGB): _hsl_to_srgb,
    (ColorRepresentation.SRGB, ColorRepresentation.LINEAR_SRGB): _srgb_to_linear_srgb,
    (ColorRepresentation.LINEAR_SRGB, ColorRepresentation.SRGB): _linear_srgb_to_srgb,
    (ColorRepresentation.LINEAR_SRGB, ColorRepresentation.OKLAB): _linear_srgb_to_oklab,
    (ColorRepresentation.OKLAB, ColorRepresentation.LINEAR_SRGB): _oklab_to_linear_srgb,
    (ColorRepresentation.OKLAB, ColorRepresentation.OKLCH): _oklab_to_oklch,
    (ColorRepresentation.OKLCH, ColorRepresentation.OKLAB): _oklch_to_oklab,
}


def _build_conversion_routes():
    routes = {}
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


def convert_colors(colors: ColorArray, representation: ColorRepresentation) -> ColorArray:
    if not isinstance(colors, ColorArray):
        raise TypeError("colors must be a ColorArray")
    if not isinstance(representation, ColorRepresentation):
        raise TypeError("representation must be a ColorRepresentation")

    if colors.representation is representation:
        return ColorArray(colors.values.copy(), representation)

    values = np.ascontiguousarray(colors.values).reshape((-1, colors.representation.dimension_count))
    for edge in _CONVERSION_ROUTES[colors.representation, representation]:
        output = np.empty_like(values)
        _DIRECT_CONVERSIONS[edge](values, output)
        values = output

    converted_shape = (*colors.color_shape, representation.dimension_count)
    return ColorArray(values.reshape(converted_shape), representation)
