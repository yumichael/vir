---
title: Iris Language Specification (Concise)
version: 0.1
status: draft
---

# Iris Language Specification — Concise Edition

Iris is a declarative DSL for generating, transforming, and reordering arrays of vectors. Vectors live in registered **vector spaces**; the canonical domain is color, but the language is colorspace-agnostic.

A program compiles into one of three Python function shapes:

- **Generator** (`compile_generator`): `(length, seed) → vector_array`.
- **Transformer** (`compile_transformer`): `(input_array, seed) → vector_array`.
- **Permuter** (`compile_permuter`): `(input_array, seed) → int_array`, statically guaranteed to realize a permutation.

§1–§9 are normative. §10 lists disambiguation rules. Appendices A–C give the grammar sketch, standard registries, and worked examples.

---

## 1. Notation

`monospace` is normally literal Iris source, but the same formatting also wraps English metavariables (e.g. `inner`, `expr`), Python pseudocode (`arr[idx]`, `len(...)`), and math (`[0, 1)`, `mod 10`). Tell which is which from context. Italic _words_ are metavariables in prose. Section refs use §X.Y.

---

## 2. Lexical structure

Whitespace is stripped before parsing.

**Identifiers** are exactly one letter:

- lowercase `a`–`z` — coord letter / sort key.
- capital `A`–`Z` — built-in function (fixed arity per registry).
- `.x` — helper variable (lowercase, dot-prefixed).
- `.X` — user-defined prelude function (capital, dot-prefixed).

**Number literals**: integer (`45`), decimal (`.5` or `0.5`; trailing `.` illegal), fraction `m/n` where `m`, `n` are integer digit sequences and `/` binds at literal-parse precedence (tighter than any binary operator).

**Negation prefix `'`** — the only unary-negation syntax. Attaches to:

- a number literal: `'5` is −5, `'1/2` is −0.5.
- a coord/sort-key letter: `'a` is `a` ordered descending.
- a function: `'F` is `F` with output negated.

There is no unary `−`; `−` is strictly binary.

In contexts where only values with absolute value in `(0, 1)` are admissible (e.g. piecewise markers), dropping the leading `0` from decimals is conventional.

---

## 3. Program structure

```
[ .<prelude_decls> ] vectorspace<expr>
```

The prelude is optional. The vector-space wrap is required whenever any operation reads a coord value (true of all programs that name coord letters); permutation-only programs whose operations never read coord values may omit it.

**Vector-space wraps**: `<expr>` (default RGB), `ok<expr>`, `simple<expr>`, or any registered `name<expr>`. Wraps **may nest**; conversion happens only at boundary changes.

**Prelude** holds a comma-separated list of definitions in one `.<…>` block (preludes do not nest):

- `.F = expr` — 0-ary function (or operation, if `expr` produces one).
- `.F.x = expr` — 1-ary function with input bound to `.x`.
- `.l .op .r = expr` — custom binary operator. `.op` is a `.`-prefixed token matching an existing built-in operator and inheriting its precedence/associativity.

In 1-ary or permutation-only mode, prelude bodies may reference `?` (the function input).

---

## 4. Vector spaces

A vector space has a fixed-arity coordinate tuple (typically 3) and one or more **coord systems**. One coord system per space is the **base**; linear ops (`+`, scalar multiply) and vector-native functions are defined there.

A coord system registers a fixed-arity tuple of single-letter coord names (typically three coords, but the arity is whatever the vector space declares) with per-coord defaults (`0` for most; some, like `h`, have no default and must be assigned).

**Vector values are floats; indices and lengths are ints.** Vector coordinate values are IEEE float (default `float64`; the `value_dtype` parameter, §9.5). Integer types (default `int64`; the `count_dtype` parameter) are used throughout for indexing and bookkeeping — array lengths, segment boundaries, slice endpoints, resequence index arrays, the `int_array` output of `compile_permuter`. Integers stay integer end-to-end; they are not coerced through float. Integer-valued data crossing into the vector domain (uint8 sRGB on input; the `[0, 9]` Simple integers used as coord values) is converted to float at the boundary, never silently mid-computation.

---

## 5. Functions

Surface: one capital, optionally `'F` (negated output), optionally `F:o0,o1,o2:` (options as a flat literal list; blank slot uses default; `F:id:` pins an RNG stream). Application is by juxtaposition: `FX` means `F` applied to `X`.

Each capital has fixed arity 0-ary or 1-ary per the registry. Number literals act as 0-ary in value context (constant array) and 1-ary in operation context (scaling).

In **operation context**, a 0-ary function in a 1-ary slot is promoted to "ignore input, return the 0-ary value" (e.g. `Z` in `SZ`). In **value context**, no promotion.

**Componentwise vs vector-native**: componentwise functions broadcast per-coord and work at any coord system; vector-native (e.g. `N`, `M`) require the full vector and are vector-level only.

---

## 6. Reordering

Reorder evaluation tracks state `(subarray_extent, segmentation)`. Segmentation determines whether a "bare" op acts whole-subarray or per-segment.

### 6.1 Sort keys

`!k` sorts ascending by `k`; `'` flips to descending. `!` distributes onto each following lowercase or `'`-lowercase letter, then stops: `!ab'c` ≡ `!a!b!'c`.

A key is one of:

- a coord letter or `'`-coord letter.
- a helper var `.x` or `'`-helper.
- `!{expr}` — a coord-level expression as the sort key (`{expr}` must be lexically prefixed by `!`).
- `!1` / `!'1` — sort by present (current) values, ascending / descending; **the only sort form allowed at coord level** (§7.7).

All key-based sorts are stable.

### 6.2 Bare per-segment ops

`(empty)` (identity), `@` (reverse), `~` (random permutation; uses RNG, §10.1). All apply per-segment; preserve segment structure (`@`, `~`) or refine (`!…`).

### 6.3 Wrappers

- `[inner]` — runs `inner` on the whole subarray as one segment.
- `(inner)` — runs `inner` per segment, concatenates outputs.
- `[(inner)]` — treats segments as objects; runs `inner` on the segment list.

### 6.4 Blocking, stride, rotation

- `#n` — consecutive blocks of size `n`. `#/n` — `n` consecutive blocks of equal size.
- `$n` — strided blocks `[0::n], [1::n], …`. `$/n` — `n` strided blocks of equal size.
- Intergroup variants are sugar: `#~n` ≡ `#n[(~)]`, `#@n` ≡ `#n[(@)]`, etc.
- `^n` rotate left by integer `n`; `^m/n`, `^.f` by ratio (must resolve to integer); `^'n` rotates right.

Rotation **resets segmentation** to one whole segment. Per-segment rotation is `(^…)`.

### 6.5 Piecewise

`[op0;n1;op1;…;n_k;op_k]` (operation form) or `{v0;n1;v1;…;n_k;v_k}` (value form). Each `n_i` is a **cumulative prefix endpoint**: `op_i` operates on `[n_{i-1} : n_i]` (with `n_0 = 0` and the trailing slot's endpoint implicit at length).

A marker may be integer, ratio in `(0, 1)`, decimal in `(0, 1)`, or `'`-prefixed integer (complement). Markers must be strictly increasing. A slot may be empty (identity). After this op, segmentation is exactly the slices defined.

### 6.6 Resequencing

A resequence body produces a new array by selecting items by index. Three delimiters:

- `[reseq]` — whole subarray.
- `(reseq)` — per segment.
- `[(reseq)]` — segment list as objects.

Body terms (comma-separated):

| Form         | Meaning                                                                                   |
| ------------ | ----------------------------------------------------------------------------------------- |
| integer `n`  | absolute index; `'n` is complement (last).                                                |
| `1/2`, `.5`  | fractional index — `ratio × length` must already be integer.                              |
| `start:stop` | Python slice (stop exclusive); endpoints int / fractional / `'`.                          |
| `*`          | random index, with replacement.                                                           |
| `+`          | random index, drawn without replacement from the **complementary pool** (see notes below) |

Notes for `+`: It's sampled from `[0, length)` minus the indices explicitly picked by integer / fractional / slice terms (`*` does not constrain the pool). The set of all `+` terms together is a uniform sample without replacement of size `k` (= number of `+` terms) from this pool.

Repetition allowed; items not referenced are **dropped**. Output length need not match input length.

### 6.7 Segmentation state model

| Construct                | Segmentation after                                                 |
| ------------------------ | ------------------------------------------------------------------ |
| Initial                  | one whole segment                                                  |
| `!k`                     | refines: each segment subdivided into ties under `k`               |
| `@`, `~`, bare `!…`      | per-segment; structure preserved (`@`, `~`) or refined (`!…`)      |
| `[inner]`                | one whole segment                                                  |
| `(inner)`                | concatenation of per-segment post-segmentations                    |
| `[(inner)]`              | segment list as resequenced                                        |
| `#n`, `#/n`, `$n`, `$/n` | redefined to those blocks/strides                                  |
| Intergroup variants      | redefined to blocks/strides, then per-segment-list reorder applied |
| `^…` rotation            | resets to one whole segment                                        |
| Piecewise                | exactly the slices defined by the markers                          |
| `[reseq]`, `(reseq)`     | one segment / concatenation of per-segment outputs                 |
| `[(reseq)]`              | resequenced segment list                                           |
| `\`, `\\`                | resets to one whole segment                                        |

### 6.8 Chain operators

`\` joins **units** into **terms**; `\\` joins **unit-expressions** into **expressions**. Both reset segmentation. See §8 for the full precedence ladder.

---

## 7. Generation and transformation

Iris distinguishes **value context** (produces an array) from **operation context** (produces an operation applied to an implicit input). Paired delimiters signal which:

- Value-context grouping: `{…}`.
- Operation-context grouping: `[…]`.
- `(…)` is reserved for per-segment application and resequencing.

### 7.1 Coord-assignment blocks

`{a=expr_a, b=expr_b, …}` declares the coords of an output array. Each `expr_i` is a coord-level value expression yielding a 1-D coord array.

- Letters must come from a single registered coord-name tuple in the active coord system.
- The author **writes assignments in an order that satisfies the dependency DAG** of output coords plus helper vars `.x`, `.y`, …; implementations evaluate strictly left-to-right and error if a name is referenced before definition.
- No coord letter or helper var may be redefined within a scope.
- Self-reference (`{a = … a …}`) is a compile error.
- Unassigned coords take their declared default.

### 7.2 Concatenation `_`

Two equivalent surface forms exist for piecewise concatenation with explicit segment lengths (used wherever there is no input array to inherit length from):

- Explicit chain: `{v0;len0}_{v1;len1}_…`.
- Piecewise shortcut: `{v0;n1;v1;…;n_k;v_k}` — same cumulative-prefix-endpoint convention as §6.5; trailing slot is the remainder.

Forms cannot be mixed at the same level.

Length-marker rules:

- Positive integer = absolute count/index; `'`-prefixed integer = complement; ratio in `(0, 1)` = fractional length.
- **Fixed-length regime**: any integer marker forces all integer markers, summing exactly to target length.
- **Ratio regime**: all ratios; emitter picks smallest target length compatible (LCM of denominators).

In transform value context and operation context, `_` is plain concatenation; lengths inherit from inputs. `_` is permitted at the top level of 1-ary mode without an enclosing wrapper. `_` is strictly a binary infix.

### 7.3 Brace taxonomy

| Variety                  | Pattern                           | Counts as transform level (§7.5)? |
| ------------------------ | --------------------------------- | --------------------------------- |
| Vector-level transform   | `input{…?…}`                      | yes                               |
| Coord-assignment block   | `{a=…, b=…, …}`                   | no                                |
| Coord-redefinition block | `{a_=…, b_=…, …}` postfix         | yes                               |
| Coord-level transform    | `input{…?…}` inside coord context | yes                               |
| Value grouping           | `{expr}` for grouping/piecewise   | no                                |

### 7.4 Coord-redefinition transforms

Inside `{a_=expr, b_=expr, …}`:

- Bare letters `a`, `b`, `c`, … are **input snapshots at block entry** (≡ `?a`, `?b`, …; bare form preferred).
- `a_` is the freshly redefined `a`; longer-`_`-suffixed names are intermediate redefinitions.
- A redefinition may reference earlier `_`-suffixed names; bare letters never refer to redefined values.
- The final value of a coord is the longest-`_`-suffixed redefinition.
- Body must contain at least one bare-letter reference, one `?`-bearing reference, or one redefinition.
- Same DAG / no-self-reference rules as §7.1.

### 7.5 Transform input accessors `?`, `??`, …

`?` and its repetitions count **enclosing transform braces only**, walking outward from the use site, skipping value-grouping braces and coord-assignment blocks.

- `?` = input to the immediate enclosing transform; `??`, `???`, … step further out.
- Shape of `?` follows the enclosing transform: vector array (varieties 1 and 3) or coord array (variety 4).
- Coord extraction `?a`, `??a`, … extracts the `a` coord of the corresponding vector-array `?`/`??`. Only valid when that level's `?` is a vector array.
- At coord level, bare letters are preferred over `?<letter>`.
- Length-changing operations between `?` levels require explicit re-alignment.
- Depth-exceeding references are a compile error.
- `{?}` is a valid identity transform.

**Top-level `?`**: 0-ary mode — compile error. 1-ary and permutation-only modes — refers to the function input.

### 7.6 Postfix transforms and colorspace switching

A vector-level transform `{…?…}` is a postfix unary operator on its left operand; composition is by juxtaposition: `input{…?…}{…?…}` applies left-to-right. A piecewise transform is `input{trans0;n1;trans1;…;n_k;trans_k}` with §6.5 semantics.

When `colorspace<…>` appears inside a transform body, the `?` input is converted at the boundary and converted back on exit. The emitter inserts conversions only at boundary changes.

### 7.7 No coord-letter sort keys at coord level

Inside any coord-level expression (RHS of `{a=…}` or `{a_=…}`, body of `!{…}` at coord level, or any coord-level operation expression), only `!1`, `!'1`, the bare per-segment ops, and structural reorder ops are allowed. Coord-letter sort keys (`!a`, `!{a+b}`, …) are forbidden at coord level — they have no consistent meaning when the expression is itself a 1-D coord array.

---

## 8. Unified value/operation syntax

Programs are built up from **units**, **terms**, and **expressions** chained by `\` and `\\`. Both **operation** and **value** flavors exist; the surrounding context picks the flavor.

### 8.1 Operation flavor

- **Unit**: `functions postfix-ops` (either may be empty). `functions` is a juxtaposed sequence of capitals or numeric scalings.
- **Term**: `\`-joined units.
- **Unit-expression**: terms joined by binary value-based operators. Grouping uses `[…]`.
- **Expression**: `\\`-joined unit-expressions. An entire expression may be wrapped in `[…]` to become a postfix operator (and may then be prefixed by functions for another unit).

### 8.2 Value flavor

Mirrors the operation flavor with these differences:

- **Value unit**: `functions value postfix-ops`. The middle slot **value** is either a 0-ary function (capital or number literal) or `{value-expr}`.
- **Value term**: `\`-joined units. The first unit must be a value unit; later units may be operation units.
- **Value unit-expression**: terms joined by binary value-based operators. Grouping uses `{…}`.
- **Value expression**: `\\`-joined unit-expressions. The first must be a value unit-expression; later may be operation unit-expressions.

### 8.3 Evaluation order within a unit

Inside `functions … postfix-ops`:

- Function juxtaposition associates **right-to-left** (`SQF` ≡ `S(Q(F(?)))`).
- Postfix ops associate **left-to-right** (leftmost postfix applies first).

This is the only place in Iris where adjacent constructs evaluate in opposite directions.

### 8.4 Operator precedence

Full ladder, high → low:

```
function juxtaposition / postfix-ops          (within a unit; §8.3)
\                                              (term-level chain)
**                                             (right-associative)
* / // %
+ -
&
|
_                                              (concatenation)
\\                                             (expression-level chain)
```

All binary value-based operators are left-associative except `**`. `&` (elementwise minimum) is tighter than `|` (elementwise maximum). `_` is the lowest binary value-based operator. `\` binds tighter than every binary value-based operator; `\\` binds looser than every binary value-based operator. Grouping (`[…]` for operation, `{…}` for value) overrides.

---

## 9. Compilation APIs

Three top-level compile entry points produce numba-compatible Python functions.

### 9.1 `compile_generator` — 0-ary

`(length: int, seed: int) → vector_array`. The DSL body is generative (no `?` at top level).

Length is **target-driven**: the emitter computes `length_base` as the LCM of divisibility constraints (blocking, stride, fixed-length concat, length-changing resequencing) propagated **backward** from the target. The caller's `length` must be a multiple of `length_base`; checked at entry. Metadata: `f.length_base : int`.

### 9.2 `compile_transformer` — 1-ary

`(input_array: vector_array, seed: int) → vector_array`. The body is an operation expression on the implicit input; `?` at top level refers to the input. Top-level piecewise `[op0;n;op1;…]` is allowed; bare `op0;n;op1` is forbidden.

Length is **forward-facing**: input length determines the start; operations propagate length forward. Length-changing ops are allowed. Divisibility constraints come only from operations that read divided segments of the input (e.g. `#/3` requires input length divisible by 3). Metadata: `f.input_length_base : int` (LCM of input-side constraints; `1` if none).

To write a transform-value expression at top level, wrap explicitly in `{…}` (e.g. `simple<{a_=a+1}>`).

### 9.3 `compile_permuter` — permutation-only

`(input_array: vector_array, seed: int) → int_array`. Returns an integer index array `idx` of length `N` (input length) such that the equivalent transformer would produce `arr[idx]`. The input array itself is required because sort-key reorder ops read coord values to determine the resulting permutation.

Compile-time **permutation purity**:

- **Allowed**: all reorder ops in §6 (sort keys, bare ops, blocking/stride/intergroup, rotation, piecewise of permutation-valid pieces, chain operators); resequencing only when provably a permutation of `[0..N-1]`; vector-space switching `vectorspace<…>` (for coord-letter disambiguation across spaces); `~` (always a permutation).
- **Forbidden**: coord-assignment / coord-redefinition blocks; concatenation `_`; 1-ary value functions (`D`, `H`, `T:n:`, …); length-changing resequencing.

A resequence is "provably a permutation" iff it has length exactly `N`, every term resolves to a distinct integer in `[0, N)`, and no `*` (random-with-replacement). `+` terms count toward length; `+,+,…,+` of length `N` is a permutation. Fractional and slice terms are accepted when they resolve to a permutation, e.g. `(.4:.6,:.4,.6:)`.

The vector-space wrap is required only if any operation reads coord values.

### 9.4 Length propagation summary

| API         | Length determined by | Constraint propagation | Metadata            |
| ----------- | -------------------- | ---------------------- | ------------------- |
| Generator   | caller (`length`)    | backward (LCM)         | `length_base`       |
| Transformer | input array          | forward                | `input_length_base` |
| Permuter    | input array          | forward                | `input_length_base` |

### 9.5 Dtype parameters

Set at code-generation time, not runtime:

- `count_dtype` — integer type for counters/lengths/indices. Default `int64`.
- `value_dtype` — float type for vector coords. Default `float64`.

---

## 10. RNG and disambiguation

### 10.1 RNG

Primitive: **SplitMix64**, deterministic in `(seed, stream_id, index)`. Each random-using construct has a stable stream identity:

- if it has a `:id:` option (`R:id:`, `~:id:`), that pins the stream;
- otherwise the emitter assigns a stable syntactic hash of the call site.

**No cross-N coherence**: two calls of the same compiled function with different array lengths produce independent random patterns. Random primitives `R`, `U`, `Z`, `B`, the reorder `~`, and resequencing terms `*`, `+` all draw from this mechanism.

### 10.2 Disambiguation rules

The grammar is unambiguous after whitespace stripping. Cases that would otherwise have two valid parse trees:

- **Bracketed singleton**: `[X]` and `(X)` always parse as a wrapper around an operation expression, not a single-element resequence. For a single-element resequence, use a trailing comma: `[1,]`, `(1,)`. Multi-element resequences `[1,2]`, `(1,2)` are unambiguous.
- **`/` between digit sequences**: a fractional literal at literal-parse precedence (`1/2` is 0.5). With at least one non-digit operand, `/` is binary division (`1/I`, `(1)/(2)`).
- **Whitespace**: stripped before parsing (§2). Two surface forms differing only in whitespace are identical to the parser. Programs that would only be unambiguous with whitespace must be rewritten with explicit grouping.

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
piecewise      ::= "[" slot ( ";" marker ";" slot )* "]"
                 | "{" v_slot ( ";" marker ";" v_slot )* "}"
resequence     ::= "[" reseq_body "]"
                 | "(" reseq_body ")"
                 | "[" "(" reseq_body ")" "]"
reseq_body     ::= reseq_term ( "," reseq_term )+
                 | reseq_term ","                            # forced singleton

transform      ::= "{" coord_assign_list "}"                 # coord assignment
                 | "{" coord_redef_list "}"                  # redef
                 | "{" "?" expr "}"                          # transform body

functions      ::= ( CAP options? | NUMBER )*
options        ::= ":" opt_list ":"
binop          ::= "**" | "*" | "/" | "//" | "%" | "+" | "-" | "&" | "|" | "_"
NUMBER         ::= "'"? ( int | decimal | fraction )
fraction       ::= int "/" int
```

Implementation uses an Earley parser with a permissive grammar; the semantic pass enforces context-sensitive choices.

---

## Appendix B: Standard registries

### B.1 Default colorspace `<>`

Standard RGB, range `[0, 1]` per coordinate. Base coord system: linear `rgb` (converted on ingest from uint8 sRGB). View coord systems: `rgb`, `hsv`, `htl`. Chroma `c` is readable everywhere but assignable only in coord systems registering it.

| Letter | Meaning          | Coord systems | Default                 |
| ------ | ---------------- | ------------- | ----------------------- |
| `r`    | red              | `rgb`         | 0                       |
| `g`    | green            | `rgb`         | 0                       |
| `b`    | blue             | `rgb`         | 0                       |
| `h`    | hue              | `hsv`, `htl`  | none (must be assigned) |
| `s`    | saturation (HSV) | `hsv`         | 0                       |
| `v`    | value (HSV)      | `hsv`         | 0                       |
| `t`    | saturation (HSL) | `htl`         | 0                       |
| `l`    | lightness (HSL)  | `htl`         | 0                       |
| `c`    | chroma           | (read-only)   | computed from base      |

`t` is HSL saturation; HSL's saturation differs from HSV's `s`, so the two systems use different letters.

**0-ary functions** (componentwise):

| Symbol    | Semantics                                              |
| --------- | ------------------------------------------------------ |
| `I`       | Closed linear ramp `[0, 1/(N−1), …, 1]`.               |
| `J`       | Right-open ramp `[0, 1/N, …, (N−1)/N]`.                |
| `O`       | Both-open: as if `N+2`-spaced then dropping endpoints. |
| `R:id:`   | i.i.d. uniform on `[0, 1)`.                            |
| `U:id:`   | i.i.d. uniform on `(−1, 1)`.                           |
| `Z:id:`   | i.i.d. standard normal.                                |
| `B:id,p:` | i.i.d. Bernoulli (`p` default `0.5`).                  |

**1-ary functions** (componentwise unless noted):

| Symbol                      | Semantics                                               |
| --------------------------- | ------------------------------------------------------- |
| `S`                         | Sine of period 1.                                       |
| `Q:duty:`                   | Square wave, period 1, amplitude 1, `duty` default 0.5. |
| `W:rise:`                   | Sawtooth, period 1, amplitude 1, `rise` default 0.5.    |
| `X:id,octaves,persistence:` | Simplex / fBm noise.                                    |
| `F:alpha:`                  | FFT / spectral noise.                                   |
| `A`                         | Absolute value.                                         |
| `E`                         | `exp(x)`.                                               |
| `L`                         | `log(x)`.                                               |
| `G`                         | Gate: `1` if `x ≥ 0` else `0`.                          |
| `T:a:`                      | Translation by `a` (required).                          |
| `Y`                         | Negate.                                                 |
| `V`                         | One-minus: `1 − x`.                                     |
| `H`                         | Half: `0.5 x + 0.5`.                                    |
| `D`                         | Double: `2 x − 1`.                                      |
| `K`                         | Constant 1.                                             |
| `C`                         | Count (array length, broadcast).                        |
| `P`                         | Sum of array, broadcast.                                |
| `N:p:` (vector-native)      | `p`-norm normalized vector. `p` default 2.              |
| `M:p:` (vector-native)      | `p`-norm magnitude. `p` default 2.                      |

**Binary value-based operators** (precedence ladder in §8.4):

| Symbol | Semantics              |
| ------ | ---------------------- |
| `**`   | exponentiation         |
| `*`    | multiplication         |
| `/`    | division               |
| `//`   | floor division (float) |
| `%`    | remainder              |
| `+`    | addition               |
| `-`    | subtraction            |
| `&`    | elementwise minimum    |
| `\|`   | elementwise maximum    |
| `_`    | array concatenation    |

### B.2 OK colorspace `ok<>`

OKLAB. Base `lab`. Views `lab`, `lch`. Conversions implemented in our own numba-compatible kernels; no external library on the hot path.

### B.3 Simple test space `simple<>`

A deterministic space for hand-traceable testing.

- Base `abc` (three coords each in `[0, 9]`).
- Alternative view `pqr`, related to `abc` by:
  - Forward: `p = a`, `q = (a + b) mod 10`, `r = (a + b + c) mod 10`.
  - Inverse: `a = p`, `b = (q − p) mod 10`, `c = (r − q) mod 10`.

  This is a bijection on `[0, 9]^3`.

- Vectors are floats internally; in examples each coord is integer in `[0, 9]`, so a vector displays as a 3-digit integer in `[000, 999]`.
- Mod-10 arithmetic. Binary ops `+`, `-`, `*`, `&`, `|` apply coordinatewise mod 10.

Overridden function semantics:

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

A companion **antisimple** space `antisimple<>` is the per-coord complement: simple-`abc` value `(a, b, c)` corresponds to antisimple-`abc` value `(9 − a, 9 − b, 9 − c)`, so the 3-digit display flips by `999 − abc`. Antisimple registers the same coord-system structure (`abc` base, `pqr` view) with the same forward/inverse formulas. As a distinct vector space, its coord letters do not collide with simple's.

A second companion space, **septisimple** `septisimple<>`, is a digit-mixing variant. Conversion goes through the 3-digit-integer display:

- Forward (`simple → septisimple`): `septisimple_int = (7 · simple_int) mod 1000`, where `simple_int = 100·a + 10·b + c`; decompose `septisimple_int` into hundreds/tens/ones digits.
- Inverse (`septisimple → simple`): `simple_int = (143 · septisimple_int) mod 1000` (since `7 · 143 = 1001 ≡ 1 mod 1000`); decompose into digits.

Bijection on `[0, 9]^3`. Every output digit depends on every input digit (multiplication shuffles digit weights), so converting between simple and septisimple genuinely entangles all three coords (unlike antisimple's per-coord conversion). Septisimple registers the same coord-system structure and overridden function table as simple. Worked check: simple display `123` → `7 × 123 = 861` → septisimple displays `861`; round-trip `143 × 861 = 123123 mod 1000 = 123`.

A **deterministic-sequence RNG** is also available for testing: the user supplies a list of float values, and each call to `R`, `U`, `Z`, `B` draws the next value in order.

---

## Appendix C: Worked examples

All examples use `simple<>`.

**C.1 Basic generation** — `.<.G = {I;1/2}_{1;1/2}> simple<{a=.G, b=2, c=3}>` at N=6: `I = [0,1,2,3,4,5]`; `.G = [0,1,2,1,1,1]`; result `[023, 123, 223, 123, 123, 123]`.

**C.2 Refinement segmentation** — `simple<!a!b>` on `[123, 101, 222, 212]`: `!a` partitions by `a` (already sorted by `a`, no change in element order); `!b` refines within each segment. Result `[101, 123, 212, 222]`, four singleton segments. Compare `simple<!a[!b]>`: `[!b]` resets and globally sorts by `b` → `[101, 212, 123, 222]`, one segment.

**C.3 Stride** — `simple<$@/2>` on `[101, 102, 103, 104, 105, 106]`: `$/2` strides into 3 blocks `{101,104}, {102,105}, {103,106}`; `$@/2` reverses block order → `[103, 106, 102, 105, 101, 104]`.

**C.4 Bare-letter snapshot** — `simple<{a_=a+1, b_=a+2, c_=a+3}>` on `[100, 200, 300]`: bare `a` is the input snapshot at block entry, independent of `a_`. Per element `100 → (2,3,4) = 234`. Final `[234, 345, 456]`. (If bare `a` had picked up `a_`, the result would be `[245, 356, 467]`.)

**C.5 Permutation-only** — `compile_permuter("simple<!b>")` on `[123, 101, 222, 212]`: stable ascending sort by `b` (values `2, 0, 2, 1`) → `idx = [1, 3, 0, 2]`; `arr[idx] = [101, 212, 123, 222]`.

**C.6 Coord-system switching inside a transform** — `simple<{a=1, b=0, c=0}{?{p_=p+1}}>` at N=6: base array is six `(1, 0, 0)` (display `100`). In `pqr` view: `(p, q, r) = (1, 1, 1)` (display `111`). Apply `p_ = p+1`: `(2, 1, 1)`. Convert back: `a = 2`, `b = (1−2) mod 10 = 9`, `c = (1−1) mod 10 = 0`, so abc = `(2, 9, 0)` (display `290`). Result: six copies of `290`.

---

_End of Iris Specification (Concise Edition), v0.1._
