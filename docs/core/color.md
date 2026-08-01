# Core color model

Status: core model; conversion implementation pending.

## Representation model

A **color vector space** identifies the color values being represented. A **color coordinate system** identifies the
ordered coordinates used to store values in that vector space. A **color representation** is one supported pair of
vector space and coordinate system. Public color arrays carry a complete `ColorRepresentation` so invalid pairs
cannot be constructed accidentally.

| Representation | Vector space | Coordinate system | Channels | Nominal ranges |
| --- | --- | --- | --- | --- |
| `SRGB` | sRGB | RGB | `r, g, b` | each `[0, 1]` |
| `SRGB_HSV` | sRGB | HSV | `h, s, v` | `h` in `[0, 1)` turns; `s, v` in `[0, 1]` |
| `SRGB_HSL` | sRGB | HSL | `h, s, l` | `h` in `[0, 1)` turns; `s, l` in `[0, 1]` |
| `LINEAR_SRGB` | linear sRGB | RGB | `r, g, b` | each `[0, 1]` |
| `OKLAB` | OKLab | Lab | `l, a, b` | `l` in `[0, 1]`; `a, b` unbounded |
| `OKLCH` | OKLab | LCh | `l, c, h` | `l` in `[0, 1]`; `c` nonnegative; `h` in `[0, 1)` turns |

RGB and Lab are the base coordinate systems of their vector spaces. HSL uses the conventional channel name `s` in
core color APIs; the Iris Color domain maps this coordinate to its Iris-specific letter `t`.

Nominal ranges describe ordinary color data but are not validation limits. Color arrays retain finite out-of-range
values, `nan`, and infinities. Conversions do not clamp unless a future operation explicitly documents clamping.
Conversions preserve `float32` or `float64` dtype. Conversions into a cylindrical representation use `nan` hue for an
achromatic result and measure every hue in turns rather than degrees.

## Color arrays

`ColorArray` contains a NumPy array and its `ColorRepresentation`. Values must have dtype `float32` or `float64` and
shape `(..., 3)`. The leading shape may describe one color, a palette, an image, or higher-dimensional batches; empty
dimensions are allowed. Alpha is not part of a color representation and is handled separately by callers.

Construction retains caller-owned storage without copying or normalizing its strides. The frozen wrapper prevents
field reassignment but does not make the underlying NumPy array immutable. Public conversion is initially
out-of-place: converted numerical storage will be fresh and will not alias its input.

## Derived color properties

A **color property** is a scalar quantity derived from a color but not necessarily stored as a coordinate in any
complete representation. Properties are identified separately from representations and are qualified by vector
space because the same common name can denote different computations in different spaces.

`ColorProperty.SRGB_CHROMA` is defined on encoded sRGB as `max(r, g, b) - min(r, g, b)`. It is distinct from both
linear-sRGB RGB range and OKLab chroma `sqrt(a**2 + b**2)`. `get_color_property` returns a scalar NumPy array with the
input color shape and dtype. It currently requires the property's canonical representation; once the conversion graph
is implemented, the dispatcher will convert any supported input representation to that canonical representation
internally.

The Iris Color domain binds its read-only derived `c` coordinate in `s<>` to the same sRGB-chroma implementation.
Derived properties are not assignment targets and do not become metadata on `ColorArray`.
