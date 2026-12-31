# Lattice interference

This project explores how sampling continuous phase fields on discrete lattices can produce intricate generative art, and how nonlinear local interactions can turn these interference patterns into larger-scale structures. It grew out of observations of logarithmic radial fields in Grid Trees and earlier direct interference shaders.

The artistic goals are multiscale detail, large-scale compositional variety, less dependence on global symmetry, and color that reveals distinct mathematical observables.

## Current explorer

Open [the recursive interference explorer](recursive_interference/index.html) directly in a browser with WebGL 2. No Python, dependencies, or local web server are required. The default scene is Recursive log, with fixed-in-image offsets, the Extend field boundary, and the Arctic palette.

### Exploring scenes

The scene menu contains 25 complete recipes grouped by classic patterns, asymmetric fields, wave fields, recursive dynamics, and coupled channels. Try Archipelago, Fault lines, Complex garden, Liquid filigree, Folded lattice, or Connected islands for different starting points. Loading a recipe resets the view and replaces experiment parameters while retaining boundary, zoom and offset modes, auto-render, base precision, and resolution (unless the recipe specifies a resolution).

Explore random offers four scopes:

- **New scene:** vary field, recurrence, and coloring, and return to Fit. Settings marked Kept remain unchanged.
- **Field only:** vary the base field, frequency, phase, center, and coordinate transforms.
- **Recursion only:** vary offsets, comparisons, response, feedback, and coupling.
- **Color only:** vary color observables and mappings without changing the recurrence.

The last three scopes retain the viewport and all settings not marked Varied. Random proposals exceeding the working-lattice budget are rejected rather than silently altering kept settings. Previous and Next navigate up to 80 exploration states, including loaded recipes and imported settings; individual manual control changes do not create separate entries. Each state includes the viewport.

### Phase fields and recursion

The 19 base fields include radial and spiral phases, harmonic polynomials, irregular logarithmic source constellations, iterated complex maps, rational zero/pole fields, local derivative fields, and quasi-periodic and nested sine waves. Every field has a recommended frequency; rotation is continuously adjustable, while stretching, shear, and five domain warps are named choices.

Eight stencils provide opposite, center-neighbor, triangular, diagonal, skew, and ring comparisons. Nine combiners include minimum, maximum, mean, product, range, RMS, median, agreement, and close-bond count. The offset pattern chooser includes geometric, constant, ascending, Fibonacci, prime, alternating, reverse-geometric, and breathing schedules. The base offset is a continuous scaling parameter; each pass's lattice displacement is rounded independently. Explicit numeric offsets remain available as an override.

Variation across recursion levels provides named stencil, combiner, and gain sequences, five comparison metrics, six response curves, and optional blending with the preceding level. Interacting phase channels optionally introduce a second field with three coupling rules. The displayed layer can be changed independently of the total depth. Actual offsets and pass plans are shown in the interface. Previous-level blend, coupling strength, and close-bond threshold have sliders with exact numerical entry across the full normalized range.

### Coloring

Ten coloring modes include scalar palette, stencil components, recursion history, structure tensor, cross-level change, barycentric stencil, close-bond density, contour bands, coupled phases, and connected components. Choose among 11 scalar palettes, four tone mappings, independent palette reversal and tone inversion, and mode-specific options. Reverse palette samples the selected palette in reverse order after gamma and any contour quantization; Invert tone complements the tone curve output before gamma. In multidimensional coloring, only tone inversion applies, changing lightness rather than the hue observable. The multidimensional observables use Oklab with gamut-limited chroma; these observables do not feed back into the scalar recurrence.

Close-bond density colors local stencil comparisons. Connected components instead builds a finite graph of the displayed viewport, bonding adjacent pixels whose normalized circular phase difference is at most the selected threshold. It uses four or eight neighbors and colors entire components by identity or logarithmic size. This analysis supports resolutions up to 4096, subject to the usual working-lattice limits. It runs on the CPU and can briefly pause the interface at large resolutions; the status reports component count and largest-component share. Graph connectivity depends on the finite viewport, even when the underlying scalar field is invariant under zoom.

Rotation, gamma, hue rotation, color strength, connection threshold, contour band count, and lattice resolution also have sliders with exact numerical entry. Contour bands accept any integer from 2 to 128, and lattice resolution any integer from 256 to 4096 subject to hardware and working-lattice limits. The standard power-of-two resolutions are indicated on the slider.

### Zoom, boundaries, and reproduction

The default zoom recomputes the viewport at the selected resolution while keeping recursion offsets fixed in image coordinates. This reveals new samples of the same mathematical field rather than enlarging existing pixels. Fixed-in-pixels recomputed zoom keeps offsets fixed in viewport cells, so the recurrence changes with zoom. Fixed-in-image recomputation uses powers of two for exact integer-grid offsets; fixed-in-pixels recomputation and pixel inspection support continuous zoom.

Extend field evaluates a padded working lattice so the rendered image's edges cannot affect its scalar recurrence. Reflect, Wrap, and Clamp instead apply at the edges of the rendered lattice, which move with the viewport in recomputed zoom. Pixel inspection magnifies the rendered image without recomputing it. All four boundary options are available in either zoom mode. Zoom and resolution may be limited by working-texture dimensions, GPU memory, and numerical precision.

Settings and PNG exports preserve version 7 reference settings; PNGs embed the same versioned JSON in a PNG international text chunk. Load settings / PNG restores either format. Exports describe the last rendered viewport in recomputed mode and the full image in inspection mode. Corresponding filenames describe the main parameters and include a settings hash.

Version 2 settings load in inspection mode with their original boundary rule. Version 3 settings preserve the former effective rule: Extend field in recomputed mode and the saved boundary condition in inspection mode. Version 4 through 6 settings retain their boundary and zoom options. Legacy previous-level blend choices are converted to their equivalent normalized blend fractions. Older Inverse ink and Invert tone choices load as Ink with palette reversal and Standard with tone inversion, respectively. Unwrapped legacy settings with viewport parameters follow version 3 semantics; use the versioned envelope for new settings. Exact cross-GPU reproduction is not guaranteed.

See [mathematical notes](mathematics.md) for the model and [prior work](prior_art.md) for provenance and references. Earlier explorer versions are preserved in Git history at the same path.

### High-resolution export

Set **Export multiplier** to any positive integer that keeps both output dimensions at or below 32768 pixels. At 4096 lattice resolution, multipliers 2, 3, 4, and 8 export 8192, 12288, 16384, and 32768 pixels per side, respectively. The preview resolution and all experiment settings remain unchanged. The exporter samples the same spatial recurrence at a finer pixel spacing, preserving the already rounded stencil vectors, displayed layer, tensor distances, zoom, and framing. It does not resize or interpolate the original raster.

All four boundary rules operate on the entire reference image rather than individual tiles. Clamp retains the original edge-pixel centers, including at even multiples. The output pixel centers use the ordinary centered sampling grid; odd multiples share the original sample locations. Connected-component coloring is defined on the discrete reference graph, so its export multiplier is locked to 1.

The exporter processes overlapping GPU working tiles in bounded scanline bands and streams lossless RGB PNG compression without allocating a full-size canvas. Large exports may take substantial time and compressed-output memory; use Cancel export to stop between tiles. Excessive stencil reach can exceed the working-texture budget even when the output dimensions are valid. Higher-resolution export requires browser support for WebGL 2 and streaming compression.

Higher-resolution PNGs and matching settings exports record the reference lattice resolution and a separate export multiplier; filenames include both the actual output dimensions and a reference-resolution suffix. Loading them restores the original experiment and selected multiplier. Multipliers do not participate in scene randomization or render history.

### Checks

Run the dependency-free settings and mathematical planning checks with Node:

```sh
node experimental/lattice_interference/recursive_interference/test_explorer.cjs
```

The checks cover recipe loading, field transforms, offsets and sequences, settings migration, random scope preservation, exploration history, PNG metadata, connected components, render-cache keys, export planning, lossless tiled PNG assembly, and cancellation. Optional browser regression checks exercise actual WebGL rendering and the download flow with Playwright and Chromium installed: `node experimental/lattice_interference/recursive_interference/test_export_browser.cjs`. Set `CHROMIUM_PATH` to use an existing Chromium executable.

## Directions

### Scalar fields and composition

Compare asymmetric fields, different source configurations, harmonics, nonlinear coordinate maps, and local derivatives. Develop ways to obtain a range of compositional structures rather than depending on global symmetry.

### Discrete interference and lattice resonances

Study wrapped finite differences, local edge correlations, rational resonances, coherence lengths, Hessian and higher-derivative effects, and alternative lattice geometries. Develop predictive hypotheses for the transition between coherent motifs, intricate repeating structures, and noise. These questions are open, not established mechanisms for any particular image.

### Recursive interference

Investigate stable, periodic, or irregular recurrence behavior across the operator sequences, response curves, feedback, and interacting channels. Characterize how their parameters distribute detail across scales.

### Graph-based interference

Explore threshold-component hierarchies, weighted shortest-path wavefronts, competing growth fronts, cellular automata, and reaction-diffusion with phase-dependent interactions. Compare these to the ranked-frontier Grid Trees construction. The current connected-component coloring is a static threshold graph; these other dynamics remain proposed investigations.

### Multiscale structure

Separate logical lattice resolution from output rendering where useful, explore rendering internal cell detail, compare higher-denominator local resonances and multiple finite-difference scales, and study how frequency and offsets should scale with resolution. Near-critical connectivity may offer another route to structure over many scales. Distinguish real multiscale detail from simple pixel enlargement.

### Multidimensional coloring

Explore additional independent observables, orbit-trap-like histories, spatially varying palette families, quantile remapping, and alternative color-space mappings.

## Reproducibility

Record implementation commit, settings schema, numerical precision, storage mode, resolution, and output checksum with selected artwork.
