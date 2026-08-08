---
title: Iris v0.8d Review Discussion
status: stable
---

# Iris v0.8d Review Discussion

This document records the working discussion over the four v0.8d reviews (`_review_ClaudeOpus4.8Max`, `_review_ClaudeOpus5Max`, `_review_ClaudeOpus5Ultracode_isolated`, `_review_ClaudeSonnet5Max`) and the decisions reached, up to the point v0.8e is written. Findings are cited by their reviewing document and number. Items still awaiting a decision are marked **Open**.

## Decided

### Runtime counts and `value_dtype` exactness (Opus 4.8 #1, Sonnet #1)

Constrain the dtype pairing rather than checking at runtime. _Dtype parameters_ will require that a valid `(count_dtype, value_dtype)` pairing have `value_dtype` represent every `count_dtype` integer up to the maximum supported length exactly, which makes the "assumed throughout" claim true where it is asserted. The consequence is stated openly: `float32` caps usable length near `2^24`.

This decision interacts with the integer-literal rejection rule; see _Integer literals under a narrow `value_dtype`_ below.

### Semantic-option supply (Opus 5 #3, Sonnet #3)

Replace the over-supply sentence with one statement that separates slot counting from option supply: a semantic row supplies its slots positionally; slots beyond the declared count are invalid; a declared option with no corresponding slot, and a blank slot, take the declared default and are invalid without one. Counting is by commas, so `n` commas give `n+1` slots, and a row of zero characters is the sole exception and supplies zero slots.

A wholly blank row is then legal exactly when every declared option has a default, which keeps `I:;;0:` working and correctly rejects `T:;;0:`, since `T`'s `y` is required.

### Call-site ID source form (Opus 5 #2, Sonnet #2)

Fold the source form into the contract, and repoint the stale example. The contract becomes: its source form is an integer literal, which may carry a trailing `'`, and its value after ordinary domain evaluation must be finite, an exact integer, nonnegative, and representable by `count_dtype`. The _Argument contracts_ example at line 468 drops "nonnegative", which is vacuous for a literal because there is no unary `-`, and refers to the contract by name instead of restating it.

### Aggregator identity result (Opus 5 #5)

Drop the identity-element claim. An entry-empty extent has no entries through which to broadcast its aggregate, so the aggregate is unobservable; that is all that needs saying, and it is true for every aggregator including count-like ones.

### Invocation phrasing (Opus 5 #6)

Use one phrasing at every invocation site instead of the present mix of "counted under" and "admitted by".

### Function organization bullet (Opus 4.8 #3)

No change. The section is explicitly descriptive and its sibling bullets carry no qualifier either.

### Ratio machinery in Digits (Ultracode F1, and Opus 5 #10 / Ultracode F4)

No normative change. Correct the claim that Digits supports testing every Iris feature, and state that behaviors which are not integer-valued are outside what Digits can exercise — ratio-to-count conversion, the inexact-index policy, and the exact-rational lift of postfix negation among them. The lift's illustration in the Digits appendix additionally notes that the form shown cannot appear in a fixture, since the single-digit source convention excludes it.

### Square/parenthesis tie-break (Ultracode F2)

No change to the rule. Record the rationale so the decision stops being re-raised:

- `[(complete-expr)]` parsed as two groupings has no usage need, because the two groupings' behaviors do not synergize. `[(…)]` was therefore taken as a distinct grouping operator.
- `[((complete-expr))]` then has three parses, and none is useful. `[ ((complete-expr)) ]` is useless for the same reason `[ (complete-expr) ]` is. `[( (complete-expr) )]` is useless because `[(…)]` resets segmentation to the default. `[ ( (complete-expr) ) ]` breaks apart an otherwise unified `((…))`, defeating the purpose of the parenthesis family.
- Since none is useful, all are disallowed rather than tie-broken.

### Diagnostics model (Ultracode F9)

Out of scope. State that the observable diagnostic surface — exception types, warning categories, multiplicity, ordering, and whether diagnostics carry source positions — is outside this specification, in the same manner as the RNG algorithm and the environment registry's version-resolution API.

### Division-effect table versus prose (Ultracode F19)

No change to the split. The prose explanations are longer because they clarify details; the table concentrates the data. Add a reference from the table's section to the detailed prose so a reader knows where the elaboration lives.

## Author corrections to the v0.8d edit

Raised by the author against text introduced in v0.8d.

### "Skips" is the wrong verb for an aggregator

An aggregator does not skip an entry-empty sampling unit. The unit is included, and the sum of no entries is `0`. The wording must not describe this as skipping. This reframing is the basis for the restructure discussed under _Entry-empty behavior_ below.

### "Fails before changing …" is doing no work

The count-representable definition ends "fails before changing division, order, carried entry identities, or RNG state". A failure aborts execution, so the caller never observes whether anything was changed first. The clause is dropped.

This also removes one of the two occurrences of "RNG state", a term Sonnet noted contradicts the counter-based, order-independent RNG design described in _Call-site keys and core RNG service_. The remaining occurrence in _Argument contracts_ should be reworded for the same reason.

### `C` needs no summation order

The Color aggregator prose pins `C` to "current sampling-unit order". Counting is order-independent — the accumulator adds one per unit and reduces mod 10 — so the order clause is removed. It also sat oddly beside `P`, whose summation order is explicitly implementation-defined.

### The compound-expression carve-outs are too heavy

The nonemptiness clause reads "this restriction governs the main expression only, not a definition's own right-hand side, and not a coord-assignment body". A coord-assignment body is a separate body kind and was never at risk of being caught by the clause. Both carve-outs are removed in favor of naming the subject directly as the **main expression**, a term the spec already uses in _Closed and open wraps_ and _Helper syntax_.

### Entry-empty behavior: invariant plus inline statements (Opus 5 #1)

The author prefers the pre-consolidation arrangement, where each function's entry-empty behavior was stated inline where that function is specified, partly because it keeps the four function categories descriptive rather than normative. Opus 5 #1 independently found that the consolidated rule contradicts the spec's own statement that the categories "do not determine those semantics", since after consolidation the categories became the only place some functions' entry-empty behavior is stated.

Resolution, splitting the universal part from the per-function part:

- Core states once, as an invariant rather than a dispatch: an entry-empty sampling unit supplies no representative and holds no entries, so nothing can be read from it and nothing can be broadcast into it.
- Whether such a unit is nevertheless **counted** — whether it occupies a ramp position, contributes to an extent's length, or increments a count-like aggregator — is part of each function's contract, stated where that function is specified, following v0.8c's inline arrangement.
- The four categories revert to pure description, so no registry field and no derivation from arity are needed, and Opus 5 #1 dissolves.

This also accommodates the author's correction above: a sum-like aggregator does not skip an entry-empty unit, it contributes the empty sum.

The restore is not a pure revert. Opus 5 #1 observed that v0.8c's inline arrangement never stated the behavior for Digits `C` or `K`, whose table entries say only "count sampling units within each extent" — under v0.8c the answer came solely from the category assignment, which is exactly the dependency being removed. Reverting without patching that hole would reinstate it, so both Digits entries must state their counting behavior explicitly.

### Integer literals under a narrow `value_dtype`

Drop v0.8d's compile-time rejection of integer literals that `value_dtype` cannot represent exactly. Decimal and fraction literals are already accepted inexactly, so singling out integers is inconsistent, and the dtype-pairing constraint decided above guarantees exactness for every integer up to the maximum supported length, which covers every structural use where a rounded value would name the wrong position.

The one residual hazard is closed separately: an explicit call-site ID is an identity rather than an arithmetic quantity, so a rounded ID would alias with its neighbour. The call-site ID contract therefore additionally requires the ID to lie within the exactly representable range.

### Promoting zero units (Ultracode F5)

Add a sentence to _Generalized parenthesis grouping_: promoting zero units yields an empty body partition scope; body value evaluation and RNG draws do not occur; source that is invalid independently of runtime structure remains invalid; and exit restores the original unit unchanged.

Operations over an empty scope complete vacuously rather than failing. Sorting in particular succeeds trivially, because there are no atoms to sort and no keys to evaluate, so neither the non-entry-empty-atom requirement nor the `nan`-key rule can be violated.

### `input_length_divisor` across specializations (Ultracode F7)

The finding is not about the meaning of `n` in `assess_length(n)`, which is defined. It is that `input_length_divisor` is a single integer on a compilation result that may hold several input-space specializations, and no rule says how per-specialization values combine, where `assess_length` does state one.

Resolution without new machinery: the constraints that establish the divisor are static block and stride arguments, which depend on the domain rather than the input vector space, and all specializations of one compilation share a domain. The divisor is therefore identical across accepted specializations, and one clause saying so closes the finding.

### Output vector space metadata (Ultracode F8)

Add `output_vector_space` to the compilation-result metadata: a registered name for a generator, and a registered name or `same_as_input` for a transformer.

### Normative grammar (Ultracode F10)

Out of scope. A token table, EBNF or PEG, and an ordered disambiguation pipeline are implementation work rather than specification content.

### Unregistered capital letter (Ultracode F14)

Add a sentence: a capital letter the active domain's function registry does not define is a compile-time error, as is a reference to an undefined helper function.

### A closed wrap is not a complete program (Ultracode F15)

Add a sentence to _Program structure_ stating that the root wrap's `>` must be omitted, so a source consisting of a closed wrap such as `s<K>` is not a program. Note while writing it that the minimal permuter is `<`, since a permuter requires the empty-name root wrap; `s<` is a minimal transformer, not a permuter.

### Footnotes

Of the four candidates, three — the diagnostics scope statement, the division-effect table cross-reference, and the tagged-array canonical-output note — are one-line statements that belong in the body. The square/parenthesis rationale becomes the sole footnote: it is long, and it explains why a form is disallowed rather than defining what the language is, which is the spec's purpose. Add a line to _Notation conventions_ describing the convention.

### Terminology for runtime-determined arguments (Ultracode F26)

Standardize on **nonliteral**. The distinction that drives behavior is the source form rather than when the value is known, so "dynamic" and "runtime-evaluated" are replaced, including in labels such as "Dynamic point index".

### Random-draw derivation (Ultracode F13)

Lift the derivation from the Color appendix into _Core and domain random behavior_, but state it as a suggestion for implementing the intended behavior rather than as a requirement. The normative content is that division units drawing independently receive distinct RNG keys.

Pin the ambiguous "when" to the unit's current dense position at the point the producer is evaluated, rather than to the position of its representative entry in the array as that entry entered the expression. The two differ whenever entries have moved: in `~R`, the atom at current position `0` carries the entry that entered at position `3`.

Accepted consequence: because the derivation is a suggestion, two conforming implementations may produce different random values for the same program and `rng_key`. This loses no guarantee, since the RNG algorithm, hashing, and distribution conversion are already implementation-defined.

### Literal versus nonliteral rotation amounts (Ultracode F17)

No change to the design, which is deliberate. Add a worked example contrasting the two ways of extracting `^4`:

- Extracting the operation into a helper function, as in `{.R=^4,.R}`, is safe. The body expands at the call site with `4` still written as an integer literal, so it still rotates by four atoms.
- Extracting the argument into a helper value, as in `{.x=4,^.x}`, is not. A helper-value reference is a nonliteral primary, so the amount is interpreted through `offset`, giving `offset(4, N) = 4N`, which reduces modulo `N` to a rotation of zero. `^{4}` behaves the same way for the same reason.

Include the absolute-count idiom `^{.k./C}`, which divides the desired count by the partition's atom count so that `offset` recovers it, and note that it requires a bound division operator.

### Explicit registry defaults and read validation (Ultracode F18)

No change. The spec already states the consequence and gives the `P` versus `P:;;0,2:` example, so the behavior is evidently deliberate rather than accidental.

### Tagged-array canonical output (GPT v0.8c finding 1)

Add a brief note stating that canonical tagged-array output — which coord system a printer emits, and whether the environment prefix is printed — is explicitly not normative.

### sRGB branch thresholds (Ultracode F24)

No change.

## Decisions after the v0.8e draft was written

Reached while reviewing the draft itself, and superseding the earlier entries they name.

### Count precision is documented, not constrained

This supersedes _Runtime counts and `value_dtype` exactness_ above. The dtype-pairing constraint is withdrawn, and with it the `value_dtype` clause that had been folded into count-representable division.

The constraint capped `float32` division counts near `2^24`. A 4096x4096 image is 16,777,216 pixels, exactly at that boundary, so the spec's own primary domain would have hit a hard wall at an ordinary size. The reviewers' finding was that the exactness claim was asserted without being guaranteed or checked, and documenting the imprecision discharges it as well as constraining does; Sonnet listed exactly this as an option.

_Numerical dtypes_ now names the three points where a count enters `value_dtype` arithmetic — the unit count in ratio-to-count conversion, a ramp's length, and a ramp's per-unit position — and states that counts beyond the exact range round there. _Ratio-to-count conversion_ and the linear-ramp definition carry pointers to it. Direct structural fractions remain exempt, since their arithmetic is exact integer arithmetic.

The call-site ID keeps its exact-representability requirement. An ID is an identity rather than a quantity, so rounding would alias two distinct written IDs instead of shifting a position by one.

### No new policy setting for count precision

`inexact_index_policy` governs a different phenomenon. It fires when the intended index does not exist, as in half of seven atoms, and choosing among the possible compromises is a legitimate per-program decision, which is why `allow` is its default. A count that rounds is not a compromise between valid answers; the intended answer exists and was lost. A permissive setting for it would be a suppression switch rather than a choice, so neither a new policy nor routing this through the existing one is adopted.

Relatedly, no gap exists between the specified and computed product. _Ratio-to-count conversion_ defines its result in terms of the `value_dtype` product and tests that product for integrality, so the computed float is the specified answer.

### Exact-rational arithmetic is bounded

After the domain's exact-rational lift and reduction to lowest terms, a direct structural fraction's numerator and denominator must each be `count_dtype`-representable, and so must their product. This keeps count-relative conversion in exact integer arithmetic without 128-bit or arbitrary-precision intermediates: the numerator and denominator are compile-time constants, so dividing the runtime count before multiplying keeps every intermediate bounded, and the only product of two constants is compile-time checkable. The bounds constrain the exact path alone; the same fraction used as an ordinary value rounds like any other literal.

### Rationale appendix rather than footnotes

Markdown footnote syntax is valid GFM but VS Code's built-in preview runs markdown-it without the footnote plugin and cannot render it. The square/parenthesis rationale moved to an _Appendix: Design rationale_, referenced by name like every other cross-reference.

## Open

Nothing outstanding.
