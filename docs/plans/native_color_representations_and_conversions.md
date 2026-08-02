# Native color representations and conversions

Status: In progress

Created: 2026-08-01

## Outcome

Color data is carried in objects that identify its representation, and production color conversion uses Tori-owned,
Numba-accelerated implementations rather than third-party runtime conversion functions. Iris reuses the same core
color definitions and kernels.

## Decisions

- `tori.core.color` owns color-array objects, representation identities, numeric conventions, and conversion kernels.
  Iris depends on this layer; core color code does not depend on Iris.
- A `ColorRepresentation` identifies the complete stored representation, avoiding invalid or ambiguous independent
  space and coordinate tags.
- A `ColorProperty` identifies a space-qualified scalar derivation that is not necessarily part of a complete coord
  system. Property extraction reuses the conversion graph and low-level kernels but returns an ordinary scalar array.
- `ColorArray` accepts arbitrary `(..., 3)` float arrays so palettes and images share one public abstraction.
- Public objects remain ordinary Python objects. Numba kernels operate on raw NumPy arrays behind the public dispatch
  API.
- Conversion is out-of-place initially. Conversion routes and conventions are fixed Tori behavior rather than
  behavior inherited from an installed library.
- Iris keeps vectors in each Iris vector space's base coordinates and converts at its boundaries.

## Milestones

- [x] Define `ColorRepresentation`, `ColorArray`, and the numeric conventions for every supported representation.
- [x] Define derived color-property identities and canonical sRGB-chroma extraction.
- [x] Implement the native conversion graph and the public `convert_colors` dispatcher.
- [x] Make property extraction accept every supported input representation through that graph.
- [x] Establish correctness, edge-case, round-trip, dtype, and warmed-up performance coverage.
- [x] Migrate Rainbow Smoke, color utilities, studio code, and remaining production consumers.
- [x] Bind the Iris Color domain to the core representations and conversion kernels.
- [ ] Remove duplicated conversion logic and third-party runtime conversion dependencies.

## Completion criteria

- Color arrays crossing production component boundaries carry an explicit representation.
- Production color conversion uses only Tori-owned kernels; third-party implementations may remain only as test
  oracles if still useful.
- Native conversions meet the accepted correctness conventions and performance targets for both palettes and images.
- Derived color properties have explicit vector-space semantics and reuse the same native kernels in core and Iris.
- Iris and non-Iris callers use the same representation definitions and numerical conversion implementations.
