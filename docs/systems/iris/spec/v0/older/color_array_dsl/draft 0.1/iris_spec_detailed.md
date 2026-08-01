---
title: Iris Language Specification (Detailed)
version: 0.1
status: draft
---

# Iris Language Specification — Detailed Edition

## Overview

Iris is a small, declarative DSL for generating, transforming, and reordering arrays of vectors. Its primary intended domain is color (arrays of colors in named colorspaces), but the language is colorspace-agnostic at the syntactic and semantic core: any **vector space** registered with the runtime — together with one or more **coord systems**, a base, and a function registry — is usable.

A program written in Iris compiles to one of three Python function shapes:

- **Generator** — `compile_generator(dsl_string)` produces `(length: int, rng_key: int) → vector_array`. Use this when you want to synthesize an array from scratch.
- **Transformer** — `compile_transformer(dsl_string)` produces `(input_array: vector_array, rng_key: int) → vector_array`. Use this when you have an input array and want to rearrange or modify it.
- **Permuter** — `compile_permuter(dsl_string)` produces `(input_array: vector_array, rng_key: int) → int_array`. Use this when you specifically want a permutation of the input expressed as an index array; the compiler statically guarantees the program is permutation-pure.

The rest of this document is the language specification proper. Sections §1–§9 are normative: §1–§2 cover lexical structure, §3–§5 cover program structure / vector spaces / functions, §6–§7 cover the two main sublanguages (reordering and generation/transformation), §8 covers the unified value/operation syntax, and §9 covers compilation. §10 specifies the RNG. §11 lists the disambiguation rules that resolve grammar choices. Appendices contain an informal grammar sketch, the v0.1 standard registries, and worked examples.

This is the **detailed edition**. Each non-obvious rule is followed by a brief explanation of _why_ it is the rule (so future readers can judge edge cases) and frequently a worked example. A sister document, the concise edition, presents the same language with the elaborations stripped out.

---

## 1. Notation conventions

Code in `monospace` is **usually** literal Iris source, but the same monospace formatting in this document is also used for:

- English metavariable names standing in for arbitrary subexpressions: e.g. `inner`, `expr`, `length`, `idx`.
- Python-flavored pseudocode and slice notation: e.g. `arr[idx]`, `len(arr)`, `numpy.linspace(0, 1, N)`.
- Mathematical notation: e.g. `[0, 9]`, `(0, 1)`, `mod 10`.

You can tell which is which from context: anything that could not parse as Iris source (English words, Python operators, mathematical relations) is descriptive prose dressed up in monospace for legibility.

Italic _words_ in prose are metavariables. Section references use §X.Y. Worked traces are introduced with **Trace:**, examples with **Example:**, and rationale paragraphs with **Why:**.

---

## 2. Lexical structure

### 2.1 Whitespace

All whitespace (spaces, tabs, newlines) is stripped before parsing. Whitespace is purely cosmetic; the parser sees no whitespace at all.

**Why:** This rule means a single canonical form exists per program. Two surface forms differing only in whitespace must produce identical parses. As a consequence, whitespace cannot be used to disambiguate (§11.3).

### 2.2 Identifiers

Iris uses an intentionally minimal identifier alphabet — every identifier is exactly one letter:

- A **lowercase letter** (`a`–`z`) names a coordinate (within a coord system) or a sort key.
- A **capital letter** (`A`–`Z`) names a built-in function. Each capital is fixed-arity (0-ary or 1-ary) per the registry.
- A **dot-prefixed lowercase letter** (`.x`, `.y`, …) names a helper variable, scoped to its enclosing coord block or prelude definition.
- A **dot-prefixed capital letter** (`.X`, `.Y`, …) names a user-defined prelude function.

Identifiers are exactly one letter. Multi-letter names (`.FOO`), digit suffixes (`.F1`), and mixed-case (`.Fa`) are not legal. User-defined `.X` and built-in `X` coexist — the dot prefix distinguishes them.

**Why:** The single-letter alphabet keeps the surface syntax dense, which matters because Iris programs strip whitespace and rely on juxtaposition for function application. Letting an identifier span multiple characters would force a delimiter between adjacent functions and undermine that. The 26-letter cap is a real constraint, but in practice the language operates on a small fixed registry per domain.

### 2.3 Number literals

Numbers come in three forms:

- **Integer**: `0`, `45`, `100`.
- **Decimal**: `.5` or `0.5` are both legal — the leading `0` is allowed but not required. Trailing `.` is illegal (`5.` is not a valid literal).
- **Fraction**: `m/n` where `m` and `n` are integer-literal digit sequences. The `/` between two adjacent digit sequences binds at literal-parse precedence — tighter than any binary operator. Outside a literal context, `/` is the binary division operator (§11.2).

The `'` prefix (§2.4) is part of the literal: `'5` is the literal −5, `'1/2` is the literal −0.5.

**Convention:** In any context where only values with absolute value in `(0, 1)` are admissible (piecewise markers, ratio rotations), dropping the leading `0` from a decimal is encouraged for visual neatness — `.5` reads more cleanly than `0.5` when only fractional values can occur. This is style, not enforcement.

### 2.4 Negation prefix `'`

`'` is the **only** unary-negation syntax in Iris. It applies to:

- A number literal: `'5`, `'1/2`. Negates the literal.
- A coord/sort-key letter: `'a` is the same key, ordered descending.
- A function: `'F` is `F` with its output negated.

There is no unary `-` operator. `-` is strictly binary.

**Why:** Having a single, syntactically-tight negation token avoids the expression-vs-prefix ambiguity that arises from overloading `-`. `'` binds so tightly that you should think of it as part of the token to its right, not as an operator.

---

## 3. Program structure

A complete Iris program has the shape:

```
[ .<prelude_decls> ] vectorspace<expr>
```

The prelude (§3.2) is optional. The vector-space wrap (§3.1) is required when any operation reads a coord value — which is true of all programs that name coord letters; for permutation-only programs whose operations never read coord values (e.g. just `~`, `@`, or `^3`), the wrap is optional. There is at most one prelude block at the start of a program.

### 3.1 Vector-space wrap

A wrap names a vector space and supplies its body as an expression evaluated in that space:

- `<expr>` — the default RGB colorspace (§B.1).
- `ok<expr>` — the OK colorspace, OKLAB (§B.2).
- `simple<expr>` — the Simple test space (§B.3).
- `name<expr>` — any registered space.

Wraps **may nest**: `simple<… ok<…> …>` is well-formed. Conversion between spaces happens at boundary crossings; the emitter never inserts redundant round-trips, and it tracks the active coord system to avoid recomputing values that have not been invalidated.

**Why:** The wrap requirement is what makes a tuple of scalar values meaningful — without it, `(0.3, 0.5, 0.2)` could mean RGB, HSV, OKLAB, or anything else. A registered vector space pins the meaning, and conversion at boundaries propagates that meaning across coord-system changes.

### 3.2 Prelude

A prelude block holds a comma-separated list of definitions inside one `.<…>` block. **Preludes do not nest** — there is at most one prelude per program, at the very start. Each definition is one of:

- `.F = expr` — 0-ary function. (If `expr` resolves to an operation rather than a value, `.F` is an operation; see §5.2.)
- `.F.x = expr` — 1-ary function with input bound to `.x`.
- `.l .op .r = expr` — custom binary operator. `.op` is a `.`-prefixed token matching some existing built-in operator symbol (`.+`, `.-`, `.*`, …); the new operator inherits that symbol's precedence and associativity. The user writes `.+` in source — there is no `+` override at the symbol level itself.

Bodies may reference earlier prelude definitions; resolution is by DAG. In 1-ary or permutation-only mode, prelude bodies may also reference `?` (the function input), making preludes a place to compute shared helpers across multiple uses of the input.

**Why prefix is `.<…>`:** Both prelude identifiers (`.F`, `.x`, `.+`) and the prelude block delimiter use the dot prefix, which makes the prelude visually distinct from the main body. Earlier drafts used `?<…>` (taken from the handwritten notes) and `=<…>` (used during v5); the current `.<…>` form is the final convention.

---

## 4. Vector spaces and coordinates

A **vector space** has a fixed-arity coordinate tuple (typically 3) and one or more **coord systems**, each a named representation. One coord system per space is the **base**: linear operations (`+`, scalar multiply) and vector-native functions (`N`, `M`) are defined natively in the base.

Each coord system **registers a fixed-arity tuple** of single-letter coord names — typically three (RGB, HSV, OKLAB, abc, …), but the arity is whatever the vector space declares; a 4-component or 2-component space is just as legal. Coord letters from different tuples cannot mix in one coord-assignment block.

A coord letter not assigned in a block takes the colorspace-declared default (typically `0`; some letters, like `h`, have no default and must be assigned).

`c` (chroma) in the default colorspace illustrates a special case: it is readable at vector level (e.g. as a sort key `!c`) because the runtime computes it on the fly, but it is not assignable in any coord system that does not register `c` in its coord-name tuple.

### 4.1 Vector values are floats; indices and lengths are ints

Two distinct numeric kinds coexist in Iris, and they don't get coerced into each other:

- **Vector coordinate values** are IEEE floating-point (default `float64`; the `value_dtype` parameter, §9.5). Anything appearing as the value of a coord — RGB channels, OKLAB axes, the `[0, 9]` Simple coords as they appear inside vector arrays, the result of every coord-level expression — is float.

- **Indices, lengths, and other bookkeeping** are integers (default `int64`; the `count_dtype` parameter, §9.5). This includes array lengths, segment boundaries, resequence index arrays, slice endpoints, RNG counter positions, and the `int_array` returned by `compile_permuter`. Integers stay integer end-to-end; they are _not_ routed through float at any point.

Integer-valued data crossing **into** the vector domain — e.g. uint8 sRGB on input, or the `[0, 9]` integer values of the Simple test space (§B.3) when they appear as coord values — is converted to float at the vector-space ingest boundary. The conversion happens once at the boundary, never silently in the middle of a computation.

**Why two numeric kinds rather than one:** Vector coords need float for smooth interpolation, scaling, and conversion arithmetic; indices need integer because they are positions in arrays and any drift from integer would corrupt the data layout. Keeping them syntactically and semantically distinct (the `value_dtype` and `count_dtype` parameters) is what lets the emitter generate clean numba kernels without per-call type inference.

---

## 5. Functions

### 5.1 Surface

A function is one capital letter, optionally with negation `'F`, optionally with options:

```
F                       # bare
'F                      # output negated
F:o0,o1,o2:             # options
F:o0,,o2:               # blank slot uses default
F:id:                   # RNG stream identity
```

Options are a flat comma-separated list of literal numbers (or strings, for `:id:`); no expressions allowed here. Blank slots use the registry-declared default. Application is by juxtaposition: `FX` means "F applied to X" — there are no parentheses around function arguments.

### 5.2 Arity, promotion, and number literals

Each capital letter has fixed arity (0-ary or 1-ary) per the registry.

Number literals act as both:

- 0-ary in **value contexts** — they denote the constant array of that value.
- 1-ary in **operation contexts** — they denote scaling.

The value-vs-operation distinction is determined by the surrounding grammar (§7 introduction); it does not depend on whether `?` is in scope, and it is the same rule whether the value context is the from-scratch generation case (`{a=…}`) or a transform body that reads `?`.

**Promotion rule (operation context only).** A 0-ary function that appears in a 1-ary slot inside an operation expression is implicitly promoted to "ignore input, return the 0-ary value." For example, in `SZ` parsed as an operation, `Z` (a 0-ary random source) is promoted to "discard input, return `Z`," and then `S` is applied to that. In a value context (`a = HJ`), no promotion occurs; both `H` and `J` must be used in compatible arity.

**Why:** Promotion keeps operation expressions composable — without it, you would need an explicit "constant operation" function. Since 0-ary and 1-ary functions occupy different slots semantically, the surrounding context unambiguously determines what was meant.

### 5.3 Componentwise vs vector-native

The registry classifies each function as one of:

- **Componentwise** — applies per-coord. Works at any coord system; broadcasts at vector level.
- **Vector-native** — requires the full vector (e.g. `N` is a vector norm-normalize, `M` is a magnitude). Vector-level only; cannot appear inside a coord-level expression.

Most user-facing functions are componentwise. Vector-native functions are an explicit exception that the registry calls out.

---

## 6. Reordering

A **reorder operation** rearranges the elements of an array (and may, for resequencings, change the array's length). Reorder evaluation tracks state continuously: `(subarray_extent, segmentation)`. The segmentation is what determines whether a "bare" op acts whole-subarray or per-segment.

### 6.1 Sort keys

`!k` sorts ascending by key `k`. `'` flips to descending: `!'k` sorts descending. `!` distributes onto each following lowercase-letter-or-`'`-prefixed-lowercase-letter, then stops: `!ab'c` ≡ `!a!b!'c`.

A key is one of:

- A lowercase coord letter or `'`-coord letter: `!a`, `!'b`.
- A helper var or `'`-helper: `!.x`, `!'.y`.
- `!{expr}` — a coord-level expression as the sort key. The `{expr}` brace must be lexically prefixed by `!` (this is what flags it as a sort-key expression rather than a value-grouping brace).
- `!1` / `!'1` — sort by the **present (current)** values of the subarray, ascending / descending. **This is the only sort form allowed at coord level** (see §7.7).

All key-based sorts are stable: ties preserve pre-existing order.

**Why:** `!1` exists because at coord level the expression _is_ the array being sorted, so "sort by `a`" is meaningless — there is no per-element vector with multiple coords to choose from. `!1` says "sort by the present values"; `!'1` is the descending variant.

### 6.2 Bare per-segment ops

Three operations are **bare** (no `!` prefix) and apply per-segment by default:

- `(empty)` — identity (preserve current order).
- `@` — reverse current order.
- `~` — random permutation (uses the RNG; see §10.1).

Stable sorts and `~` both respect segment boundaries when applied per-segment.

**Trace:** `simple<~>` on `[1, 2, 3]` with one segment shuffles all three elements. `simple<#3~>` on `[1, 2, 3, 4, 5, 6]` first defines three segments via `#3` (`{1,2}, {3,4}, {5,6}`), then `~` shuffles within each independently — say, `{2,1}, {4,3}, {6,5}` → `[2, 1, 4, 3, 6, 5]`.

### 6.3 Wrappers

Three bracket forms wrap an inner reorder/operation expression, each with different semantics for the segmentation it operates on:

- `[inner]` — resets segmentation to one whole subarray, runs `inner`, leaves a single whole segment.
- `(inner)` — runs `inner` per segment; result is the concatenation of per-segment outputs, with segmentation being the concatenation of per-segment post-segmentations.
- `[(inner)]` — treats segments themselves as objects; runs `inner` on the segment list (e.g. `[(@)]` reverses the order of segments).

**Why three forms:** They cover the three places where segmentation can matter: ignore it (`[…]`), respect it (`(…)`), or operate on it as an object (`[(…)]`).

### 6.4 Blocking and stride

These ops redefine segmentation, ignoring prior structure:

- `#n` — consecutive blocks of size `n` (input length must be divisible by `n`).
- `#/n` — `n` consecutive blocks of equal size (input length must be divisible by `n`).
- `$n` — strided blocks: `order[0::n]`, `order[1::n]`, …, `order[n-1::n]`.
- `$/n` — `n` strided blocks of equal size. So `$/2` on length 6 has stride 3; blocks `{0,3}, {1,4}, {2,5}`.

**Intergroup variants** combine blocking with a per-block-list operation: `#~n` ≡ `#n[(~)]` (block then shuffle blocks); `#@n` ≡ `#n[(@)]` (block then reverse blocks); same for `$`.

**Trace:** `simple<#3@>` on `[a, b, c, d, e, f]`: `#3` segments into `{a,b,c}, {d,e,f}`, then bare `@` reverses each segment (per-segment) → `[c, b, a, f, e, d]`. Compare `simple<#@3>`: `#@3` is `#3[(@)]`, which segments into `{a,b,c}, {d,e,f}` then reverses the _segment list_ → `[d, e, f, a, b, c]`.

### 6.5 Rotation

`^n` rotates left by integer `n`. `^m/n` and `^.f` rotate by ratio (must resolve to an integer index — see §6.6 for the same exact-integer rule on fractional indices). `^'` after the `^` reverses direction: `^'3` rotates right by 3.

Rotation **resets segmentation** to one whole segment. (Per-segment rotation is achieved with `(^…)`.)

**Why segmentation reset:** Earlier drafts had rotation preserve segments-rotated-in-place, but this turned out to be both rare in practice and confusing as a default. Resetting matches the behavior of other length-aware ops (blocking, stride) that fully redefine segmentation rather than refining it.

### 6.6 Piecewise

`[op0;n1;op1;n2;…;n_k;op_k]` (operation form) — or `{v0;n1;v1;…;n_k;v_k}` in value context — has `k+1` slots separated by `k` numeric **markers**. Each `n_i` is a **cumulative prefix endpoint**: `op_i` operates on the slice ending at index `n_i`, beginning at the previous endpoint (or `0` for the first slot). The trailing slot's endpoint is implicit (= length).

Markers must be strictly increasing along the chain. After this op, segmentation is exactly the slices defined by the markers.

A marker may be:

- An integer (absolute index).
- A ratio `m/n` ∈ (0, 1) or decimal `.f` ∈ (0, 1). The ratio resolves to the integer index `ratio × length`, which must come out to an integer exactly; otherwise it is an error.
- A `'`-prefixed integer (complement: `length − n`).

A slot may be empty (`[t0;5;]` or `[;5;t1]`) — the empty slot is identity.

**Example:** `[!a;3;@]` on length-6 input applies `!a` to the first 3 elements and reverses the last 3.

**Example (value form):** `{1;1/3;2;2/3;3}` ≡ `{1;1/3}_{2;1/3}_{3;1/3}` (three thirds: constant 1, constant 2, constant 3).

A piecewise group and explicit `_` concatenation may not be mixed at the same level — pick one form.

**Why cumulative endpoints (not segment lengths):** The cumulative form composes more naturally with `'`-prefixed complement markers ("end at `length − 5`"), and matches the "slice ending at index" reading. It also avoids the per-segment-length form's awkward "what is the last slot's length?" question.

### 6.7 Resequencing

A **resequence** body produces a new array out of an existing one by selecting items by index. Wrapped in one of three delimiters:

- `[reseq]` — resequences elements of the whole subarray.
- `(reseq)` — resequences each segment independently.
- `[(reseq)]` — resequences the segment list (segments treated as objects).

Body terms (comma-separated):

- **Integer index**: `0`, `3`, `'1` (last). Negative-style indexing via `'`-prefix.
- **Fractional index**: `1/2`, `.5` — the index is `ratio × length`, which must come out to an integer exactly. (No rounding or truncation: a non-integer is an error.)
- **Slice**: `start:stop` (Python semantics, stop exclusive). Either endpoint optional. Endpoints may be integer, fractional (with the same exact-integer requirement), or `'`-prefixed.
- `*` — random index, with replacement. Each `*` is an independent uniform draw.
- `+` — random index, drawn without replacement from the **complementary pool**: the set `[0, length)` minus the indices that are _explicitly_ picked by integer, fractional, or slice terms elsewhere in the body. The random `*` terms do **not** constrain the pool (they are themselves random and may collide with `+` draws or each other). If there are `k` `+` terms, the collection of all `+` results together is a uniform random sample without replacement of size `k` from the complementary pool.

  Worked examples:
  - `[0, +, +]` on length-4 input: explicit picks `{0}`; the two `+` terms are drawn without replacement from `{1, 2, 3}` (e.g. `{2, 1}` or `{3, 1}`).
  - `[+, +, +]` on length-3 input: no explicit picks; the three `+` terms together are a uniform random permutation of `{0, 1, 2}`.
  - `[:2, +, +]` on length-5 input: explicit picks `{0, 1}` (from the slice); the two `+` terms are drawn without replacement from `{2, 3, 4}`.
  - `[*, +, +]` on length-3 input: no explicit picks (the `*` term doesn't constrain); the two `+` terms are drawn without replacement from `{0, 1, 2}`. The `*` term is an independent draw, possibly colliding with one of the `+` draws.

Repetition is permitted (`1,1,1`). Items not referenced are **dropped**. The output length need not match the input length.

In strict reordering contexts (e.g. the permutation-only API, §9.3), only resequences provably equivalent to a permutation of `[0..N−1]` are accepted.

**Why "drop unreferenced":** A resequence is an explicit selection list, so anything not selected is, by intention, omitted. This avoids requiring users to write `:` (the full slice) and lets them shrink an array with no extra ceremony.

### 6.8 Segmentation state model

The full table of how each construct affects segmentation:

| Construct                | Segmentation after                                                        |
| ------------------------ | ------------------------------------------------------------------------- |
| Initial state            | one whole segment                                                         |
| `!k`                     | refines: each segment is subdivided into `k`-tie sub-segments             |
| `@`, `~`, `!…` bare      | per-segment; structure preserved (`@`, `~`) or refined (`!…`)             |
| `[inner]`                | one whole segment                                                         |
| `(inner)`                | concatenation of per-segment post-segmentations                           |
| `[(inner)]`              | the segment list as resequenced                                           |
| `#n`, `#/n`, `$n`, `$/n` | redefined to those blocks/strides                                         |
| `#~n`, `#@n`, …          | redefined to blocks/strides, then per-segment-list reorder applied        |
| `^…` rotation            | resets to one whole segment                                               |
| Piecewise                | the slices defined by the markers                                         |
| `[reseq]`                | one whole segment                                                         |
| `(reseq)`                | concatenation of per-segment outputs (each segment one whole sub-segment) |
| `[(reseq)]`              | resequenced segment list                                                  |
| `\`, `\\`                | resets to one whole segment                                               |

The segmentation is a property of the _current state_, not of the next operation. It does not depend on how the next operation will be applied.

### 6.9 Chain operators

- `\` joins **units** into **terms** (higher precedence; sequential apply).
- `\\` joins **unit expressions** into **expressions** (lower precedence; sequential apply across full unit expressions).

Both reset segmentation. See §8.4 for the full precedence ladder relative to binary value-based operators.

---

## 7. Generation and transformation

Iris distinguishes between **value context** (an expression that produces an array) and **operation context** (an expression that produces an operation applied to an implicit input). The same syntactic construct can mean different things in different contexts; the surface grammar uses paired delimiters to signal which:

- Value-context grouping uses `{…}`.
- Operation-context grouping uses `[…]`.
- `(…)` is reserved for per-segment application and resequencing.

### 7.1 Initial-value coord blocks

A **coord-assignment block** `{a=expr_a, b=expr_b, …}` declares the coords of an output array. Each `expr_i` is a coord-level value expression evaluating to a 1-D coord array. Rules:

- Letters must come from a single registered coord-name tuple in the active coord system (you cannot mix `rgb` and `hsv` letters in one block).
- The author **writes assignments in an order that already satisfies the dependency DAG** of output coords plus helper vars `.x`, `.y`, …. Implementations evaluate strictly left-to-right; if a left-to-right reading would reference a name not yet defined, that is a compile error. The user controls evaluation order explicitly, so there is no surprising reordering.
- No coord letter or helper var may be redefined within a scope.
- Self-reference (`{a = … a …}`, referencing `a` inside its own RHS) is a compile error.
- Unassigned coords take their declared default (e.g. `0` for most coords; `h` has no default and must be assigned).

**Example:** `{a=1, b=2, c=3}` produces vectors `(1, 2, 3)`. `{.x=R, h=.x, s=R, v=1}` defines `.x` as an iid uniform helper, then references it for `h`. (Helpers are scoped to the enclosing block.)

### 7.2 Concatenation `_`

Two equivalent surface forms exist for piecewise concatenation with explicit segment lengths. These forms are used wherever the segment lengths cannot be inherited from an input array — most often inside a coord-assignment block at top level of 0-ary mode, but also inside any helper-var or sub-expression that has to be sized from scratch:

- **Explicit `_` chain**: `{v0;len0}_{v1;len1}_…` — each piece is `{v;len}`; pieces are joined by `_`.
- **Piecewise shortcut**: `{v0;n1;v1;n2;…;n_k;v_k}` — same cumulative-prefix-endpoint convention as §6.6. Trailing slot is the remainder.

Forms cannot be mixed at the same level.

Length-marker rules:

- Positive integer: absolute count/index.
- `'`-prefixed positive integer: complement count.
- Ratio in `(0, 1)`: fractional length; must resolve to an integer.

**Fixed-length regime.** If any segment's marker is an integer, all must be integer or `'`-integer, and they must sum to the target length exactly.

**Ratio regime.** All markers are ratios; the emitter picks the smallest target length compatible with all ratios (LCM of denominators), propagated upward.

In transform value context and operation context, `_` is plain concatenation; lengths are inherited from the inputs and need not be specified.

`_` is permitted at the top level of 1-ary mode without an enclosing `[…]` or `{…}` wrapper.

`_` is strictly a binary infix; `_` does not appear in piecewise tail position or as a literal.

### 7.3 Brace taxonomy

There are four lexically distinct uses of `{…}` plus a fifth grouping use that does not count as a transform:

| Variety                     | Pattern                           | Counts as transform level (§7.5)? |
| --------------------------- | --------------------------------- | --------------------------------- |
| 1. Vector-level transform   | `input{…?…}`                      | yes                               |
| 2. Coord-assignment block   | `{a=…, b=…, …}`                   | no                                |
| 3. Coord-redefinition block | `{a_=…, b_=…, …}` postfix         | yes                               |
| 4. Coord-level transform    | `input{…?…}` inside coord context | yes                               |
| 5. Value grouping           | `{expr}` for grouping             | no                                |

Note that the same syntactic shape `{…?…}` can be either variety 1 (vector-level) or variety 4 (coord-level) depending on the surrounding context. The semantic pass decides based on whether the enclosing context demands a vector or a coord array.

### 7.4 Coord-redefinition transforms

Inside `{a_=expr_a, b_=expr_b, …}`:

- The bare letters `a`, `b`, `c`, … denote **input snapshots** at block entry — equivalent to `?a`, `?b`, … in this context. Bare form is preferred.
- The `_`-suffixed letter `a_` denotes the freshly redefined `a` (per the DAG of intra-block dependencies).
- Bare letters never refer to redefined `_`-suffixed values; they always refer to the input snapshot. This is what makes the bare-letter form unambiguous.
- A redefinition may reference earlier redefinitions in the same block by their `_`-suffixed name: `b_ = a_ + 1` reads the redefined `a`.
- The final value of a coord is the longest-`_`-suffixed redefinition.
- A transform body must contain at least one bare-letter reference, one `?`-bearing reference, or one coord redefinition; an empty / no-op body is a compile error (otherwise the grammar would accept programs that the user almost certainly did not mean).

The same DAG / no-self-reference / left-to-right-must-respect-DAG rules from §7.1 apply.

**Trace:** `simple<{a_=a+1, b_=a+2, c_=a+3}>` on `[100, 200, 300]`. For element `100`: bare `a = 1`, so `a_ = 2`, `b_ = 3`, `c_ = 4` → vector `(2, 3, 4)` = display `234`. Element `200` → `(3, 4, 5)` = `345`. Element `300` → `(4, 5, 6)` = `456`. Final `[234, 345, 456]`. (If bare `a` had picked up `a_`, we would have gotten `[245, 356, 467]` instead.)

### 7.5 Transform input accessors `?`, `??`, …

`?` and its repetitions count **enclosing transform braces only**, walking outward from the use site, skipping value-grouping braces and coord-assignment blocks.

- `?` — input to the immediate enclosing transform.
- `??`, `???`, … — input one, two, … levels further out.
- The **shape of `?`** depends on the enclosing transform: vector array (variety 1 or 3 in the §7.3 table) or coord array (variety 4).
- **Coord extraction**: `?a`, `??a`, … extract the `a` coordinate of the corresponding `?` — only valid when that `?` is a vector array.
- **Bare letters at coord level** are the preferred form for input-coord access: `a` ≡ `?a` inside any coord-level block, with the snapshot semantics of §7.4. `?a` (verbose) is permitted.
- **Length-changing operations** between `?` levels require the user to re-align lengths before combining; the emitter enforces compatibility.
- **Depth-exceeding references** are a compile error.
- `{?}` is a valid identity transform.

**Top-level `?`**:

- 0-ary mode: `?` at the top level is a compile error (no input).
- 1-ary and permutation-only mode: `?` at the top level refers to the function input.

**Trace** — `simple<{a=1,b=0,c=0}{?{a_=a+1}{a_=??a+2}}>`:

- `{a=1,b=0,c=0}` is variety 2 (coord-assignment block) — not a transform, not counted.
- `{?{a_=a+1}{a_=??a+2}}` is variety 1 (vector-level transform). Its body is the value expression `?{a_=a+1}{a_=??a+2}` — take `?` (the base array), apply coord-redef `{a_=a+1}`, then apply coord-redef `{a_=??a+2}`.
- Inside the second coord-redef `{a_=??a+2}`: `??` skips past the inner coord-redef (level 1) to the vector-level transform (level 2), whose input is the base array. So `??a` is the base array's `a`, which is `1`.
- Result: `a_ = 1 + 2 = 3` per element → `[300, 300, …, 300]`.

**Why "skip varieties 2 and 5":** Coord-assignment blocks and value-grouping braces don't have a "transform input" semantically — they don't take anything in. Counting them would force the user to track two different kinds of brace nesting, defeating the simplicity of the `?`/`??` notation.

### 7.6 Postfix transforms

A vector-level transform `{…?…}` is a postfix unary operator on its left operand. Composition is by juxtaposition: `input{…?…}{…?…}` applies left-to-right.

A piecewise transform is `input{trans0;n1;trans1;…;n_k;trans_k}` with the same cumulative-prefix-endpoint convention as §6.6.

### 7.7 Colorspace switching inside a transform

When `colorspace<…>` appears inside a transform body, the `?` input is converted to the new colorspace at the switch and converted back on exit. The emitter tracks the active coord system and inserts conversions only at boundary changes — never redundantly.

Vector-space wraps may nest (§3.1).

### 7.8 No coord-letter sort keys at coord level

Inside a coord-level expression (the RHS of `{a=…}` or `{a_=…}`, the body of `!{…}` at coord level, or any coord-level operation expression), only `!1`, `!'1`, the bare per-segment ops (empty / `@` / `~`), and structural reorder ops are allowed as reorderings. Coord-letter sort keys (`!a`, `!{a+b}`, …) are **forbidden** at coord level; they are valid only at vector level.

**Why:** A coord-level expression manipulates a single 1-D coord array; "sort by `a`" is meaningless when the expression _is_ the `a` array. The `!1` form is what coord-level needs — it sorts by the present values, which is the only thing that has a well-defined meaning at this level.

---

## 8. Unified value/operation syntax

Iris programs are built up from **units**, **terms**, and **expressions** using two chain operators (§8.4). Both **operation** and **value** flavors exist; the surrounding context picks the flavor.

### 8.1 Operation flavor

- A **unit** is `functions postfix-ops` (either may be empty). `functions` is a juxtaposed sequence of capitals or numeric-literal scalings.
- `\`-joined units form a **term**.
- Terms joined by binary value-based operators form a **unit-expression**. Grouping inside a unit-expression uses `[…]`.
- `\\`-joined unit-expressions form an **expression**. An entire expression may be wrapped in `[…]` to act as a postfix operator (and may then be prefixed by functions for another unit).

**Evaluation order within a single unit (potentially surprising).** Inside `functions … postfix-ops`:

- Function juxtaposition associates **right-to-left**: in `SQF`, the rightmost function applies first, so the unit means "apply `F`, then `Q`, then `S`." This matches the mathematical reading `S(Q(F(x)))`.
- Postfix operations associate **left-to-right**: in `… !a@~`, the leftmost postfix applies first.

So within a unit, you read functions right-to-left up to the value/operation seed, then read postfix ops left-to-right out from the seed. This split is the only place in Iris where adjacent constructs are evaluated in opposite directions. Across `\` and `\\` chains, application is always left-to-right.

### 8.2 Value flavor

The value flavor mirrors the operation flavor's four-level structure (unit / term / unit-expression / expression). Each level corresponds to its operation-flavor counterpart with a small added constraint or a different grouping delimiter.

- **Value unit**: `functions value postfix-ops`. The new ingredient is the **value seed** in the middle, which is either:
  - a 0-ary function (capital letter or number literal acting as a constant array), or
  - `{value-expr}` — a parenthesized value expression.

  `functions` (a juxtaposed sequence of 1-ary capitals and/or numeric scalings) and `postfix-ops` are optional; the value seed is the only mandatory ingredient.

- **Value term**: `\`-joined units. **The first unit of the term must be a value unit**; later units in the chain may be plain operation units (since by then there is a value flowing through the chain).

- **Value unit-expression**: value terms joined by binary value-based operators (§8.4). **Grouping inside a value unit-expression uses `{…}` (not `[…]`)** — this is the syntactic marker that distinguishes value context from operation context. The body inside `{…}` is itself a value expression.

- **Value expression**: `\\`-joined unit-expressions. **The first unit-expression in the chain must be a value unit-expression** (i.e. starts with a value unit at its head); later slots in the chain may be operation unit-expressions. A value expression is the form that ultimately specifies the output of an Iris program.

The same right-to-left function / left-to-right postfix evaluation order from §8.1 applies inside each unit.

### 8.3 Why two flavors share so much

Operation-flavor and value-flavor expressions are structurally near-identical because they describe the same kind of computation tree — the only differences are (a) where the input comes from (an explicit value seed vs an implicit input) and (b) which delimiter signals grouping (`{…}` vs `[…]`). Sharing the chain operators `\` and `\\`, the postfix-op set, the function-application rules, and the precedence ladder lets users transfer their intuition between contexts without learning two parallel syntaxes.

### 8.4 Operator precedence

The full precedence ladder, high → low:

```
function juxtaposition / postfix-ops          (within a unit; §8.1)
\                                              (term-level chain)
**                                             (right-associative)
* / // %
+ -
&
|
_                                              (concatenation)
\\                                             (expression-level chain)
```

Within the binary value-based operator block: all are left-associative except `**`, which is right-associative; `&` (elementwise minimum) binds tighter than `|` (elementwise maximum); `_` (concatenation) is the lowest of the value-based operators.

The chain operators `\` and `\\` bracket the binary operators on **both** sides:

- `\` is **tighter** than every binary value-based operator. Units are first joined by `\` into terms; the binary operators then combine terms into unit-expressions. So in `A \ B + C \ D`, the term `A \ B` and the term `C \ D` are formed first, and `+` then combines them into a unit-expression.
- `\\` is **looser** than every binary value-based operator. Binary operators first combine terms into unit-expressions; `\\` then chains those unit-expressions. So in `A + B \\ C + D`, the unit-expression `A + B` and the unit-expression `C + D` are formed first, and `\\` then sequences them.

Grouping (`[…]` for operation context, `{…}` for value context) overrides this precedence as usual.

**Why the chain-operator placement bracket the value-based operators:** `\` produces a term (a chained operation), and binary value-based operators combine _values_ extracted from terms — so the term has to be formed before the binop fires. Symmetrically, `\\` produces an expression that sequences unit-expressions, and a unit-expression is the result of binops being fully evaluated — so `\\` runs after the binops. The hierarchy is: build units → chain into terms → combine via binops into unit-expressions → chain via `\\` into expressions.

---

## 9. Compilation APIs

Three top-level compile entry points produce numba-compatible Python functions.

### 9.1 `compile_generator` — 0-ary

Signature: `(length: int, rng_key: int) → vector_array`.

The DSL body is generative — there is no `?` at top level. Length is **target-driven**: the emitter computes `length_base` as the LCM of divisibility constraints (blocking, stride, fixed-length concat, length-changing resequencing) propagated **backward** from the target. The caller's `length` must be a multiple of `length_base`; the function checks this on entry.

Compiled-function metadata: `f.length_base : int`.

**Why backward LCM:** In 0-ary mode the user picks the target length and the emitter has to make sure every operation's divisibility constraint can be satisfied. LCM gives the smallest length that satisfies all constraints simultaneously; a multiple of that LCM is always acceptable.

### 9.2 `compile_transformer` — 1-ary

Signature: `(input_array: vector_array, rng_key: int) → vector_array`.

The DSL body is an operation expression applied to the implicit input; `?` at top level refers to the input. The body acts semantically as if wrapped in a top-level `[…]` — top-level piecewise notation `[op0;n;op1;…]` is allowed; bare `op0;n;op1` (without brackets) is forbidden.

Length is **forward-facing**: input length determines the start, and operations propagate length forward. Length-changing ops (concat, fixed-length piecewise, length-changing resequencing) are allowed; their output length is computed from the input. The only divisibility constraints are those imposed by operations that read divided segments of the input (e.g. `#/3` requires input length divisible by 3).

Compiled-function metadata: `f.input_length_base : int` (LCM of input-side divisibility constraints; `1` if there are none).

To write a transform-value expression at top level (rather than a bare operation), wrap it explicitly in `{…}`: `simple<{a_=a+1}>` is a transform-value `{a_=a+1}` applied to the implicit input.

**Why forward propagation:** The user already provides the input length, so there is no target to back-solve against. Operations just compute their output length from their input length and parameters.

### 9.3 `compile_permuter` — permutation-only

Signature: `(input_array: vector_array, rng_key: int) → int_array`.

Returns an integer index array `idx` of length `N` (input length) such that the equivalent transformer would produce `arr[idx]` for any input `arr`. The input array itself is required (not just its length) because sort-key reorder ops (`!a`, etc.) read coord values from the input to determine the resulting permutation.

The semantic pass enforces compile-time **permutation purity**:

**Allowed:**

- All reorder ops in §6 (sort keys, bare ops, blocking, stride, intergroup variants, rotation, piecewise of permutation-valid pieces, chain operators).
- Resequencing only when provably a permutation of `[0..N−1]` (see below).
- Vector-space switching `vectorspace<…>` — different vector spaces may share coord-letter names that need disambiguation for sort-key resolution.
- `~` — always a permutation by definition.

**Forbidden:**

- Coord-assignment blocks `{a=…}` and coord-redefinition blocks `{a_=…}` (they change vector values, not just order).
- Concatenation `_` (changes length).
- 1-ary value functions (`D`, `H`, `T:n:`, …) used as value transforms.
- Length-changing resequencing.

A resequence is "provably a permutation" iff it has length exactly `N`, every term resolves to a distinct integer in `[0, N)`, and no `*` (random-with-replacement) appears. `+` (random-without-replacement) terms count toward length; `+,+,…,+` of length `N` is a permutation. Fractional and slice terms are accepted when they resolve (compile-time if length is known, runtime otherwise) to a permutation: e.g. `(.4:.6,:.4,.6:)` is a valid per-segment permutation.

The vector-space wrap is **optional** for permutation-only programs whose operations never read a coord value (e.g. just `~`, `@`, `^3`).

### 9.4 Length propagation summary

| API         | Length determined by | Constraint propagation | Caller-facing metadata |
| ----------- | -------------------- | ---------------------- | ---------------------- |
| Generator   | caller (`length`)    | backward (LCM)         | `length_base`          |
| Transformer | input array          | forward                | `input_length_base`    |
| Permuter    | input array          | forward                | `input_length_base`    |

### 9.5 Dtype parameters

Each compiled function has two dtypes set at code-generation time:

- `count_dtype` — integer type for counters, lengths, indices. Default `int64`.
- `value_dtype` — floating type for vector coordinates. Default `float64`.

These are **not** runtime arguments; choosing `float32`/`int32` produces a different compiled function.

---

## 10. RNG

### 10.1 Stream identity

The primitive RNG is **SplitMix64**, a counter-based generator deterministic in `(rng_key, stream_id, index)`. Each random-using construct in the program has a stable stream identity:

- If the construct has a `:id:` option (e.g. `R:id:`, `~:id:`), that id pins the stream.
- Otherwise the emitter assigns a stable syntactic hash of the call site, so cosmetic edits don't change the stream.

**Why counter-based:** SplitMix64 is fast, has good statistical properties, and lets us index a stream by integer position rather than stepping a state — which makes parallelism trivial and reproducibility unbreakable.

### 10.2 No cross-N coherence

There is no cross-N coherence. Two calls of the same compiled function with different array lengths produce independent random patterns. There is no attempt to make the i-th draw at N=10 match anything specific at N=100, and no proportional-position rule.

**Why:** Proportional locking would not be observable as "the same shape" because changing N adds elements at intermediate positions whose neighbors will be different draws regardless of whether some specific indices are aligned. So a proportional-position rule wouldn't deliver a useful guarantee, and the simpler "every length is its own world" model is more honest.

### 10.3 Random primitives

`R`, `U`, `Z`, `B` (registry-defined random functions) and `~` (random reorder) all draw from the same RNG mechanism. The resequencing terms `*` and `+` are RNG-driven (§6.7).

---

## 11. Disambiguation rules

The grammar is unambiguous after whitespace stripping. The following rules resolve cases that would otherwise have two valid parse trees.

### 11.1 Bracketed singleton: op-wrap by default

`[X]` and `(X)` always parse as a wrapper around an operation expression, not as a single-element resequence. To denote a single-element resequence, use a trailing comma: `[1,]`, `(1,)`. Multi-element resequences `[1,2]` and `(1,2)` are unambiguous (the `,` distinguishes them from any operation expression).

**Why:** Op-wraps are vastly more common than singleton resequences. Defaulting to op-wrap and making the (rare) singleton resequence opt in via trailing comma matches the frequency.

### 11.2 `/` between digit sequences

`/` joins two adjacent digit sequences into a fractional literal at literal-parse precedence. `1/2` is the literal 0.5. `/` with at least one non-digit operand is the binary division operator: `1/I` is integer literal divided by `I`. `(1)/(2)` is binary division (the parentheses make the left operand non-digit).

### 11.3 Whitespace cannot disambiguate

Whitespace is stripped (§2.1). Two surface forms differing only in whitespace are identical to the parser. Programs that would only be unambiguous with whitespace must be rewritten with explicit grouping.

---

## Appendix A: Informal grammar sketch

```
program        ::= [ ".<" prelude_decls ">" ] vectorspace_wrap
prelude_decls  ::= prelude_def ("," prelude_def)*
prelude_def    ::= "." CAP "=" expr                          # 0-ary
                 | "." CAP "." LOWER "=" expr                # 1-ary
                 | "." LOWER "." op "." LOWER "=" expr       # operator
vectorspace_wrap
               ::= [ NAME ] "<" expr ">"

expr           ::= value_expr | op_expr
value_expr     ::= value_unit_expr ( "\\\\" value_unit_expr )*
op_expr        ::= op_unit_expr   ( "\\\\" op_unit_expr   )*
value_unit_expr::= value_term ( binop value_term )*
op_unit_expr   ::= op_term    ( binop op_term    )*
value_term     ::= value_unit ( "\\" unit )*
op_term        ::= op_unit    ( "\\" unit )*
value_unit     ::= functions value postfix_ops
op_unit        ::= functions postfix_ops

value          ::= zeroary_or_literal | "{" value_expr "}"
postfix_ops    ::= ( reorder_op | transform | "_" value_unit )*

reorder_op     ::= "!" key_chain
                 | bare_op
                 | bracket_wrap
                 | paren_wrap
                 | "[" "(" inner ")" "]"
                 | block_op | stride_op | rotate_op
                 | piecewise
                 | resequence
key_chain      ::= ( "'"? LOWER )+ | "{" coord_expr "}" | "1" | "'1"
bare_op        ::= "@" | "~" | (* empty *)
bracket_wrap   ::= "[" inner "]"
paren_wrap     ::= "(" inner ")"
piecewise      ::= "[" slot ( ";" marker ";" slot )* "]"
                 | "{" v_slot ( ";" marker ";" v_slot )* "}"           # value form
resequence     ::= "[" reseq_body "]"                                  # whole-subarray
                 | "(" reseq_body ")"                                  # per-segment
                 | "[" "(" reseq_body ")" "]"                          # segment-list
reseq_body     ::= reseq_term ( "," reseq_term )+
                 | reseq_term ","                                      # forced singleton

transform      ::= "{" coord_assign_list "}"                           # coord assignment
                 | "{" coord_redef_list "}"                            # redef transform
                 | "{" "?" expr "}"                                    # vector-/coord-level

functions      ::= ( CAP options? | NUMBER )*
options        ::= ":" opt_list ":"
binop          ::= "**" | "*" | "/" | "//" | "%" | "+" | "-" | "&" | "|" | "_"
NUMBER         ::= "'"? ( int | decimal | fraction )
fraction       ::= int "/" int
```

This is a sketch. The actual implementation uses an Earley parser with a more permissive grammar; the semantic pass enforces the context-sensitive choices (value vs operation context, transform variety, permutation purity) and applies the disambiguation rules from §11.

---

## Appendix B: Standard registries

### B.1 Default colorspace `<>`

Standard RGB, range `[0, 1]` per coordinate. Base coord system: linear `rgb` (converted on ingest from uint8 sRGB). View coord systems: `rgb`, `hsv`, `htl`. Chroma `c` is readable in any expression but assignable only in coord systems that register it.

**Coord letters and defaults.**

| Letter | Meaning          | Coord systems               | Default                 |
| ------ | ---------------- | --------------------------- | ----------------------- |
| `r`    | red              | `rgb`                       | 0                       |
| `g`    | green            | `rgb`                       | 0                       |
| `b`    | blue             | `rgb`                       | 0                       |
| `h`    | hue              | `hsv`, `htl`                | none (must be assigned) |
| `s`    | saturation (HSV) | `hsv`                       | 0                       |
| `v`    | value (HSV)      | `hsv`                       | 0                       |
| `t`    | saturation (HSL) | `htl`                       | 0                       |
| `l`    | lightness (HSL)  | `htl`                       | 0                       |
| `c`    | chroma           | (read-only; not assignable) | computed from base      |

The HSL view is named `htl` (rather than the common `hsl`) and uses `t` for its saturation rather than `s`, because HSV's saturation and HSL's saturation are different quantities — both letters live in the default colorspace simultaneously, so `s` and `t` had to be distinct letters. (`t` is therefore an Iris-specific naming choice, not a standard color-science letter.)

**Standard-domain functions.** Each entry shows the symbol with its options (defaults in parentheses) and semantics. Functions are componentwise unless explicitly grouped under "vector-native" below; componentwise functions broadcast independently across coords, vector-native functions require the full vector and are vector-level only.

_0-ary functions_ — produce a constant array of the target length:

| Symbol    | Semantics                                                                                 |
| --------- | ----------------------------------------------------------------------------------------- |
| `I`       | Closed linear ramp `[0, 1/(N−1), 2/(N−1), …, 1]` (i.e. `numpy.linspace(0, 1, N)`).        |
| `J`       | Right-open linear ramp `[0, 1/N, 2/N, …, (N−1)/N]` (`linspace(0, 1, N, endpoint=False)`). |
| `O`       | Both-open ramp: `[0, 1]`-spaced as if `N+2` then dropping both endpoints.                 |
| `R:id:`   | i.i.d. uniform on `[0, 1)`. `:id:` pins the RNG stream (§10).                             |
| `U:id:`   | i.i.d. uniform on `(−1, 1)` (rejection sampling on `[0, 1)`, then scaled and shifted).    |
| `Z:id:`   | i.i.d. standard normal.                                                                   |
| `B:id,p:` | i.i.d. Bernoulli with success probability `p` (default `0.5`).                            |

_1-ary functions, waveforms_ — period 1, amplitude 1:

| Symbol    | Semantics                                                                                                                                                                                                                                |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `S`       | Sine of period 1: `sin(2π x)`.                                                                                                                                                                                                           |
| `Q:duty:` | Square wave of period 1, amplitude 1. Transitions from `−1` to `+1` at `0`; stays `+1` until dropping to `−1` at `duty`. With `duty = 0.5` (default) the function is odd except at the discontinuities, which take the right-hand value. |
| `W:rise:` | Sawtooth of period 1, amplitude 1. Value `0` at `0`, rising to `+1` over fraction `rise` of the period, then falling back. With `rise = 0.5` (default) the function is odd. At `rise = 0` or `1`, the discontinuity takes value `0`.     |

_1-ary functions, noises_ — semantics intentionally underspecified within these contracts:

| Symbol                      | Semantics                                                                           |
| --------------------------- | ----------------------------------------------------------------------------------- |
| `X:id,octaves,persistence:` | Simplex / fBm noise, optionally combined across octaves with the given persistence. |
| `F:alpha:`                  | FFT / spectral noise with spectral exponent `alpha`.                                |

_1-ary functions, shaping_:

| Symbol | Semantics                                         |
| ------ | ------------------------------------------------- |
| `A`    | Absolute value: `\|x\|`.                          |
| `E`    | `exp(x)`.                                         |
| `L`    | `log(x)`.                                         |
| `G`    | Gate: `1` if `x ≥ 0` else `0`.                    |
| `T:a:` | Translation: `x + a`. `a` is required.            |
| `Y`    | Negate: `−x`.                                     |
| `V`    | One-minus: `1 − x`.                               |
| `H`    | Half: `0.5 x + 0.5` (maps `[−1, 1]` to `[0, 1]`). |
| `D`    | Double: `2 x − 1` (maps `[0, 1]` to `[−1, 1]`).   |
| `K`    | Constant `1` (ignores its input).                 |

_1-ary functions, nonlocal_:

| Symbol | Semantics                                   |
| ------ | ------------------------------------------- |
| `C`    | Count: returns the array length, broadcast. |
| `P`    | Sum of the input array elements, broadcast. |

_1-ary functions, vector-native_ (require the full vector; vector-level only):

| Symbol | Semantics                                                   |
| ------ | ----------------------------------------------------------- |
| `N:p:` | Per-element `p`-norm-normalized vector. `p = 2` by default. |
| `M:p:` | Per-element `p`-norm magnitude. `p = 2` by default.         |

**Standard binary value-based operators.** All apply elementwise across operand arrays except `_` (concatenation, which joins arrays end-to-end). Precedence ladder is in §8.4; semantics:

| Symbol | Semantics                           | Notes                                 |
| ------ | ----------------------------------- | ------------------------------------- |
| `**`   | Exponentiation (float power).       | Right-associative.                    |
| `*`    | Multiplication.                     |                                       |
| `/`    | Division (float).                   |                                       |
| `//`   | Floor division (still float-typed). |                                       |
| `%`    | Remainder (Python semantics).       |                                       |
| `+`    | Addition.                           |                                       |
| `-`    | Subtraction.                        | Strictly binary; no unary `−` exists. |
| `&`    | Elementwise minimum.                | Tighter than `\|`.                    |
| `\|`   | Elementwise maximum.                |                                       |
| `_`    | Array concatenation (end-to-end).   | Lowest precedence; see §7.2.          |

### B.2 OK colorspace `ok<>`

OKLAB. Base coord system: `lab`. View coord systems: `lab`, `lch`. Coordinate conversions (between `lab` and `lch`, and between `lab` and the default sRGB base) are implemented in our own numba-compatible kernels, not by an external library. This keeps every coord-system boundary inside the JIT-compiled hot path.

### B.3 Simple test space `simple<>`

A deterministic space designed for hand-traceable testing of every Iris feature.

- Coord systems:
  - `abc` (**base**), three coords each in `[0, 9]`.
  - `pqr` (**alternative view**) related to `abc` by the cumulative-sum transformation:
    - **Forward (`abc → pqr`)**:
      - `p = a`
      - `q = (a + b) mod 10`
      - `r = (a + b + c) mod 10`
    - **Inverse (`pqr → abc`)** (the differences):
      - `a = p`
      - `b = (q − p) mod 10`
      - `c = (r − q) mod 10`

  This pair is a bijection on `[0, 9]^3`. (An earlier proposal — `p = (10 − b − c) mod 10` and analogues — was 2-to-1 over `[0, 9]^3` because the kernel contains the constant shift `(5, 5, 5)`, so it could not serve as an invertible coord system. The cumulative-sum form supersedes it.)

- Vectors are stored internally as 3-tuples of floats. In all examples, however, the values per coordinate are kept as integers in `[0, 9]`, so each vector is unambiguously displayed as a 3-digit integer `abc ∈ [000, 999]` (or `pqr ∈ [000, 999]` in the alternative view).
- All arithmetic is mod-10 (wrapping). Binary operators `+`, `-`, `*`, `&`, `|` apply coordinatewise mod-10.
- Functions overridden:

| Function | Semantics                                  |
| -------- | ------------------------------------------ |
| `A`      | mirror: `x if x ≤ 5 else 10 − x`           |
| `C`      | `len(array) mod 10` (per coord)            |
| `D`      | double: `(2x) mod 10`                      |
| `E`      | `(2**x) mod 10`                            |
| `H`      | half: `x // 2`                             |
| `I`      | integer linspace `[0, 1, …, (N−1) mod 10]` |
| `K`      | constant 1                                 |
| `L`      | bit length of `x`                          |
| `M`      | `(a+b+c) mod 10` (vector-native)           |
| `P`      | per-coord sum across length, mod 10        |
| `T:y:`   | translation: `(x+y) mod 10`                |
| `Y`      | negate: `(10−x) mod 10`                    |

A companion **antisimple** space `antisimple<>` is the per-coord complement of simple: a vector with simple-`abc` value `(a, b, c)` corresponds to antisimple-`abc` value `(9 − a, 9 − b, 9 − c)`, so the 3-digit integer display flips by `999 − abc`.

Antisimple registers the same two coord-system names as simple — `abc` (base) and `pqr` (alternative view) — with the same forward/inverse formulas linking them. Because antisimple is a distinct vector space, its coord letters do not collide with simple's even when both are in scope; conversion happens at vector-space wrap boundaries (§3.1, §7.7). All mod-10 arithmetic and overridden functions in §B.3 apply identically inside antisimple.

A second companion space, **septisimple** `septisimple<>`, exercises vector-space conversion in a way antisimple cannot. Septisimple is defined via the 3-digit integer-display interpretation:

- **Forward (`simple → septisimple`)**:
  1. Interpret the simple vector as `simple_int = 100·a + 10·b + c ∈ [0, 999]`.
  2. Multiply mod 1000: `septisimple_int = (7 · simple_int) mod 1000`.
  3. Decompose `septisimple_int` into hundreds, tens, and ones digits, which become the septisimple `(a, b, c)`.

- **Inverse (`septisimple → simple`)**: the same shape with multiplier `143` (since `7 · 143 = 1001 ≡ 1 mod 1000`):
  1. `septisimple_int = 100·a + 10·b + c`.
  2. `simple_int = (143 · septisimple_int) mod 1000`.
  3. Decompose into digits to get the simple `(a, b, c)`.

This is a bijection on `[0, 9]^3` because `gcd(7, 1000) = 1`.

**Why a second test space:** Antisimple's `(a, b, c) → (9 − a, 9 − b, 9 − c)` is **per-coord** — converting any output coord requires reading only the corresponding input coord. So antisimple does not exercise the runtime's ability to _mix_ coords across digit positions during vector-space conversion. Septisimple, by contrast, has every output digit depending on every input digit (because integer multiplication shuffles digit weight), so it tests the full conversion pathway. The pair (antisimple as the trivial conversion, septisimple as the entangling one) gives both ends of the conversion-testing spectrum.

**Worked example:** simple `(1, 2, 3)` displays `123`; `7 · 123 = 861`; septisimple displays `861`. Round trip: `143 · 861 = 123123`; `123123 mod 1000 = 123` ✓.

Septisimple registers the same two coord-system names as simple (`abc` base, `pqr` view) with the same forward/inverse formulas linking them. As a distinct vector space, its coord letters do not collide with simple's. Mod-10 arithmetic and the overridden function table of §B.3 apply identically inside septisimple.

A **deterministic-sequence RNG** is also available for the Simple space (and likewise for antisimple and septisimple): the user supplies a list of float values, and each call to a generator function (`R`, `U`, `Z`, `B`) draws the next value in order. This permits exact tracing of stochastic operations, complementary to the SplitMix64 RNG used in production.

---

## Appendix C: Worked examples

All examples use `simple<>` for traceability.

### C.1 Basic generation

`.<.G = {I;1/2}_{1;1/2}> simple<{a=.G, b=2, c=3}>` at N=6.

`I = [0, 1, 2, 3, 4, 5]`. The prelude defines `.G = {I;1/2}_{1;1/2}` — for half the length, take `I`; for the other half, take the constant `1`. At N=6, that is `[0, 1, 2, 1, 1, 1]`. Then `{a=.G, b=2, c=3}` builds vectors with `a` from `.G`, `b` constant 2, `c` constant 3. Result: `[023, 123, 223, 123, 123, 123]`.

### C.2 Refinement segmentation

`simple<!a!b>` on input `[123, 101, 222, 212]`.

`!a` partitions by `a`: segments `{123, 101}` (a=1), `{222, 212}` (a=2). Already sorted by a, so element order in the array is unchanged. `!b` refines each segment by b within: segment 1 → `[101, 123]`, segment 2 → `[212, 222]`. Final: `[101, 123, 212, 222]`. Segments: four singletons.

Compare `simple<!a[!b]>`: `!a` partitions; `[!b]` resets to whole-subarray and globally sorts by b. Final values `[101, 212, 123, 222]`; one whole segment.

### C.3 Stride

`simple<$@/2>` on `[101, 102, 103, 104, 105, 106]`.

`$/2` strides into 3 blocks of 2: `{101, 104}`, `{102, 105}`, `{103, 106}`. `$@/2` is `$/2[(@)]` — reverses the segment list → `[103, 106, 102, 105, 101, 104]`.

### C.4 Bare-letter snapshot

`simple<{a_=a+1, b_=a+2, c_=a+3}>` on `[100, 200, 300]`.

Bare `a` is the input snapshot at block entry, independent of `a_`'s redefinition. Per element: `100 → (2, 3, 4) = 234`. Final: `[234, 345, 456]`.

If bare `a` had picked up the redefined `a_`, the result would have been `[245, 356, 467]`.

### C.5 Permutation-only

`compile_permuter("simple<!b>")` applied to `[123, 101, 222, 212]`.

`!b` sorts ascending by `b` (stable). Per element:

| input idx | vector | `b` |
| --------- | ------ | --- |
| 0         | 123    | 2   |
| 1         | 101    | 0   |
| 2         | 222    | 2   |
| 3         | 212    | 1   |

Stable ascending order: `b=0` first (idx 1), then `b=1` (idx 3), then `b=2` (idx 0 before idx 2 since stable). The function returns the index array `[1, 3, 0, 2]` — `arr[idx] = [101, 212, 123, 222]`.

### C.6 Coord-system switching inside a transform

`simple<{a=1, b=0, c=0}{?{p_=p+1}}>` at N=6.

The base array (in `abc`) is six copies of `(a=1, b=0, c=0)`, displayed as `100`.

Per §B.3, the forward `abc → pqr` map gives:

- `p = a = 1`
- `q = (a + b) mod 10 = 1`
- `r = (a + b + c) mod 10 = 1`

So in the `pqr` view each vector is `(1, 1, 1)`, displayed `111`.

The transform `{p_=p+1}` redefines `p_ = p + 1 = 2`. The vector becomes `(p=2, q=1, r=1)` in pqr.

Converting back via the inverse `pqr → abc`:

- `a = p = 2`
- `b = (q − p) mod 10 = (1 − 2) mod 10 = 9`
- `c = (r − q) mod 10 = (1 − 1) mod 10 = 0`

So abc = `(2, 9, 0)`, displayed `290`. Result: an array of 6 copies of `290`.

Note: `pqr<…>` is **not** its own vector space — `pqr` is a coord-system view inside `simple<>`. Wrap nesting only applies to true vector spaces (`simple<…ok<…>…>` is legal; `simple<…pqr<…>…>` is not). Switching to `pqr` inside a transform is done by reading/writing `p`, `q`, `r` as coord letters; the emitter triggers the conversion automatically. There is no `pqr<…>` syntax.

---

_End of Iris Specification (Detailed Edition), v0.1._
