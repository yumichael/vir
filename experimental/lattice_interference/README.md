# Lattice interference

This project explores how sampling continuous phase fields on discrete lattices can produce intricate generative art, and how nonlinear local interactions can turn these interference patterns into larger-scale structures. It grew out of observations of logarithmic radial fields in Grid Trees and earlier direct interference shaders.

The artistic goals are multiscale detail, large-scale compositional variety, less dependence on global symmetry, and color that reveals distinct mathematical observables.

## Current explorer

Open [the recursive interference explorer](recursive_interference/index.html) directly in a browser with WebGL 2. No Python or local web server is required. The app implements six scalar fields, four stencils, five combiners, geometric or explicit offset schedules, three boundary modes, and display of intermediate recursion levels. The scalar palette, stencil-component, recursion-history, and structure-tensor coloring modes do not change the scalar recurrence. JSON import and export and full-resolution PNG export are provided; corresponding filenames describe the main parameters and include a settings hash.

The original scalar-color explorer is preserved in Git history at the same path. See [mathematical notes](mathematics.md) for the model and [prior work](prior_art.md) for provenance and references.

## Directions

### Scalar fields and composition

The current fields are logarithmic radial, softened logarithmic, harmonic cubic, harmonic quartic, radial quadratic, and logarithmic spiral. Explore unequal logarithmic sources at arbitrary positions, mixtures of harmonic polynomials with complex coefficients, iterated complex polynomial or rational maps, recursive coordinate warping, and fields designed through their local derivatives. Use generic coefficients and source placement to reduce global symmetries.

### Discrete interference and lattice resonances

Study wrapped finite differences, local edge correlations, rational resonances, coherence lengths, Hessian and higher-derivative effects, and alternative lattice geometries. Compare direct sampling with square, triangular, diagonal, and center-to-neighbor stencils. Develop predictive hypotheses for the transition between coherent motifs, intricate repeating structures, and noise. These questions are open, not established mechanisms for any particular image.

### Recursive interference

Explore per-iteration stencils, combiners, gains, and offset schedules; multiple interacting phase channels; coupled recursion and complex dynamics; and stable, periodic, or irregular recurrence behavior. The present explorer supports scalar recursion with fixed stencil and combiner and variable integer offsets. Preserve a stable settings schema as the implementation evolves.

### Graph-based interference

Interpret circular phase differences as edge weights and investigate bond percolation, threshold-component hierarchies, weighted shortest-path wavefronts, competing growth fronts, cellular automata, and reaction-diffusion with phase-dependent interactions. Compare these to the ranked-frontier Grid Trees construction. These alternatives are proposed investigations, not implemented in this project.

### Multiscale structure

Separate logical lattice resolution from output rendering where useful, explore rendering internal cell detail, compare higher-denominator local resonances and multiple finite-difference scales, and study how frequency and offsets should scale with resolution. Near-critical connectivity may offer another route to structure over many scales. Distinguish real multiscale detail from simple pixel enlargement.

### Multidimensional coloring

The explorer already supports stencil-component imbalance, recursion-history statistics, and tensor orientation/coherence mapped through Oklab. Explore barycentric palettes, cross-level coloring, orbit-trap-like history statistics, spatially varying palette families, quantile remapping, contour overlays, and independently selectable two- or three-dimensional observables and color mappings.

## Reproducibility and next steps

1. Embed complete versioned settings in PNG exports and support loading them from PNG or JSON. Current PNGs do not embed the settings.
2. Explore asymmetric scalar fields and characterize multiscale detail before generalizing the recursive operator.
3. Investigate graph-based alternatives and mathematical resonance hypotheses in controlled experiments.
4. Improve boundary handling and resolution scaling where the current results warrant it.

Record implementation commit, settings schema, numerical precision, storage mode, resolution, and output checksum with selected artwork. Exact reproduction across different GPU implementations is not guaranteed. Store full-resolution outputs externally; keep only compact selected evidence and settings in Git when needed. The repository-wide storage policy applies.
