# Iris conformance fixtures

Hand-traceable `.iristest` cases against the Iris spec v0.7 Digits domain (`ten`/`sten`).
Expected results are intentionally blank: each case ends at its `=` line, and the
acceptable result lines are to be filled in by hand.

Basic complete Color-environment cases live separately in `../color/smoke.iristest`.

| File | Coverage |
| ---- | -------- |
| `01_lexical_literals_negation.iristest` | Whitespace stripping, number-literal forms and malformed clusters, postfix `'` chains, value vs scaling literal roles, `\`/`\\` role selection, nontrapping fraction division |
| `02_wraps_vector_spaces.iristest` | Root/closed/open wraps, empty-name input-space wraps, name tokenization and case sensitivity, conversion boundaries, scalar non-mapping, output-tail rules |
| `03_coords_assignment.iristest` | Coord extractors (base and `pqr`), scalar input lineage, constructor and updater blocks, `_` versions, cross-system targets, layout/segmentation effects of assignment |
| `04_functions_options_sampling.iristest` | The full Digits function registry, semantic-option forms, read levels and recontextualization, sampling/extent third rows, aggregators, option-contract errors |
| `05_sort_shuffle_blocks_rotation.iristest` | Sort keys, ties, key recontextualization, key-run segmentation, reverse, shuffle (forced-deterministic), blocking, striding, interblock variants, all rotation forms |
| `06_groupings_piecewise_empty.iristest` | `{}` `[]` `()` `[()]` division behavior, piecewise markers and slots, nested piecewise, empty units and atoms, atom-layout joins |
| `07_resequence.iristest` | Point indices, complements and their exact formula, slices, dynamic terms, `*`/`+` pool rules, per-grouping variants, entry-count and bijection rules |
| `08_helpers_operators_precedence.iristest` | Bound/unbound binary operators, the precedence ladder, implicit-input omission rules, helper values/functions/operators, slot scoping, option and level parameters |
| `09_modes_policies_rng.iristest` | Generator/transformer/permuter mode rules, NaN-output, inexact-index, and representative-read policy pairs, RNG stream identity, settings machinery |
| `10_interactions_complex.iristest` | Multi-feature pipelines: sort+piecewise+blocks, cross-space sorts and slots, generator+structural chains, aggregates as keys/options, permuter compositions |

Conventions:

- Random-feature cases are constructed so the result is either forced (single-element
  pools, one-atom segments, identical values, repeated explicit stream identities) or
  limited to a small set of alternatives, keeping them fillable by hand.
- Policy behavior is tested in error/allow pairs that differ by exactly one per-case
  setting override, so each pair isolates one policy.
- Intentionally invalid programs say so in their comment; fill those with
  `compile_error:`/`runtime_error:` codes (both lines when the diagnosis point is
  implementation-dependent).
- Comments above each case state the intended test goal; if a hand trace disagrees
  with a comment's framing, treat it as a spec-ambiguity signal worth recording.
