---
title: Review of Iris Language Specification v0.8f
reviewer: Claude Opus 5 (isolated)
status: review
spec_commit: 5f2147cbfabd085b3e8de05028fb0d33a20c396b
---

# Review of Iris Language Specification v0.8f

## Scope and method

Reviewed revision: `spec_v0.8f.md` at commit `5f2147c` ("Iris spec v0.8f: assess_length improvement", 2026-08-06), the commit immediately preceding this document's first commit, recorded in full as `spec_commit` in the front matter. The spec is maintained in place rather than copied per review, so every quotation and section reference below is against that revision and later edits to the spec will diverge from what is described here.

This is an isolated review: I read `spec_v0.8f.md` in full and nothing else — no earlier spec versions, no prior reviews, no implementation, no test fixtures. Every finding below is derived from internal consistency of the document itself, from checking worked examples against the rules they illustrate, and from checking the domain appendices against standard published formulas.

## Overall assessment

The specification is in good shape. It is unusually disciplined for a document of this size: the division model is developed once and then reused consistently, the core/domain boundary is drawn explicitly and the two summary lists agree with the body, and the entry-empty case is carried through nearly every construct rather than being waved at. The worked examples are load-bearing and mostly correct — I recomputed several of the harder ones and they hold.

The findings below are concentrated in three places: one normative formula with a symbol collision, one worked example that contradicts a core invariant, and a handful of enumerations that are stated as if exhaustive but are not.

## Findings that change normative meaning

### 1. `q` is used for two different quantities in one sentence of _Ratio-to-count conversion_

Step 1 defines the exact rational path as: "It is evaluated in `count_dtype` integers, dividing before multiplying: writing `N = qb + r`, the result is `aq + ar/b`".

`q` is already bound, three lines earlier, as the finite scalar being interpreted as a ratio. Here it is silently rebound to `N // b`. The formula is mathematically correct under the second reading (`aN/b = a(N//b) + a(N mod b)/b`) and incoherent under the first, but a reader has no signal to switch. This is the only place in the spec where a normative arithmetic definition is stated symbolically, so it deserves distinct names: write `N = mb + r` with `m = N // b` and `0 <= r < b`, giving `am + ar/b`.

**Decision**: Fix it for me.

While fixing this, two adjacent gaps are worth closing:

- "It is evaluated in `count_dtype` integers" is not literally true of `ar/b`, which is the fractional part that step 2 then tests for integrality. Saying that `am` and `ar` are formed in `count_dtype` and that integrality is the test `ar mod b == 0` would make the intent exact.
  - **Decision**: I don't quite grasp the original context in the spec; just fix it for me and I'll check.
- The derivation assumes `b > 0` and `0 <= r < b`. Source fractions always have positive denominators, but the value reaching `offset` is the domain's exact-rational lift, and the spec never requires the lift to normalize sign into the numerator. Either state that the lifted fraction is normalized with `b > 0` after reduction to lowest terms, or say the rounding convention explicitly.
  - **Decision**: Seems the normalization is the best way, but I'm not sure what another rounding convention could even be. Just fix it for me.

### 2. `[5,]` in _Length summary_ is invalid at every length, so it cannot illustrate what it is cited for

The passage reads: "An absolute resequence point index constrains from a third, since `[5,]` requires six atoms."

Under the default division each atom holds one entry, so an input of length `N` presents `N` atoms and `N` entries. `[5,]` selects one atom, producing one entry. _Resequencing_ requires that "every resequence must preserve entry count independently in each partition of its input partition scope," which forces `N = 1`; the point index `5` forces `N >= 6`. The two cannot both hold, so `assess_length(n)` is `invalid` for every `n`, and the example demonstrates an unsatisfiable source rather than a third kind of length constraint.

`[5,:5]` is the minimal repair: it selects atom `5` and then atoms `[0,5)`, giving six atoms and six entries, and is valid at exactly six atoms and no other length. That is a genuine non-divisibility, non-residue constraint and makes the intended point.

**Decision**: Fix it for me.

### 3. Piecewise markers are missing from the list of enclosures that permit an omitted binary operand

_Implicit-input reference_ enumerates the enclosures: "a grouping operator, a vector-space wrap (closed or open, including the root wrap), or a piecewise slot," extended by "A definition or assignment right-hand side and a delimiter-free semantic-option expression."

_Piecewise_ says "Each marker may be a numeric-literal primary or a scalar expression," and markers are `;`-delimited exactly as slots are. The list therefore makes `[a;+1;b]` invalid while `[a;{+1};b]` is valid, for no stated reason: the marker position is as self-delimiting as the slot position, and the marker's implicit input is separately well defined ("evaluated independently against the same completed pre-piecewise subject"). The exclusion reads as an oversight in the enumeration rather than a decision. Either add markers to the list or state that they are deliberately excluded and why.

The same list should be checked against helper option and level _defaults_, which are also delimiter-free scalar expressions. They are probably covered by "a definition or assignment right-hand side," but "semantic-option expression" naming the call-site form and not the declaration-site default leaves it to inference.

**Decision**: The option defaults should not be covered by definition or assignment right-hand side, I think. We should state that the omitted binary operand accept those and piecewise marker slots.

### 4. `#/n` and `$/n` as "equivalent to `#k`" conflicts with the positivity requirement on an atomless partition

_Blocking and striding_ defines `#/n` as "equivalent to `#k`, where `k = partition_atom_count / n`," then requires that the argument "must be finite, positive, exactly integral, and representable by `count_dtype`; otherwise the operation fails," and separately states that "An atomless partition skips a nonliteral read and yields one entry-empty segment containing zero atoms."

For an atomless partition the derived `k` is `0`, so the stated equivalence expands to `#0`, which the positivity rule rejects, while the atomless rule says the operation succeeds with one entry-empty segment. The intent is clear from the atomless rule, but the equivalence is written without a carve-out and the positivity rule is written as applying to "these forms." Scoping the equivalence to non-atomless partitions, or scoping the positivity requirement to the written argument `n` rather than the derived `k`, removes the collision.

**Decision**: This is basically a nit; the fix would be just briefly scoping the equivalence to non-atomless partitions, but I don't think it's worth the extra reading to basically repeat what is clarified in the prose paragraph.

### 5. Policy-dependent length constraints are not accounted for in the divisor or in `assess_length`

Two statements interact badly.

_`compile_transformer`_ justifies the single divisor across specializations with: "The constraints that establish it come from statically known block and stride arguments, which depend on the active domain rather than on the input vector space."

But a ratio-valued marker or endpoint under `inexact_index_policy = error` also constrains length by divisibility. `[:1/2,1/2:]` requires an even atom count under `error` and is unconstrained under `allow`. The requirement is statically known in the sense that matters — it follows from source plus compile settings, with no runtime input needed — yet it is not a "block or stride argument," so the enumerated justification does not cover it and the spec never says whether such a constraint participates in `length_divisor` / `default_division_length_divisor` or in `assess_length`.

The conclusion the justification is reaching for still holds (the policy is a compile setting, not a per-specialization property, so specializations still cannot disagree), but the premise is an incomplete list of the kind the repo's own writing guidance warns about. Naming the concept once — the constraints that follow from source and compile settings alone — and referring to it by name would fix both the justification and the silence about `assess_length`.

This is not hypothetical for the document's own examples. The worked case "in `[a;3;b;1/2;c]` the first boundary is fixed at atom `3` while the second tracks `N`, so the two are nondecreasing only for `N = 0` and `N >= 6`" is correct, but only under the default `inexact_index_policy = allow`. I recomputed it: the second boundary is `offset(1/2, N)`, which is non-integral for every odd `N`, so under `error` every odd `N` fails the conversion before the ordering check ever runs, and the valid set collapses to `N = 0` and even `N >= 6`. Since the surrounding paragraph is about what `assess_length` answers, the policy dependence should be stated rather than assumed.

**Decision**: Let's make the length divisor a function instead, and make both it and the `assess_length` take in an `inexact_index_policy` parameter. The length divisor function will return the minimum divisor that guarantees the length does not not lead to indexing-related problems if the length is a multiple of the minimum divisor, or `None` if no divisor can guarantee it; the latter case can happen when division units' lengths can vary depending on sort keys. Same behavior for `assess_length`, except it's a boolean when the behavior is guaranteed either way, or `None` if no guarantee can be made.

### 6. The suggested RNG key derivation cannot satisfy the requirement it illustrates

_Core and domain random behavior_ states the requirement — "distinct units must receive distinct keys" — and then suggests deriving "each unit's key from the call-site RNG key together with the entry index at which the unit's span begins."

Sibling entry-empty units all have span `[i, i)` for the same `i`, so the suggestion collides on exactly the units the rest of the spec works hardest to keep distinct. For most constructs the collision is harmless, because _Entry-empty division units_ says a random 0-ary producer makes no draw for an entry-empty unit. It is not harmless for `~`: _Grouping operators_ and the segmentation-reset rule both preserve explicit entry-empty atoms, so an entry-empty segment can contain several entry-empty atoms, those atoms can carry distinct explicit latent shapes (`{}` and `{{}}` are "pairwise structurally distinct"), and permuting them is observable in the output division.

Since the derivation is explicitly "a suggestion rather than a requirement," this is a documentation defect rather than a semantic one, but an illustration that fails the stated requirement is worse than no illustration. Adding the unit's ordinal position among its siblings, or noting that the span start must be disambiguated for entry-empty units, would repair it.

**Decision**: Just get rid of the suggestion. Leave it completely up to the implementation.

### 7. "Counts cross in the other direction at three points" is a core claim a domain can extend

_Numerical dtypes_ lists three crossings from `count_dtype` into `value_dtype`. That list is exhaustive for core, and the Color appendix goes out of its way to keep it exhaustive: "`C` counts directly in `value_dtype` ... It does not first form a `count_dtype` total and convert that integer," with Digits repeating the discipline.

But nothing in _Domain binding_ requires that discipline of a domain, and a count-like aggregator that forms an integer total and converts it would add a fourth crossing. Either state the three points as the core crossings and add the requirement to the domain-supplies list, or note that a domain may introduce further crossings and that `C`'s definition deliberately does not. As written, a domain author reading only the core section would not know this was a constraint on them.

**Decision**. State that the three points are only core crossings and that a domain may introduce further crossings, but the provided domains do not.

## Editorial and consistency notes

- _Number literals_ closes with "The dual role of number literals (as value literals and scaling literals)", while _Number literals as values and scaling_ opens with "Number literals (possibly negated) have three contextually determined roles" and lists the argument-position role first. The forward reference should say three.
- _Vector spaces and coord systems_ states "A derived readable coord letter must not duplicate a letter in an assignable tuple or another derived readable coord" without scoping it to a vector space. Scoping is required by the appendices — `c` is a derived read-only coord in `s<>` and an assignable `lch` coord in `ok<>` — and _Coord extractors_ does say "registered for that space," but the constraint itself should carry the qualifier, since it is the rule a domain author checks when registering.
- **subject** is bolded as a definition in three places: under _Surface syntax_ ("called its **subject**"), under _Coord extractors_ ("the **subject** value's vector array"), and under _Operations_ ("the value on the left is its **subject**"). The three agree, but the repo's guidance is to define a concept once and refer to it by name; the _Operations_ definition is the general one and the other two could point at it.
- The note at the top — "The changes from v0.8c to this version have been human verified" — is not checkable from the document and names a version two revisions back. Whatever it certifies, a per-version changelog or a `status:` field would carry it better than a floating line above the title in a document whose front matter already says `status: stable`.
- _Resolution inference_ gives the piecewise-body row as "finest of partition-resolution and all slot resolutions in the temporary child-partition division." This is correct only because "partition" there means the _temporary child_ partition and the grouping row then rebases on exit; read with the ordinary meaning of partition-resolved it would wrongly claim that `[0;1/2;1]` is uniform across the parent partition. The qualifier is present but does a lot of work at the end of a table cell. A sentence below the table pinning "all levels in this row are levels of the temporary division" would remove the trap.

**Decision**. Just do something reasonable about these without telling me, and I'll take a look at the finished edits.

## Checked and found correct

Recording these so a later reader knows what this pass covered and need not redo it.

- **Blocking/striding arithmetic.** `#n` and `$/n` produce blocks of `n`; `#/n` and `$n` produce `n` blocks; and for the slash forms, divisibility by `n` is indeed equivalent to integrality of the derived `k`. All four cross-checks hold.
- **`[;3;#2]` valid lengths.** The claim "admitting `0`, `1`, `2`, and then every odd length" is right, including the non-obvious `N = 3` case where marker clamping makes the second slot empty.
- **`[a;3;b;1/2;c]` ordering.** Nondecreasing exactly at `N = 0` and `N >= 6` under the default policy, as computed above; see finding 5 for the policy caveat.
- **Rotation examples.** `{.R=^4,x.R}` rotating by four and `{.x=4,x^.x}` rotating by zero both follow from the literal/nonliteral split, and `x^{.k./C}` recovers `.k` atoms because `C` defaults to atom sampling with partition extent.
- **Scaling versus value literals.** `value + 5\2` is `value + 10` under the stated precedence, `x^3\4` separates rotation from scaling, and `something[5P]` sums one representative per atom. All three follow from the rules as written.
- **HSV/HSL tie determinism.** I checked all three two-way maximum ties (`r = g`, `g = b`, `r = b`); the ordered cases agree numerically in every one, so "Equivalent tied cases have the same numeric result" is accurate. The sector inverse, the `hsv`/`htl` chroma-and-offset derivations, and the claim that retaining either `(s,v)` or `(t,l)` preserves the same offset `m` all check out.
- **`Q` and `W` edge behavior.** `Q`'s right-hand-value convention at both discontinuities, its degenerate `duty = 0` and `duty = 1` cases, and its oddness at `duty = 0.5` are consistent. `W` is continuous for `0 < r < 1` with amplitude 1 at `|t| = r/2`, and both endpoint cases use a midpoint convention that keeps it odd; no discontinuity convention is needed in the interior, which is why none is stated.
- **sRGB transfer pair.** The thresholds are mutually consistent (`0.04045 / 12.92 = 0.0031308`), and the negative-value claim holds: negatives take the linear branch in both directions, which also keeps the fractional power away from a negative base.
- **OKLAB constants.** Both matrices and the LMS-to-Lab inverse match the standard published OKLAB coefficients to the digits given.
- **Digits and Sten.** The `abc`/`pqr` cumulative-sum pair is a bijection on `[0,9]^3`; `7 * 143 = 1001` and the worked round trip `143 * 861 = 123123` are correct; `gcd(7, 1000) = 1` justifies the bijection. The claims that Digits degenerates ratio conversion (integral `q` makes `offset(q, N)` a multiple of `N`), cannot spell `-inf` (its negation of `+inf` is `nan`), and cannot reach a nonintegral product are all correct. `1/2'` lifting to `19/2` and `4'` evaluating to `6` check out, as does `I:;;4':` failing its level contract at `6`.
- **Permuter implies Transformer.** The argument survives the NaN-output policy for the stated reason: a permuter forbids named root and output-tail wraps, so its output base coords are the input's, which cannot be statically proven all-`nan`.
- **Output-tail chain.** `s<K\ok<N` tags its output `ok` and the scalar-to-vector broadcast happens inside `ok`, as claimed; the two invalid cases (`s<r+ok<b`, `s<[r;1/2;ok<b]`) each violate one of the enumerated output-tail exclusions.
- **Square/parenthesis ambiguity.** The depth-one tie-break, the depth-two-or-greater rejection, and the brace escapes are mutually consistent, and the rationale appendix's argument that no parse at depth two earns the syntax is sound given `[(…)]`'s segmentation reset.
- **Coord-assignment lineage.** `{r_=K,g_=.v r F r_}` failing at the `.v` layer follows from _Input lineage_ ("Extraction stops there even if the requested coord or assignment version is unavailable") plus the rule that an ordinary vector layer carries no `_` versions.

## Open questions for the author

1. In finding 3, is the exclusion of piecewise markers from the omitted-operand enclosures deliberate? If it is, the reason belongs in the _Design rationale_ appendix, because the syntactic situation is indistinguishable from the slot case.
2. In finding 5, should a divisibility constraint that exists only under `inexact_index_policy = error` appear in `length_divisor`, in `assess_length`, in both, or in neither? Any of the four is defensible; the document currently implies none of them.
3. Does the entry-empty-sibling key collision in finding 6 matter enough to constrain implementations, or is the intent that shuffling structurally distinct entry-empty atoms is observable but not required to be independently keyed? The requirement sentence currently says more than the suggestion can deliver.

## Addendum: findings raised after the initial pass

These came out of follow-up questions about the spec rather than the front-to-back read. Everything above this heading is the original pass.

### A1. The rule forbidding helper definitions before a resequence body is stated where a reader will not look

The rule itself is unambiguous and I found no conflict with it. _What can go inside each grouping_ says: "A grouping may start with helper definitions before either kind of body, within each slot if piecewise is allowed; helper definitions are not allowed before a resequence body." Being generic over resequence bodies, it covers `[reseq]`, `(reseq)`, `[(reseq)]`, and deeper parenthesis depths alike.

It is also consistent with the grammar rather than an extra restriction layered on top of it. _Helper syntax_ places definitions "at the beginning of a compound expression," and _Expression syntax_ defines a compound expression as "an expression optionally preceded by helper definitions." A resequence body is not an expression at all — it is a comma-separated term list — so no production would admit definitions in front of one. The sentence makes explicit what the productions already imply.

Two improvements:

- **Findability.** The rule is a trailing clause on a sentence whose subject is mixing coord-assignment lists with ordinary expressions, in a section about grouping bodies. _Resequencing_ says nothing about it, even though that section already carries the neighbouring disambiguation rules — the trailing-comma requirement for a sole point index, the `[X]`-versus-resequence tie, and the prohibition on a resequence as the direct body of a piecewise slot. A reader working out what `[.x=1,2,]` means will look there first and find the surrounding cases but not this one. One cross-reference in _Resequencing_, next to the piecewise-slot prohibition it most resembles, would close the gap.
- **Rationale.** None is given, and the _Design rationale_ appendix does not cover it — it addresses only the square/parenthesis ambiguity and the exact fraction evaluation. The restriction looks arbitrary beside coord-assignment lists, which _are_ allowed a definition preamble despite also being comma-separated. My reading is that it avoids a body in which `,` separates definitions and resequence terms at once, so that `[.x=1,2]` and `[.x=1,2,]` would differ in kind on the strength of a trailing comma several tokens later. That is decidable, but the rule sidesteps it entirely. If that is the reason, it is worth one line in the appendix.

Worth recording alongside the rule, because it is the natural next question and the spec answers it only by implication: a resequence can still _use_ helpers, just not define them. A nonliteral point index or slice endpoint is "any scalar primary," a helper-value reference is a primary, definitions are "scoped to the enclosing grouping or piecewise slot," and parent scopes are visible, since parent-scope shadowing is "allowed but discouraged." So the workaround is to hoist the definitions one level, as in `x{.k=expr,[.k:,:.k]}`.

Open question for the author: is the trailing-comma parse above the actual reason for the prohibition, or is it a simpler grammar-uniformity choice?

**Decision**: Make the rule more findable. Do not add an explanation: it's too small of a concern to be worth more reading.

### A2. The implicit input of a helper option default is specified, but the rule has no referent for helper binary operators

The general answer is stated, in _Helper syntax_: "At a call, option expressions and defaults are evaluated against the same completed pre-call subject, recontextualized onto its division, and representative-read at the coarser of entry level and the helper call's sampling level." So a default's implicit input is the completed pre-call subject at the call site — the same input an explicitly written option expression receives there, and the same rule _Surface syntax_ gives for built-ins. The preceding paragraph says it from the other direction ("Defaults use definition-site lexical names and call-site ambient context"), and _Helper functions_ lists the implicit-input reference as part of the ambient context. The constructor case is covered as well, by _Implicit-input reference_: "Helper-function bodies, explicit option expressions, and defaults are checked under the same rules as directly written source at that call site," so a default relying on the implicit input is invalid inside a constructor coord assignment.

Two gaps remain.

- **A helper binary operator has no subject, so "pre-call subject" has no referent.** For `.l.op:.o=default;;.s:.r=expr`, invoked as `A.+:5:B`, there is no subject to evaluate an option expression or default against. _Helper syntax_ resolves the analogous question for the body — "The body's implicit-input reference resolves to the incoming input both operands receive" — but the option rule speaks only of a subject. The question is live, because a helper operator's options may be nonliteral (`A.+:{+1}:B`) and its declared defaults are delimiter-free scalar expressions. The obvious answer is the incoming input both operands receive, matching the body rule, and the option rule should say so rather than leaving a term of art that does not apply.
- **"Cannot reference the helper's subject parameter" is a rule about names, not values, and will be read as the latter.** A default may not write `.x`, yet its implicit input _is_ that subject, so `.x.F:.o=+1:=…` obtains the subject's value regardless. This is coherent — the companion prohibitions ("another option parameter, or the helper itself") are ordering and recursion concerns, so the rule is plainly about what is bound at default-evaluation time — but as written it reads as "a default must not depend on the subject," which is false. One clause separating the binding environment from the ambient input would settle it.

**Decision**: Do the obvious answer for the binary operator. For referencing the helper's subject parameter, actually the usage of the `.x` name to refer to the call-site subject. That consistently fixes the problem the other way.

### A3. Helper parameter-name distinctness is stated for only two of the collisions a definition can have

One sentence in _Helper syntax_ carries the whole rule: "Ordinary option declarations are comma-separated distinct dot-lowercase names. ... Ordinary option names must be distinct from the subject and level parameters." That is the only distinctness statement anywhere in the helper section, and it constrains exactly two pairings — ordinary option names against each other, and ordinary option names against the subject and level parameters.

Three collisions are left unaddressed, all of them writable under the forms given in _Helper syntax_:

- **Subject against level parameters.** `.x.F:;;.x:=expr` declares subject `.x` and sampling parameter `.x`. The distinctness sentence constrains only ordinary option names, so nothing forbids this. It is also the most confusing of the three, since the two are not even the same kind of thing: a subject parameter is a runtime helper value and a level parameter is a compile-time literal that "may appear only in sampling or extent slots of function calls inside the helper body."
- **Sampling against extent.** `.x.F:;;.s=0,.s=2:=expr` declares both level parameters with one name. _Helper syntax_ distinguishes them purely positionally — "The first declared level parameter is the helper's sampling parameter and the optional second is its extent parameter" — and never requires the two names to differ.
- **Left operand against right operand, for a binary-operator helper.** `.l.op.r=expr` is not required to declare `.l` and `.r` distinct. Worse, it is unclear whether the existing rule reaches operand parameters at all: it says option names must differ from "the subject," and a binary-operator helper has no subject — the spec calls `.r` the "right-operand parameter." So `.l.+:.l=5:.r=expr` is arguably unconstrained too.

Helper-function names cannot collide with any parameter, since names are dot-capital and parameters dot-lowercase, so that case needs no rule.

The fix is a single sentence replacing both halves of the current one: every parameter name a helper definition declares — subject or operand parameters, ordinary option parameters, and level parameters — must be distinct. That is shorter than what is there now, covers all six pairings instead of two, and follows the repository's own guidance to state a rule once over a named set rather than enumerate pairs that can drift.

**Decision**: Apply the single sentence. For better clarity we also need to add the clause that option-parameter default definition expressions cannot contain usage of any option parameter names in that same helper function definition.

### A4. Helper-function non-semantic options

I don't think it's explicitly stated in the spec the rules on declaring second and third row option parameters for helper functions. Second row declarations should not be allowed, as it has a fixed semantic. Third row declarations are allowed with arbitrary number of slots; they have no special semantic. Using it to pass in sampling and extent data still requires them to be passed explicitly to the calls that use them in the helper function's definition body.
