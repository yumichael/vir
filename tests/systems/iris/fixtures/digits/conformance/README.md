# Digits conformance fixtures

Hand-traceable `.iristest` cases against the Iris spec Digits domain (`ten`/`sten`). Expected results are intentionally blank: each case ends at its `=` line, and the acceptable result lines are to be filled in by hand.

Small, complete Digits cases live in `../smoke.iristest`. Color cases live under `../../color/`.

| File                                           | Coverage                                                                                                                                                                                                                   |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lexical_literals_and_negation.iristest`       | Whitespace stripping, integer-literal forms, postfix `'` chains, value vs scaling literal roles, `\`/`\\` role selection                                                                                                   |
| `vector_spaces_and_wraps.iristest`             | Root/closed/open wraps, empty-name input-space wraps, name tokenization and case sensitivity, conversion boundaries, scalar non-mapping, output-tail rules, wrap bodies as helper scopes and coord-assignment bodies       |
| `coord_assignment.iristest`                    | Coord extractors (base and `pqr`), scalar input lineage, constructor and updater blocks, `_` versions, cross-system targets, layout/segmentation effects of assignment                                                     |
| `functions_options_and_sampling.iristest`      | The full Digits function registry, semantic-option forms, read levels and recontextualization, sampling/extent third rows, aggregators, option-contract errors, option-row delimiter shielding                             |
| `structural_operations.iristest`               | Sort keys, ties, key recontextualization, key-run segmentation, reverse, shuffle (forced-deterministic), blocking, striding, interblock variants, all rotation forms                                                       |
| `groupings_piecewise_and_empty_units.iristest` | `{}` `[]` `()` `[()]` division behavior, piecewise markers and slots, nested piecewise, empty units and atoms, atom-layout joins, marker ordering as a length constraint, marker evaluation against the projected division |
| `resequencing.iristest`                        | Domain-evaluated signed point indices, slices, dynamic terms, `*`/`+` pool rules, per-grouping variants, entry-count and bijection rules                                                                                   |
| `helpers_operators_and_precedence.iristest`    | Bound/unbound binary operators, the precedence ladder, implicit-input omission rules, helper values/functions/operators, slot scoping, option and level parameters                                                         |
| `modes_policies_and_rng.iristest`              | Generator/transformer/permuter mode rules, NaN-output, inexact-index, and representative-read policy pairs, RNG stream identity, settings machinery                                                                        |
| `complex_interactions.iristest`                | Multi-feature pipelines: sort+piecewise+blocks, cross-space sorts and slots, generator+structural chains, aggregates as keys/options, permuter compositions                                                                |
| `concise_forms.iristest`                       | Minimal juxtaposition pipelines and ungrouped primary arguments, plus the contrasting case where a compound argument genuinely requires braces                                                                             |
| `edge_contracts.iristest`                      | Multi-letter sort-key non-distribution, even-prime cancellation, single-element random resequences, empty-partition selection, and skipped dynamic reads                                                                   |

Conventions:

- Every case follows the active specification's single-digit source convention.
- Random-feature cases are constructed so the result is either forced (single-element pools, one-atom segments, identical values, repeated explicit stream identities) or limited to a small set of alternatives, keeping them fillable by hand.
- Policy behavior is tested in error/allow pairs that differ by exactly one per-case setting override, so each pair isolates one policy.
- Intentionally invalid programs say so in their comment; fill those with `compile_error`/`runtime_error` result lines (both when the diagnosis point is implementation-dependent).
- Comments above each case state the intended test goal; if a hand trace disagrees with a comment's framing, treat it as a spec-ambiguity signal worth recording.
