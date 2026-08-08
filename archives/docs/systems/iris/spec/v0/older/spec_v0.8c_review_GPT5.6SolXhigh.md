---
title: Review of Iris Language Specification v0.8c
reviewer: GPT 5.6 Sol Xhigh
status: stable
---

# Review of Iris Language Specification v0.8c

## Scope

This review considers only `spec_v0.8c.md`. I did not consult earlier Iris specifications, existing reviews, the implementation, or the test suite.

## Overall assessment

This is a strong specification. The difficult parts of the language—division structure, entry-empty units, latent atomization, positional value joins, argument recontextualization, representative reads, input lineage, and runtime-polymorphic vector spaces—mostly fit together as one coherent model. The examples tend to explain the exact edge on which an implementer would otherwise make a different choice. The separation between core behavior and domain bindings is also unusually disciplined.

I found no broad design contradiction. I did find several boundary contracts that should be tightened before calling the version implementation-complete. The first five can produce different values or validity decisions in otherwise reasonable implementations. The final finding concerns diagnostics, which the spec treats as observable but does not fully order or count.

## Findings

### 1. Major — tagged-array coord-system normalization and canonical output are undefined

The overview says every vector array carries dense base-coordinate data (line 11). Tagged array notation nevertheless accepts any registered coord system in its header (lines 367–390), and the Digits compact form explicitly interprets digits in the header's coord order (line 396). The parser section never says when those coords are mapped into the space's base system, while the canonical-printer rule specifies structural markers and float spelling but does not say which coord-system header to print (lines 394–447).

For example, `ten(pqr): 123` supplies `(p,q,r) = (1,2,3)`. One implementation could correctly inverse-map that to base `abc = (1,1,1)`; another could place `(1,2,3)` directly into base storage. Even if all parsers map to base, a canonical printer could emit either `ten(abc): 111` or `ten(pqr): 123`. The current text does not choose.

Specify that parsing an alternate-system header applies that space's deterministic direct mapping into base coordinates. Then either require canonical output to use the base coord system, or make the printer's requested output coord system an explicit parameter and stop calling context-dependent output canonical. Also say whether canonical output includes the environment prefix.

**Decision**: No action.

### 2. Major — explicit RNG call-site IDs lack a complete numeric contract

Call-site IDs are structural numeric arguments and therefore undergo ordinary domain evaluation, including trailing `'` (lines 453–466). Their individual contract, however, says only “nonnegative integer literal” (lines 600–612 and 1297–1301). It does not require the evaluated result to be finite and exactly integral, say whether it must fit `count_dtype`, or define an alternative range used by RNG hashing.

This matters because literal classification survives a trailing `'`. In Digits, for example, the ID literal in `R:;4':` evaluates to `6`; a future domain's `'` binding could map an integer literal to a noninteger. Large literal IDs also pass through `value_dtype` under the general argument rule, with no stated overflow or precision decision.

Define the ID contract in the same explicit style as blocking: after domain evaluation, the value must be finite, an exact integer, and nonnegative. Then state either that it must be representable by `count_dtype` or that IDs are arbitrary-precision integers consumed by the key derivation. An example distinguishing `R:;4':` (transformed ID) from `R:;4:'` (negated function result) would close the syntax edge as well.

**Decision**: Change it in the same style as blocking and state it must be representable by `count_dtype`. Do not add the additional example.

### 3. Major — direct structural integer literals can silently name the wrong integer

The spec preserves the exact numerator and denominator of a direct structural fraction (lines 71–73), but gives a direct integer literal no equivalent treatment. All scalar arguments otherwise become `value_dtype` (lines 224–231), and signed literal positions merely require the resulting float to be an exact integer (line 482). Rotation applies the same evaluated-integer rule (lines 796–800).

With the default `float64`/`int64` pair, `9007199254740993` is representable by `count_dtype` but rounds to `9007199254740992` in `value_dtype`. The rounded value is still an exact integer-valued float, so a source such as `^9007199254740993` appears to be accepted with the neighboring rotation amount. On a three-atom partition the intended integer is `0 mod 3`, while the rounded integer is `2 mod 3`, so this is observable even on a tiny array.

Define a direct structural integer alongside a direct structural fraction and retain its digit sequence through validation and `count_dtype` conversion. A simpler alternative is to reject a structural integer literal when conversion to `value_dtype` does not exactly preserve the source integer, though that unnecessarily gives up part of an `int64` count domain. If trailing `'` is allowed, the domain's exact-rational lift can naturally operate on `n/1`.

**Decision**: Correct me if I'm wrong, but the spec does not appear to clearly articulate whether an integer literal is stored as (and therefore immediately converted to) a `value_dtype` or a `count_dtype`. Integers not both representable by `int64` and `float64` are not in practical use. I propose to state somewhere that use of integer literals not representable by both `count_dtype` and `value_dtype` has undefined behavior. Double check if there could be a better solution that remains simple.

### 4. Moderate — attached division data has no `count_dtype` representability boundary

`count_dtype` owns counters, indices, lengths, and segment boundaries (lines 224–231). Division permits arbitrarily many distinct entry-empty siblings at the same span and arbitrary finite explicit latent structure (lines 272–284). At the transformer/permuter API boundary, however, only dense entry length is required to fit `count_dtype`; attached division data need only satisfy the structural invariants (lines 1196–1209).

Because empty units do not consume entries, a division can have a representable dense length but an unrepresentable number of partitions, segments, or atoms. Such a value is valid under the stated invariants but cannot use `count_dtype` for unit ordinals, child offsets, or some structural-operation results. Different implementations may reject it at different points or overflow internal bookkeeping.

Add one API-boundary invariant covering the coherent concept of count-representable division data: every materialized unit count, child offset/count, and stored boundary needed by core operations must be representable by `count_dtype`. Require operations that create division data to preserve that invariant and fail before structural mutation when they cannot.

**Decision**: Add it.

### 5. Moderate — Color `Q`'s branch formula conflicts with global `nan` propagation

Core requires value-producing functions to propagate `nan` (lines 239–243). The Color table defines `Q` as `z = x mod 1`, then `+1` when `z < duty`, else `-1` (lines 1482–1498). Under ordinary IEEE comparison behavior, `x = nan` makes `z = nan`, the comparison is false, and the written branch rule returns `-1`. The same issue arises for an infinite `x`, because `inf mod 1` is indeterminate and produces `nan` under the spec's nontrapping arithmetic.

State that `Q` returns `nan` whenever computing `z` produces `nan`, before testing the branch. Also qualify the prose about transitions: `duty = 0` produces constant `-1` and `duty = 1` produces constant `+1`, so the stated pair of discontinuities applies only for `0 < duty < 1`.

**Decision**: Make the change.

### 6. Moderate — warning multiplicity and order are not specified even though diagnostics are observable

The representative-read section requires laziness not to change diagnostics (line 572), and conversion optimization is likewise forbidden from changing diagnostics. Representative-read `warn` suggests a warning for each nonuniform unit (lines 558–564), while the inexact-index policy says only “emit a warning” for a nonintegral product and does not say whether that means per conversion, partition, operation, call site, or execution (lines 1277–1285). The NaN-output policy has another compile-time/runtime split (lines 245–253).

This leaves parallel and vectorized implementations without a normative observable target. For one operation applied to several partitions, one implementation may emit one aggregate warning and another one warning per partition while both follow the numeric rules.

Either define warning events and their deterministic order—for example, compile warnings per expanded call site, runtime conversion warnings per failed conversion in partition-scope order, and one NaN-output warning per execution—or explicitly declare warning count and order nonsemantic and narrow “must not change diagnostics” to the set of diagnostic categories and affected source sites.

**Decision**: No action.

## Recommended disposition

Resolve findings 1–3 before freezing v0.8c because they affect interchange, RNG identity, and structural results. Finding 4 should be settled with the dtype/API contract. Finding 5 is a small local correction. Finding 6 needs either a normative event model or an explicit statement that diagnostic aggregation is implementation-defined.

After those changes, the specification looks ready to drive an independent implementation and a conformance suite.

## Follow-up resolutions

These record decisions reached in discussion after the per-finding decisions above. Where a resolution refines a decision, the refinement governs. Findings 1 and 6 keep their decision of no action.

### Finding 2 — call-site ID contract

Confirmed. State the contract once where the call-site ID row is introduced, in the same style as blocking: after domain evaluation the value must be finite, an exact integer, nonnegative, and representable by `count_dtype`. Refer to that single statement from the RNG section and from the non-function constructs that carry an ID row, rather than restating it at each site.

The consequence is accepted deliberately: because IDs are domain-evaluated, `R:;4':` is ID `6` in Digits and is rejected in Color as negative, so RNG identity is domain-dependent. The additional example is not added.

### Finding 3 — integer-literal precision

The premise needs one correction. The spec does state that an integer literal is `value_dtype`: ordinary Iris values contain only their evaluated `value_dtype` numeric content, a scalar expression used in an argument slot produces `value_dtype` values, and the numeric-kinds section assigns coordinate values to `value_dtype` generally. What is missing is a pointer in _Number literals_, where a reader looks first.

Resolution: reject at compile time any integer literal whose conversion to `value_dtype` is not exact. No direct structural integer concept is introduced, and the behavior is not left undefined. This is consistent with the design rather than a new restriction, because count-relative conversion already converts the unit count `N` to `value_dtype` and multiplies there, so exact float representability of counts is assumed throughout.

The consequence under a non-default `value_dtype` is accepted: with `float32`, `^16777217` is rejected.

### Finding 4 — count-representable division data

Accepted, with three scoping points. Name the concept **count-representable division** and define it once in _Array division_ beside the existing invariants, referring to it from _Numerical dtypes_ and from the transformer and permuter API boundaries. Limit it to materialized structure, because implicit singleton tails are infinite in depth and cannot be covered. Include the second half of the recommendation: operations that create division data must preserve the invariant and must fail before structural mutation when they cannot.

### Finding 5 — Color `Q`

Local fix only. State that `Q` returns `nan` whenever computing `z` produces `nan`, before the branch test, and qualify the transition prose to `0 < duty < 1`. `G`'s separately stated `nan` behavior stays as written; no general branch-propagation rule is hoisted into the Color preamble.
