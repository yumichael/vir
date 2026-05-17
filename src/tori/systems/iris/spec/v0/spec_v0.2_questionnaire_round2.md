---
title: Iris v0.2 Spec — Questionnaire Round 2
status: awaiting answers
---

# Iris v0.2 Spec Questionnaire — Round 2

Same fill-in conventions as round 1: write between `<<<` and `>>>`. `PROPOSE` if you want me to bring a proposal in round 3. `MOOT` if the question is no longer relevant.

These are all the points where my best guess could meaningfully diverge from what you'd write yourself. I'll draft v0.3 against your answers.

---

## A. Postfix `'` — surface details

### A.1 Placement relative to options

For "F with options a,b applied, output negated," I see three candidates:

- (i) `F:a,b:'` — options first, then negation
- (ii) `F':a,b:` — negation glued to the letter, then options
- (iii) Both legal, canonical is (i)

The natural postfix-everything reading favors (i): apply F (with its options) to the value, then negate. (ii) treats `'` as a token-internal modifier on the function name (like v0.1).

**Answer:**

```
<<<

>>>
```

### A.2 `'` chaining

Is `''` (double-negation, identity) legal? Is `'''` ? Or do we forbid stacking and require exactly one `'` per target?

**Answer:**

```
<<<

>>>
```

### A.3 Legacy `'5` literal form

Now that `'` is postfix, the natural way to write negative five is `5'`. But `'5` would be a 0-length-input postfix on nothing — does it parse to anything sensible? Options:

- (i) `'5` is illegal; only `5'`.
- (ii) `'5` is legal as a single literal token meaning −5 (preserving v0.1 surface form), and `5'` is also legal.
- (iii) `'5` parses by the empty-input rule: empty input value `'`-negated → no, this doesn't compose.

I lean (i) for consistency, but (ii) preserves v0.1 muscle memory. Pick.

**Answer:**

```
<<<

>>>
```

### A.4 `'` on sort-key arguments

In v0.1, `!'a` meant "sort descending by coord a." With postfix `'`, the natural form is `!a'`. Is `!'a` still legal (as a synonym), or only `!a'`?

Also: when the right argument is a grouped expression, where does `'` go to mean "sort descending"? `!{a+b}'` (negate the result of the inner expression, sort ascending) — does this work the same as "sort descending by a+b"? They're mathematically equivalent but the spelling matters.

**Answer:**

```
<<<

>>>
```

### A.5 `'` on coord-assignment and override

`a_' = expr` (override a, negate the result) and `a' = expr` (assign a, negate) — legal? Or does negation only attach to value-producing expressions, not assignment targets?

**Answer:**

```
<<<

>>>
```

---

## B. Number literals and 0-ary functions

### B.1 Promotion still needed?

V0.1 had: in operation context, a 0-ary function gets implicitly promoted to "ignore input, return 0-ary value." You restated this in answer 2.2. In the new postfix world, is the rule unchanged — a 0-ary function used in a postfix slot always promotes? Or does it ever stay 0-ary in a postfix slot (e.g. at the very start of an operation expression, where there's no input yet)?

**Answer:**

```
<<<

>>>
```

### B.2 Standalone number literal — scalar shape policy

You said standalone `5` is a single scalar. But the v0.1 rule was that values take the most-specific possible shape kind. In an operation context that's about to feed into a per-element operation, does `5` stay single-scalar (broadcasting) or get promoted to scalar-array of the subarray length?

Concretely: in `{+5}`, the `5` is single-scalar and broadcasts to each element of the input — that's the natural reading. Is this universal, or are there positions where `5` becomes array-shaped?

**Answer:**

```
<<<

>>>
```

### B.3 `K` (the new linspace) — does it still need a length?

In v0.1, `I` (now `K` in v0.2) produced `linspace(0, 1, N)` where N is the active array length. With the new array-division model where "array length" is now ambiguous (whole? subarray?), which length does `K` use? I'd guess subarray length (since operations run per-subarray). Confirm.

**Answer:**

```
<<<

>>>
```

### B.4 `I` (the new identity function) — semantics

You said `I` is now the identity function. So `xI` = x, and `{...}[I5]` was your example for scalar scaling via piecewise. Walk me through `[I5]`:

- `I5` = identity of input, scaled by 5? Or `I` 0-ary-promoted, then scaled by 5 = constant scalar 5?
- Is `[I5]` then "operation that takes input and returns 5x"?

The point of `I` seems to be to give scaling something to attach to when there's no preceding value. Confirm this is the intended pattern and that's roughly the only use.

**Answer:**

```
<<<

>>>
```

---

## C. `_` concatenation in operation context

The v0.1 §7.2 said `_` is concat: in value seed context it splits the target length backward; in transform/operation context it's plain concat of input-derived pieces.

### C.1 Operation-context `_` with the new array-division model

Suppose `x{F}_{G}` — does this mean "apply F to x, apply G to x, concatenate the two outputs into a length-2N array"? Or does each `{...}` only see "its" portion of the input?

If the former, what is the subarray/segmentation state of the resulting array?

**Answer:**

```
<<<

>>>
```

### C.2 `_` and individuation

When `_` joins two value-producing pieces (each producing a vector array), the v0.2 changes say "Concatenation using `_` joins separately defined subarrays." So each piece is its own subarray. Does this also apply in operation context? Or only in value seed context?

**Answer:**

```
<<<

>>>
```

---

## D. Sort keys — shape and disambiguation

### D.1 Required shape of the right argument

For `x!k`, the key `k` must evaluate to a scalar array of the same length as `x`'s subarray (one key per element). Or can it be a single scalar (meaningless — all keys equal — but legal)? Or a vector array (and we do lexicographic sort)?

**Answer:**

```
<<<

>>>
```

### D.2 `!1` for "sort by present values"

In v0.1, `!1` meant "sort by the present values of the subarray itself." With the new rule that the right argument of `!` evaluates against the left, `!1` would now parse as "sort by the constant scalar 1" — which is nonsense (all keys equal).

Is `!1` retired? Replaced by what? Options:

- (i) Use `!{}` (empty op expression on left = identity = present values).
- (ii) Use `!I` (apply identity function = present values, but `I` is shape-preserving 1-ary so on a vector array returns vector array — would `!` lexicographic-sort?).
- (iii) `!1` is a kept-as-magic surface form for back-compat.
- (iv) Just write the sort target explicitly, e.g. `!a` for coord a, no shorthand for "current values."

**Answer:**

```
<<<

>>>
```

### D.3 Sorting a vector array by itself

When you say "present values" — the elements are vectors. How do you sort vectors? Lexicographic across coords in the base coord system? Some other rule? Or just disallow it (force you to specify a scalar key)?

**Answer:**

```
<<<

>>>
```

---

## E. Helper functions — surface syntax

### E.1 1-ary form: `.x.F=body` or `.F.x=body`?

In v0.1 it was `.F.x=body` (function name first, then bound parameter). Your answer to 9.1 wrote `.x.F=body`. Was that a typo for the v0.1 form, or are you deliberately reversing it (parameter first, then function name — consistent with postfix-everything)?

If reversed: how does a 0-ary helper `.F=body` distinguish from a 1-ary with no argument? Both look like `.F=body` if the argument is omitted.

**Answer:**

```
<<<

>>>
```

### E.2 Calling a 1-ary helper function

To call helper function `.F` on value `x`, postfix style: `x.F`? Confirm. With the postfix-everything rule this is the obvious form.

Calling a 0-ary helper function: just `.F` standalone (when in initial position) and `x.F` calls it with implicit input x?

**Answer:**

```
<<<

>>>
```

### E.3 Binary helper operator surface

`.l .op .r = expr` — the user writes the call as `arg1 .op arg2`. With `.op` being e.g. `.+`. The `.` prefix distinguishes user-defined `.+ ` from built-in `+`. Confirm this is unchanged from v0.1.

**Answer:**

```
<<<

>>>
```

---

## F. Call-site IDs and the `:;id:` syntax

V0.1 used `:;id:` for explicit call-site identity (e.g. `R:;1:`, `~:;1:`). With `;` also being the piecewise marker, this surface form coexists with piecewise but inside option brackets so there's no real conflict.

### F.1 Kept as is?

Confirm `:;id:` syntax is preserved. The id is an integer literal? Can it be a `'`-negated integer? Can it be a multi-character string?

**Answer:**

```
<<<

>>>
```

### F.2 IDs on resequencing

V0.1 allowed `[0,+,+]:;2:`. With the new world where `[]` does more jobs, does the trailing `:;id:` still work? Where else might an id-override be needed (e.g. coord-override blocks producing random helpers)?

**Answer:**

```
<<<

>>>
```

---

## G. `[()]` segment-item value — details

You clarified: 0-ary functions allowed inside; coord extraction not; linspace gets num_segments-many nodes.

### G.1 What other functions are allowed?

Specifically: a 1-ary function like `H` applied to a 0-ary `K` — `K H` — would this be allowed inside `[(...)]`? My read: yes, because `K H` produces num_segments values (K is the per-segment-index linspace, H halves each).

Does anything go besides: 0-ary functions, scaling literals, 1-ary functions, binary operators on these, helper values? Specifically: are random primitives `R`, `Z`, etc. allowed (and if so, do they draw num_segments-many values)?

**Answer:**

```
<<<

>>>
```

### G.2 Single-segment case

You said when there's one segment the result is just a constant. So `[(K)]` on a single-segment input of length N — what does it produce? A length-N constant array, where the constant is `K`'s sole value (which would be `linspace(0,1,1)` = `[0]` or `[1]` or undefined?). Pin down the single-segment edge.

**Answer:**

```
<<<

>>>
```

### G.3 Output shape

`[(value_expr)]` produces an array. What length? My read: same length as the input subarray, with each segment's slice filled with that segment's constant. Confirm.

Does the output array's segmentation get preserved (= the input's segmentation), or reset?

**Answer:**

```
<<<

>>>
```

### G.4 Position in the grammar

`[(...)]` looks like a `[]` wrapping a `(...)`, but you said it's its own distinct operator (per v0.1 §8.5 final paragraph). With the new world, can `[(...)]` only appear in specific positions, or anywhere a value/op expression can?

**Answer:**

```
<<<

>>>
```

---

## H. Domain binding section — what's the minimum useful content?

You picked option (d) in round 1: conceptual content only, with a note that the implementation API is separate.

### H.1 Specifically what to say

I propose covering:

- What a domain is (set of vector spaces + coord systems + mappings + function registry + binary-op registry + default vectors).
- The notion of "binding" a domain to the core (the core is domain-agnostic; binding instantiates a usable environment).
- The boundary between core and domain: which language features are core (everything in §1–§7-ish), which features come from a domain (specific letters and their semantics, coord-system mappings, default vectors, random primitives' implementations).
- Versioning: domains can be versioned independently of the core language; the environment string (e.g. `:color-v1:`) selects a domain+version.

Anything I should add, cut, or de-emphasize?

**Answer:**

```
<<<

>>>
```

### H.2 RNG as "core or domain"

You said RNG goes in appendix as "entirely domain specified." Does that mean:

- (a) The whole RNG mechanism (SplitMix64 choice, stream identity scheme, the no-coherence rule) is part of the domain, not the core.
- (b) The mechanism is in the core, but the specific random primitives (`R`, `U`, `Z`, `B`) are domain-defined.

These differ in what the core spec needs to mandate. (b) is more standard; (a) gives more freedom to domains. Pick.

**Answer:**

```
<<<

>>>
```

---

## I. Terminology — concrete proposals

Decide each. "✓" if you accept, "✗" if reject (and supply alternative or `PROPOSE` for me to bring another).

### I.1 "operation" vs "transform"

**Proposal:** Keep "operation" for the postfix-applied side; retire "transform" entirely (no more transform construct exists). The word "transform" is too overloaded to keep as a casual synonym.

[ ✓ / ✗ / alt: ___ ]

**Answer:**

```
<<<

>>>
```

### I.2 Context vocabulary

**Proposal:** Use "enclosing" (immediate parent), "outer" (any ancestor), "inner" (any descendant). Avoid "surrounding" / "inherited" / "ambient" except where they have specific technical meaning (e.g. "ambient context" for the dynamically-scoped state — RNG salt, active vector space, etc. — that helper functions read from the call site).

[ ✓ / ✗ / alt: ___ ]

**Answer:**

```
<<<

>>>
```

### I.3 "program" vs "source"

**Proposal:** "Iris program" = the compiled artifact (an in-memory representation of what the source defines). "Iris source" = the textual form. Use "source" in prose unless we specifically mean the compiled form.

[ ✓ / ✗ / alt: ___ ]

**Answer:**

```
<<<

>>>
```

### I.4 Value-shape names

**Proposal:** "vector array" (was "array of vectors"), "scalar array" (was "array of scalars"), "vector" (was "single vector"), "scalar" (was "single scalar"). Shape kinds are these four words.

[ ✓ / ✗ / alt: ___ ]

**Answer:**

```
<<<

>>>
```

### I.5 "body" vs "expression"

**Proposal:** "expression" = the syntactic category (anything that evaluates). "body" = the contents inside a grouping operator (`{}`, `[]`, `()`) or the RHS of a definition (helper, coord assignment, coord override). Use "expression" when discussing grammar; "body" when discussing structure of a specific construct.

[ ✓ / ✗ / alt: ___ ]

**Answer:**

```
<<<

>>>
```

### I.6 "wrapper" / "wrap" for vector-space syntax

**Proposal:** Keep "vector-space wrap" for the `name<…>` form. Don't introduce a new term.

[ ✓ / ✗ / alt: ___ ]

**Answer:**

```
<<<

>>>
```

### I.7 "function" vs "coord extraction"

**Proposal:** "Function" is reserved for things from the function registry (capital letters and `.`-prefixed user helpers). Coord extraction is its own category (lowercase coord letters); refer to them as "coord accessors" or just "coord references" — distinct from functions.

Pick term: [ "coord accessor" / "coord reference" / other: ___ ]

**Answer:**

```
<<<

>>>
```

### I.8 New bolded terms

You confirmed: individuation, segmentation, subarray. Adding these as core technical terms.

Anything to add to that list? E.g. "operation chain," "value seed," "grouping body" — would you bold any of these on first use, or leave informal?

**Answer:**

```
<<<

>>>
```

---

## J. Array-division behavior table — scope check

You confirmed I should make a table with rows = each construct, column = effect on segmentation (since only `{}`/`[]`/`()` change individuation).

### J.1 Row set proposal

I plan to list these rows:

- Initial state (entry into a subarray)
- `!k` (sort, all variants)
- `@` (bare reverse)
- `~` (bare random shuffle)
- `#n`, `#/n`, `$n`, `$/n` (blocking/striding)
- `#~n`, `#@n`, `$~n`, `$@n` (intergroup variants)
- `^…` (rotation)
- Piecewise inside `{}`, inside `[]`, inside `()` (separate rows since the wrapping behaviors differ)
- `[reseq]`, `(reseq)`, `[(reseq)]` (resequencing in each wrapping)
- `\` (term chain)
- `\\` (expression chain)
- All value-based binary operators (grouped) — `+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, `|`
- `_` (concatenation)
- Function application (postfix function on a value)
- Coord-extraction (postfix coord letter)
- Coord override (in each of `{}`, `[]`, `()`)
- `[(...)]` segment-item value

Add or remove?

**Answer:**

```
<<<

>>>
```

### J.2 Where to put it

- (i) Inline in the array-division section (early in spec).
- (ii) Inline in each construct's own section (one row per section as a callout).
- (iii) Centralized table near the end of the operations chapter.

I lean (iii) for easy reference. Pick.

**Answer:**

```
<<<

>>>
```

---

## K. Compilation APIs — do any change?

The v0.2 changes doc didn't touch compilation APIs directly, but two indirect questions:

### K.1 Vector-space wrap requirement for `compile_generator`

V0.1 §9.1 said: a generator's body must be wrapped in a top-level vector space. With `{}` now being a segmentation-transparent grouping (no more transform), and a value-seed `{a=1,b=2}` being the natural body, do we still require an outer `vec_space<…>` wrap to disambiguate the output coord system?

**Answer:**

```
<<<

>>>
```

### K.2 Permuter purity rules

V0.1 §9.3 listed forbidden constructs (coord-assignment, coord-override, concat, etc.) for the permuter. With coord-override now also allowed in `[]`/`()`, the forbidden list extends to those too — I'll just say "coord override anywhere" rather than enumerate. Is there anything new that needs to be on the forbidden list (e.g. `[(value_expr)]` since it produces values, not just a permutation)?

**Answer:**

```
<<<

>>>
```

---

## L. Anything else

Specific points I want you to weigh in on that I didn't ask:

- (a) Should the spec include any worked-example walkthroughs (like v0.1 §7.4's `simple<{a_=...}>` trace)? If yes, how many — sprinkled throughout, or a dedicated "Worked examples" appendix?
- (b) Are there any v0.1 features I should explicitly call out as removed (so a reader migrating from v0.1 sees them)? Or do we treat v0.3 as a clean reset and not mention v0.1?
- (c) Anything I haven't asked about that you want surfaced before I write?

**Answer:**

```
<<<

>>>
```

---

_End of round 2._
