---
companion-to: color_array_dsl_handwritten.md
questionnaire-rounds: v1 (A-I), v2 (J-N), v3 (O-S), v4 (T-Z), v5 (AA-BD) — this addendum updated after v5
dsl-name: Iris
---

# Addendum to the color-array DSL handwritten spec (Iris)

This addendum records the specification deltas that emerged from clarifying questionnaires. It does **not** repeat the handwritten doc; only items that change, sharpen, or extend the original. Section numbering tracks the handwritten doc's structure.

**Structure note**: This addendum is split into two parts:

- **Part A: DSL Specification** — defines the language itself, valid under any domain.
- **Part B: Implementation & Testing** — describes the compiler pipeline, RNG, and testing architecture specific to the initial implementation.

Conventions:

- "**Fix**" = original text was wrong or ambiguous; this is the corrected reading.
- "**Tighten**" = original was loose; this is the binding rule.
- "**Extend**" = new capability or rule not present in the original.
- "**Confirm**" = original stood; noted here because it was questioned.

---

# Part A: DSL Specification

---

---

## 0. Cross-cutting

### 0.1 Vector spaces, not just colors (Extend)

The DSL operates on **vectors** — arrays of scalar components. Vectors live in **vector spaces**, each with one or more **coordinate systems**. A domain (like color rendering) assigns meaning to vectors. Terminology:

- **Vector**: a fixed-length tuple of scalar components (e.g. RGB, HSV, XYZ).
- **Vector space**: a collection of possible vectors, with algebraic operations defined on them.
- **Coordinate system** (within a space): one representation choice for vectors in that space. E.g. RGB and HSV are two coordinate systems in the same RGB vector space.
- **Base coordinate system**: the canonical representation for a vector space where linear operations (`+`, scalar multiply) and vector-native ops (`N`, `M`) are natively defined.

The handwritten doc uses "color" and "array of colors" to mean "vector" and "array of vectors." Both readings are correct; the DSL is color-domain-agnostic at the language level.

### 0.2 Negation via `'` (Tighten)

`'` is the _only_ unary-negation syntax in the DSL. There is no unary `-` on numbers, keys, functions, or expressions. This mirrors the Python "negative index" feel throughout. As a corollary: `-` is strictly a binary operator.

### 0.3 Whitespace (Confirm)

All whitespace is stripped before parsing. Any whitespace in examples or user-written DSL is purely cosmetic. A single canonical form exists per program.

### 0.4 Value contexts: initial vs transform (Tighten)

When a value expression appears in two different contexts, its semantics may differ subtly:

- **Initial value context**: the left side of a definition chain, where a value is generated from scratch. E.g. `a=R` or `a=3HJ`.
- **Transform value context**: inside a `{…}` block used as a postfix operation on an array, where the value may reference the input via `?`. E.g. `input{a_=?a+1}`.

The distinction affects whether `?` is accessible and how 0-ary functions are promoted in operation expressions.

Note: `?{a}` is **not** the way to access a coordinate of the transform input. At coord level, `?{a}` would parse as `?` (the input vector array) postfix-transformed by `{a}`, which would have to return an array of vectors — but a coord-level expression must return an array of single coordinates. Use `?a` instead. See §2.9.

### 0.5 Modular architecture (Extend)

The three tiers (language fundamentals / built-in constructs / domain constructs) are realized as a **registry**. The registry is the gatekeeper for which letters/symbols bind to which meanings, and defines:

- Which vector spaces and coordinate systems exist.
- Which letters are functions, their arity, and their implementation (base-dependent or componentwise).
- Which lowercase letters are sort keys for each vector space.
- Which binary value-based operators are available.

The grammar is permissive; the semantic pass consults the registry to validate and lower to an IR. This makes the DSL trivially mockable for testing — e.g. a `simple` vector space with mock functions, deterministic RNG, and integer-based arithmetic.

---

## 1. Reordering language

### 1.1 `!` distribution (Confirm)

`!ab'c` desugars to `!a!b!'c`. `!` distributes onto each following lowercase-letter-or-`'`-prefixed-lowercase-letter, then stops.

### 1.2 Linear-combination sort `!{…}` (Extend)

The expression inside `!{…}` is a full **coord-level** expression, not just a linear form. In particular:

- Arithmetic, functions, and helper vars are all allowed.
- "Linear combination" in the handwritten doc is a descriptive common case, not a syntactic restriction.
- Coefficients promote integer literals to float at emission time.

### 1.3 `.x` as sort key (Extend)

Dot-variables defined in the enclosing helper scope are first-class sort keys wherever a lowercase letter is accepted, i.e. `!.x`, `!a.xb`, and inside `!{…}`.

### 1.4 `@`, `~`, empty-key (Confirm)

- empty key = current order (identity).
- `@` = reverse of current order.
- `~` = random permutation (uses the RNG; see §6.2).
  These are _not_ prefixed by `!`, and they apply per-segment (see §1.6).

### 1.5 Stable sorts (Confirm)

All key-based sorts are stable. Ties preserve pre-existing order. `~` is the only shuffling primitive, and it respects segment boundaries when applied per-segment.

### 1.6 Resolving the handwritten doc's TODO on `[@]` vs bare `@` (Fix)

The handwritten doc's TODO asks whether `!ab[@]`, `!'a'b@`, and `@[!'a'b]` are equivalent. They produce the **same output array** (the fully reversed array) but in general have **different post-segmentation**. The full state-model rules — including how `[inner]` and `(inner)` interact with segmentation — are in §1.7; this entry only records that the TODO resolves to "equivalent values, possibly different segmentation."

### 1.7 Segmentation state model (Tighten)

At every point during reorder evaluation, state is a pair `(subarray_extent, segmentation)`. The rules are:

1. **Initial state**: subarray = entire input, segmentation = one segment.
2. **Sort by key** (`!k`): segmentation **refines** by subdividing each existing segment into ties under `k`. If a segment already has all elements tied on `k`, it remains one sub-segment. Example: after `!a`, then `!b`, the `!b` subdivides each a-tie-group by b-ties within that group.
3. **`@`, `~`, `!…` bare**: apply per segment; each segment is permuted or refined independently. Segmentation is updated per the operation's rules (e.g. `~` preserves structure, `!k` refines).
4. **`[inner]`**: a special case of piecewise with one segment. Resets to whole-subarray as single-segment input, runs `inner`, and results in one segment on the output (the whole subarray after `inner`).
5. **`(inner)`**: run `inner` per segment (each segment acts as its own subarray). The resulting segmentation is the concatenation of each segment's post-`inner` segmentation, preserving relative order.
6. **`#n`, `#/n`, `$n`, `$/n`**: redefine segmentation to the blocks or strides produced, ignoring prior segmentation structure. `#n` makes consecutive runs of size `n`; `$n` makes "every n-th" strides — i.e. `order[0::n], order[1::n], …, order[n-1::n]` — so `$/2` on length 6 has stride `n = 3` and yields blocks `{0,3}`, `{1,4}`, `{2,5}`.
7. **`^…` rotation** (Fix in v5): rotation **resets** segmentation to one whole segment. The rotation operates on the entire current subarray ignoring segments, and the resulting segmentation is a single whole segment. (This supersedes the earlier "preserves segments rotated in position" rule.)
8. **Piecewise `[inner0;n1;inner1;n2;…;n_{k};inner_k]`**: the numeric slots are **cumulative prefix endpoints**, not per-segment lengths. So `[t0;1/3;t1;2/3;t2]` means `t0` acts on slice `[:N/3]`, `t1` on `[N/3:2N/3]`, `t2` on `[2N/3:]`. After this op, segmentation is exactly those slices. The trailing slot's endpoint is implicit (it ends at `N`). See §1.9 for the legal forms of the numeric slots.
9. **Resequencing** (`[reseq]`, `(reseq)`, `[(reseq)]`): see §1.11 for the resequencing notation itself. Segmentation effects:
   - `[reseq]` resets to one segment (the whole resequenced output).
   - `(reseq)` applies per-segment, with each segment independently resequenced; the resulting segmentation is the concatenation of per-segment outputs (segment lengths may change if `reseq` changes length).
   - `[(reseq)]` resequences the segments as objects; resulting segmentation is the resequenced segment list.
10. **Intergroup variants** (`#~n`, `#@n`, etc.): redefine segmentation to blocks/strides (like `#`/`$`), then shuffle or reverse the block order.
11. **Chain operators `\` and `\\`**: reset segmentation to one segment over the whole subarray.

The segmentation is a property of the _current state_, not of the next operation. It does not depend on how the next operation will be applied.

### 1.8 Length-changing resequencing (Tighten)

The handwritten doc's "sequencing" syntax is renamed to **resequencing** for clarity (per user update to the handwritten doc, v5). Resequencing is a generation primitive: it produces a new array out of the existing subarray's items. In a strictly reordering context (e.g. permutation-only API mode), a resequencing op is accepted only if it is provably a permutation of the current subarray; otherwise it is a generation op and is legal only at the color/coord generation level. The semantic pass decides.

### 1.9 Piecewise numeric slots — cumulative prefix endpoints (Tighten in v5)

A piecewise group `[t0;n1;t1;n2;…;n_k;t_k]` (or the value-context analogue `{v0;n1;v1;…;n_k;v_k}`) has `k+1` slots separated by `k` numeric markers. Each marker `n_i` is a **cumulative prefix endpoint**: `t_i` operates on the slice that ends at index `n_i`, starting from the previous endpoint (`n_{i-1}`, or 0 for the first slot). The trailing slot `t_k` takes everything from `n_k` to the end of the subarray.

Example: `[t0;1/3;t1;2/3;t2]` on length-N input means `t0` on `[:N/3]`, `t1` on `[N/3:2N/3]`, `t2` on `[2N/3:]`.

Marker forms:

- Integer → literal absolute index (`[:n]`).
- `m/n` with `0 < m/n < 1` → ratio of subarray length, must multiply to an integer index.
- `.f` with `0 < .f < 1` → same as ratio. Leading zero before `.` is always omitted (`.5`, never `0.5`).
- `'`-prefixed integer → complement count (interpreted as `length - n`).

Markers must be **strictly increasing** along the chain. The final marker must be `< length` (or equivalent ratio `< 1`); the trailing slot's endpoint is implicit at `length`.

### 1.10 Tentative piecewise shortcuts (Defer)

`[!b;/3]` and `[!b;(1/4,1/2)]` remain tentative. Not in v0.1. Revisit once the main grammar is stable.

### 1.11 Resequencing notation (Extend in v5)

The body of a resequencing wrapper (`[…]`, `(…)`, or `[(…)]`) is a comma-separated list of selector terms. Each term refers to one or more elements of the input subarray (or, for `[(…)]`, the segments). Term forms:

- **Integer index**: `0`, `3`, `'1` (last). Negative-style indexing via `'`-prefix is supported.
- **Fractional index**: `1/2`, `.5` — interpreted as `floor(ratio × length)`, must resolve to an integer index.
- **Slice**: `start:stop` with Python semantics (start inclusive, stop exclusive). Either endpoint may be omitted (`:5`, `2:`, `:`); endpoints may be integer, fractional, or `'`-prefixed. Endpoints must resolve to integer indices.
- **Random with replacement**: `*` — draws one random index uniformly with replacement. Multiple `*` terms are independent draws.
- **Random without replacement**: `+` — successive `+` terms together form a uniform random sample without replacement of as many items as there are `+` terms.

Repetition of indices is allowed (`1,1,1`). The resulting length need not equal the input length — resequencing may shrink, preserve, or grow the subarray length. Items not referenced by any term are **dropped** from the output.

In strictly reordering contexts (e.g. permutation-only API), only resequencing instances that are provably a permutation of the input subarray are accepted (compile-time check); otherwise the operation is rejected.

---

## 2. Color generation and transformation

### 2.1 Representation levels (Confirm)

`{…}` has two modes, disambiguated by context:

- **Coordinate level**: inside a coord-assignment block (`{a=…, b=…}`), or inside `!{…}`, or inside a helper whose target is at coord level.
- **Color level**: the default, producing arrays of vectors.

### 2.2 Number literals (Tighten)

- Integer, decimal, or fraction `m/n`.
- `.5` is a decimal (leading zero dropped). `5.` is not a legal literal (reserved to avoid ambiguity).
- `'` is a prefix on the literal itself, not an operator. `'1/2` is the literal −0.5.
- `/` in a fraction literal binds at literal-parse precedence, tighter than any binary operator.

### 2.3 Functions (Tighten)

- Capital letters denote functions; the **registry** assigns each letter a fixed arity (0-ary or 1-ary).
- No implicit variadic functions. Arity is a property of the letter.
- **Literal-as-function**: numeric literals are 0-ary in initial value contexts and 1-ary (meaning scaling) in operation contexts. In transform value contexts, the context determines which.
- **Promotion rule** (operation context only): a 0-ary function in a 1-ary slot in an operation expression is implicitly promoted to the 1-ary function that ignores input and returns the 0-ary value. E.g. in `SZ` (an operation expression), `Z` is promoted to "generate `Z` then discard input." In initial value context `a=HJ`, no promotion occurs; both `H` and `J` must be 1-ary or 0-ary respectively in a composable order.
- **Componentwise vs vector functions**: the registry classifies each function as:
  - **Componentwise**: applies per-coordinate independently. Works at any coord system and is usable at vector level with broadcasting.
  - **Vector-native**: requires the full vector (e.g. `N`, `M` for norm/magnitude). Vector-level only.
- `'` before a function negates its output, per the handwritten doc.

### 2.4 Function options (Tighten)

- `F:op0,op1,op2:` — comma-separated options wrapped in `:…:`. No row structure; just a flat list.
- A blank position (double comma) uses the default for that parameter: `F:op0,,op2:` uses `op0`, default, `op2`.
- Option values are **literal numbers only** for now. No expressions. Revisit if a use case arises.
- `F:id:` naming for RNG instances: the `:id:` slot allows an optional integer or string to pin the stream identity. (The handwritten doc already reflects this; it is called out here for completeness of the RNG wiring in §6.2.)

### 2.5 Intervals `[a::b]` etc. (Confirm + Tighten)

Interval literal syntax is kept in the grammar but is _not_ directly exposed to users. `I`, `J`, `O` are the user-facing 0-ary functions mapped to `[0::1]`, `[0::1)`, `(0::1)` respectively.

### 2.6 Unified value and operation syntax (Tighten)

The chain operators are:

- `\` joins **units** into **terms** (higher precedence, sequential apply).
- `\\` joins **unit expressions** into **expressions** (lower precedence, sequential apply across full unit expressions).

Both `\` and `\\` reset segmentation to a single-segment state.

Grouping symbols by context:

- **Value context**: group with `{…}`.
- **Operation context**: group with `[…]`.
- `(…)` is reserved for per-segment application and sequencing.

The first slot of a value-context expression must be a value unit (i.e. starts with a value, not with operators). Subsequent slots in a `\`/`\\` chain may be pure operation units.

### 2.7 Binary operators (Tighten)

Precedence (high → low): `**`, {`*`, `/`, `//`, `%`}, {`+`, `-`}, `&`, `|`, `_`.
Right-associative: `**`. Left-associative: everything else.

`_` (concatenation) is allowed in:

- **Initial value context**: requires explicit `{expr;length}` segments to specify component lengths (see §2.8).
- **Transform value context** and **operation context**: the input length is fixed, so no length specification is needed. `expr0 _ expr1` concatenates the results, with their relative lengths inherited from the input.

`_` is also permitted at the top level of 1-ary mode without an enclosing `[...]` or `{...}` wrapper.

### 2.8 Concatenation length slots (Tighten)

Two equivalent surface forms exist for a piecewise initial-value generation:

- **Explicit `_` chain**: `{valueexpr;length}_{valueexpr;length}_…` — each `{…;length}` block is one piece; pieces are joined by `_`.
- **Piecewise shortcut** (Extend in v5): `{v0;n1;v1;n2;…;n_k;v_k}` — analogous to operation-context piecewise (§1.9). Numeric markers `n_i` are **cumulative prefix endpoints**; the trailing slot `v_k` takes the remainder. So `{1;1/2;2}` ≡ `{1;1/2}_{2;1/2}`, and `{1;1/3;2;2/3;3}` ≡ `{1;1/3}_{2;1/3}_{3;1/3}`.

Mixing the two forms at the same level is forbidden — pick one.

Length-marker rules (apply to both forms):

- A marker is a ratio in `(0, 1)` (decimal or fraction), OR an explicit positive integer (absolute index/length), OR a `'`-prefixed positive integer (complement count).
- In the `_`-chain form, ratios must sum to exactly 1, and ratio × target-length must be an integer per segment.
- In the shortcut form, markers must be strictly increasing along the chain and must each resolve to an integer index.
- **Fixed-length regime**: if _any_ segment/marker uses an integer length, _all_ segments must use integer or `'`-integer lengths, and the sum must equal the context's target length exactly.
- **Ratio regime**: all segments use ratios; the emitter picks the smallest target length compatible with all ratios (LCM of denominators), propagated upward.

### 2.9 Transform input accessors `?`, `??`, and coordinate extraction (Tighten in v5)

`?` and its repetitions count **enclosing transform braces only**, walking outward from the use site. They skip over (do not count) initial-value braces and initial-value grouping braces. The classification of `{…}` braces (per v5 clarification) is:

- **Vector-level transform `{…}`** — used as a postfix on a value/operation. Body must be a value expression that involves `?`. This is what `?` counts as one level of nesting.
- **Coordinate-assignment block `{a=…, b=…, …}`** (initial value) or `{a_=…, b_=…, …}` (transform redefinition) — defines coords. Coord assignment uses bare letters; `?` is not required here.
- **Coordinate-level transform `{…}`** — used inside the RHS of `{a_=…}` as part of a coord-level operation expression. Counts as a transform level for `?`/`??` (its body is a coord-level value expression involving `?`).
- **Initial-value grouping `{…}`** — wraps a value expression for grouping/precedence (e.g. inside a piecewise value `{1;1/2}`, or wrapping a sub-expression). Does **not** count as a transform; `?`/`??` skip past it.

Rules:

- `?` references the immediate enclosing transform's input (depth 1).
- `??`, `???`, etc. step further outward, counting only enclosing transforms (vector-level or coord-level), skipping initial-value and grouping braces.
- **The shape of `?`** depends on the enclosing transform's level: inside a vector-level transform, `?` is a vector array; inside a coord-level transform, `?` is a coordinate array. The same site can mean different shapes depending on its lexical position.
- **Coordinate extraction `?a`, `??a`, …** accesses the `a` coordinate of the corresponding vector-array `?`/`??`. Only valid when the referenced input is a vector array (not a coord array).
- **Bare letters at coord level supersede `?<letter>`**: inside a coord-assignment block (initial value `{h=…}` or transform `{h_=…}`), the bare letters `a`, `b`, `c`, … already denote the appropriate snapshot of the input/entry vector, so `?a` is redundant. Bare letters are the preferred form at coord level. `?` (vector form) and `??`, `???` for deeper depths remain necessary at vector level and for cross-depth access. See §2.11 for the precise snapshot semantics inside transforms.
- **Length-changing operations**: references across resequencing/concat/piecewise that change length require the user to re-align lengths before combining. The emitter enforces length compatibility.
- **Depth-exceeding references**: referring to a deeper `?` level than enclosing transforms exist is a compile-time error.
- **Top-level rules** (see §5.4 below): `?` at the top level in 0-ary API mode is a compile error (no input). In 1-ary API mode, `?` is permitted and refers to the function's input array.

Worked example (the v4 U3/V3 fix from v5):

```
simple<{a=1,b=0,c=0}{?{a_=a+1}{a_=??a+2}}>
                    ^^^^^^^^^^^^^^^^^^^^^^^
                    vector-level transform body = `?{a_=a+1}{a_=??a+2}`
```

The outer vector-level transform is `{?{a_=a+1}{a_=??a+2}}` — its body is the value expression `?{a_=a+1}{a_=??a+2}` (take `?` and apply two coord-level transforms in sequence). Inside the second coord-level transform `{a_=??a+2}`:

- `??` skips out past the inner coord-level transform (1 level) to the outer vector-level transform (2 levels), so `??a` = the outer transform's input's `a` coord = the original base array's `a`.
- The initial-value block `{a=1,b=0,c=0}` is _not_ a transform and is _not_ counted by `?`.

### 2.10 Piecewise transform (Tighten)

`input{trans0;n1;trans1;…;n_k;trans_k}` with the same cumulative-prefix-endpoint rule as §1.9 / §2.8 (numeric markers are endpoints, trailing slot is implicit remainder).

### 2.11 Coordinate-level redefinition in transforms (Tighten)

Inside a transform body `{h_=…, k_=…, …}`, the bare letters `a`, `b`, `c`, … are **snapshots of the input vector's coordinates, fixed at block entry**. They retain their input meaning throughout the block, even when their `_`-suffixed counterparts are being redefined in the same block. Concretely:

- `a` (bare) ≡ `?a` (input's a coord at entry). Bare form is preferred.
- `a_` is the freshly redefined a (per DAG rules below).
- A redefinition like `b_ = a + 1` reads input-a; `b_ = a_ + 1` reads the redefined a.

Within a single transform block:

- All redefinitions of coordinate `h` share the dependency DAG rules of §3.2.
- The final value is the one with the longest `_` suffix.
- Intermediate `_`-suffixed forms may be referenced by other redefinitions in the same block.
- Bare letters never refer to redefined `_`-suffixed values; they always refer to the input snapshot.
- A transform body must contain at least one bare-letter or `?`-bearing reference _or_ at least one coordinate redefinition; a body with neither is a compile error (it would be a no-op that the grammar would otherwise accept).

### 2.12 Colorspace switching inside a transform (Extend)

When `colorspace<…>` appears inside a transform body, the `?` input is automatically converted into the new colorspace at the point of the switch, and converted back on the way out. The emitter tracks the current coord system and inserts conversions only at boundary crossings, never redundantly.

---

## 3. Coordinates

### 3.1 Coord systems and the base (Tighten)

Each colorspace declares:

- A **base coord system** (vector space where `+`, scalar multiply, and colorspace-aware ops are defined natively). For `<>`: linear sRGB `rgb`. For `ok<>`: `lab`.
- One or more **view coord systems** (for user-level coordinate assignment and redefinition).
  The base need not be one of the view systems, but usually is.

### 3.2 Coord assignment rules (Tighten)

In a coord block `{a=…, b=…, …}`:

- All output letters must belong to **exactly one** registered triple in the current colorspace (i.e. you may not mix letters from `rgb` and `hsv` in one block).
- The order of assignments is a topological order of the dependency DAG over output coords and helper vars `.x`, `.y`, …
- Self-reference is a compile error: `a = … a …` at coord level refers to nothing defined.
- Variables and output coords cannot be redefined within a scope. `{.x=R, .x=2.x}` is illegal (handwritten rule confirmed).
- Coord letters not assigned take their colorspace-declared default (e.g. `0` for most; `h` has no default and must be assigned).

### 3.3 `c` (chroma) (Tighten)

`c` in the default colorspace can be **read** at vector level (e.g. sorting by `!c` in a vector-level reordering context), but is **not assignable** in most coordinate systems. It becomes writable only in coordinate systems that explicitly register it in their triple. Trying to assign `c` in an `rgb`/`hsv`/`htl` block is an error; reading it computes it on-the-fly from the base coordinates.

### 3.5 No coord-letter sort keys inside coord-level expressions (Tighten in v5)

Inside a coord-level expression (the RHS of `{a=…}` or `{a_=…}`, the body of `!{…}` at coord level, or a coord-level value/operation expression), sort-by-coord-letter is **not** allowed. That is, `!a`, `!b`, `!{a+1}`, etc. are forbidden in coord-level contexts. The only valid sort keys at coord level are:

- `!1` — sort by the present (current) coord-array values, ascending.
- `!'1` — sort by the present coord-array values, descending.
- `@`, `~`, and the empty key — apply as usual (identity, reverse, random shuffle of the present values).

Coord-letter sort keys (`!a`, `!{a+b}`, etc.) remain valid only at vector level, where there is a meaningful per-element vector with multiple coords to sort by. (Rationale: a coord-level expression manipulates a single 1-D coord array; "sort by `a`" has no consistent meaning when the expression _is_ the `a` array, and disambiguating "sort by input-`a` versus current values" is needlessly subtle.)

### 3.4 Coord-level functions usable at color level (Extend)

Every function the registry classifies as componentwise (the majority — `S`, `Q`, `W`, `A`, `E`, `L`, `G`, `T`, `Y`, `V`, `H`, `D`, `K`, `R`, `U`, `Z`, `B`, `X`, `F`, `C`, `P`) can be applied at color level; it broadcasts independently across each coordinate of the color's base system. Vector-native functions (`N`, `M`) are color-level only.

---

## 4. Colorspace

### 4.1 Default colorspace (Confirm)

`<>` = standard RGB, range `[0, 1]` per coordinate. Base is linear sRGB (converted on ingest from uint8 sRGB). Exposed coord systems: `rgb`, `hsv`, `htl`. `c` is not part of any default-registered triple.

### 4.2 OK colorspace (Confirm)

`ok<>` = OKLAB. Base is `lab`. Exposed coord systems: `lab`, `lch`. Conversion via colour-science.

### 4.3 Top-level wrapping rule (Tighten)

The program's non-prelude expression **must** be wrapped in an explicit vector space / colorspace specification, e.g. `vectorspace<expr>` (or `<expr>` for the default colorspace, `ok<expr>`, `simple<expr>`, etc.). The wrap is mandatory regardless of whether the expression uses coordinate assignments — a tuple of scalar values is meaningless without knowing what vector space and coordinate system the values inhabit. The compiled function is fixed to output arrays of vectors, never arrays of bare scalars.

In practice:

- 0-ary API: `vectorspace<expr>` wraps the generation expression.
- 1-ary API: `vectorspace<expr>` wraps the operation expression.
- Permutation-only API (§5.5): the wrap is **required only if any operation reads coord values** (e.g. `!a` reads coord `a`). Pure-structure programs (e.g. `simple<~>` is allowed but degenerate; `~` alone needs no wrap). When a coord-reading op is present, the wrap is needed to resolve coord-letter meaning. The semantic pass enforces this conditionally.

**Wrap nesting** (Tighten in v5): vector-space wraps may appear nested inside another vector-space wrap (e.g. `simple<… ok<…> …>`). Conversion is performed on entry and exit per §4.4. Preludes (`.<…>`) **may not nest**; the prelude appears exactly once at the start of the program.

### 4.4 Colorspace boundary conversions (Tighten)

The emitter maintains the current coord system. A conversion is emitted only on boundary change:

- Entering `colorspace<…>` from a different colorspace.
- Leaving a colorspace back to its parent.
- Switching coord systems within a colorspace via a coord block whose triple is not the current one.
  No redundant round-trips.

---

## 5. Prelude

### 5.1 Prelude marker (Fix; updated post-v6)

`.<…>` marks the prelude block at the start of a program. (The handwritten doc used `?<…>`, but `?` is now reserved for transform input depth accessors. The post-v5 draft used `=<…>`; this was changed to `.<…>` for visual consistency with the dot-prefixed prelude identifier convention.)

### 5.2 Prelude function syntax (Tighten)

```
.F = valueexpr           // 0-ary function .F (or operation if valueexpr is an operation)
.F.x = valueexpr         // 1-ary function .F with input .x
```

No parentheses around `.x`. The argument dot-var `.x` (or any `.letter`) is introduced lexically and scoped to that prelude definition.

Multiple prelude definitions are comma-separated within one `.<…>` block.

Within a prelude definition body:

- References to other prelude-defined functions and operators are allowed; resolution is DAG-based.
- A 0-ary definition `.F = expr` can contain 1-ary functions, making the definition an operation instead of a pure value. E.g. `.F = 2D` is an operation that doubles its input then scales by 2 (`D` is a 1-ary function; in operation context the literal `2` acts as a 1-ary scaling). Whether `.F` ends up as a value or an operation is determined by whether the resulting expression has any unsatisfied 1-ary slot.
- In 1-ary API mode, `?` can be used in prelude definitions to reference the overall input array, fixed for that compilation.

### 5.3 Prelude operator syntax (Tighten)

```
.l .+ .r = valueexpr
```

Where `.+` is any `.`-prefixed name matching some existing binary operator token (inheriting its precedence and associativity). Argument dot-var names on either side can be any lowercase letter. Custom operators extend, never override, the built-in operator set at the symbol level — the user writes `.+`, not `+`.

### 5.4 Top-level compilation APIs: 0-ary, 1-ary, permutation-only (Extend; v5)

The DSL string can be compiled into three different function signatures:

- **0-ary API** (`compile_generator(dsl_string)`): Produces a function `(length: int, seed: int) → vector_array` that generates an array from scratch. Length is **target-driven**: the caller supplies `N`, and the emitter computes `length_base = LCM(divisibility constraints)` propagated **backward** from the target. Runtime check: `N % length_base == 0`. The prelude and main DSL are all generative; `?` cannot be used at the top level (no input).
- **1-ary API** (`compile_transformer(dsl_string)`): Produces a function `(input_array: vector_array, seed: int) → vector_array` that transforms an input array. Length is **forward-facing**: the input array's length determines the start, and operations propagate length forward (length-changing ops like concat, fixed-length piecewise, length-changing resequencing are all allowed). Length constraints come only from operations that are divisibility-sensitive on the input (e.g. `#/3` requires input length divisible by 3); no backward LCM propagation. The function exposes the input-side divisibility constraints as runtime metadata.
- **Permutation-only API** (`compile_permuter(dsl_string)`): see §5.5 below.

In 1-ary mode:

- `?` at the top level refers to the input array to the function.
- The prelude can also use `?` to reference the same input (useful for computing shared helper values across multiple transforms).
- The DSL string at top level is an **operation expression**, not a transform value expression. To write a transform value expression at top level, wrap it explicitly in `{…}` (i.e. `{a_=?a+1}` is a transform value applied to the implicit input). Bare top-level operations (e.g. `!a@`, `D`, `2K`) are operation expressions applied to the input.
- Top-level piecewise `[expr0;n;expr1;…]` is allowed (explicit); bare `expr0;n;expr1` (no brackets) is forbidden.

### 5.5 Permutation-only API (Extend in v5)

`compile_permuter(dsl_string)` produces a function with signature

```
(input_array: vector_array, seed: int) → int_array
```

The returned `idx` of length `N` (input length) has the property that for any input array `arr`, the equivalent 1-ary call would produce `arr[idx]`. The input array itself is required at call time (not just its length) because sort-key reorder ops (e.g. `!a`) read coord values from `arr` to determine the resulting permutation.

**Compile-time check**: every operation in the program must be statically provable as a permutation of the input array. Allowed operations:

- All reorder ops: `!a` (and other coord sort keys), `!{…}`, `@`, `~`, `#n`, `#/n`, `$n`, `$/n`, intergroup variants. Rotation `^…` is allowed (it permutes; per the v5 fix in §1.7 it resets segmentation but is still a permutation).
- Resequencing `[reseq]`, `(reseq)`, `[(reseq)]` only when the resequence body is provably a permutation of `[0..N-1]` (no length change, no repeats, no random `*`/`+` that could repeat).
- Piecewise `[op0;n;op1;…]` where each `op_i` is permutation-valid.
- Chain operators `\`, `\\`.
- Wrappers `[inner]`, `(inner)` where `inner` is permutation-valid.
- **Vector-space switching** `vectorspace<…>` (Extend in v5): allowed, since different vector spaces may share coord-letter names that need disambiguation for sort-key resolution.

**Forbidden** (compile error):

- Any coord-level block `{a=…}` or `{a_=…}` (changes vector values).
- Concatenation `_` at top level (changes length).
- 1-ary value functions (`D`, `H`, `T:n:`, etc., applied as value transforms).
- Length-changing resequencing.

**RNG**: `~` is allowed — it is a permutation by definition. The returned index array is seed-dependent.

**Wrap requirement**: per §4.3, the vector-space wrap is required only if any operation reads coord values (e.g. `!a`); pure-structure programs (e.g. just `~` or `@`) need no wrap. The semantic pass enforces this conditionally.

This three-API approach lets the same DSL infrastructure support generative, transformative, and pure-permutation use cases without syntactic overload.

---

# Part B: Implementation & Testing

---

## 6. Vector array representation and transformation caching

### 6.1 Vector array value objects (Extend)

At any point during DSL execution, the machine is manipulating a **vector array**—an array of vectors, each living in a vector space with a current active coordinate system.

Key property: **Vectors are coordinate-system-invariant**. A vector has the same "identity" regardless of how it's represented. However, transformations between coordinate systems are not exact (due to floating-point precision), so:

- **Determinism**: transformations happen only when necessary (entering a new coordinate system).
- **Caching**: values computed in one coordinate system are cached if they're accessed again at a shallower nesting level. This ensures that `?a` (the `a` coordinate of the input to a transform) computes the same value as `?` followed by accessing `a` later, without redundant re-transformation.

Example: if a transform redefines a coordinate in the OKLCH system and later reads from the RGB system, the output is transformed OKLCH → RGB. If the transform later accesses OKLCH again, the cached OKLCH representation is used (not re-computed from RGB).

### 6.2 Coordinate system membership and base selection

Each vector space has:

- A **base coordinate system** where vector operations (`+`, scalar multiply) and vector-native functions (`N`, `M`) are natively defined.
- One or more **view coordinate systems** (for user-level assignment and reading).

The emitter tracks which coordinate system is currently active and inserts conversions only at boundaries. This minimizes recomputation.

---

## 7. Implementation contract

### 7.1 Compilation pipeline (Extend)

1. **Tokenize + parse** with Lark's Earley algorithm (the grammar should be unambiguous; see §7.6 — any genuine ambiguity is a spec bug to fix, not a parser feature).
2. **Semantic pass** resolves context-sensitive choices (e.g. value vs operation context for literals), validates registry membership, computes DAG orders, propagates length divisibility, and lowers to an IR.
3. **Emit** numba-compatible Python source. For 0-ary API, output is `(length: int, seed: int) → vector_array`. For 1-ary API, `(input_array: vector_array, seed: int) → vector_array`. For permutation-only API, `(input_array: vector_array, seed: int) → int_array`.
4. **Compile** by calling numba at import time of the generated module (or lazily on first invocation).

### 7.2 RNG design (Fix in v5)

- **Primitive**: SplitMix64 as the counter-based generator. Deterministic given `(seed, stream_id, index)`.
- **Stream identity**: a function instance's `:id:` option pins the stream ID. If omitted, a stable syntactic hash of the call site is used so cosmetic DSL edits don't change the stream.
- **Per-call independence across N** (Fix v5): there is no cross-N coherence requirement. Two calls of the same compiled function with different array lengths produce independent random patterns; there is no attempt to make the i-th draw at N=10 match anything specific at N=100. Rationale (per user): proportional locking would not be observable as "the same shape" because changing N adds elements at intermediate positions whose neighbors will be different draws regardless of whether some specific indices are aligned, so a proportional-position rule is not realizable as a useful guarantee.
- Random primitives `R`, `U`, `Z`, `B`, and the reorder `~` all draw from the same RNG mechanism.

### 7.3 Dtype parameters (Extend)

The compiled function (0-ary, 1-ary, and permutation-only) has two dtype parameters determined at code-generation time:

- `count_dtype` — the integer type for counters, lengths, indices. Default `int64`.
- `value_dtype` — the floating type for vector coordinates. Default `float64`.

Choosing `float32`/`int32` changes code generation; it is not a runtime argument.

### 7.4 `K` function (Fix)

`K` is a 1-ary function that returns the constant 1.0 in all coordinates, ignoring its input. It is **not** a marker for "constant values"; it is simply a function with no input dependence. Usage: `K` outputs an array of 1's; `3K` outputs an array of 3's (scaling).

### 7.5 Length propagation (Tighten in v5)

Length propagation differs by API:

- **0-ary (target-driven, backward LCM)**: Every node carries a length modulus = LCM of divisibility constraints from blocking, stride, fixed-length concat, and resequencing length factors. The root node's modulus is the DSL's `length_base`, exported as metadata on the compiled function. Callers pass a target length `N` that must be a multiple of `length_base`.
- **1-ary (forward-facing)**: The input array's length `N` is the start. Each operation propagates length forward (length-changing ops compute their output length from the input plus their own parameters). Divisibility constraints come only from operations that read from a divided input (e.g. `#/3` requires `N` divisible by 3); the compiled function exposes these input-side constraints as runtime metadata. There is no backward LCM propagation because the output length is whatever the operations produce, not a target the user picks.
- **Permutation-only**: Same as 1-ary for input-side divisibility checks, but the output length always equals the input length (permutations preserve length by definition; length-changing resequencings are forbidden, see §5.5).

### 7.6 Grammar should be unambiguous (Tighten in v5)

The DSL grammar is intended to be unambiguous after whitespace stripping. Earley/LALR parsing acceptance is necessary but not sufficient — the semantic pass should never face genuine ambiguity that requires arbitrary tie-breaking. Where the v3/v4 addendum text mentioned "ambiguity present by design," that wording is retracted. If any concrete program admits two valid parse trees with different meaning, that is a spec bug to fix before v0.1 ships. (See v6 questionnaire for a list of concrete ambiguity candidates that must be resolved.)

---

## 8. The Simple domain—mock testing infrastructure

### 8.1 Simple vector space (Extend)

For testing deterministic (non-RNG) behavior, we define a **simple** vector space with:

- **Base coordinate system**: `abc` (three single-digit coordinates `a`, `b`, `c`, each in `[0, 9]`).
- **Representation**: vectors are 3-tuples of floats, displayed as 3-digit integers `abc` ∈ `[000, 999]`.
- **Alternative coordinate system** `pqr`:
  - `p = (10 - b - c) mod 10`
  - `q = (10 - c - a) mod 10`
  - `r = (10 - a - b) mod 10`
  - Inverse is analogous by definition symmetry.
- **Antisimple vector space**: derived from simple by the transformation `abc → (999 - abc)` and unpacking into `a'b'c'`. All operations apply analogously to the antisimple space.

### 8.2 Simple domain functions (Extend)

All arithmetic is mod-10 (wrapping behavior). The following functions are overridden for the simple domain:

| Function | Semantics                                                 |
| -------- | --------------------------------------------------------- |
| `A`      | `mirror(x) = x if x ≤ 5 else 10-x`                        |
| `C`      | `len(array) mod 10` (count, per-coordinate)               |
| `D`      | `double(x) = (2*x) mod 10`                                |
| `E`      | `(2**x) mod 10` (exponentiation)                          |
| `H`      | `half(x) = x // 2` (integer division)                     |
| `I`      | Integer linspace: `[0, 1, 2, ..., (N-1) mod 10]`          |
| `K`      | Constant 1 function                                       |
| `L`      | Bit length of `x` (as integer)                            |
| `M`      | Sum of vector coords `(a+b+c) mod 10` (vector-level only) |
| `P`      | Per-coordinate sum across array length, `mod 10`          |
| `T:y`    | Translation: `(x+y) mod 10`                               |
| `Y`      | Negate: `(10-x) mod 10`                                   |

All binary value-based operators (`+`, `-`, `*`, `&`, `|`) apply coordinatewise and wrap mod-10.

### 8.3 Simple domain mock RNG (Extend)

For testing without random variance, the simple domain can use **DeterministicSequenceRng**: the user supplies a list of float values, and each call to a generator function (R, U, Z, B) draws the next value from the list. This allows exact tracing of stochastic operations.

### 8.4 Simple domain testing approach (Extend)

- **Phase 1: Parser bring-up** — verify grammar accepts all test DSL strings.
- **Phase 2: Reorder sublanguage** — implement `!a`, `@`, `~`, `#n`, `$n`, `^`, `[inner]`, `(inner)`, piecewise `[...;n;...]` with simple domain.
- **Phase 3: Generation sublanguage** — coordinate-level and vector-level arithmetic, deterministic functions, `I` linspace.
- **Phase 4: Transforms** — `?`, `??` syntax, coordinate redefinition `a_=?a+1`.
- **Phase 5: Prelude** — custom function and operator definitions.
- **Phase 6: Colorspace switching** — add a second mock space (e.g. `antisimple`) and test conversions.
- **Phase 7: RNG** — real SplitMix64; seed reproducibility tests.
- **Phase 8: Default domain** — real sRGB, HSV, HSL derivations.
- **Phase 9: OK domain** — OKLAB, OKLCH.

At each phase, hand-traced examples confirm correctness.

---

## 9. Deferred items

The following require further design decisions:

- Saturation constraints: Depending on vector space semantics, certain combinations of coordinates may be invalid (e.g. impossible RGB values). Error handling TBD.
- Custom function / operator base dependence: Users can define functions in prelude; the registry should support marking them as base-dependent or componentwise. Design for registry extension TBD.
- Piecewise shortcuts: tentative syntax from handwritten doc (e.g. `[!b;/3]` meaning "sort each third by b") deferred to v0.2.
- Tentative per-segment generation: `h_=h#/3({I;1/2;DI})` style segmentation-aware generation. Under review; may be kept implicit via piecewise instead.
