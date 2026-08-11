# Color conformance fixtures

These cases cover floating-point value behavior that does not belong in the Digits suite. Expected results are intentionally blank for manual completion.

| File                                            | Coverage                                                                                                                                                                        |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `numeric_literals_and_operators.iristest`       | Valid and malformed decimal and fraction literals, scaling, postfix negation, arithmetic, `nan`, and infinity                                                                   |
| `coords_and_functions.iristest`                 | Floating coord reads and writes, Color pointwise functions, aggregators, and fractional ramps                                                                                   |
| `floating_sort_keys.iristest`                   | Finite fractional, infinite, and `nan` sort-key paths                                                                                                                           |
| `groupings_piecewise_and_empty_units.iristest`  | Fractional and decimal piecewise markers, including negative, dynamically evaluated, and mixed start- and end-relative forms, source-form ordering, and the literal ratio range |
| `resequencing.iristest`                         | Fractional and decimal point indices and slice endpoints                                                                                                                        |
| `structural_operations.iristest`                | Fractional block sizes, proportional rotations, and multi-digit structural literals                                                                                             |
| `modes_policies_and_rng.iristest`               | Inexact-index policy behavior for proportional structural arguments, including the exact-rational versus `value_dtype` integrality split                                        |
| `complex_interactions.iristest`                 | Fractional markers composed with sorting, helpers, mappings, generators, and aggregators                                                                                        |
| `helpers_operators_and_precedence.iristest`     | Helper scoping across fractionally divided piecewise slots, and the Color domain scope                                                                                          |
| `concise_structural_arguments.iristest`         | Bare coord primaries used directly as dynamic block, stride, rotation, piecewise, and resequence arguments                                                                      |
| `coord_systems_and_mappings.iristest`           | CMY, HSV, HSL, chroma, OKLCH, assignment-system selection, and mappings among `s`, `ss`, linear RGB, and OKLAB                                                                  |
| `functions_options_and_special_values.iristest` | Color pointwise functions and options, deterministic random edges, vector arithmetic, and IEEE special-value behavior                                                           |

Cases should use small inputs and values whose results can be calculated by hand. Add more specialized Color topics as separate descriptively named files.
