---
title: Review of Iris Language Specification v0.8b
reviewer: Claude Opus 5 Max
status: draft
---

# Review of Iris Language Specification v0.8b

Read in isolation: only `spec_v0.8b.md`, without reference to earlier spec versions or prior reviews.

## Overall

The spec is in strong shape. The core/domain split holds up under scrutiny, the division model
(partition → segment → atom → latent atoms, with implicit singleton tails) is applied consistently across every
construct that touches it, and the resolution/uniformity/representative-read layer is more rigorous than most DSL
specs attempt.

The worked examples were verified rather than taken on trust, and they are correct:

- The `((@))`, `((#1))`, `((;1;@))`, and `((2,1,0))` projection traces reproduce exactly as written.
- The `a+b-1` nesting claim checks out for `((((E))+F))`, including the parse depths asserted for `(((E)))` and
  `((E)+F)`.
- `(.4:.6,:.4,.6:)` really is a permutation under ties-to-even rounding at both `N=5` and `N=7`.
- The HSV and HSL forward and inverse formulas are correct, including the hue-sector table, the `hsv` offset `v-c`,
  the `htl` offset `l-c/2`, and the claim that retaining either `(s,v)` or `(t,l)` preserves the same chroma and RGB
  offset.
- The sRGB transfer pair is correct and its two thresholds are mutually consistent (`0.04045 / 12.92 = 0.0031308`),
  so the negative-value claim about the linear branch holds.
- The OKLAB matrices and their inverse are the standard ones.
- The Sten arithmetic is correct (`7 · 143 = 1001`, `143 · 861 = 123123`).

Findings below, ranked.

## Substantive

### 1. Dynamic point index: "ratio" vs "signed ratio"

*Resequencing*, dynamic point index bullet, dynamic endpoint bullet, and *Position argument interpretation*.

The point-index bullet says a dynamic point index "is always interpreted as a ratio of the current input atom count."
The endpoint bullet says a dynamic endpoint is "interpreted as a **signed** ratio." *Position argument
interpretation* pins down only the `q = 1` case, where both readings agree.

For `q = -0.5` they diverge. Plain `offset` gives `-N/2`, which is always outside `[0, N-1]`, so every negative
dynamic point index is dead syntax. Signed-ratio position gives `N/2`, which is end-relative and matches how literal
indices behave through signed-literal position.

Pick one and state it. If the intent is plain `offset`, say explicitly that negative dynamic point indices are always
invalid, because the asymmetry against literal indices will surprise readers.

### 2. Ratio-to-count conversion: exact or `value_dtype` multiply?

*Ratio-to-count conversion*, step 1.

"Form the theoretical product `q × N`. … otherwise multiply the evaluated `value_dtype` value by `N`." The word
"theoretical" implies exact real arithmetic over the float's exact value; "multiply the evaluated `value_dtype` value"
implies a float multiply. Step 2's integrality test depends on which is meant.

Concretely, with `q = .1` and `N = 10`: the exact product is `1.0000000000000000555…`, which is not integral, so
`error` rejects. The `value_dtype` multiply rounds to exactly `1.0`, so `error` accepts. Same source, same policy,
opposite outcome.

### 3. Helper level defaults bypass the representative-read policy

*Representative reads*: "Hard-coded levels, forwarded levels, and helper defaults count as explicit; registry defaults
do not."

Consequently `value P` validates uniformity under the default `error` policy, but a helper declared as
`.x.F:;;.s=0:=.x P:;;.s:` and invoked as `value.F` does not — same numeric level, same subject reads, no validation.
A helper author can silently disable a safety check for every caller.

This may be intended, and it is consistent with *Helper syntax*'s stated goal of making the helper author define how
sampling and extent affect the expanded body. But the consequence is not stated anywhere, and it is the sharpest edge
in the current draft.

### 4. The `a+b-1` composition rule is stated more generally than it holds

*Generalized parenthesis grouping*: "a depth-`b` grouping evaluated inside the body of a depth-`a` grouping gives its
own body the same net projection as depth `a+b-1` relative to the outer input."

True for `b ≥ 2`, because latent levels are value-carried and immune to intervening segmentation. False for `b = 1`
once the body changes segmentation, because `P_1` promotes the body's *current segments*.

In `((#1(@)))` the rule predicts that `@` behaves as at net depth 2 — reversing all first-latent atoms within the
promoted current atom. But `#1` has already placed each exposed atom in its own segment, so `(@)` promotes
single-atom partitions and `@` is a no-op.

Scope the claim to the case where the depth-`b` grouping is evaluated on the projection as entered, or split it: the
exposed atom level composes unconditionally, the promoted unit does not when `b = 1`.

### 5. Digits structurally cannot express entry or latent levels

*Array division* (level table note), *Surface syntax* (level literals), and the *Digits domain* appendix.

Under the single-digit source convention, Digits literals are `0` through `9`, and level slots require `-inf` or an
integer no greater than `2`. Digits sampling and extent are therefore confined to `{0, 1, 2}`. Even setting the
convention aside, `1/0'` evaluates to `(10 − inf) mod 10` = `nan`, so `-inf` is unreachable by two independent
routes.

The level-table note acknowledges the fact but not the consequence. The domain built for "hand-traceable testing of
every Iris feature" is the one domain carrying explicit latent-atom fixtures, and it cannot spell latent-level or
entry-level sampling at all. Explicit entry sampling, latent sampling, the policy-bypass rule in finding 3, and every
ratio-based structural argument are therefore Color-only.

Either carve a convention exception for level slots, or state the coverage boundary explicitly in the Digits
appendix.

### 6. "signed ratio" collides with the defined term *signed-ratio position*

*Rotation*.

Rotation says a fraction or decimal literal "is a signed ratio," then two lines later says rotation "deliberately
differs from signed-literal positions" and uses plain `offset(q, N)`. So an unbolded phrase means something different
from the bolded term defined in *Ratio-to-count conversion*, inside a paragraph that references the neighboring term.

This is precisely the drift that the project's "define the concept once and refer to it by name" rule targets.
Suggested rewording: "interpreted as a ratio of the partition atom count via `offset`."

### 7. Uniformity equality and signed zeros

*Value shape, resolution, and uniformity*: "scalar equality is exact `value_dtype` equality with all `nan` values
treated as equal to one another."

The `nan` patch implies IEEE `==`, under which `-0.0 == 0.0`. So a unit holding `[0.0, -0.0]` is uniform, passes
`error`, and a representative collapse silently drops the sign.

The spec addresses signed zeros deliberately in three other places — sort ties, compact Digits printing, and permuter
provenance — so the omission here reads as an oversight rather than a decision. One sentence either way.

### 8. Digits `T:y:` option contract is incomplete

*Digits domain* function table, against *What a domain supplies*.

The domain-binding requirements call for each option's default/value domain, accepted source form, and default
representative-read level. Digits supplies only the read level, and states it twice (in the prose bullet list and
again in the function table). Required-vs-default and value domain are unstated, and Digits has no analogue of
Color's blanket "accepts a number literal or delimiter-free scalar expression unless stated otherwise" sentence.

## Design questions worth deciding explicitly

### 9. Should division-level literals be domain-evaluated at all?

This is the root cause of finding 5. Levels are pure core structural metadata, yet their spelling routes through the
domain's negation binding, so a domain can lose the ability to name half the level space.

The principle in *Postfix negation marker* — "Postfix negation has no syntax-carried structural meaning" — is clean
and worth keeping. But the level slot is the one place where the cost is a genuine expressiveness hole rather than
merely a surprising number. A core-fixed level token would resolve it without weakening the principle elsewhere.

### 10. Why is `[((E))]` an error rather than tie-broken?

The depth-one rule resolves `[(E)]` in favor of the atomizing operator. The depth-two-or-greater rule rejects the
analogous form outright.

Extending "atomizing wins" uniformly would make `[((E))]` atomizing around `(E)` and `[(((E)))]` atomizing around
`((E))`, with `[{P_d(E)}]` available for the other reading. That is one rule instead of two, and it removes the only
syntactically complete but rejected form in the language.

The counterargument — a hard error is more discoverable than a silent pick — is legitimate. The spec should state
which it chose and why, since as written the asymmetry between depth one and depth two looks unmotivated.

### 11. Reproducibility undercuts the filename goal

The *Overview* makes source-as-durable-record a stated goal, and *Program structure* gives durability advice about
naming the environment explicitly. But default call-site IDs are an "implementation-defined stable syntactic hash,"
and *Reproducibility across executions* guarantees exact random output only for the same implementation version.

So any source using randomness without explicit call-site IDs is not durably reproducible, including across upgrades
of the same implementation. Either normatively specify the ID derivation (a defined traversal index would suffice),
or place the durability caveat next to the environment guidance where readers will actually meet it.

### 12. Color's function registry is exactly saturated

K J O R U Z B I S Q W A E L G T Y V H D X F C P N M — all 26 capitals, no duplicates, no free letters. Adding any
built-in to Color requires displacing an existing one.

Helper functions and other domains provide escape valves, so this is not a defect. It is worth being deliberate about
now rather than discovering it later.

## Minor and editorial

- *Resequencing*: "`*` and `+` **can** be used as point-index terms" reads permissively, and the slice bullet
  excludes them only by omission. Add "only."
- *Surface syntax*: "place identities in their second row" means call-site IDs, but "identity" already carries two
  other loads in this spec — the identity operation (`{}`, `()`, `I`, the empty implicit-input reference) and the
  algebraic identity element in *Empty division units*. Use "IDs."
- *Resolution inference*: the table has a row for helper functions but none for helper-value references; that rule
  lives only in prose under *Helper values*. Add the row.
- *Implicit-input reference* and *Constructor coord assignment*: input-unavailability is stated for "bodies and their
  right-hand sides," and the analysis is framed as happening "after helper expansion" — but helper *values* are
  frozen, not expanded. `{.x=, h=.x}` should be invalid for the same reason `{r=}` is; say so.
- *`compile_permuter`*: "a vector-space mapping whose result survives to output is always value-changing" appears
  unreachable for permuters, since named open wraps are barred and every closed wrap round-trips under the following
  clause. Harmless, but worth confirming it is not dead text.
- *Vector spaces and coord systems*: "not assignable in any coord system that does not register `c`" is tautological.
  The point is that no `s<>` coord system registers it.
- Policy defaults are asymmetric without motivation: the representative-read and NaN-output policies default to
  `error`, the inexact-index policy to `allow`. Probably deliberate, since ratio indices are meant to be ergonomic,
  but one clause would settle it.
- *Linear-ramp 0-ary functions*: `K` specifies its `N=0` behavior; `J` and `O` do not. Trivially inferable, but the
  table is otherwise exhaustive.

## Summary

Nothing here is structural; the model holds. Findings 1, 2, and 3 are the ones to fix before anything downstream
depends on them, since each changes observable behavior rather than wording.
