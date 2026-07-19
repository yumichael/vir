# Prompt

> Review this DSL spec `src/tori/systems/iris/spec/v0/spec_v0.6b1.md` and only this file. Really dig into the details. Try to break the language through edge cases. Also pick apart the writing. Only briefly comment on the style side though; what I really want picked apart is any lacking of logical coherence or precision. Also audit the specialized terminology invented in the spec; will alternatives suit their places better? Keep in mind these terms will likely be written into the implementation code, which could make them very hard to change after.

> No need to pick apart the design choices of the language. They are pretty much all already thought through and intentional. Some things other AIs are known to have complained about but I don't care about: the hard to parse syntax, used up capital letters namespace, lack of formal grammar. The RNG is underspecified because it's not important to have random effects be reproducible at this stage of the language, so don't care about that. Having full examples is out of scope for this spec; ideally it should read well with only small examples.

> Finally, also think hard about any possible addition features that would work well with the language.

# Review

I reviewed only [spec_v0.6b1.md](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md>). I did not assess the intentional choices you excluded.

Bottom line: the underlying semantic model is unusually coherent for a DSL this dense. The main risks are not broad design failures; they are a handful of rule collisions and undefined implementation contracts that could cause two reasonable implementations to disagree.

## Implementation blockers

### 1. Apostrophe ownership is contradictory

The universal rule says `'` belongs to the primary immediately to its left and negates it ([lines 75–90](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:75>)). Later:

- `!k'` makes the sort descending ([line 604](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:604>)).
- A piecewise integer marker with `'` means `N − n` ([lines 667–673](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:667>)).
- In resequence slots it means end-relative complement ([lines 707–715](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:707>)).

Consequently, `!a'` can mean either “ascending by `-a`” or “descending by `a`.” `!{a}'` is even less defensible under the current wording, because grouped expressions are explicitly negatable primaries. Piecewise does not say what `3''` means, although resequencing does.

This needs one normative ownership table: context, syntactic owner, meaning of odd/even chains, and whether ordinary primary negation remains expressible in that context.

**Decision**

`!a'` derives its meaning from what `a'` means in the usual Color domain, and then sort by that.

To resolve `!{a}'` adopt the rule that a primary is parsed greedily, so this means `!{{a}'}` and not `{!{a}}'`.

The other points can be addressed by adding more normative statements. No need for a table, as I understand (raise if I'm not correct).

**Clarification**

Postfix `'` has domain-supplied numeric semantics. Color binds it to IEEE `-x`; the Test domain binds it to `(10-x) mod 10`, like `Y`. Core lifts the scalar binding componentwise over vectors and preserves division. Prime chains in structural complement positions remain core-defined and do not invoke the domain binding. `!k'` is not universally a descending-sort form: it sorts by the domain-transformed key and is descending only when that transformation reverses the key ordering.

### 2. “Explicit vector references” do not exist anywhere else

Constructor-safe input-independent forms include “explicit vector references” ([line 789](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:789>)), but that is their only appearance. There is no syntax, value rule, lineage rule, resolution rule, or primary category for one.

Either remove the phrase or define the feature. It cannot safely remain as an implementation hint.

**Decision**

Remove it.

### 3. The initial division of transformer/permuter inputs is unclear

Vector arrays are described as self-contained values carrying division ([lines 11 and 175](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:11>)), but the canonical “initial division” applies to a vaguely defined “newly introduced” array ([line 250](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:250>)). The compilation APIs never explicitly say whether an input array’s existing division is honored or replaced.

This matters immediately for:

- A transformer receiving an already segmented value.
- A zero-length input carrying several distinct empty partitions or segments.
- Whether permuter output division can be passed into a later transformer.
- Validation of malformed or noncanonical caller-supplied divisions.

My reading is that transformer/permuter inputs retain their supplied division and only generator virtual inputs receive canonical initial division, but the spec must say so.

**Decision**

Correct. Described more thoroughly in the Claude review.

### 4. Helper lexical scope contradicts dynamic coord resolution

“Every identifier” in a helper body is said to resolve at definition time ([line 897](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:897>)); a few lines later, coord `a` resolves against the call-site vector space ([line 904](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:904>)). Coord letters are identifiers according to the lexical section.

The intended rule seems to be:

- Dot-prefixed lexical names resolve at definition time.
- Registry-backed coord meanings and ambient constructs resolve at the call site.

Say that rather than “every identifier.”

**Decision**

Ok.

### 5. Permuter dataflow vocabulary is not defined tightly enough

The correctness-critical terms “candidate output path,” “output-contributing,” and “control-only argument path” appear only in the permuter rules ([lines 999–1016](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:999>)). Reasonable compilers could disagree about a helper, nested wrap, piecewise marker, or branch that affects order but not payload values.

Define this as a dataflow analysis, probably with separate concepts for:

- Occurrence/payload provenance.
- Control dependency affecting selection or ordering.
- Division dependency.
- Argument-only values whose layout and payload are discarded.

Also, the proposed testing equality uses ordinary `==` even though the preceding sentence explicitly mentions `nan` ([lines 1003–1010](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:1003>)). Ordinary float equality is false for gathered `nan`. Use a NaN-aware comparison or describe occurrence-preserving gather without spelling it as `==`.

**Decision**

Addressed partially in Claude review. Agree that the "output-contributing" concept should be properly defined. Use your judgement to define it for me.

The `==` problem should be fixed. Fix it for me.

### 6. The Color function registry omits required kind contracts

Core requires every built-in to declare accepted and output kinds ([line 499](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:499>)); the domain contract repeats that requirement ([line 1112](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:1112>)). The Color appendix provides explicit kinds only for `N` and `M`.

It should explicitly settle:

- Whether `K`, `J`, `O`, `R`, `U`, `Z`, and `B` always output scalar.
- Whether `C` and `P` accept both scalar and vector.
- Whether vector `C` yields a vector with the count repeated per coord.
- Whether `X` and `F` are componentwise and kind-preserving.

The introductory “componentwise functions preserve kind” does not resolve 0-ary output kind.

**Decision**

Yes, add these explicit statements for me. I clarify some of these behaviors in my manual review.

## Other significant precision gaps

### 7. Sort tie equality is undefined

Sorting forms tie segments, so equality affects later semantics, not just presentation ([lines 608–614](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:608>)). “IEEE ordering” does not decide whether `-0.0` and `+0.0` are one tie or separate ties; IEEE numeric comparison and `totalOrder` differ.

Specify both the ordering relation and tie relation. Exact `value_dtype` numeric comparison with signed zeros tied is probably the least surprising, but this is a semantic choice the current text does not make.

**Decision**

Use IEEE numeric comparison (`<` and the other comparisons).

### 8. Explicit sampling through helpers loses its “explicitness” provenance

A caller-written sampling override bypasses the representative-read policy; registry defaults do not ([line 422](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:422>)). Helper level parameters are substituted during expansion ([lines 861–873](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:861>)).

The spec must classify:

- A level hard-coded in a helper body.
- A caller-supplied helper level forwarded into a built-in call.
- A helper declaration default forwarded into a built-in call.
- An omitted built-in level using its registry default.

Those can currently produce different policy behavior depending on how the compiler represents expansion.

**Decision**

As long as a sampling override is passed in it bypasses the representative-read policy.

**Clarification**

A level hard-coded in a helper body, a caller-supplied helper level forwarded into a function call, and a helper declaration default forwarded into a function call all count as explicit overrides and bypass the policy. Only an omitted function level supplied from the built-in registry default is implicit and governed by the representative-read policy.

### 9. `\` is serving as a token separator while retaining semantic effects

`F\<>` is prescribed when `F<>` would be captured as a space name ([line 141](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:141>)). But `\` has a domain-defined segmentation effect ([line 301](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:301>)).

In a domain where `\` resets segmentation, merely separating the tokens changes structure. The spec should explicitly acknowledge this as intended, or add a semantically neutral lexical separator.

**Decision**

That's fine. Acknowledge it.

### 10. The `W` endpoint functions are not fully specified

`rise` accepts both `0` and `1`, but the actual formula covers only `0 < r < 1` ([lines 1281–1288](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:1281>)). The prose gives discontinuity locations and values, but not a normative formula away from those discontinuities.

Give explicit `r=0` and `r=1` formulas rather than relying on an inferred limiting waveform.

**Decision**

You failed to read it properly: it says `W(0)=0`. I also think the formula can be expanded for free to `0<=r<1`. Check this and add it in if it's true.

**Clarification**

`W(0)=0` fixes the value at input `x=0`; it does not by itself define the parameter endpoints. The interior formula cannot be extended literally to either endpoint because it would evaluate `0/0` at `r=0, t=0`, and it would give `-1` rather than the required discontinuity value `0` at `r=1, t=-1/2`. Use the explicit endpoint formulas:

```text
r = 0: W = 0 when t = 0; otherwise sign(t)*(1-2*abs(t))
r = 1: W = 0 when t = -1/2; otherwise 2*t
```

### 11. Empty-expression insertion needs a normalization rule

The empty-input rule includes positions “before or after an operator” ([line 787](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:787>)), but only a simple leading `+` example is supplied.

The spec should decide, without needing a formal grammar, what ASTs result from:

- `A++B`
- `A**`
- `**A`
- Consecutive `\` or `\\`
- An expression containing only a binary operator

This is especially important for right-associative `**`.

**Decision**

See the manual review.

### 12. Slash blocking terminology overloads `n`

For `#/n`, `n` is the written divisor while the effective `#` argument is `N/n`; later, “resolved `n`” is used in the divisibility rule ([lines 628–637](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:628>)).

Use separate metavariables such as `requested_count` and `effective_size`, and state validation order. Do the same for `$/n`, whose effective stride has a subtly different structural interpretation.

**Decision**

Partially addressed in Claude review. Don't add the metavariables; just remove "the resolved", since it doesn't matter which `n` is taken, either way the count must be divisible by `n`.

### 13. Coord-system registry invariants are incomplete

Coord tuples have the correct arity, but the spec does not require letters within a tuple to be distinct ([lines 112–118](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:112>)). A tuple such as `(a,a,b)` makes extraction and assignment ill-defined. Derived-readable letter collisions should also be prohibited or defined.

**Decision**

Sure, explain that.

### 14. Runtime length contracts need boundary rules

`compile_generator` accepts `length: int`, but never explicitly requires it to be nonnegative and representable by `count_dtype` ([lines 961–969](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:961>)). Also state:

- Whether zero is valid; the rest of the spec strongly implies yes.
- That `length_base` is `1` when there are no constraints.
- That satisfying `length_base` is necessary but may not be sufficient because local runtime constraints remain.

**Decision**

Yes, make these edits.

### 15. A few smaller context holes

- Rotation and piecewise spell decimal ratios as `.f`, while the lexical section says `0.5` is equally legal and dropping the zero is only style ([line 71](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:71>)). State explicitly that both spellings are admitted.
  - **Decision**: fine.
- `*` resequencing does not explicitly say what happens in an empty partition; `+` exhaustion is specified, and point indices are invalid, but `*` should be named too ([lines 697–703](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:697>)).
  - **Decision**: `*` is a point index when used like a point index (same as `+`); you can add this explanation in, although you should double check if it's really necessary.
- “Not allowed nakedly” should be replaced with an AST-level statement: a resequence cannot be the direct root of a slot in a piecewise body with markers ([line 727](</Users/michaelyu/Library/CloudStorage/GoogleDrive-michael.yang2357@gmail.com/My Drive/mac/art/tori/src/tori/systems/iris/spec/v0/spec_v0.6b1.md:727>)).
  - **Decision**: answered in Claude review.

## Edge cases worth making conformance cases

Some are unresolved defects above; others are correctly specified but unusually easy to implement incorrectly:

- `!a'` and `!{a}'`.
- Piecewise `3''` versus resequence `3''`.
- Sorting keys `[-0.0, +0.0]`, followed by an operation sensitive to tie segmentation.
- `F\<>` in a domain whose `\` profile is `reset`.
- `^5`, `^5/1`, and `^{5}`: five atoms versus five whole-array ratios.
- `^0.5` versus `^.5`.
- `A++B`, `A**`, and `**A`.
- `[*]` and `[+]` on an empty partition.
- A zero-entry transformer input containing multiple explicit empty segments.
- A helper forwarding a supplied sampling level versus forwarding its default.
- `W:0:` and `W:1:` immediately to either side of both discontinuities.
- A permuter sort key containing conversions and value-changing helpers while the payload remains untouched.
- A caller input whose division contains duplicate empty boundaries.
- Coord-system registration with duplicate letters, which should be rejected.

**Decision**

Handled elsewhere.

## Terminology audit

The highest-risk names to settle before implementation are:

| Current term                            | Assessment                                                                                                                          | Suggested replacement                                                                     | **Decision**                                                              |
| --------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| **array division**                      | Most problematic. It collides with arithmetic division and divisibility throughout the same spec.                                   | **array structure** or **grouping structure**; `StructuralUnit` instead of `DivisionUnit` | no                                                                        |
| **value resolution**                    | Easily confused with image resolution and the many places where an index “resolves.” It really means a static uniformity guarantee. | **value granularity** or **uniformity guarantee**                                         | no                                                                        |
| **vector space**                        | Mathematically stronger than what sRGB/HSV-like values satisfy. Likely to leak deeply into code.                                    | **value space**, **vector type**, or simply **space**                                     | no                                                                        |
| **environment**                         | Sounds runtime-mutable, while this is a versioned core/domain binding.                                                              | **dialect**, **language profile**, or **binding**                                         | no                                                                        |
| **helper**                              | Friendly but vague in code and diagnostics.                                                                                         | **local value**, **local function**, **local operator**                                   | no                                                                        |
| **strictly 1-ary helper**               | Awkward and does not communicate the contrast cleanly.                                                                              | **explicit-subject helper** versus **ambient-subject helper**                             | **explicit-subject helper**                                               |
| **argument-result recontextualization** | Accurate but forbiddingly abstract.                                                                                                 | **argument alignment** or **positional realignment**                                      | no                                                                        |
| **intergroup variant**                  | Does not clearly say that blocks are the reordered units.                                                                           | **block-reorder variant**, **block shuffle**, **block reverse**                           | **interblock variant** along with **block shuffle** and **block reverse** |
| **call-site identity**                  | It is specifically an RNG concern.                                                                                                  | **RNG stream ID** or **random stream ID**                                                 | no                                                                        |
| **ordinary 0-ary generator**            | Collides with the top-level compiled “generator.”                                                                                   | **nullary producer** or **sample generator**                                              | rename "generator" to **producer** here, and also for the linear ramps    |

**Clarification**

The `generator` → `producer` rename applies to all function-category terminology, including ordinary 0-ary producers, linear-ramp 0-ary producers, random producers, and generic references to zero-ary producers. It does not rename `compile_generator` or the top-level `Generator` program classification.

Terms I would keep: **atom**, **partition**, **segment**, **resequence**, **permuter**, **input lineage**, **representative read**, **atom layout**, and probably **wrap**. They are distinctive and mostly match their semantics.

## Additions that fit the language

The best-fitting additions are those that reuse the existing resolution, lineage, and layout machinery:

1. **Explicit index interpretation modes.** Dynamic postfix arguments are always ratios, so runtime-computed absolute indices and runtime-computed end-relative indices are unavailable. Add explicit “absolute,” “ratio,” and “from-end” modes without changing current defaults.

2. **A semantically neutral sequence delimiter.** This would solve vector-space-name token separation without invoking a domain pipeline segmentation effect.

3. **A value-selecting conditional.** A pointwise `where`/conditional that selects between two value branches would fit the existing binary layout-join, scalar broadcast, resolution, and vector-space conversion rules. It would add expressive power without introducing filtering or violating entry-count preservation.

4. **Core structural introspection.** Expose current unit index, unit count, partition index, and perhaps normalized position as core concepts rather than relying on every domain to recreate parts of them through `K` and `C`.

5. **Explicit lineage anchors.** A concise way to name the current vector layer or an enclosing input would make scalar coord extraction and deeply nested helpers easier to reason about. This might also be what the stray “explicit vector references” phrase was anticipating.

6. **Assertions/contracts.** Runtime/compile-time assertions for uniformity, integrality, finiteness, non-NaN, and divisibility would work naturally with the existing policies and make sophisticated filename programs debuggable.

**Decision**

Skip all.

## Brief writing assessment

The prose is generally strong: it anticipates interactions, distinguishes structural from numeric semantics, and uses small examples effectively. The main stylistic problem is that normative rules, implementation advice, and author recommendations sometimes share the same paragraph. Marking those categories explicitly—“Normative,” “Domain requirement,” and “Guidance”—would expose contradictions earlier.

The long taxonomy of **unit term / term / unit expression / expression / compound expression** is also hard to retain. Even if the syntax remains unchanged, parser-oriented names such as “application chain,” “pipeline chain,” and “binary expression” would make both implementation code and diagnostics easier to read.
