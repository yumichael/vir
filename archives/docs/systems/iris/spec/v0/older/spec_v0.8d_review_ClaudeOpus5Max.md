---
title: Review of Iris Language Specification v0.8d
reviewer: Claude Opus 5 Max
status: stable
---

# Review of Iris Language Specification v0.8d

## Scope

Unlike the earlier reviews in this series, this one was not read in isolation. I read `spec_v0.8d.md` in full, and I also read `spec_v0.8c_review_ClaudeOpus5Max.md` and the `v0.8c → v0.8d` diff so I could check whether the recorded decisions landed and concentrate on the new text. Every finding below is stated against v0.8d's own wording; where a defect is a consequence of a v0.8d edit rather than a pre-existing one, I say so. I did not consult the implementation or the test suite.

## Overall

Every decision recorded in the v0.8c review landed, and most landed better than the decision text asked for. The consolidation pass is the significant one: the entry-empty behavior of the four function categories is now defined once as the **entry-empty sampling rule** (line 664) and invoked from _Resolution inference_, _Entry-empty division units_, and both function appendices instead of being restated four times. The nullable-expression reformulation (lines 1145–1149) is exactly the derivation the follow-up called for, including the two scoping carve-outs and the explicit note that terms stay non-nullable so `A\\` is underivable rather than merely prohibited. The `=` ladder placement, the dotted-operator rule with its `./` exception, the positional-supply rule for semantic options, the `T:y:` rename in both domains, and the rotation and `offset` wording fixes are all in.

v0.8d also carries four changes that no review asked for, and three of them are clear improvements: the `value_dtype` exact-representability rule for integer literals (line 71), the **count-representable** division bound (line 288) wired into _Numerical dtypes_ and `compile_transformer`, the named **call-site ID contract** (line 611), and `Q`'s explicit `nan` clause plus its `duty=0` / `duty=1` endpoint prose (lines 1496, 1508). The `Q` change is a real bug fix, not a clarification: `z<duty` with `z=nan` is false in IEEE, so the v0.8c wording silently returned `-1` for `nan` and for every infinite subject value.

Things I checked and found correct, rather than merely plausible:

- All 25 italicized cross-references resolve to actual headings, measured against the heading list rather than by eye.
- `Q` at both new endpoints. `duty=1` makes `z<1` true for all `z∈[0,1)`, giving constant `+1`; `duty=0` makes `z<0` false everywhere, giving constant `-1`. Both match line 1508, and "takes the right-hand value at either discontinuity" is correct at `z=0` and `z=duty`.
- `W`'s `nan` behavior, which the spec never states and does not need to. `t` is `nan`, `abs(t) <= r/2` is false, and the fall-through branch produces `nan`; both endpoint tables also fall to `nan`-producing branches because `nan != 0` and `nan != -1/2` are true. `W` propagates without an explicit clause, unlike `Q`, and the difference is real rather than an oversight.
- The resolution row `Ordinary 0-ary producer | its sampling level` (line 539) is complete despite not mentioning options, and this is not obvious. A semantic option's effective read level is the coarser of its declared level and the sampling level (line 620), and a representative read coarsens resolution to at least the read level (line 526), so every option resolution is at least as coarse as the sampling level and the "finest of" therefore collapses to the sampling level. The same argument covers the linear-ramp row.
- Digits closure. Every Digits function (`A`, `C`, `D`, `E`, `H`, `K`, `I`, `L`, `M`, `P`, `T`, `Y`), the scaling binding, the negation binding, and all five bound binary operators keep non-`nan` values in the exact integers `[0,10)`; `L`'s bit length over `[0,9]` lands in `[0,4]`.
- The Digits exact-rational arithmetic at line 1663. `(10 − 1/2) mod 10 = 19/2`, and `4'` gives `6`, which exceeds the level contract's bound of `2` and so correctly rejects `I:;;4':`.
- The generalized-parenthesis traces at lines 937–961, re-derived from the entry/exit rules at 921–925. `((@))`, `((#1))`, `((;1;@))`, and `((2,1,0))` all produce exactly the stated results, including the deliberately non-congruent `((#1))` output.
- Sten: `7 · 143 = 1001 ≡ 1 mod 1000`, and the worked round trip `143 · 861 = 123123`.
- Table cell widths in the two tables v0.8d edited. The three new resolution rows and the renamed `T:y:` row are padded to match their neighbours exactly (175 and 124 characters), so nothing here is waiting to be reflowed. I could not run Prettier itself — Node is unavailable in this environment.

The four substantive findings below are all consequences of v0.8d edits. Three of them are the same shape: a rule was extracted and given a name, and one clause of the original stayed behind.

## Substantive findings

### 1. The entry-empty sampling rule dispatches on categories the spec says do not determine semantics

Line 664 defines the rule by category: a pointwise 1-ary function and an ordinary 0-ary producer skip an entry-empty sampling unit, a linear-ramp producer counts it, an aggregator skips it when consuming representatives and counts it when counting units structurally. Line 682 then says of those same four categories:

> These categories are not defined by Iris core and need not be represented in a domain's function registry. They summarize the sampling, extent, and resolution semantics specified for the individual functions; they do not determine those semantics.

After the consolidation that is no longer true. The categories now determine the entry-empty semantics of every registered function, and for at least one function that is the only place the behavior is stated. Digits `C` (line 1672) says "count sampling units within each extent, mod 10" and Digits `K` (line 1676) says "the sampling unit at zero-based position `i` within each extent receives `i mod 10`" — neither says whether entry-empty units are counted. The answer comes only from line 1665's category assignment, which is introduced with the words "For the organizational grouping above" and then explicitly separated from what the registry declares. Color states the behavior twice, once through the category and once in prose (lines 1467, 1479, 1539, 1543, 1544), which is why the gap does not show there.

The registry contract has the same hole from the other side. Line 650 says a registry entry declares "fixed arity, accepted and output kinds, its ordered semantic-option contracts, segmentation effect, supported third-row parameters and their defaults, and coordinate behavior where applicable", and line 1338's domain-supplies list matches. Neither includes the category, so core has nothing to dispatch on.

There is a clean fix that requires no new registry field. For any function supporting at least sampling, the four categories are exactly determined by two things the registry already declares: 1-ary with sampling only is pointwise, 1-ary with sampling and extent is an aggregator, 0-ary with sampling only is an ordinary producer, and 0-ary with sampling and extent is a linear ramp. The remaining registry option at line 618, support for neither parameter, has no sampling units and so falls outside the rule entirely — worth saying, since no function in either appendix is in that class and the omission would otherwise be invisible. Stating the derivation in _Arity and input replacement_ would make the rule dispatchable from declared data, and line 682 could then say the categories are derived from the registry rather than that they do not determine semantics. The one part that genuinely cannot be derived is the aggregator's consume-versus-count split, which is `C` versus `P` and is properly per-function; the rule already words that branch as a property of what the aggregator does rather than of its category, so it needs no change.

### 2. The call-site ID contract omits the source form it was extracted from

Line 611 names the contract:

> `call-site-id` is an optional integer literal overriding the automatically derived call-site ID for this function application; under the **call-site ID contract**, its value after ordinary domain evaluation must be finite, an exact integer, nonnegative, and representable by `count_dtype`, and every construct accepting an ID row uses that contract

The contract, as delimited by that sentence, constrains the evaluated value only. "Optional integer literal" sits outside it and is scoped to "this function application". So when line 780 says `~` "accepts an explicit call-site ID override in its second row under the call-site ID contract", it imports the value constraints and not the source form. v0.8c's line 780 said "explicit integer-literal call-site ID override"; v0.8d dropped that word when it switched to the contract name. The same loss applies to `#~:;1:n` and `$~:;1:n` (line 799) and to the resequence ID row (line 882), none of which state a source form.

The only generic statement left is an example in _Argument contracts_ (line 468): "an explicit RNG call-site ID requires a nonnegative integer literal". That is both the wrong place for a normative source form and imprecise, because "nonnegative" is vacuous as a constraint on a literal — there is no unary `-` (line 102) and integer literals are unsigned, so every integer literal is nonnegative. The constraint that actually bites is on the domain-evaluated value: in Color `~:;1':` evaluates to `-1` and must be rejected, while in Digits `~:;1':` evaluates to `9` and is fine.

Fold the source form into the contract — "its source form is an integer literal, optionally carrying a postfix negation marker, and its value after ordinary domain evaluation must be …" — and drop "nonnegative" from line 468, which then correctly reads as an example of a contract that demands a literal where a rotation amount does not.

### 3. Semantic-option under-supply is undefined, and the wholly-blank-row rule contradicts required options

Line 622 states the over-supply rule and then makes a blanket claim:

> A row supplying more slots than the function declares is invalid, and a blank slot is still a slot, so a trailing comma adds one. A wholly blank semantic row remains legal for every function, including one that declares no options, because forms such as `I:;;0:` need it as a positional placeholder.

Two problems.

First, under-supply is not covered anywhere. `X` declares two options; is `X:3:` valid, with `persistence` taking its default, or invalid for supplying one slot where two are declared? The spec forbids more slots and defines blank slots, but says nothing about fewer. The parallel rule for the third row is stated explicitly at line 618 — "An omitted third row or a blank slot within it uses the corresponding registry default" — so the semantic row's silence is a straightforward omission rather than a deliberate contrast. The fact that the option table writes `X:octaves,:` with an explicit trailing comma hints that the author expects the slot count to match, but line 622's own following sentence establishes that those names are documentation rather than source syntax, so the hint carries no weight.

Second, "legal for every function" collides with required options. `T:y:` is "required" with no default (lines 1461, 1667), as is `F:alpha:` (line 1460). By line 622, `T:;;0:` is legal; by line 620 ("Blank slots use declared defaults or are invalid") and by `T`'s contract it cannot be, because nothing supplies `y`. The sentence reads as unconditional legality because it directly follows a validity rule phrased as "is invalid".

Both are fixed by one statement that separates slot counting from option supply: a semantic row supplies its slots positionally; slots beyond the declared count are invalid; a declared option with no corresponding slot, and a blank slot, take the declared default and are invalid without one. A wholly blank row then supplies no slots, so it stays legal exactly when every declared option has a default — which keeps `I:;;0:` working, since `I` declares none, and correctly rejects `T:;;0:`.

### 4. Nullable expressions break the open-wrap tail production

Line 1151 attaches the open wrap to the grammar this way:

> To complete these productions, an expression in output-tail position may replace its final sequential component with an open vector-space wrap.

In v0.8c an expression was "one or more `\\`-joined unit expressions", so a final component always existed. v0.8d makes an expression "zero or more" (line 1145), and an empty expression has no final component to replace. Two forms fall through the gap.

`s<ok<N` — a root wrap whose body is nothing but a nested open wrap — has no derivation, even though _Closed and open wraps_ plainly intends it: line 178 puts the body of an open wrap in output-tail position, line 173 allows that body to be empty, and line 1151's own clause "otherwise it consumes the enclosing expression's implicit input" exists precisely to describe an open wrap with nothing to its left.

`s<.x=K,ok<.x` is worse, because it is not merely underivable but affirmatively rejected. If an expression consisting solely of an open wrap is modeled as an empty expression with the wrap attached, line 1146's new clause — "When at least one helper definition precedes it, that expression cannot be empty" — fires on it. A helper definition followed by an open wrap is an ordinary thing to write and should not be a syntax error.

The narrowest fix is in line 1151: an expression in output-tail position may replace its final sequential component with an open wrap, or consist solely of one. Line 1146's nonemptiness clause then needs the corresponding carve-out, or should be worded against the expression before the open-wrap substitution rather than after.

## Consistency and clarity

### 5. "The aggregator's identity result" assumes an identity element the spec never establishes

Line 664 closes the aggregator branch with: "An entry-empty extent has the aggregator's identity result conceptually but no entries through which to broadcast it." This was carried over verbatim from v0.8c's bullet list, and consolidating it into a rule that now covers count-like aggregators exposes two problems. It presumes every aggregator has an identity element, which is fine for `P` and awkward for a mean- or max-like aggregator that a domain might register. And it is wrong for `C` in exactly the case the surrounding rule was written to handle: a partition that is entry-empty but contains two explicit entry-empty atoms has `C:;;0,2:` equal to `2`, not the additive identity `0`, because the same rule says count-like aggregators count entry-empty units.

Nothing observable turns on this — an entry-empty extent has no entries to broadcast through and no representative to read — which is an argument for saying only that. "An entry-empty extent has no entries through which to broadcast its aggregate, so the aggregate is unobservable" is shorter and true for every aggregator.

### 6. The rule is invoked with three different phrasings, one of which names a relation it does not define

Line 1467 says `N` is "the number of sampling units counted under the entry-empty sampling rule"; line 1539 says `C` adds one "per sampling unit counted under the entry-empty sampling rule"; line 1479 says `R`, `U`, `Z`, `B` draw "per sampling unit admitted by the entry-empty sampling rule". The rule's vocabulary is skip and count, not admit, so "admitted by" asks the reader to infer that skipping is non-admission. Using "counted under" at all three sites costs nothing.

Separately, the rule's name says sampling but its last two sentences govern extents. Line 591's invocation already has to say "Sampling and extent semantics treat entry-empty units according to the entry-empty sampling rule" to compensate. Either the name should widen or the extent sentence should move.

### 7. The resolution table's column header contradicts two of its rows

Line 532 heads the column "Result resolution before required rebasing". The reordering-and-selection row (542) reads "subject resolution, then rebased onto the output division", and the new grouping row (551) reads "body resolution, rebased at the grouping's exit boundary as described after this table". Both describe the state after rebasing. The reordering row predates v0.8d, so the header was already slightly off; adding a second such row is a good moment to retitle the column "Result resolution" and let the two rows say where rebasing applies.

### 8. The `=` ladder note omits the terminator that actually applies most often

Line 1181: "`=` appears on the ladder to place a definition or assignment right-hand side, which may contain `\\` and ends at the next `,` or `;`." A right-hand side also ends at the closing delimiter of its enclosing construct, and that is the common case — `{r=K}` at line 1044, `v=1` in the block at line 1112. The ladder placement itself is right: `\\` above `=` gives `a=(b\\c)`, and `=` above `,` gives `(a=b),(c=d)`.

### 9. The `./` exception is stated with a reason that is not one

Line 1153: "`./` is the exception: it is itself the reserved binary-division token and has no further dotted form, which is why it cannot be declared or shadowed as a helper operator." `+` is equally a reserved token and does have `.+`, so being reserved is not what distinguishes `./`. What distinguishes it is that its dotted form would have to be `../`, since `./` already spends a dot on avoiding the fraction slash, and the language does not provide that token. One clause — "because its dotted form would be `../`, which is not a token" — turns the sentence from an assertion into an explanation.

## Design observations

### 10. Digits' exact-rational negation lift cannot be exercised in Digits

Line 1663 specifies and demonstrates the interesting half of the exact-rational lift: "direct structural fraction `1/2'` supplies exact value `19/2` to its argument contract". But line 1627 establishes the single-digit source convention — "every number literal in a Digits fixture's Iris source is exactly one integer digit (`0` through `9`)" — and line 1629 says all Digits conformance fixtures follow it. A fraction is a number literal (line 61), so `1/2'` is unavailable in every Digits fixture, and the behavior the appendix illustrates cannot be tested in the domain that defines it.

Color cannot pick up the slack in any meaningful sense. Its lift maps `a/b` to `-a/b` (line 1447), so a Color fixture exercises the plumbing that routes a direct structural fraction through the negation binding but never a lift that changes the rational's magnitude. The `mod 10` wrap — the only reason the lift is specified as a separate concept rather than a sign flip — is precisely what goes untested.

Two ways out, neither large. Carve fractions with a trailing `'` out of the single-digit convention explicitly, on the grounds that this specific interaction is the one thing Color cannot cover. Or say plainly next to line 1631, where the other Digits coverage exclusions already live, that the exact-rational lift is outside Digits conformance and accept that no fixture covers it.

## Nits

- Line 1010 ("Chain operators require a nonempty component on each side") and line 1149 ("an empty chain component is underivable rather than merely prohibited") now say the same thing twice, and line 1149 goes on to describe the first as a "restriction … [that] continue[s] to apply". Describing a form as underivable and then preserving a prohibition against it in the same breath reads as though the two might disagree. Since line 1149's whole point is that the grammar already excludes it, the restriction at 1010 can go, leaving only the genuine exception there (the omitted binary operand and the required postfix argument).
- Line 71's justification runs backwards. "The constraint is not specific to literals: count-relative conversion already converts a unit count to `value_dtype` and multiplies there, so exact `value_dtype` representability of integer counts is assumed throughout." That an assumption is already made elsewhere is a consistency argument, not a reason the literal rule must exist. The rule is right; the "therefore" is doing work it cannot support.
- The exactness rule at line 71 makes an integer literal reject at a magnitude where the fraction spelling of the same value is accepted, since fractions carry their exact rational form. It only bites past `2^53` under the default dtypes and I do not think it is worth a rule, but if the asymmetry is intentional it is the kind of thing a future reader will trip over.
- Line 307 says "Every ordinary partition retains at least one segment", introducing a qualifier — ordinary — that appears nowhere else and is not defined. Line 284 states the same invariant unqualified. Dropping the word would settle it.
- `compile_permuter` (line 1236) says "Input division omission and input-length validity follow transformer rules", which does not obviously reach the new count-representability requirement that `compile_transformer` states at line 1210. Line 288's blanket rule covers it, so nothing is undefined; "input division and input-length validity follow transformer rules" would close the wording gap.

## Summary

None of this is structural. Findings 3 and 4 are the ones that reject or admit real source and should be fixed; finding 2 is a normative clause that went missing in an otherwise good extraction; finding 1 is a broken link in a chain the consolidation created, and has a fix that adds no registry surface. The rest is polish.

The pattern worth noticing is that three of the four substantive findings are the same failure mode, and it is the failure mode this kind of pass invites: a rule was named and pulled out for reuse, and one clause of the original — the source form at line 611, the under-supply case at line 622, the final-component premise at line 1151 — did not come with it. That is not an argument against the consolidations, which are clearly the right direction and have made the document shorter and more internally consistent. It is an argument for reading each extraction site once more against everything the extracted text used to be doing.
