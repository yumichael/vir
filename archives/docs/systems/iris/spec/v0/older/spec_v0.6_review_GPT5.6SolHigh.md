---
title: Review of Iris Language Specification v0.6
reviewer: GPT 5.6 Sol High
status: stable
---

Overall, **v0.6 is substantially more coherent and close to implementable**. The changes around positional helper values, constructor lineage, mixed scalar/vector piecewise slots, final scalar broadcasting, zero-parameter helper terminology, and inclusion of `array_length` in RNG identity all resolve real problems from v0.5.

I still see **four core semantic blockers**, followed by several localized issues.

## 1. Helper-function calls have contradictory division semantics

The division table says:

> Function application (postfix function on a value) — division preserved

But helper functions are defined as behaving like call-site expansion, and their bodies can contain operations that change division. The resolution table already correctly says a helper function gets the resolution of its expanded body.

For example:

```iris
{.x.F=.x#2,K.F}
```

The expanded body of `.F` performs `#2`, so it should redefine segmentation into two-atom blocks. The function-application row instead says the call preserves the division that `K` had before the call.

The same uncertainty applies to custom helper binary operators. If the operator body ends in a blocking, rotation, resequence, or grouping operation, does the body's division survive, or does the fact that the call syntactically occupies a binary-operator position force the ordinary binary reset?

I think your macro model implies:

- **Registry-defined built-in function application:** preserves division.
- **Helper-function call:** has the division effect of its expanded body.
- **Custom helper binary operator:** explicitly state whether it has expanded-body division or an obligatory binary-operator reset.

The current “analysis is identical whether inlined or emitted as a function call” wording strongly favors expanded-body semantics. The division table should distinguish built-ins from helper functions.

## 2. Argument reads do not define how the argument’s division aligns with the subject’s division

This is most visible for sort keys, but it is a general argument-contract problem.

A sort needs one key per **subject atom**. Yet its key can be any primary, including a grouping or resequence that changes the key value’s atom structure. Preserving entry count does not imply preserving atom count: inside `[(…)]`, atoms can contain different numbers of entries, so a resequence can duplicate several small atoms and omit a large atom while preserving the total number of entries.

The specification then says only the key’s representative atom values matter, without establishing:

- that the key has the same number of atoms as the subject;
- that each key atom corresponds to exactly one subject atom;
- whether representatives are taken from the key’s atoms or from the subject’s atoms;
- what happens when their atom spans differ.

This also affects atom-read function options. An option expression can produce a value with division different from the pre-call subject, but the contract says the option is read at an atom level “of the subject.”

You need one general rule for argument results. The cleanest rule appears to be:

> After an argument expression is evaluated, its dense per-entry result is positionally recontextualized onto the subject’s division before the declared representative read occurs. The argument expression’s own temporary segmentation and atomization do not determine the read units.

That is analogous to helper-value recontextualization and makes “partition-read,” “segment-read,” and “atom-read” unambiguously refer to the consuming subject’s units.

The alternative is to require structural congruence at the read level, but that would reject many expressions unnecessarily.

## 3. Vector-space reconciliation is specified for piecewise slots, but not for general expressions

The new piecewise rule is good: mixed vector slots are converted to the enclosing space, and scalar slots are broadcast there.

The equivalent rule is missing for ordinary expression composition. Consider a transformer expression conceptually like:

```iris
s<...> + ok<...>
```

Both wraps are outermost relative to their respective operands, so each vector result remains in its named space. The binary operator requires a vector pair, but the specification does not say whether:

- one operand is mapped to the other’s space;
- both are mapped to the surrounding active space;
- differing spaces are a compile-time error;
- one wrap changes the active space for the entire containing expression.

A related ambiguity occurs at API return. Without a root vector-space wrap, `compile_transformer` selects the input space as the output space. But if the completed result is a vector tagged with another space, the spec says neither that it is mapped back nor that compilation fails.

There is also a generator-root issue. Top-level helper definitions are legal before the main expression:

```iris
.v = some-vector-expression,
s<...>
```

For generator compilation there is no input vector space before entering `s<>`. If `.v` needs a vector-space context, its active space is undefined. You should specify whether:

1. the required generator wrap must be the root around the **entire compound expression**, including helper definitions; or
2. helper definitions before it are allowed, with the eventual root wrap retroactively supplying their active vector-space context; or
3. only space-independent top-level helper definitions are allowed before the wrap.

I recommend making the generator’s root wrap syntactically enclose the whole compound expression. For general vector operands, either require equal vector-space tags or explicitly convert both to the current active space. The final API boundary should explicitly map a vector result to the selected output space.

## 4. The `compile_permuter` guarantee is false for input-dependent permutations

It currently says that the function returns `idx` such that the equivalent transformer produces `arr[idx]` “for any input `arr`.” Immediately afterward, it explains that the actual input array is necessary because sorting may use its coordinates.

Those statements conflict. For a source such as `!r`, different arrays generally generate different index arrays.

The normative guarantee should be closer to:

```text
For the supplied input_array and rng_key, the returned idx satisfies:

equivalent_transformer(input_array, rng_key) == input_array[idx]
```

You may then separately say that the returned `idx` can be applied to another positionally aligned array to apply the already-determined permutation. It is not generally the permutation that rerunning the equivalent transformer on that other array would choose.

## 5. Coord-system cardinality and target inference need slightly sharper wording

The spec first says a vector space has a “fixed-arity coordinate tuple,” then says coord-system tuple size may vary even within one vector space. Those can coexist only if the first statement means the base representation has fixed arity while alternate representations may have different cardinalities. At present it reads as a direct contradiction.

If differing cardinalities are intentional, you should explain:

- what the dimension/arity of a vector value means;
- whether alternate systems may be redundant or noninvertible outside a constrained manifold;
- what guarantees are required of their mappings.

Also, “assignment-target letters … must collectively identify exactly one registered coord-name tuple” should explicitly mean:

> The set of target letters must be a subset of exactly one registered coord-name tuple.

That rule has an important consequence worth giving an example for. In `s<>`, `{h=K}` is ambiguous between `hsv` and `htl`; in `ok<>`, an updater containing only `l_` is ambiguous between `lab` and `lch`. If those are intentionally invalid, say so. Otherwise you need syntax that names the intended coord system.

## 6. The `+` resequence term has three underspecified cases

The complementary pool excludes indices explicitly selected by integer, fractional, or slice terms, but it does not mention a **dynamic point index**. Since dynamic indices are evaluated before selection starts, it is unclear why they would not also be removed from the pool.

The output ordering of multiple `+` terms is also not quite defined. A uniformly sampled set is not enough because each `+` occupies a particular position in the resequence output. Specify either:

- left-to-right draws without replacement; or
- a uniformly random ordered `k`-tuple of distinct pool elements.

Finally, explicitly state that evaluation fails if there are more `+` terms than available pool elements.

A compact rule would be:

> Resolve all nonrandom terms first. Remove the union of every index they select, including dynamic point indices and slices, from the pool. Then fill `+` terms from left to right by uniformly drawing without replacement; fail if the pool is exhausted.

## 7. The Color function registry does not satisfy the option-contract requirements declared by the core

The core says each semantic-option contract specifies its value domain, default behavior, accepted source form, and read level. The Color appendix gives the common accepted source form and atom-read level, but several individual contracts remain incomplete:

- `Q:duty:` has a default but no valid range.
- `W:rise:` has a default but no valid range.
- `X:octaves,persistence:` defines the `octaves` domain, but not its default, and gives neither the domain nor default status of `persistence`.
- `F:alpha:` does not say whether `alpha` is required or defaulted, nor its valid domain.
- `N:p:` and `M:p:` default to 2, but do not define valid `p` values or exceptional behavior for zero, negative, infinite, or `nan` values.

The waveform descriptions would also benefit from formulas. In particular, “always odd” plus a variable rise fraction is difficult to reconstruct uniquely from prose.

A small registry table with columns for **required/default**, **value domain**, and **exceptional behavior** would fix this.

## 8. The Sten mapping is not defined for the values Iris actually permits

Ten and Sten coordinates are stored as floats, and core Iris allows arbitrary floating-point coordinate values. But the Sten mapping interprets a vector as a three-digit integer and then decomposes a result into hundreds, tens, and ones digits.

That is well-defined for exact integer coordinates in `[0,9]`, but not for values such as:

```iris
ten<{a=.123,b=0,c=0}>
```

Nor is behavior stated for out-of-range values, infinity, or `nan`. Yet generator expressions and transformer inputs can produce them.

You should either:

- make Ten/Sten discrete spaces whose vector inputs and constructor results are validated as exact digit integers;
- normalize every coord modulo 10 and define a deterministic quantization rule before digit decomposition; or
- replace the decimal-digit mapping with a total floating-point bijection.

Because this is only the test appendix, it does not block the core language, but it currently prevents the test domain from being a complete conforming domain.

## Smaller edits

- Define the ramp edge cases explicitly. The displayed formula for `K` contains division by `N−1`, while `numpy.linspace(0,1,1)` returns `[0]`. State `K(0) = []` and `K(1) = [0]`, assuming that is intended.
- Change “Initial state (on entry to a partition)” in the division table to “Initial division of a newly introduced array.” Existing partitions do not always enter evaluation with one segment.
- In the constructor helper-expansion rule, replace the temporal phrase “before an input-independent form establishes a value” with an input-dependency rule. Binary operands branch independently, so an input-independent left operand does not establish an input for an empty right operand.
- State whether helper functions accept no semantic options but may accept an identity-row override such as `.F:;2:`.
- In the domain/core boundary, describe `R`, `U`, `Z`, and `B` as the Color domain’s random primitives rather than implying every possible domain supplies those exact letters.

My assessment is that **issues 1–4 should be settled before implementing the semantic analyzer**. The rest are mostly local specification repairs. The language model itself now feels stable; the remaining problems are chiefly about where independently evaluated values rejoin—helper-call expansion, argument divisions, vector spaces, and permuter provenance.
