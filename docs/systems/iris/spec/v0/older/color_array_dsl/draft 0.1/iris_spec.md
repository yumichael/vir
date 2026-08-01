---
title: Iris Language Specification
version: 0.1
status: draft
supersedes:
  - color_array_dsl_handwritten.md
  - color_array_dsl_addendum.md
  - color_array_dsl_questionnaire_v1.md … v6.md
---

# Iris Language Specification

Iris is a small, declarative DSL for generating, transforming, and reordering arrays of vectors. Its primary domain is color (arrays of colors in named colorspaces), but the language is colorspace-agnostic at the syntactic and semantic core: any vector space registered with the runtime is usable.

A program is compiled into one of three Python function shapes:

- **Generator** (`compile_generator`) — produces an array from scratch given a target length and seed.
- **Transformer** (`compile_transformer`) — transforms an input array.
- **Permuter** (`compile_permuter`) — produces an integer index array realizing a value-independent permutation of the input.

The rest of this document specifies the language. §1–§8 are the language proper. §9–§10 describe the compilation contract. §11 lists the disambiguation rules that resolve grammar choices. Appendices contain the standard registries (default RGB colorspace, OK colorspace, Simple test domain), an informal grammar sketch, and worked examples.

---

## 1. Notation conventions

In this spec, code in `monospace` is **usually** literal Iris source, but the same monospace formatting is also used for:

- English metavariable names (e.g. `inner`, `expr`, `length`) standing in for arbitrary subexpressions.
- Python-flavored pseudocode and slice notation (e.g. `arr[idx]`, `floor(ratio × length)`).
- Mathematical expressions (e.g. `[0, 9]`, `(0, 1)`, `mod 10`).

Tell which is which from context: anything that could not parse as Iris (English words, Python operators, mathematical relations) is descriptive. Italic _words_ denote metavariables in prose. Section references use §X.Y. Examples are introduced with **Example:** and worked traces with **Trace:**.

---

## 2. Lexical structure

### 2.1 Whitespace

All whitespace (spaces, tabs, newlines) is stripped before parsing. Whitespace is purely cosmetic.

### 2.2 Identifiers

Iris uses a minimal identifier alphabet:

- A **lowercase letter** (`a`–`z`) names a coordinate (within a coord system) or a sort key.
- A **capital letter** (`A`–`Z`) names a built-in function. Each capital is fixed-arity (0-ary or 1-ary) per the registry.
- A **dot-prefixed lowercase letter** (`.x`, `.y`, …) names a helper variable, scoped to its enclosing coord block or prelude definition.
- A **dot-prefixed capital letter** (`.X`, `.Y`, …) names a user-defined prelude function.

Identifiers are exactly one letter. Multi-letter names (`.FOO`), digit suffixes (`.F1`), and mixed-case (`.Fa`) are not allowed. User-defined `.X` and built-in `X` coexist; the dot prefix distinguishes them.

### 2.3 Number literals

Numbers come in three forms:

- Integer: `0`, `45`.
- Decimal: `.5` or `0.5` are both legal (leading `0` is allowed but not required). Trailing `.` is not allowed (`5.` is illegal). In contexts where only values with absolute value in `(0, 1)` are admissible (e.g. piecewise markers, ratio rotations), dropping the leading `0` is conventional and encouraged for visual neatness, but not enforced.
- Fraction: `m/n` where `m` and `n` are integer-literal digit sequences. `/` between digit sequences binds at literal-parse precedence, tighter than any binary operator. Outside a literal, `/` is the binary division operator.

The `'` prefix (§2.4) is part of the literal: `'1/2` is the literal −0.5.

### 2.4 Negation prefix `'`

`'` is the only unary-negation syntax. It applies to:

- A number literal (`'5`, `'1/2`): negates the literal.
- A coord/sort-key letter (`'a`): the same key, ordered descending.
- A function (`'F`): the function with its output negated.

There is no unary `-` operator. `-` is strictly binary.

---

## 3. Program structure

A complete program has the shape

```
[ .<prelude_decls> ] vectorspace<expr>
```

The prelude is optional. The vector-space wrap is required when any operation reads a coord value (which is true of all programs that name coord letters); for permutation-only programs whose operations never read coord values (e.g. `~`, `@`, `^3`), the wrap is optional. There is at most one prelude block at the top of a program.

### 3.1 Vector-space wrap

A wrap names a vector space and supplies its body as an expression evaluated in that space:

- `<expr>` — the default RGB colorspace.
- `ok<expr>` — the OK colorspace (OKLAB).
- `simple<expr>` — the Simple test space (see Appendix B.3).
- `name<expr>` — any registered space.

Wraps **may nest**: `simple< … ok<…> … >` is well-formed. Conversion between spaces happens at boundary crossings; no redundant round-trips.

Preludes **may not nest**.

### 3.2 Prelude

A prelude block holds a comma-separated list of definitions. Each definition is one of:

- `.F = expr` — 0-ary function (or operation, if `expr` resolves to one — see §5.2).
- `.F.x = expr` — 1-ary function with input bound to `.x`.
- `.l .op .r = expr` — custom binary operator. `.op` is a `.`-prefixed token matching some existing built-in operator symbol (`.+`, `.-`, …); the new operator inherits that symbol's precedence and associativity. The user writes `.+` — there is no `+` override at the symbol level.

The prelude block itself is delimited by `.<…>`.

Bodies may reference earlier prelude definitions; resolution is by DAG. In 1-ary or permutation-only mode, prelude bodies may reference `?` (the function input).

---

## 4. Vector spaces and coordinates

A **vector space** has a fixed-arity coordinate tuple (typically 3) and one or more **coord systems**, each a named representation. One coord system per space is the **base**: linear operations (`+`, scalar multiply) and vector-native functions (`N`, `M`) are defined natively in the base.

**Vectors are floats.** All coordinate values are represented internally as IEEE floating-point numbers (default `float64`; see §9.5). Integer-valued data — e.g. uint8 sRGB on input, the `[0, 9]` integer values in the Simple test space (§B.3), and the index arrays returned by `compile_permuter` — are converted to/from floats at vector-space boundaries, but the language itself sees only floats inside any coord-level or vector-level computation.

Each coord system **registers a triple** of single-letter coord names. Coord letters from different triples cannot mix in one coord-assignment block.

A coord letter not assigned in a block takes the colorspace-declared default (typically `0`; some letters, like `h`, have no default and must be assigned).

`c` (chroma) is readable at vector level (e.g. as a sort key) in the default colorspace, but is not assignable in any coord system that does not register `c` in its triple.

---

## 5. Functions

### 5.1 Surface

A function is one capital letter, optionally with negation `'F`, optionally with options:

```
F                       # bare
'F                      # negated output
F:o0,o1,o2:             # options
F:o0,,o2:               # blank slot uses default
F:id:                   # RNG stream identity (where applicable)
```

Options are a flat comma-separated list of literal numbers (or strings, for `:id:`); no expressions. Application is by juxtaposition: `FX` means `F` applied to `X`. No parentheses.

### 5.2 Arity and promotion

Each capital letter has fixed arity (0-ary or 1-ary) per the registry. Number literals act as both: 0-ary in initial value contexts (the constant array), 1-ary in operation contexts (scaling). In transform value context the surrounding context decides.

In **operation context**, a 0-ary function appearing in a 1-ary slot is promoted to "ignore input, return the 0-ary value." E.g. in `SZ` (operation context), `Z` is promoted; the operation generates `Z` and discards its input.

In **initial value context**, no promotion occurs.

### 5.3 Componentwise vs vector-native

The registry classifies each function as:

- **Componentwise** — applies per-coord. Works at any coord system; broadcasts at vector level.
- **Vector-native** — requires the full vector (e.g. `N` norm, `M` magnitude). Vector-level only.

Most user-facing functions are componentwise.

---

## 6. Reordering

A reorder operation rearranges the elements of an array (and may, for resequencings, change length). Reorder evaluation tracks state `(subarray_extent, segmentation)` continuously; segmentation is what determines whether a "bare" op acts whole-array or per-segment.

### 6.1 Sort keys

`!k` sorts ascending by key `k`. `'` flips to descending: `!'k` sorts descending. `!` distributes onto each following lowercase-letter-or-`'`-prefixed-lowercase-letter, then stops: `!ab'c` ≡ `!a!b!'c`.

A key is one of:

- A lowercase coord letter or `'`-coord letter.
- A helper var `.x` or `'`-helper.
- `!{expr}` — a coord-level expression as the sort key. `{expr}` must be lexically prefixed by `!`.
- `!1` / `!'1` — sort by the present (current) values, ascending / descending. **This is the only form allowed at coord level**; coord-letter sort keys are forbidden inside coord-level expressions (§7.5).

All key-based sorts are stable.

### 6.2 Non-`!` per-segment ops

Three operations are **bare** (no `!` prefix) and apply per-segment by default:

- (empty) — identity (preserve current order).
- `@` — reverse current order.
- `~` — random permutation (uses RNG, §10).

Stable sorts and `~` both respect segment boundaries when applied per-segment.

### 6.3 Wrappers

Three bracket forms wrap an inner reorder/operation expression:

- `[inner]` — resets to whole-subarray as one segment, runs `inner`, leaves a single whole segment.
- `(inner)` — runs `inner` per segment; result is the concatenation of per-segment outputs, segmentation is the concatenation of per-segment post-segmentations.
- `[(inner)]` — treats segments themselves as objects; runs `inner` on the segment list (e.g. `[(@)]` reverses the order of segments).

### 6.4 Blocking and stride

These ops redefine segmentation, ignoring prior structure:

- `#n` — consecutive blocks of size `n`.
- `#/n` — `n` consecutive blocks of equal size (input length divisible by `n`).
- `$n` — strided blocks: `order[0::n]`, `order[1::n]`, …, `order[n-1::n]`.
- `$/n` — `n` strided blocks of equal size (so `$/2` on length 6 has stride 3; blocks `{0,3}, {1,4}, {2,5}`).

**Intergroup variants** combine blocking with a per-block-list operation: `#~n` ≡ `#n[(~)]`, `#@n` ≡ `#n[(@)]`, etc.

### 6.5 Rotation

`^n` rotates left by integer `n`. `^m/n` and `^.f` rotate by ratio (must resolve to integer index). `^'` after the `^` reverses direction: `^'3` rotates right by 3.

Rotation **resets segmentation** to one whole segment. (Per-segment rotation is achieved with `(^…)`.)

### 6.6 Piecewise

`[op0;n1;op1;n2;…;n_k;op_k]` (or, in value context, `{v0;n1;v1;…;n_k;v_k}`) has `k+1` slots separated by `k` numeric **markers**. Each `n_i` is a **cumulative prefix endpoint**: `op_i` operates on the slice ending at index `n_i`, beginning at the previous endpoint (or 0). The trailing slot's endpoint is implicit (= length).

Markers must be strictly increasing along the chain. After this op, segmentation is exactly the slices defined by the markers.

A marker may be:

- An integer (absolute index).
- A ratio `m/n` ∈ (0, 1) or decimal `.f` ∈ (0, 1) (must resolve to an integer index).
- `'`-prefixed integer (complement: `length - n`).

A slot may be empty (`[t0;5;]` or `[;5;t1]`) — the empty slot is identity.

**Example:** `[!a;3;@]` on length-6 input applies `!a` to the first 3 elements and reverses the last 3.

**Example (value context):** `{1;1/3;2;2/3;3}` ≡ `{1;1/3}_{2;1/3}_{3;1/3}`.

A piecewise group and explicit `_` concatenation may not be mixed at the same level — pick one form.

### 6.7 Resequencing

A **resequence** body produces a new array out of an existing one by selecting items by index. Wrapped in one of three delimiters:

- `[reseq]` — resequences elements of the whole subarray.
- `(reseq)` — resequences each segment independently.
- `[(reseq)]` — resequences the segment list (segments as objects).

Body terms (comma-separated):

- Integer index: `0`, `3`, `'1` (last).
- Fractional index: `1/2`, `.5` — the index is `floor(ratio × length)`, but the unrounded value `ratio × length` itself must already be an integer (i.e. no information is lost in flooring). Otherwise it is a compile/runtime error.
- Slice: `start:stop` (Python semantics, stop exclusive). Either endpoint optional. Endpoints may be integer, fractional, or `'`-prefixed (with the same exact-integer requirement on fractional endpoints).
- `*` — random index, with replacement (one draw per `*`).
- `+` — random index, without replacement (the set of all `+` terms is a uniform random sample without replacement).

Repetition is permitted (`1,1,1`). Items not referenced are **dropped**. The output length need not match the input length.

In strict reordering contexts (e.g. permutation-only API), only resequences provably equivalent to a permutation of `[0..N-1]` are accepted (see §9.3).

### 6.8 Segmentation state model

The segmentation effects of every reorder construct, summarized:

| Construct                | Segmentation after                                                         |
| ------------------------ | -------------------------------------------------------------------------- |
| Initial state            | one whole segment                                                          |
| `!k`                     | refines: each segment is subdivided into `k`-tie sub-segments              |
| `@`, `~`, `!…` bare      | per-segment; structure preserved (`~`) or refined (`!…`)                   |
| `[inner]`                | one whole segment                                                          |
| `(inner)`                | concatenation of per-segment post-segmentations                            |
| `[(inner)]`              | the segment list as resequenced                                            |
| `#n`, `#/n`, `$n`, `$/n` | redefined to those blocks/strides                                          |
| `#~n`, `#@n`, …          | redefined to blocks/strides, then per-segment-list reorder applied         |
| `^…` rotation            | resets to one whole segment                                                |
| Piecewise                | the slices defined by the markers                                          |
| `[reseq]`                | one whole segment                                                          |
| `(reseq)`                | concatenation of per-segment outputs (each segment one whole sub-segment)  |
| `[(reseq)]`              | resequenced segment list                                                   |
| `\`, `\\`                | resets to one whole segment                                                |

### 6.9 Chain operators

- `\` joins **units** into **terms** (higher precedence; sequential apply).
- `\\` joins **unit expressions** into **expressions** (lower precedence; sequential apply across full unit expressions).

Both reset segmentation.

---

## 7. Generation and transformation

Iris distinguishes between **value context** (where an expression produces an array) and **operation context** (where an expression produces an operation applied to an implicit input). The same syntactic construct can mean different things in different contexts; the surface grammar uses paired delimiters to signal which:

- Value-context grouping uses `{…}`.
- Operation-context grouping uses `[…]`.
- `(…)` is reserved for per-segment application and resequencing.

### 7.1 Initial-value coord blocks

A **coord-assignment block** `{a=expr_a, b=expr_b, …}` declares the coords of an array. Each `expr_i` is a coord-level value expression evaluating to a 1-D coord array. Rules:

- Letters must come from a single registered triple in the active coord system.
- The author **must write assignments in an order that already satisfies the dependency DAG of output coords plus helper vars `.x`, `.y`, …**. Implementations evaluate strictly left-to-right; if a left-to-right reading would reference a name not yet defined, that is a compile error. (This rule means the user controls evaluation order explicitly, so there is no surprising reordering.)
- No coord letter or helper var may be redefined within a scope.
- No self-reference: `{a = … a …}` (referencing `a` inside its own RHS) is a compile error.
- Unassigned coords take their declared default.

### 7.2 Concatenation `_`

Two equivalent surface forms exist for piecewise initial-value generation:

- **Explicit `_` chain**: `{v0;len0}_{v1;len1}_…` — each piece is `{v;len}`; pieces are joined by `_`.
- **Piecewise shortcut**: `{v0;n1;v1;n2;…;n_k;v_k}` — same cumulative-prefix-endpoint convention as §6.6. Trailing slot is the remainder.

Forms cannot be mixed at the same level.

Length-marker rules:

- Positive integer: absolute count/index.
- `'`-prefixed positive integer: complement count.
- Ratio in (0, 1): fractional length; must resolve to an integer.

**Fixed-length regime** — if any segment's marker is an integer, all must be integer or `'`-integer, and they must sum to the target length exactly.

**Ratio regime** — all markers are ratios; the emitter picks the smallest target length compatible with all ratios (LCM of denominators), propagated upward.

In transform value context and operation context, `_` is plain concatenation; lengths are inherited from the inputs and need not be specified.

`_` is permitted at the top level of 1-ary mode without an enclosing `[…]` or `{…}` wrapper.

`_` is strictly a binary infix; `_` does not appear in piecewise tail position or as a literal.

### 7.3 Brace taxonomy

There are four lexically distinct uses of `{…}`:

1. **Vector-level transform** — used as a postfix on a value or operation: `input{?…}`. The body is a vector-value expression that involves `?`. Counts as one transform level for `?`/`??` (§7.5).
2. **Coord-assignment block (initial value)** — `{a=…, b=…, …}` or `{.x=…, a=…}`. Generates an array. Not a transform.
3. **Coord-redefinition block** — `{a_=…, b_=…, …}` (or longer underscores). Used as a postfix transform on a vector array. Counts as one transform level for `?`/`??`.
4. **Coord-level transform** — `{?…}` where `?` is a coord array. Used inside the RHS of `{a_=…}` or as part of a coord-level operation expression. Counts as one transform level for `?`/`??`.

A fifth use, **value grouping** — bare `{expr}` wrapping a value sub-expression for grouping or piecewise — does **not** count as a transform; it is a grammar-level grouping only. `?`/`??` skip past it.

### 7.4 Coord-redefinition transforms

Inside `{a_=expr_a, b_=expr_b, …}`:

- The bare letters `a`, `b`, `c`, … denote **input snapshots** at block entry — equivalent to `?a`, `?b`, … in this context. The bare form is preferred.
- The `_`-suffixed letter `a_` denotes the freshly redefined `a` (per the DAG of intra-block dependencies).
- Bare letters never refer to redefined `_`-suffixed values; they are always the input snapshot.
- A redefinition may reference earlier redefinitions in the same block by their `_`-suffixed name: `b_ = a_ + 1` reads the redefined `a`.
- The final value of a coord is the longest-`_`-suffixed redefinition.
- A transform body must contain at least one bare-letter reference, one `?`-bearing reference, or one coord redefinition; an empty/no-op body is a compile error.

The same DAG/no-self-reference rules from §7.1 apply.

### 7.5 Transform input accessors `?`, `??`, …

`?` and its repetitions count **enclosing transform braces only**, walking outward from the use site, skipping value-grouping braces and initial-value coord blocks.

- `?` — input to the immediate enclosing transform.
- `??`, `???`, … — input one, two, … levels further out.
- The **shape of `?`** depends on the enclosing transform: vector array (variety 1) or coord array (variety 4 / coord-redef body).
- **Coord extraction**: `?a`, `??a`, … extract the `a` coordinate of the corresponding `?` — only valid when that `?` is a vector array.
- **Bare letters at coord level** are the preferred form for input-coord access: `a` ≡ `?a` inside any coord-level block, with the snapshot semantics of §7.4. `?a` (verbose) is permitted.
- **Length-changing operations** between `?` levels require the user to re-align lengths before combining; the emitter enforces compatibility.
- **Depth-exceeding references** are a compile error.

`{?}` is a valid identity transform.

**Top-level `?`**:

- 0-ary mode: `?` at the top level is a compile error.
- 1-ary and permutation-only mode: `?` at the top level refers to the function input.

**Trace** — `simple<{a=1,b=0,c=0}{?{a_=a+1}{a_=??a+2}}>`:

- `{a=1,b=0,c=0}` (initial-value coord-assignment): not a transform, not counted.
- `{?{a_=a+1}{a_=??a+2}}` (vector-level transform): body is the vector-value expression `?{a_=a+1}{a_=??a+2}` — take `?` (the base array), apply coord-redef `{a_=a+1}`, then coord-redef `{a_=??a+2}`.
- Inside `{a_=??a+2}`: `??` skips past the inner coord-redef (level 1) to the vector-level transform (level 2), whose input is the base array. `??a` = base `a` = 1.
- Result: `a_ = 1 + 2 = 3` per element → `[300, 300, …, 300]`.

### 7.6 Postfix transforms

A vector-level transform `{?…}` is a postfix unary operator on its left operand. Composition is by juxtaposition: `input{?…}{?…}` applies left-to-right.

A piecewise transform is `input{trans0;n1;trans1;…;n_k;trans_k}` with the same cumulative-prefix-endpoint convention as §6.6.

### 7.7 Colorspace switching inside a transform

When `colorspace<…>` appears inside a transform body, the `?` input is converted to the new colorspace at the switch and converted back on exit. The emitter tracks the active coord system and inserts conversions only at boundary changes — never redundantly.

Vector-space wraps may nest (§3.1).

### 7.8 No coord-letter sort keys at coord level

Inside a coord-level expression (the RHS of `{a=…}` or `{a_=…}`, the body of `!{…}` at coord level, or any coord-level operation expression), only `!1`, `!'1`, the bare per-segment ops (empty / `@` / `~`), and structural reorder ops are allowed as reorderings. Coord-letter sort keys (`!a`, `!{a+b}`, …) are forbidden at coord level; they are valid only at vector level.

Rationale: a coord-level expression manipulates a single 1-D coord array; "sort by `a`" is meaningless when the expression _is_ the `a` array.

---

## 8. Unified value/operation syntax

Iris programs are built up from **units**, **terms**, and **expressions** using two chain operators (§6.9). Both **operation** and **value** flavors exist; the surrounding context picks the flavor.

### 8.1 Operation flavor

- A unit is `functions postfix-ops` (either may be empty). `functions` is a juxtaposed sequence of capitals or numeric-literal scalings.
- `\`-joined units form a term.
- Terms joined by binary value-based operators form a unit-expression. Grouping inside a unit-expression uses `[…]`.
- `\\`-joined unit-expressions form an expression. An entire expression may be wrapped in `[…]` to act as a postfix operator (and may then be prefixed by functions for another unit).

**Evaluation order within a single unit (potentially surprising).** Inside `functions postfix-ops`:

- Function juxtaposition associates **right-to-left**: in `SQF`, the rightmost function applies first, so the unit means "apply `F`, then `Q`, then `S`." This matches the mathematical reading `S(Q(F(x)))`.
- Postfix operations associate **left-to-right**: in `... !a@~`, the leftmost postfix applies first.

So within a unit, you read functions right-to-left up to the value/operation seed, then read postfix ops left-to-right out from the seed. This split is the only place in Iris where adjacent constructs are evaluated in opposite directions.

### 8.2 Value flavor

The value flavor mirrors the operation flavor's four-level structure (unit / term / unit-expression / expression), with the differences listed below. Each level corresponds to its operation-flavor counterpart.

- **Value unit**: `functions value postfix-ops`. The new ingredient is the **value seed** in the middle, which may be:
  - a 0-ary function (capital letter or number literal acting as a constant array), or
  - `{value-expr}` — a parenthesized value expression.

  `functions` (a juxtaposed sequence of 1-ary capitals and/or numeric scalings) and `postfix-ops` are optional, just as in the operation flavor; the value seed is the only mandatory ingredient.

- **Value term**: `\`-joined units. **The first unit of the term must be a value unit**; later units in the chain may be plain operation units (since by then there is already a value flowing through the chain).

- **Value unit-expression**: value terms joined by binary value-based operators (§8.3). **Grouping inside a value unit-expression uses `{…}` (not `[…]`)** — this is the syntactic marker that distinguishes value context from operation context. The body inside `{…}` is itself a value expression.

- **Value expression**: `\\`-joined unit-expressions. **The first unit-expression in the chain must be a value unit-expression** (i.e. starts with a value unit at its head); subsequent slots in the chain may be plain operation unit-expressions. A value expression is the form that ultimately specifies the output of an Iris program.

The same right-to-left function / left-to-right postfix evaluation order from §8.1 applies inside each unit. Across `\` and `\\` chains, application is always left-to-right.

### 8.3 Operator precedence

The full precedence ladder, high → low:

```
function juxtaposition / postfix-ops              (inside a single unit; see §8.1)
\           (term-level chain: joins units into terms)
**          (right-associative)
* / // %
+ -
&
|
_                                                 (concatenation)
\\          (expression-level chain: joins unit-expressions into expressions; lowest)
```

Within the binary value-based operator block: all are left-associative except `**`, which is right-associative; `&` (elementwise minimum) binds tighter than `|` (elementwise maximum); `_` (concatenation) is the lowest of the value-based operators.

The chain operators `\` and `\\` bracket the binary operators on **both** sides:

- `\` is **tighter** than every binary value-based operator. Units are first joined by `\` into terms; the binary operators then combine terms into unit-expressions. So in `A \ B + C \ D`, the term `A \ B` and the term `C \ D` are formed first, and `+` then combines them.
- `\\` is **looser** than every binary value-based operator. Binary operators first combine terms into unit-expressions; `\\` then chains those unit-expressions. So in `A + B \\ C + D`, the unit-expression `A + B` and the unit-expression `C + D` are formed first, and `\\` then sequences them.

Grouping (`[…]` for operation context, `{…}` for value context) overrides this as usual.

---

## 9. Compilation APIs

Three top-level compile entry points produce numba-compatible Python functions.

### 9.1 `compile_generator(dsl_string)` — 0-ary

Signature: `(length: int, seed: int) → vector_array`.

The DSL body is generative (no `?` at top level). Length is **target-driven**: the emitter computes `length_base` as the LCM of divisibility constraints (blocking, stride, fixed-length concat, length-changing resequencing) propagated **backward** from the target. The caller's `length` must be a multiple of `length_base`; the function checks this on entry.

Compiled-function metadata: `f.length_base : int`.

### 9.2 `compile_transformer(dsl_string)` — 1-ary

Signature: `(input_array: vector_array, seed: int) → vector_array`.

The DSL body is an operation expression applied to the implicit input; `?` at top level refers to the input. The body acts semantically as if wrapped in a top-level `[…]` — top-level piecewise notation `[op0;n;op1;…]` is allowed; bare `op0;n;op1` (without brackets) is forbidden.

Length is **forward-facing**: input length determines the start, and operations propagate length forward. Length-changing ops (concat, fixed-length piecewise, length-changing resequencing) are allowed; their output length is computed from the input. The only divisibility constraints are those imposed by operations that read divided segments of the input (e.g. `#/3` requires input length divisible by 3).

Compiled-function metadata: `f.input_length_base : int` (LCM of input-side divisibility constraints; `1` if there are none).

To write a transform-value expression at top level (rather than a bare operation), wrap it explicitly in `{…}`: `simple<{a_=a+1}>` is a transform-value `{a_=a+1}` applied to the implicit input.

### 9.3 `compile_permuter(dsl_string)` — permutation-only

Signature: `(input_array: vector_array, seed: int) → int_array`.

Returns an integer index array `idx` of length `N` (input length) such that the equivalent transformer would produce `arr[idx]` for any input `arr`. The input array itself is required (not just its length) because sort-key reorder ops (`!a`, etc.) read coord values from the input to determine the resulting permutation.

The semantic pass enforces compile-time **permutation purity**:

**Allowed**: all reorder ops in §6 (sort keys, bare ops, blocking, stride, intergroup variants, rotation, piecewise of permutation-valid pieces, chain operators); resequencing only when provably a permutation of `[0..N-1]`; vector-space switching `vectorspace<…>` (for coord-letter disambiguation across spaces); `~` (always a permutation).

**Forbidden**: coord-assignment blocks `{a=…}`; coord-redefinition blocks `{a_=…}`; concatenation `_`; 1-ary value functions (`D`, `H`, `T:n:`, …); length-changing resequencing.

A resequence is "provably a permutation" iff it has length exactly `N`, every term resolves to a distinct integer in `[0, N)`, and contains no `*` (random-with-replacement). `+` (random-without-replacement) terms count toward length; `+,+,…,+` of length `N` is a permutation. Fractional and slice terms are accepted when they resolve (compile-time if length is known, runtime otherwise) to a permutation: e.g. `(.4:.6,:.4,.6:)` is a valid per-segment permutation.

The vector-space wrap is **optional** for permutation-only programs whose operations never read a coord value (e.g. just `~`, `@`, `^3`).

### 9.4 Length propagation summary

| API           | Length determined by | Constraint propagation | Caller-facing metadata |
| ------------- | -------------------- | ---------------------- | ---------------------- |
| Generator     | caller (`length`)    | backward (LCM)         | `length_base`          |
| Transformer   | input array          | forward                | `input_length_base`    |
| Permuter      | input array          | forward                | `input_length_base`    |

### 9.5 Dtype parameters

Each compiled function has two dtypes set at code generation time:

- `count_dtype` — integer type for counters, lengths, indices. Default `int64`.
- `value_dtype` — floating type for vector coordinates. Default `float64`.

These are **not** runtime arguments; choosing `float32`/`int32` produces a different compiled function.

---

## 10. RNG

### 10.1 Stream identity

The primitive RNG is **SplitMix64**, a counter-based generator deterministic in `(seed, stream_id, index)`. Each random-using construct in the program has a stable stream identity:

- If the construct has a `:id:` option (e.g. `R:id:`, `~:id:`), that id pins the stream.
- Otherwise the emitter assigns a stable syntactic hash of the call site, so cosmetic edits don't change the stream.

### 10.2 Per-call independence across N

There is no cross-N coherence. Two calls of the same compiled function with different array lengths produce independent random patterns. There is no attempt to make the i-th draw at N=10 match anything specific at N=100, and no proportional-position rule.

### 10.3 Random primitives

`R`, `U`, `Z`, `B` (registry-defined random functions) and `~` (random reorder) all draw from the same RNG mechanism. The resequencing terms `*` and `+` are RNG-driven (§6.7).

---

## 11. Disambiguation rules

The grammar is unambiguous after whitespace stripping. The following rules resolve cases that would otherwise have two valid parse trees.

### 11.1 Bracketed singleton: op-wrap by default

`[X]` and `(X)` always parse as a wrapper around an operation expression, not as a single-element resequence. To denote a single-element resequence, use a trailing comma: `[1,]`, `(1,)`. Multi-element resequences `[1,2]` and `(1,2)` are unambiguous (the `,` distinguishes them from any operation expression).

### 11.2 `/` between digit sequences

`/` joins two adjacent digit sequences into a fractional literal at literal-parse precedence. `1/2` is the literal 0.5. `/` with at least one non-digit operand is the binary division operator: `1/I` is integer literal divided by `I`. `(1)/(2)` is binary division.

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

transform      ::= "{" coord_assign_list "}"                           # initial value
                 | "{" coord_redef_list "}"                            # redef transform
                 | "{" "?" expr "}"                                    # vector-/coord-level

functions      ::= ( CAP options? | NUMBER )*
options        ::= ":" opt_list ":"
binop          ::= "**" | "*" | "/" | "//" | "%" | "+" | "-" | "&" | "|" | "_"
NUMBER         ::= "'"? ( int | decimal | fraction )
fraction       ::= int "/" int
```

This is a sketch — actual implementation uses an Earley parser with a more permissive grammar, with the semantic pass enforcing context-sensitive choices. Disambiguation rules from §11 apply.

---

## Appendix B: Standard registries

### B.1 Default colorspace `<>`

Standard RGB, range `[0, 1]` per coordinate. Base coord system: linear `rgb` (converted on ingest from uint8 sRGB). View coord systems: `rgb`, `hsv`, `htl`. Chroma `c` is readable in any expression but assignable only in coord systems that register it.

**Coord letters and defaults.**

| Letter | Meaning                          | Coord systems registering it | Default |
| ------ | -------------------------------- | ---------------------------- | ------- |
| `r`    | red                              | `rgb`                        | 0       |
| `g`    | green                            | `rgb`                        | 0       |
| `b`    | blue                             | `rgb`                        | 0       |
| `h`    | hue                              | `hsv`, `htl`                 | none (must be assigned) |
| `s`    | saturation (HSV)                 | `hsv`                        | 0       |
| `v`    | value (HSV)                      | `hsv`                        | 0       |
| `t`    | saturation (HSL)                 | `htl`                        | 0       |
| `l`    | lightness (HSL)                  | `htl`                        | 0       |
| `c`    | chroma                           | (read-only; not assignable here) | 0  |

The HSL view is named `htl` and uses `t` for its saturation rather than `s`, because HSV's saturation and HSL's saturation are different quantities — both letters live in the default colorspace simultaneously, so `s` and `t` had to be distinct letters. (`t` is therefore an Iris-specific naming choice, not a standard color-science letter.)

**Standard-domain functions.** Each entry shows the symbol, arity (0-ary or 1-ary; `:opts:` lists named options with defaults), classification (componentwise vs vector-native), and semantics. Componentwise functions broadcast independently across coords; vector-native functions require the full vector.

_0-ary functions_ (constant arrays of the target length):

| Symbol      | Class | Semantics                                                                              |
| ----------- | ----- | -------------------------------------------------------------------------------------- |
| `I`         | comp. | Closed linear ramp `[0, 1/(N−1), 2/(N−1), …, 1]` (i.e. `numpy.linspace(0, 1, N)`).     |
| `J`         | comp. | Right-open linear ramp `[0, 1/N, 2/N, …, (N−1)/N]` (`linspace(0, 1, N, endpoint=False)`). |
| `O`         | comp. | Both-open ramp: `[0, 1]`-spaced as if `N+2` then dropping both endpoints.              |
| `R:id:`     | comp. | i.i.d. uniform on `[0, 1)`. `:id:` pins the RNG stream (§10).                          |
| `U:id:`     | comp. | i.i.d. uniform on `(−1, 1)` (rejection sampling on `[0, 1)`, then scaled and shifted). |
| `Z:id:`     | comp. | i.i.d. standard normal.                                                                |
| `B:id;p:`   | comp. | i.i.d. Bernoulli with success probability `p` (default `0.5`).                         |

_1-ary functions, waveforms_ (period 1, amplitude 1):

| Symbol     | Class | Semantics                                                                                              |
| ---------- | ----- | ------------------------------------------------------------------------------------------------------ |
| `S`        | comp. | Sine of period 1: `sin(2π x)`.                                                                         |
| `Q:duty:`  | comp. | Square wave of period 1, amplitude 1. Transitions from `−1` to `+1` at `0`; stays `+1` until dropping to `−1` at `duty`. With `duty = 0.5` (default) the function is odd except at the discontinuities, which take the right-hand value. |
| `W:rise:`  | comp. | Sawtooth of period 1, amplitude 1. Value `0` at `0`, rising to `+1` over fraction `rise` of the period, then falling back. With `rise = 0.5` (default) the function is odd. At `rise = 0` or `1`, the discontinuity carries value `0`. |

_1-ary functions, noises_ (semantics intentionally underspecified — implementation-defined within these contracts):

| Symbol                       | Class | Semantics                                                                            |
| ---------------------------- | ----- | ------------------------------------------------------------------------------------ |
| `X:id;octaves,persistence:`  | comp. | Simplex / fBm noise, optionally combined across octaves with the given persistence. |
| `F:alpha:`                   | comp. | FFT / spectral noise with spectral exponent `alpha`.                                |

_1-ary functions, shaping_:

| Symbol  | Class | Semantics                                       |
| ------- | ----- | ----------------------------------------------- |
| `A`     | comp. | Absolute value: `|x|`.                          |
| `E`     | comp. | `exp(x)`.                                       |
| `L`     | comp. | `log(x)`.                                       |
| `G`     | comp. | Gate: `1` if `x ≥ 0` else `0`.                  |
| `T:a:`  | comp. | Translation: `x + a`. `a` is required.          |
| `Y`     | comp. | Negate: `−x`.                                   |
| `V`     | comp. | One-minus: `1 − x`.                             |
| `H`     | comp. | Half: `0.5 x + 0.5` (maps `[−1, 1]` to `[0, 1]`). |
| `D`     | comp. | Double: `2 x − 1` (maps `[0, 1]` to `[−1, 1]`).   |
| `K`     | comp. | Constant `1` (ignores its input).               |

_1-ary functions, nonlocal_:

| Symbol | Class | Semantics                              |
| ------ | ----- | -------------------------------------- |
| `C`    | comp. | Count: returns the array length, broadcast. |
| `P`    | comp. | Sum of the input array elements, broadcast. |

_1-ary functions, vector-native_:

| Symbol  | Class         | Semantics                                                  |
| ------- | ------------- | ---------------------------------------------------------- |
| `N:p:`  | vector-native | Per-element `p`-norm-normalized vector. `p = 2` by default. |
| `M:p:`  | vector-native | Per-element `p`-norm magnitude. `p = 2` by default.         |

**Standard binary value-based operators.** All operators apply elementwise across the operand arrays except `_` (concatenation, which joins arrays end-to-end). Precedence ladder is in §8.3; semantics:

| Symbol | Semantics                          | Notes                                |
| ------ | ---------------------------------- | ------------------------------------ |
| `**`   | Exponentiation (float power).      | Right-associative.                   |
| `*`    | Multiplication.                    |                                      |
| `/`    | Division (float).                  |                                      |
| `//`   | Floor division (still float-typed).|                                      |
| `%`    | Remainder (Python semantics).      |                                      |
| `+`    | Addition.                          |                                      |
| `-`    | Subtraction.                       | Strictly binary; no unary `−` exists. |
| `&`    | Element-wise minimum.              | Tighter than `\|`.                    |
| `\|`   | Element-wise maximum.              |                                      |
| `_`    | Array concatenation (end-to-end).  | Lowest precedence; see §7.2.         |

### B.2 OK colorspace `ok<>`

OKLAB. Base coord system: `lab`. View coord systems: `lab`, `lch`. Coordinate conversions (between `lab` and `lch`, and between `lab` and the default sRGB base) are implemented in our own numba-compatible kernels, not by an external library. This keeps every coord-system boundary inside the JIT-compiled hot path.

### B.3 Simple test space `simple<>`

A deterministic space for hand-traceable testing.

- Coord systems:
  - `abc` (**base**), three coords each in `[0, 9]`.
  - `pqr` (**alternative view**) related to `abc` by the cumulative-sum transformation:
    - **Forward (`abc → pqr`)**:
      - `p = a`
      - `q = (a + b) mod 10`
      - `r = (a + b + c) mod 10`
    - **Inverse (`pqr → abc`)** (the differences):
      - `a = p`
      - `b = (q - p) mod 10`
      - `c = (r - q) mod 10`

  This pair is a bijection on `[0, 9]^3`. (Note: the v5 addendum proposed `p = (10 - b - c) mod 10` and analogues, but that map is 2-to-1 over `[0, 9]^3` — the kernel contains the constant shift `(5, 5, 5)` — so it cannot serve as an invertible coord system. The cumulative-sum form supersedes it.)

- Vectors are stored internally as 3-tuples of floats. In all examples, however, the values per coordinate are kept as integers in `[0, 9]`, so each vector is unambiguously displayed as a 3-digit integer `abc ∈ [000, 999]` (or `pqr ∈ [000, 999]` in the alternative view).
- All arithmetic is mod-10 (wrapping). Binary operators `+`, `-`, `*`, `&`, `|` apply coordinatewise mod-10.
- Functions overridden:

| Function | Semantics                              |
| -------- | -------------------------------------- |
| `A`      | mirror: `x if x ≤ 5 else 10−x`         |
| `C`      | `len(array) mod 10` (per coord)        |
| `D`      | double: `(2x) mod 10`                  |
| `E`      | `(2**x) mod 10`                        |
| `H`      | half: `x // 2`                         |
| `I`      | integer linspace `[0, 1, …, (N−1) mod 10]` |
| `K`      | constant 1                             |
| `L`      | bit length of `x`                      |
| `M`      | `(a+b+c) mod 10` (vector-native)       |
| `P`      | per-coord sum across length, mod 10    |
| `T:y:`   | translation: `(x+y) mod 10`            |
| `Y`      | negate: `(10−x) mod 10`                |

A companion **antisimple** space `antisimple<>` is the per-coord complement of simple: a vector with simple-`abc` value `(a, b, c)` has antisimple-`abc` value `(9 − a, 9 − b, 9 − c)` (so the 3-digit integer display flips by `999 − abc`).

Antisimple registers the same two coord-system names as simple — `abc` (base) and `pqr` (alternative view) — with the same forward/inverse formulas linking them. Because antisimple is a distinct vector space, its coord letters do not collide with simple's even when both are in scope; conversion happens at vector-space wrap boundaries (see §3.1, §7.7). All mod-10 arithmetic and overridden functions in §B.3 apply identically inside antisimple.

A **deterministic-sequence RNG** is also available for the Simple space: the user supplies a list of float values, and each call to a generator function (`R`, `U`, `Z`, `B`) draws the next value in order. This permits exact tracing of stochastic operations.

---

## Appendix C: Worked examples

All examples use `simple<>` for traceability.

### C.1 Basic generation

`.<.G = {I;1/2}_{1;1/2}> simple<{a=.G, b=2, c=3}>` at N=6.

`I = [0,1,2,3,4,5]`. `.G = {I;1/2}_{1;1/2} = [0,1,2,1,1,1]`. With `b=2`, `c=3`: `[023, 123, 223, 123, 123, 123]`.

### C.2 Refinement segmentation

`simple<!a!b>` on input `[123, 101, 222, 212]`.

`!a` partitions by `a`: segments `{123, 101}` (a=1), `{222, 212}` (a=2). Sorted by a is already ascending so order unchanged. `!b` refines each segment by b within: segment 1 → `[101, 123]`, segment 2 → `[212, 222]`. Final: `[101, 123, 212, 222]`. Segments: four singletons.

Compare `simple<!a[!b]>`: `!a` then `[!b]` resets to whole-subarray; `!b` sorts globally by b. Final values `[101, 212, 123, 222]`; one whole segment.

### C.3 Stride

`simple<$@/2>` on `[101, 102, 103, 104, 105, 106]`.

`$/2` strides into 3 blocks of 2: `{101,104}`, `{102,105}`, `{103,106}`. `$@/2` reverses block order: `{103,106}`, `{102,105}`, `{101,104}` → `[103, 106, 102, 105, 101, 104]`.

### C.4 Bare-letter snapshot

`simple<{a_=a+1, b_=a+2, c_=a+3}>` on `[100, 200, 300]`.

Bare `a` is the input snapshot at block entry — independent of `a_`'s redefinition. Per element: `100` → `(2,3,4)` = `234`. Final: `[234, 345, 456]`.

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

The point: `pqr<…>` is **not** its own vector space — `pqr` is a coord-system view inside `simple<>`. Wrap nesting only applies to true vector spaces (`simple<…ok<…>…>` is legal; `simple<…pqr<…>…>` is not). Switching to `pqr` inside a transform is done by reading/writing `p`, `q`, `r` as coord letters (the emitter triggers the conversion); there is no `pqr<…>` syntax.

---

_End of Iris specification, v0.1._
