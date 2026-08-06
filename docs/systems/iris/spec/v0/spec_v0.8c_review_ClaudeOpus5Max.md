---
title: Review of Iris Language Specification v0.8c
reviewer: Claude Opus 5 Max
status: stable
---

# Review of Iris Language Specification v0.8c

Read in isolation: only `spec_v0.8c.md`, without reference to earlier spec versions or prior reviews.

## Overall

This is a strong document. The hard parts — the unbounded division hierarchy with implicit singleton tails, the generalized parenthesis family, atom-layout congruence for value joins, and the separation of resolution (static) from uniformity (runtime) — are specified with real precision and, where I checked them against each other, they hold together. The worked examples in _Generalized parenthesis grouping_ are the most valuable part of the spec: I traced all four (`((@))`, `((#1))`, `((;1;@))`, `((2,1,0))`) against the entry/exit rules at lines 916–920 and each is exactly right, including the deliberately non-congruent `((#1))` result.

Things I verified and found correct, rather than merely plausible:

- The Color appendix's numerics. HSV/HSL forward and inverse formulas, the achromatic bypasses, the sRGB transfer pair and its negative-value branch behavior, the OKLAB matrices (both directions), and the `W` sawtooth including all four `r=0` / `r=1` endpoint cases. The `W` endpoint table in particular is not obvious and is right: `W(-1/2)=0` for `r=1` preserves periodicity where `2*t` would give `-1`.
- The update-compatibility claims at lines 1409 and 1607. Retaining `(s,v)` versus `(t,l)` really does preserve the same chroma `M-m` and the same RGB offset `m`, so an `h`-only assignment is system-independent; the OKLAB `l` claim follows from `(a,b) ↔ (c,h)` being `l`-independent.
- The `(.4:.6,:.4,.6:)` example at line 871. Because the same rounded `r4` and `r6` appear in both the covering and the covered slice, the "covers every input atom exactly once" claim holds under any rounding, not just exact division. That is a nicer example than it looks.
- Every italicized cross-reference resolves to an actual heading.
- Digits closure: every Digits function, the scaling binding, and the negation binding keep non-`nan` values in the integer set `[0,10)`, so the claim at line 1619 is earned.

The three distinct equality notions — uniformity equality with `nan == nan` (line 508), sort-key equality with `nan` unconditionally rejected (line 760), and occurrence-based permuter provenance that ignores values entirely (line 1230) — are each explicitly scoped, and the spec says out loud that the first does not leak into the second. That is the kind of thing that usually goes wrong and here does not.

The findings below are mostly local wording defects. I did not find a structural problem with the design.

## Substantive findings

### 1. Line 546 conflates ramps with ordinary 0-ary producers on entry-empty units

> A zero-ary producer produces one value per non-entry-empty sampling unit and broadcasts through that unit; a ramp also varies between sampling units and resets at its extent.

A ramp _is_ a 0-ary producer, so the leading clause applies to it — but three other places say the opposite:

- line 587: "entry-empty sampling units count toward ramp length and position";
- line 657: a linear-ramp producer "produces one scalar ramp value per sampling unit" (no qualifier);
- line 1457: "let `N` be the number of sampling units, **including entry-empty units**".

The distinction at lines 655/657 is correct and deliberate: ordinary producers skip entry-empty units, ramps count them for position and length and simply have nowhere to broadcast. Line 546 should carry that same split, e.g. "An ordinary 0-ary producer produces one value per non-entry-empty sampling unit and broadcasts through that unit; a ramp enumerates every sampling unit, including entry-empty ones, and resets at its extent."

**Decision**: Incorporate change.

### 2. Line 669 drops the qualifier in the other direction

> **Ordinary 0-ary producer** — produces one scalar per sampling unit; supports sampling only.

Line 655 says "per non-entry-empty sampling unit". _Function organization_ is explicitly descriptive (line 677), so this is not normative, but it is the same fact stated two ways within eighteen lines. Add the qualifier.

**Decision**: Change it.

### 3. Step 1 of `offset` says "rounded" where step 2 does the rounding

Line 472:

> In every other case, `q` is already an evaluated `value_dtype` value: convert `N` to `value_dtype`, multiply in `value_dtype`, and use that rounded `value_dtype` product for the remaining steps.

Line 473 then tests whether "the product is not exactly integral" and applies the inexact-index policy. If step 1 has already rounded, step 2's integrality test can never fail and the policy is dead. The intended reading is presumably "rounded" in the IEEE sense — the correctly-rounded floating product — but "rounding" is the load-bearing word of step 2, so using it for a different operation one line earlier is a real hazard. Drop the word: "…multiply in `value_dtype`, and use that product for the remaining steps."

**Decision**: Make this change.

### 4. Line 625 is contradicted by its own examples

> Option-bearing non-function constructs retain only the rows their contracts define. For example, `~:;1:` and `[0,+,+]:;2:` place call-site IDs in their second row; they do not acquire function sampling semantics.

`~:;1:` does not retain only the call-site-ID row — it retains a blank first row as a positional placeholder. The actual rule is the opposite of what the sentence says: row _positions_ are globally fixed (semantic first, call-site ID second, levels third), and these constructs define only position two, so the first row is always written blank and the third is unavailable. Suggested replacement: "Row positions are the same for every option-bearing construct. A non-function construct defines only the rows its contract names; the earlier separators are still written, and rows it does not define are unavailable. Thus `~:;1:` and `[0,+,+]:;2:` carry a call-site ID in the second row and do not acquire function sampling semantics."

**Decision**: Make the change.

### 5. The expression-syntax productions never admit the empty form

_Expression syntax_ (lines 1133–1144) enumerates primary / application component / unit term / term / unit expression / expression / compound expression, and says the goal is "to complete these productions". None of them is stated to be nullable. But the language requires emptiness in at least four places: `{}` (line 896), empty piecewise slots (line 826), an omitted binary operand (line 1003), and an empty wrap body (lines 162, 171). _Implicit-input reference_ supplies the semantics — "An empty expression slot denotes the input value to the enclosing expression" (line 1001) — but never says _which_ production may be empty, and _Expression syntax_ never points at it.

This matters because the answer is not uniform: an expression may be empty; a `\`/`\\` component may not (line 1005); a required postfix argument may not (line 1003); a binary operand may be empty only under the immediacy rule (line 1003). One added bullet in _Expression syntax_ stating that an expression may be empty, denoting the implicit-input reference, and cross-referencing the three restrictions above, would close this.

**Decision**: How about we say an **expression** is zero or more ..., and say that a **compound expression** is a nonempty expression ...?

### 6. The resolution-inference table omits the grouping operators

Line 526 introduces the table as "The normative inference rules are:", and it covers eighteen constructs — but not `{…}`, `[…]`, `(…)`, or `[(…)]`, nor the implicit-input reference. The prose at lines 548 and 550 does cover them ("grouping exits then rebase the result when their division changes"; the `[(…)]`/parenthesis entry and exit rules), so nothing is actually undefined. But a table announced as normative and then silently non-exhaustive invites a reader to conclude a grouping has no resolution rule. Either add rows (`{…}`: body resolution, division unchanged; `[…]`: body resolution rebased onto the reset segmentation; the projecting groupings: per line 550) or soften the lead-in and say explicitly that grouping resolution is given in the following paragraphs.

**Decision**: Add rows.

### 7. Rotation at `N = 0` is covered only obliquely

Line 800:

> For a partition containing `N>0` atoms, an integer-literal amount is reduced modulo `N` without using the inexact-index policy. A ratio `q` rotates by `offset(q, N)` atoms, reduced modulo `N`. […] An atomless partition skips any nonliteral amount read; its atom order is already unchanged.

The `N>0` guard is attached to the first sentence only. The ratio sentence, which has no guard, says "reduced modulo `N`", and `mod 0` is undefined. The final sentence does settle the observable outcome, but it is framed as a rule about _skipping a read_, so it reads as if it only addresses the nonliteral case; a literal `^3` or `^1/2` on an atomless partition still routes through an undefined modulo on a literal reading. Restate as its own sentence: "An atomless partition is never rotated: no amount is read, no modulo is taken, and its atom order is unchanged."

The comparable blocking rule at line 790 has the same shape ("An atomless partition skips a nonliteral read and yields one entry-empty segment…"), but there the outcome clause is stated unconditionally, so it does not have the problem.

**Decision**: Make the change.

## Consistency and clarity

### 8. `shape` is defined, bolded, and never used again

Line 494: "Every expression has a **shape**. Shape has two compile-time axes" — value kind and value resolution. Grepping the rest of the document, the term never reappears in that sense. Meanwhile "shape" carries two other meanings: **restoration shape** (its own defined term, used constantly) and "execution shape" (lines 1182, 1186, 1198, 1220), which is a function signature. Given the notation convention at line 30 — bolding marks technical terms in the language definition — a bolded term with zero downstream uses and two homographs is worth removing. The section could simply be _Value kind, resolution, and uniformity_ and open with the two axes directly.

**Decision**: Make the change.

### 9. "zero-ary" appears once against twenty uses of "0-ary"

Line 546 only. Same fix as finding 1.

**Decision**: Fix it.

### 10. The square/parenthesis asymmetry has no stated rationale

Depth one is tie-broken in favor of the atomizing operator (line 966); depth two or greater with the same dual-complete-parse shape is a hard syntax error (line 968). Both rules are clear, but the spec gives no reason why the tie-break is not simply extended, and a reader who has just accepted "atomizing wins" at depth one will read the depth-two rejection as an inconsistency.

There is a good reason available: `[(E)]` _is_ the canonical spelling of the atomizing operator, so the ambiguity is unavoidable and must be resolved by fiat, whereas `[((E))]` is nobody's canonical spelling of anything and both readings are already writable unambiguously with braces (`[{((E))}]`, `[({(E)})]`, both given at line 970). One sentence saying that would convert the asymmetry from arbitrary to obvious.

**Decision**: No action.

### 11. The precedence ladder omits `=`

Lines 1156–1169 present "the full precedence ladder", ending at `,` and `;`. `=` — used in both helper definitions and coord assignments — does not appear. In practice the right-hand side extends to the next `,`, `;`, or closing delimiter, so `=` binds looser than everything except those two, and nothing is ambiguous. But a ladder that claims to be full should either include `=` below `,` or state that `=` is part of definition/assignment syntax rather than an operator.

**Decision**: Add it.

### 12. Dotted-operator formation is given by example, not by rule

Line 1077 offers "`.+` or `.*`", line 1079 excludes `./`, and line 67 confirms `.//` and `.**` by way of the longest-match rule. The general rule — prefix the reserved symbol with `.` — is never stated, so the reader has to reconstruct that the family is exactly `.+ .- .* .// .% .** .& .|`. An explicit sentence plus the reason for the `./` exclusion (its dotted form would be `../`) would take one line.

**Decision**: State it, but note that `./` is an exception: it has no extra dotted form.

### 13. Over-long semantic-option rows are unaddressed

Line 617 covers blank slots ("A blank slot without a declared default is invalid") and line 619 covers defaults, but nothing says what happens when a call supplies more option values than the function declares, or supplies an option row to a function that declares none (`I:5:`). Compare the explicit handling for levels: "Extent cannot be supplied to a function that supports only sampling" (line 617). One parallel sentence for the semantic row would complete it.

**Decision**: Add it.

## Design observations

### 14. Digits cannot exercise the ordinary 0-ary producer category

Line 1621 candidly documents one Digits coverage hole (no negative or entry-level literals, so those forms fall to Color). There is a second one it does not mention: Digits registers `K` as its only 0-ary producer, so the "ordinary 0-ary producer" category — one draw per _non-entry-empty_ sampling unit, no draw for entry-empty units (lines 655, 589) — has no Digits function at all. Since that skip-versus-count distinction is exactly the subtle bit that finding 1 shows is easy to get wrong in prose, it is worth either adding a deterministic ordinary 0-ary producer to Digits or stating explicitly, next to line 1621, that this category is Color-only. Core randomness (`~`, `*`, `+`) and the call-site-ID machinery remain testable in Digits, so the gap is narrow but real.

**Decision**: No action.

### 15. Color's `T` option is named `a`

Line 1451 names `T`'s option `a`, and `a` is a coord letter in `ok<>` (line 1563), where `T` is also available. Option names for built-ins are documentation only — calls are positional — so nothing is ambiguous. But the table is the place a reader learns what `T:a:` means, and `T:a:` looks like it is passing the OKLAB `a` coord. Digits already uses `y` for the same option (line 1671). Renaming Color's to `t` or `y` costs nothing.

**Decision**: Suggest ideal letter to use for both of the `T`s and use that for both.

### 16. Navigation

Line 34 explains the deliberate absence of section numbering and directs the reader to search. That is a reasonable choice, but it is orthogonal to having a table of contents: at ~1700 lines and ~90 headings, an unnumbered TOC would help without reintroducing the numbering the spec is avoiding.

**Decision**: No action.

## Nits

- Line 367 gives the tagged-array form as `[:environment:]space(coords): structure` with no space before `structure`, while every example uses one. Harmless, but the notation is otherwise whitespace-significant (unlike Iris source, where line 40 strips it), and the spec never states that contrast explicitly. One clause in the _Tagged array_ intro would settle it.
  - **Decision**: I see a space. Did the reviewer make a mistake?
- Line 328's "segment boundaries preserved" for `(reseq)` is true in entry terms (each promoted segment is a partition and must preserve its entry count), but "boundaries" reads as if the atom content were also fixed, which it is not. "one result segment per input segment" is more precise.
  - **Decision**: Change it.
- Several markdown table separator rows have cell widths that do not match their headers (lines 312, 1444, 1460). Renders fine; only matters if the file is ever reformatted mechanically.
  - **Decision**: Probably fixed by the autoformatter.

## Summary

Nothing here blocks the design. Findings 1, 3, 4, and 7 are genuine contradictions or undefined edges and should be fixed; 5 and 6 are completeness gaps in sections that present themselves as complete; the rest are polish. The two places where the same fact is stated twice and drifted (entry-empty handling for producers, in findings 1 and 2) are worth a targeted pass — per the project's own guidance on repeated rules, the entry-empty behavior of the four function categories is exactly the kind of coherent set that should be stated once and referred to by name, rather than restated in _Resolution inference_, _Entry-empty division units_, _Arity and input replacement_, and the Color appendix.

## Follow-up resolutions

These record decisions reached in discussion after the per-finding decisions above. Where a resolution refines a decision, the refinement governs. Findings not listed here keep their decision unchanged.

### Finding 5 — empty expression productions

Resolved formulation: an **expression** is zero or more `\\`-joined unit expressions, and a **compound expression** is an expression optionally preceded by helper definitions, where the expression cannot be empty if at least one helper definition precedes it.

This was checked against every construct that requires emptiness. It derives `{}`, an empty piecewise slot, an empty wrap body, and an empty helper-definition right-hand side such as `.x=`. It does not derive the omitted binary operand in `{+4}`, whose operand is a term rather than an expression. That case stays the explicitly stated exception in _Implicit-input reference_, and _Expression syntax_ cross-references it instead of making terms nullable. Leaving terms non-nullable is deliberate: it also makes an empty chain component, as in `A\\`, underivable rather than merely prohibited.

Two scoping points for the edit. The nonemptiness clause governs the compound expression's own main expression, not a helper definition's right-hand side. It also does not reach coord-assignment bodies, which are a separate body kind that helper definitions may equally precede.

### Finding 6 — resolution-inference table

Add rows for `{…}`, `[…]`, the generalized parenthesis family, `[(…)]`, and the implicit-input reference, each deferring to the existing prose rather than restating the rule. The table stops presenting itself as complete while silently omitting constructs, without creating a second copy of the rule that can drift from the first.

### Finding 13 — over-long semantic-option rows

The rule to state: a semantic row supplying more slots than the function declares is invalid, counting blank slots, so a trailing blank slot is itself a slot; a wholly blank row stays legal for every function, including one declaring no options, because forms such as `I:;;0:` need it as a positional placeholder. Do not italicize any part of this for emphasis.

### Finding 15 — `T`'s option letter

Rename the option to `y` in both Color and Digits. It avoids every coord letter in Color (`r`, `g`, `b`, `h`, `s`, `v`, `t`, `l`, `c`) and in Digits (`a`, `b`, `c`, `p`, `q`, `r`), it is already the Digits choice, and it pairs with the `x` that names the subject in both semantics columns.

The review's premise that positional matching is already settled is wrong, and checking it exposed a larger gap than this finding describes. The spec specifies the row syntax, the row order, what a single option value may be, that a blank slot takes its declared default, and each option's value domain and read level. It never states three things: that the `n`th slot of the semantic row supplies the function's `n`th declared option and that no name-based supply form exists; that a registry entry declares semantic options at all, since the enumeration of what an entry declares omits them and therefore leaves declaration order without a referent; and what the domain tables mean when they write a name in a slot, as in `X:octaves,:`.

This supersedes the original decision not to add a sentence, which was made on the premise that the rule was already stated. Add semantic options to the registry declaration list so that declaration order is defined, then state in _Surface syntax_ that semantic options are supplied positionally with no name-based form, that a name written in a slot in this specification identifies the option for reference rather than being source syntax, and that a helper's option names are declared identifiers bound in its body yet are still supplied positionally at the call site. Finding 13's rule then follows from positional binding rather than standing alone.

The rename to `y` still applies.

### Findings 11 and 12

`=` goes between `\\` and `,` on the ladder, because a right-hand side may contain `\\` but ends at the next `,`. Note alongside it that `=` is definition and assignment syntax rather than an operator, and therefore carries no associativity.

The dotted-operator rule is to prefix the reserved symbol with `.`, giving exactly `.+`, `.-`, `.*`, `.//`, `.%`, `.**`, `.&`, and `.|`. `./` is the exception: it is itself the reserved binary-division token and has no further dotted form.

### Nits — two reviewer errors

The line 367 observation is wrong. Line 370 reads `[:environment:]space(coords): structure`, with the space present, and the review's own quotation of that form contains it.

The question it gestured at is real and resolves as a spec change: whitespace in tagged array notation is not significant, except that adjacent number-literal tokens must be whitespace-separated. State that in the introduction to _Tagged array and array structure notation_.

The table-separator observation is also wrong, and was checked by measurement rather than by eye. Lines 311 through 313 are each 239 characters, lines 1443 through 1446 are each 124, and lines 1459 through 1462 are each 141, with identical per-cell widths throughout. There is nothing for the formatter to change.

### Summary — consolidation pass

Accepted. Define the entry-empty behavior of the four function categories once under a name, then refer to it from _Resolution inference_, _Entry-empty division units_, _Arity and input replacement_, and the Color appendix instead of restating it in each. Findings 1 and 2 are subsumed by that pass.
