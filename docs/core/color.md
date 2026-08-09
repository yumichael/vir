# Core color model

Status: core model.

## Representation model

A **color vector space** identifies the color values being represented. A **color coordinate system** identifies the ordered coordinates used to store values in that vector space. A **color representation** is one supported pair of vector space and coordinate system. Public color arrays carry a complete `ColorRepresentation` so invalid pairs cannot be constructed accidentally.

| Representation | Vector space | Coordinate system | Channels  | Nominal ranges                                          |
| -------------- | ------------ | ----------------- | --------- | ------------------------------------------------------- |
| `SRGB`         | sRGB         | RGB               | `r, g, b` | each `[0, 1]`                                           |
| `SRGB_CMY`     | sRGB         | CMY               | `c, m, y` | each `[0, 1]`                                           |
| `SRGB_HSV`     | sRGB         | HSV               | `h, s, v` | `h` in `[0, 1)` turns; `s, v` in `[0, 1]`               |
| `SRGB_HSL`     | sRGB         | HSL               | `h, s, l` | `h` in `[0, 1)` turns; `s, l` in `[0, 1]`               |
| `LINEAR_SRGB`  | linear sRGB  | RGB               | `r, g, b` | each `[0, 1]`                                           |
| `OKLAB`        | OKLab        | Lab               | `l, a, b` | `l` in `[0, 1]`; `a, b` unbounded                       |
| `OKLCH`        | OKLab        | LCh               | `l, c, h` | `l` in `[0, 1]`; `c` nonnegative; `h` in `[0, 1)` turns |

RGB and Lab are the base coordinate systems of their vector spaces. CMY is the componentwise complement of RGB, `1 - x` in both directions, and is the representation the Iris Color domain bases its subtractive `ss<>` space on. HSL uses the conventional channel name `s` in core color APIs; the Iris Color domain maps this coordinate to its Iris-specific letter `t`.

Nominal ranges describe ordinary color data but are not validation limits. Color arrays retain finite out-of-range values, `nan`, and infinities. Conversions do not clamp unless a future operation explicitly documents clamping. Conversions preserve `float32` or `float64` dtype. Conversions into a cylindrical representation use `nan` hue for an achromatic result and measure every hue in turns rather than degrees.

## Color arrays

`ColorArray` contains a NumPy array and its `ColorRepresentation`. Values must have dtype `float32` or `float64` and shape `(..., 3)`. The leading shape may describe one color, a palette, an image, or higher-dimensional batches; empty dimensions are allowed. Alpha is not part of a color representation and is handled separately by callers.

Construction retains caller-owned storage without copying or normalizing its strides. The frozen wrapper prevents field reassignment but does not make the underlying NumPy array immutable. Public conversion is initially out-of-place: converted numerical storage will be fresh and will not alias its input.

Production components retain `ColorArray` through representation caches and across ordinary Python boundaries. A Numba algorithm that already has a representation-specific contract unwraps `.values` once at its compiled entry point; it does not replace the owning `ColorArray` at surrounding component boundaries. Packed `uint8` output pixels, alpha, and scalar or grayscale arrays remain separate NumPy data because they are not floating three-coordinate color representations.

## Color translations

`ColorTranslations` owns one source `ColorArray`, establishes its sRGB representation, lazily caches other conversions requested through `get(representation)`, and exposes the cached sRGB representation through `srgb`. Every missing representation is converted directly from the source colors, so requesting the source representation returns the original object and a native OKLab or linear sRGB source is not needlessly round-tripped through another space.

The object also carries a separate packed `rgb_uint8` array for rendering. When supplied by the caller, that array is retained as the authoritative packed form after validating its `uint8` dtype and shape; its numerical correspondence with the floating colors is the caller's responsibility. When omitted, it is derived by converting the source to sRGB and applying `format_image_255`, which rounds and clips the nominal `[0, 1]` channels into `[0, 255]`.

## Conversions

`convert_colors(colors, representation)` converts a `ColorArray` to a requested `ColorRepresentation`. Conversion is always out-of-place, including when the requested representation already matches the input. It preserves the color shape and `float32` or `float64` dtype and does not clamp values.

The deterministic conversion graph has these reversible direct edges:

- `SRGB` with `SRGB_CMY`, `SRGB_HSV`, and `SRGB_HSL`;
- `SRGB` with `LINEAR_SRGB`;
- `LINEAR_SRGB` with `OKLAB`;
- `OKLAB` with `OKLCH`.

Every other supported conversion follows the shortest route through those edges. In particular, sRGB and OKLab always map through linear sRGB. The linear-sRGB and OKLab edge uses the 2021 updated direct matrices with sign-preserving real cube roots. Cylindrical hues use turns, and their inverse conversions bypass an undefined hue when saturation or chroma is exactly zero.

Every direct edge has lazy serial and Numba-parallel implementations generated from the same formula. The Python dispatcher selects one implementation for the complete route from the flattened color count. By default, conversions of at least 65,536 colors use parallel loops; smaller conversions remain serial to avoid thread-launch overhead. `ColorConversionSettings.parallel_min_color_count` controls the cutoff: `None` disables parallel conversion, while `1` forces it for every nonempty converted array. An explicit settings object may be passed to `convert_colors`; otherwise the process setting returned by `get_color_conversion_settings` is used. Interactive callers can set that default with `configure_color_conversion` and restore the library default with `reset_color_conversion_settings`. Selection occurs outside Numba so a changed process setting applies without recompiling an already-specialized kernel.

The large-test suite applies conservative warmed-JIT regression targets to sRGB-to-HSV and sRGB-to-OKLCH conversion, covering the native replacements for the former Matplotlib and Colour Science paths. A 256-color `float32` palette must convert in at most 250 microseconds, and a 512-by-512 `float32` image must convert at least 5 million colors per second. The first JIT compilation is excluded. These are performance floors rather than claims about typical speed; they are intended to catch loss of acceleration or a major regression without making the suite sensitive to small timing variation.

Runtime color conversion depends on NumPy and Numba, not Matplotlib or Colour Science. Matplotlib remains a project dependency for plotting, notebook display, and colormaps; it is not part of the conversion implementation.

## Derived color properties

A **color property** is a scalar quantity derived from a color but not necessarily stored as a coordinate in any complete representation. Properties are identified separately from representations and are qualified by vector space because the same common name can denote different computations in different spaces.

`ColorProperty.SRGB_CHROMA` is defined on encoded sRGB as `max(r, g, b) - min(r, g, b)`. It is distinct from both linear-sRGB RGB range and OKLab chroma `sqrt(a**2 + b**2)`. `get_color_property` returns a scalar NumPy array with the input color shape and dtype. The dispatcher converts any supported input representation to the property's canonical representation internally.

The Iris Color domain binds its read-only derived `o` coordinate in `s<>` and `ss<>` to the same sRGB-chroma implementation. It likewise binds every core color representation to the corresponding Iris coord systems and maps `ColorArray` to Iris `VectorArray` through each Iris vector space's base representation. Its `s<>` and `ss<>` spaces bind the same four sRGB representations and differ only in which is the base, so a representation reachable from more than one Iris space resolves to the space that bases on it, and otherwise to the first space registering it. Derived properties are not assignment targets and do not become metadata on `ColorArray`.
