# Iris conformance fixtures

Hand-traceable `.iristest` cases against the Iris spec v0.7 Test domain (`ten`/`sten`).
Expected results are intentionally blank: each case ends at its `=` line, and the
acceptable result lines are to be filled in by hand.

| File | Coverage |
| ---- | -------- |
| `01_literals_negation_scaling.iristest` | Number-literal forms, malformed literals, postfix `'` chains, value vs scaling roles, `\` vs `\\` literal-role selection |
| `02_wraps_coords_assignment.iristest` | Root/closed/open wraps, empty-name wraps, name tokenization, cross-space conversion, coord extractors, input lineage, constructor and updater coord assignment |
| `03_functions_sampling.iristest` | The full Test function registry, semantic-option forms and read levels, sampling/extent third rows, aggregators, empty sampling units, segmentation effects of functions vs binaries |
| `04_ordering_blocking_rotation.iristest` | Sort keys and ties, key-run segmentation, reverse, shuffle (forced-deterministic), blocking, striding, interblock variants, rotation forms |
| `05_groupings_piecewise_division.iristest` | `{}` `[]` `()` `[()]` division behavior, piecewise markers and slots, empty division units, atom-layout joins |
| `06_resequence.iristest` | Point indices, complements, slices, dynamic terms, `*`/`+` random terms (pool-constrained), per-grouping variants, entry-count and bijection rules |
| `07_helpers_binary_operators.iristest` | Bound/unbound binary operators, precedence ladder, implicit-input reference, helper values, helper functions, options, level parameters, custom operators |
| `08_modes_policies_random.iristest` | Generator/transformer/permuter mode rules, NaN-output policy, inexact-index policy, representative-read policy, rng_key plumbing, settings overrides |
| `09_feature_gaps.iristest` | Structural prime semantics, input-space nuances, assignment corners, empty atoms, count-relative `#/`, grouping transparency contrasts, helper edge rules, unprofiled settings |
| `10_interactions_complex.iristest` | Multi-feature pipelines: sort+piecewise, blocks+sort, cross-space sorts, generator+structural chains, aggregates as keys/options, permuter compositions |

Random-feature cases are constructed so the result is either forced (single-element
pools, one-atom segments, identical values) or limited to two alternatives, keeping
them fillable by hand. Comments above each case state the intended test goal.
