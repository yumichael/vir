AI prompt that generated this questionnaire:

> Ok, filled out the v5 questionnaire. Please update the addendum with your new understanding. Give me another questionnaire if you are still blocked, otherwise let me know you're ready to write the self contained spec doc.
>
> Also: (1) Rotations should reset segmentation. (2) Do not allow sorting by explicit coordinates inside coordinate level expression.

Sent to Claude Opus 4.7.

# Color array DSL (Iris) — clarification questionnaire v6

Should be the last round before the spec doc. Three blocks of items I'm still uncertain about, plus the grammar-ambiguity audit you asked for.

Companion artifact: `color_array_dsl_addendum.md` — already updated with all v5 lock-ins (including rotation→reset and no-coord-sorts-at-coord-level).

---

## Section CA — `{…}` brace taxonomy and `?` counting (follow-up to AA1)

In v5 you said: _"there are several varieties of `{...}` transforms… vector level `{...}` (needs `?` inside), coordinate assignment `{a_=...}`(no`?`needed), and coordinate level`{...}`transform (used inside the`...`of`{a*=...}`). My mental model… they only reference inputs to wrapping braces going up, as long as those wrapping braces define transforms, not initial value or initial value grouping."*

I've encoded this in addendum §2.9 as **four** distinct `{…}` varieties:

1. **Vector-level transform** `{?…}` — body is a vector-value expression involving `?`. Counts as a transform level for `?`/`??`. Used as a postfix on a value/operation: `input{?…}`.
2. **Coordinate-assignment** `{a=…, b=…}` (initial value) or `{a_=…, b_=…}` (transform redefinition). Bare letters used; `?` not required. Coord-redefinition form _is_ a coord-level transform; initial-value form is _not_.
3. **Coordinate-level transform** `{?…}` (where `?` here is a coord array, not a vector array) — used inside the RHS of `{a_=…}` or as a coord-level operation. Counts as a transform level for `?`/`??`.
4. **Initial-value grouping** `{…}` — wraps a value sub-expression for grouping or for piecewise (`{1;1/2}`). Does **not** count as a transform; `?`/`??` skip past it.

`?` and its repetitions count only varieties (1) + (3) + the coord-redefinition form of (2). The other forms are skipped.

### CA1. Is the four-variety taxonomy correct?

- [x] A. Yes, exactly these four. The shape of `?` (vector vs coord array) is determined by which kind of transform encloses it.
- [ ] B. Adjust: \***\*\_\_\_\*\***
- [ ] C. There are more or fewer varieties: \***\*\_\_\_\*\***

**Your understanding:**

### CA2. Does `{a_=…}` (coord-redefinition) count as one transform level for `?`/`??`?

- [x] A. Yes — `{a_=…}` (variety 2 redefinition form) counts as a transform level. Inside its RHS, bare letters supply input snapshots and `?`/`??` step further out.
- [ ] B. No — `{a_=…}` is just an assignment; only varieties (1) and (3) count as transform levels.
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

### CA3. Worked example for the v4 U3/V3 fix

`simple<{a=1,b=0,c=0}{?{a_=a+1}{a_=??a+2}}>`

My addendum §2.9 reading:

- `{a=1,b=0,c=0}` — initial-value coord-assignment (not a transform; not counted).
- `{?{a_=a+1}{a_=??a+2}}` — vector-level transform (variety 1). Its body is `?{a_=a+1}{a_=??a+2}` — take `?`, apply coord-redef `{a_=a+1}`, then apply coord-redef `{a_=??a+2}`.
- Inside `{a_=??a+2}` (coord-redef, counts as a transform): `?` would be its own input (the result after the first redef). `??` skips out one more level — but that hits the outer vector-level transform, whose input is the original base array. So `??a` = base array's `a` coord = 1.
- Result: `a_ = 1+2 = 3` for every element → final color `[300, 300, …]`.

- [x] A. Correct.
- [ ] B. Other: \***\*\_\_\_\*\***

**Your understanding:**

---

## Section CB — Permutation-only API name and resequence-as-permutation rule

### CB1. API name

I went with `compile_permuter`. The triple is then `compile_generator` (0-ary), `compile_transformer` (1-ary), `compile_permuter` (perm-only).

- [x] A. `compile_permuter` is fine.
- [ ] B. Different name: \***\*\_\_\_\*\***

**Your understanding:**

### CB2. When is a resequence "provably a permutation"?

A resequence body is provably a permutation of `[0..N-1]` (acceptable in permutation-only API) iff:

- It has length exactly `N`.
- Every index in the body resolves to a distinct integer in `[0, N)` — no repeats, no out-of-range.
- It contains no `*` (random with replacement, can repeat) and no fractional/slice indices unless they collectively cover `[0..N-1]` exactly.
- `+` (random without replacement) terms count toward the length; `+,+,…,+` of length `N` is a permutation by definition.

For `(reseq)` per-segment, the inner body must be a permutation of `[0..k-1]` for whatever segment length `k` applies (or, for variable-length segments, must be a permutation for each segment's length).

- [x] A. Yes, that's the right check.
- [ ] B. Adjust: \***\*\_\_\_\*\***

**Your understanding:**

Yes, and we also allow permutation using fractional slicing indices, like `(.4:.6,:.4,.6:)` (and of course these fractional indices have to resolve to integers at runtime (or better yet at compile time if the segment length is known then)).

Don't let this block you if that extra info I just gave raises more questions; this is not a super important feature.

### CB3. Top-level wrap when only `~` or pure-structure ops are present

If the program is e.g. `~`, `@`, `^3`, `#/2~`, `[(@)]` — none read coord values — the wrap is optional per addendum §4.3 (v5).

- [x] A. Optional; e.g. `compile_permuter("~")` (no wrap) is legal and produces a length-N random permutation.
- [ ] B. Wrap is always required for parser uniformity; `compile_permuter("simple<~>")` is the canonical form.
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

---

## Section CC — Grammar ambiguity audit

You asked: _"You must think through this and determine if I have made a mistake in including an ambiguity."_ Here are the concrete cases where I see two valid parse trees with different meaning. Please rule on each.

### CC1. `[1]` — single-element resequence vs `[inner]` wrapping a numeric scale-op

- **Reading 1**: `[1]` is a resequence keeping only index 1. Output length 1.
- **Reading 2**: `[1]` is `[inner]` with inner = `1` (a 1-ary scaling op equivalent to identity, since multiplying by 1 is a no-op). Output length unchanged.

Same syntax, different semantics. Resolution candidates:

- (i) Whenever the body of `[…]` is **only** numeric/index/slice/`*`/`+` material (i.e. valid resequence body), parse as resequence. Numeric ops would need `[1\\]` or some other disambiguator — but is that even a thing?
- (ii) Always parse `[X]` as `[inner]` wrapping; resequence requires at least one comma so `[1,]` (singleton resequence) is the disambiguator.
- (iii) Forbid `[1]` syntactically; require either `[1,]` (resequence) or some other form for the op.

- [ ] A. (i) — body shape decides; `[1]` parses as resequence.
- [x] B. (ii) — comma required for resequence; `[1]` parses as op-wrap.
- [ ] C. (iii) — make `[1]` a syntax error; force disambiguation.
- [ ] D. Other: \***\*\_\_\_\*\***

**Your understanding:**

### CC2. `(1)` — single-element per-segment resequence vs per-segment numeric op

Same shape as CC1 but with `(…)`. `(1)` could be per-segment resequence (each segment becomes the element at its index 1) or per-segment scaling by 1 (identity).

- [x] A. Same rule as CC1; the rule applied uniformly.
- [ ] B. `(…)` and `[…]` use different rules: \***\*\_\_\_\*\***

**Your understanding:**

### CC3. Top-level `[…]` in 1-ary mode

Per addendum §5.4, top-level `[expr0;n;expr1;…]` in 1-ary mode is "explicit slicing." But also per §5.4, the DSL string in 1-ary mode is an operation expression. So at top level:

- `simple<[!a;3;@]>` — piecewise: `!a` on `[:3]`, `@` on `[3:]`. (Reorders the two halves separately.)
- `simple<!a@>` — operations chained per-segment (or however bare ops compose).

Are these unambiguous? My belief: yes. `[…;…]` always parses as piecewise/grouping wrapper; bare ops without `[…]` are at-top-level operation expressions per §5.4. The semantic distinction is fine.

- [x] A. Yes, unambiguous.
- [ ] B. Ambiguity I missed: \***\*\_\_\_\*\***

**Your understanding:**

I don't think that even matters, as something lke `[[!a]]` i.e. trivially nested `[]` is allowed.

### CC4. `1/2` vs `1 / 2`

Per §2.2, `1/2` is a literal (the rational 0.5), parsed at literal-parse precedence. `1 / 2` (with spaces) — but whitespace is stripped per §0.3, so `1 / 2` ≡ `1/2` ≡ literal. Therefore the binary `/` operator can only act on parenthesized/braced operands like `{1}/{2}` or `[1]/[2]`. Confirm:

- [ ] A. Yes — there is no surface form for binary-`/` that doesn't require explicit grouping. `1/2` always parses as the rational literal.
- [ ] B. There's a way to get binary-`/` without grouping: \***\*\_\_\_\*\***

**Your understanding:**

I don't think you're being specific enough in asking this question, so I can't select the existing options. As mentioned before, `/` only joins digits on both sides as literals. So if you had e.g. `1/I` then that would be the division binary operator.

### CC5. Bare `_` at coord level inside an initial-value piecewise

In addendum §0.4 / §2.7, `_` is the concatenation operator. Inside an initial-value piecewise `{1;1/2;_}` — does the trailing `_` parse as concat or as a literal? It can't sensibly be either:

- As concat: `_` is a binary operator with no operands to its right.
- As a literal "value" placeholder: there's no such thing — `_` is not a value.

I believe `{1;1/2;_}` is just a syntax error; `_` only appears as a binary infix between `{…}` value blocks. Confirm:

- [x] A. Yes — syntax error. `_` is strictly a binary infix.
- [ ] B. Other: \***\*\_\_\_\*\***

**Your understanding:**

### CC6. `{?…}` vector-level transform must contain `?` — what about preludes that compute helpers?

Per addendum §2.11, "a transform body must contain at least one bare-letter or `?`-bearing reference _or_ at least one coordinate redefinition." So `{a_=1}` is OK (has a redef). But what about `{?}` — vector-level transform body that is just `?`? It's the identity transform.

- [x] A. `{?}` is a valid identity transform.
- [ ] B. `{?}` is a syntax error / no-op rejected.
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

### CC7. Other ambiguities you're aware of?

Anything you suspect is ambiguous that I haven't surfaced?

**Answer:**

No.

---

## Section CD — Small carryovers from v5

### CD1. Per-segment rotation `(^k)`

After v5, rotation `^…` resets segmentation (§1.7 #7). So at vector level, `^3` rotates the whole subarray and emits a single segment.

What about `(^3)` (rotate per-segment)? Per §1.7 #5, `(inner)` runs `inner` per segment. So each segment is independently rotated, and the post-segmentation is each segment as one whole sub-segment (since `^3` resets within the segment).

- [x] A. Yes — `(^3)` rotates each segment independently, post-segmentation is one whole-segment per original segment.
- [ ] B. Other: \***\*\_\_\_\*\***

**Your understanding:**

### CD2. `length_base` metadata in 1-ary API

Per addendum §7.5, the 1-ary API exposes input-side divisibility constraints as runtime metadata (e.g. for `#/3` it surfaces "input length must be divisible by 3"). The constraint is a single integer (LCM of input-side divisibility requirements), exposed as e.g. `f.input_length_base = 3`.

- [x] A. Yes — single integer LCM, runtime check on each call.
- [ ] B. No metadata at all — runtime check happens internally and raises if violated; user has no introspection.
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

---

## Section CE — Greenlight

### CE1. After this v6, ready to write the spec?

If all of CA–CD resolve cleanly, I have what I need to write a self-contained Iris language specification document that supersedes the handwritten doc + addendum + questionnaire trail.

- [x] A. Yes — once v6 is answered, write the spec doc.
- [ ] B. One more questionnaire likely needed: \***\*\_\_\_\*\***
- [ ] C. Implementation first, spec doc after: \***\*\_\_\_\*\***

**Your understanding:**

Some goals for the spec doc, all are important:

- Well organized
- Concise (do not repeat the same points)
- Precise
- Faithfully represents the final results of our discussion
- Should be unambiguously understandable by human or AI

---

_End of questionnaire v6._
