---
title: Iris Language Specification
version: 0.1
status: draft
---

# Iris Language Specification

## Overview

Iris is a small, declarative DSL for generating, transforming, and reordering arrays of vectors. Its primary intended domain is color (arrays of colors in named color spaces), but the language is agnostic to such interpretation at the syntactic and semantic core. Any **domain** implementation can be **bound** to the core language features to instantiate an Iris **environment**. A domain comprises **vector spaces**, each of which has one or more **coord systems** and a **registry** of functions-and-operators **definition bindings**. The arrays of vectors inputs or outputs are tagged with information on what vector space its coordinates are based on.

A program written in Iris compiles to one of three Python function shapes:

- **Generator** — `compile_generator(dsl_string)` produces `(length: int, rng_key: int) → vector_array`. Use this when you want to synthesize an array from scratch.
- **Transformer** — `compile_transformer(dsl_string)` produces `(input_array: vector_array, rng_key: int) → vector_array`. Use this when you have an input array and want to rearrange or modify it.
- **Permuter** — `compile_permuter(dsl_string)` produces `(input_array: vector_array, rng_key: int) → int_array`. Use this when you specifically want a permutation of the input expressed as an index array; the compiler statically guarantees the program is permutation-pure.

There is another API `determine_function(dsl_string)` that returns an enum giving information on which of the three main APIs the string is compatible with.

One of the goals of Iris is to be able to encode generated arrays as filenames in a human-readable way. This is possible with an appropriate Unicode mapping of Iris source; Iris source itself consists of only standard ASCII characters. The filename Unicode mapping is not part of the spec but is probably exposed as part of the actual implementation.

The rest of this document is the language specification proper. Sections §1–§9 are normative: §1–§2 cover lexical structure, §3–§5 cover program structure / vector spaces / functions, §6–§7 cover the two main sublanguages (reordering and generation/transform), §8 covers the unified value/operation syntax, and §9 covers compilation. §10 specifies the RNG. §11 lists the disambiguation rules that resolve grammar choices. Appendices contain an informal grammar sketch, the v0 standard domain registries, and worked examples.

---

## 1. Notation conventions

Code in `monospace` is usually literal Iris source, but the same monospace formatting in this document is also used for:

- English metavariable names standing in for arbitrary subexpressions: e.g. `inner`, `expr`, `length`, `idx`.
- Semantic hints like `…`.
- Python-flavored pseudocode and slice notation: e.g. `arr[idx]`, `len(arr)`, `numpy.linspace(0, 1, N)`.
- Mathematical notation: e.g. `[0, 9]`, `(0, 1)`, `mod 10`.

You can tell which is which from context: anything that could not parse as Iris source (English words, Python operators, mathematical relations) is descriptive prose dressed up in monospace for legibility.

Frequently, technical terms with a specific meaning in Iris are **bolded** where they are one of the focus items in a section. This mostly only happen when the term is first used in the section/subsection, but actual usage is haphazard; however when you do see a bolded word you can very likely infer it's an Iris-specific technical term and you would find it helpful to search for variants of bolded terms across this document to gain more information about it. Beware — bolded terms may change form, e.g. get hyphenated when used as adjectives, turned into verbs/nouns, or made plural/singular.

Section references use §X.Y.

---

## 2. Lexical structure

### 2.1 Whitespace

All whitespace (spaces, tabs, newlines) is stripped before parsing. Whitespace is purely cosmetic; the parser sees no whitespace at all.

This rule means a single canonical form exists per program. Two surface forms differing only in whitespace must produce identical parses. As a consequence, whitespace cannot be used to disambiguate (§11.3).

### 2.2 Identifiers

Iris uses an intentionally minimal identifier alphabet. Except vector space names, every identifier is exactly one letter.

- A lowercase letter (`a`–`z`) names a coordinate (within a coord system) or a sort key.
- A capital letter (`A`–`Z`) names a built-in function. Each capital is fixed-arity (0-ary or 1-ary) per the function registry.
- A dot-prefixed lowercase letter (`.x`, `.y`, …) names a helper value, scoped to its enclosing block.
- A dot-prefixed capital letter (`.X`, `.Y`, …) names a user-defined helper function, also scoped to its enclosing block.

Identifiers are exactly one letter. Multi-letter names (`.FOO`), digit suffixes (`.F1`), and mixed-case (`.Fa`) are not legal. User-defined `.X` and built-in `X` coexist — the dot prefix distinguishes them.

### 2.3 Number literals

Numbers come in three forms:

- Integer: `0`, `45`, `100`.
- Decimal: `.5` or `0.5` are both legal — the leading `0` is allowed but not required. Trailing `.` is illegal (`5.` is not a valid literal). Disallowing trailing `.` frees up `.` as a universal prefix for other syntaxes (§12).
- Fraction: `m/n` where `m` and `n` are integer-literal digit sequences. The `/` between two adjacent digit sequences binds at literal-parse precedence — tighter than any binary operator. Outside a literal context, `/` is the binary division operator (§11.2).

The `'` prefix (§2.4) is part of the literal: `'5` is the literal −5, `'1/2` is the literal −0.5.

Convention: In any context where only values with absolute value in `(0, 1)` are admissible (piecewise markers, ratio rotations), dropping the leading `0` from a decimal is encouraged for visual neatness — `.5` reads more cleanly than `0.5` when only fractional values can occur. This is style, not enforcement.

### 2.4 Negation prefix `'`

`'` is the only unary-negation syntax in Iris. It applies to:

- A number literal: `'5`, `'1/2`. Negates the literal.
- A coord/sort-key letter: `'a` is the same key, ordered descending.
- A function: `'F` is `F` with its output negated.

There is no unary `-` operator. `-` is strictly binary.

Having a single, syntactically-tight negation token avoids the expression-vs-prefix ambiguity that arises from overloading `-`. `'` binds so tightly that you should think of it as part of the token to its right, not as an operator.

---

## 3. Program structure

A complete Iris program has the shape:

```
[ :environment: ] compound-value-expression
```

The `[` and `]` are not part of Iris — they mean the contained component is optional. The plain words (including the `-` symbol) are placeholders for valid Iris code. Everything else except the whitespace appears literally.

The version (§3.1) is optional — if not provided it should be expected that the program will be compiled by the latest version.

### 3.1 Version

The environment can be any string not containing `:`. It's not specified how an implementation of Iris should handle the environment string, but this feature is at least present to allow Iris source code to specify which environment (includes version) the code should be compiled against. Current uses of Iris skips using this.

---

## 4. Vector spaces and coord systems

A **vector space** has a fixed-arity coordinate tuple (typically 3) and one or more **coord systems**, each a named representation. One coord system per space is the **base**: linear operations (`+`, scalar multiply) and vector-native functions (`N`, `M`) are defined natively in the base. Other coord systems are called **alternate**.

Each coord system registers a tuple of single-letter coord names — typically length three (RGB, HSV, OKLAB, abc, …), but the tuple size is possibly variable, even within the same vector space. Coord letters from different tuples cannot mix in one coord assignment block.

A coord letter not assigned in a block takes the color-space-declared default (typically `0`; some letters, like `h`, have no default and must be assigned).

`c` (chroma) in the default color space illustrates a special case: it is readable at vector level (e.g. as a sort key `!c`) because the runtime computes it on the fly, but it is not assignable in any coord system that does not register `c` in its coord-name tuple.

### 4.1 Vector-space wrap

Vector spaces are specified by a `name<>` wrap and supplies its body as an expression evaluated in that space:

- `s<expr>` — the standard RGB color space (§B.1).
- `ok<expr>` — the OK color space, OKLAB (§B.2).
- `ten<expr>` — the Ten space for testing (§C.1) (not exposed in production usage).
- `name<expr>` — any registered vector space.

Vector-space wraps may nest: `s<… ok<…> …>` is well-formed.

Within a vector-space wrap, vector values not further nested in another vector-space wrap are computed and represented in the base coord system. On nesting vector-space wraps, if values specific to the nested vector space are needed, the cross-vector-space **mapping** specified under the domain is applied to get the values, possibly change them, and then mapped back to the original vector space on leaving the nested wrap. Working at the vector space level, the cross-vector-space mappings are between the base coord systems of the vector spaces.

### 4.2 Coord systems

The syntax for working coord systems are specified in §7.1 and §7.4.

In short, vectors can be initially defined as coordinate-wise arrays under any coord system in the surrounding vector-space context; or they can be defined using a transform of a previously defined vector, under different coord systems.

### 4.3 Coord system mapping determination

Although suppliers of Iris domains should take care that mapping-inverse-mapping pairs between vector-space-specified coord systems (the "vector-space-specified" part is implicit from here on) faithfully gets back the original data on a round trip, this is practically impossible in floating point computing. Therefore Iris has a need to provide deterministic conditions under which mappings are used.

- **Direct mappings** between any two coord systems are freely defined by the domain. This way it's up to the domain definition to solve the problem of quadratic blowup of pairs of coord systems, e.g. by using paths in a tree to represent all direct mappings.
- If the Iris code enters a vector space wrap or a different coord system block (even if within the same vector space) and values from the new coord system are used, the direct mapping from the previous coord system to the new one is applied and the direct inverse is applied again on exit.
- If a value (the only way this is possibly is by using `?` (§7.5)) from a nesting level above is referenced in the current context, its value is directly mapped to the current context's coord system (as opposed to going through the sequence of direct mappings following the nesting sequence) if it needs to be used in the current coord system.

### 4.4 Numerical dtypes

Two distinct numeric kinds coexist in Iris, and they don't get coerced into each other:

- Vector coordinate values are IEEE floating-point (default `float64`; the `value_dtype` parameter, §9.6). Anything appearing as the value of a coord — RGB channels, OKLAB axes, the `[0, 9]` Simple coords as they appear inside vector arrays, the result of every coord-level expression — is float.

- Indices, lengths, and other bookkeeping are integers (default `int64`; the `count_dtype` parameter, §9.6). This includes array lengths, segment boundaries, resequence index arrays, slice endpoints, RNG counter positions, and the `int_array` returned by `compile_permuter`. Integers stay integer end-to-end; they are _not_ routed through float at any point.

### 4.5 Value shapes

Every Iris operation-expression or value-expression has a **shape**. The shape specifies the value's array length, and whether the array consists of vectors or a scalars.

Shapes come in four possible **kinds**:

1. Array of vectors.
2. Array of scalars.
3. One vector.
4. Scalar.

Although the array length at any nested evaluation level may not be known until runtime, the **shape kind** of each expression after all helper-function expansions is known at compile time.

Values retain their most restrictive possible shape kind when combined or operated on. Values are freely broadcasted in either the vector dimension (scalars broadcast to each coordinate in the base coord system) or the array dimension. Operation expressions derive their shape from the initial value they are attached to.

---

## 5. Functions

### 5.1 Syntax

A function is one capital letter, optionally with negation `'F`, optionally with options:

| Usage example            | Explanation                                                |
| ------------------------ | ---------------------------------------------------------- |
| `F`                      | used with or without argument                              |
| `'F`                     | output negated                                             |
| `F:o0,o1,o2:`            | options                                                    |
| `F:o0,,o2:`              | blank slot uses default                                    |
| `F:op00,op01;op10,op11:` | multi-row options                                          |
| `F:ids0..,id1,;op0,op1:` | variadic options — usually reserved for the rng stream ids |

### 5.4 Options

**Options** are a matrix of `;`-separated rows of `,`-separated tuple of scalar values (TODO explain pass in certain symbolic scalar values here eventually). Blank slots use the registry-declared default (or be disallowed by the function definition). Application is by juxtaposition: `FX` means "`F` applied to `X`" — there are no parentheses around function arguments.

Variadic options are resolved at compile time and simply expand into the comma separated list; they are used in new function definitions only. Here is an example of how they're used (come back to this after reading the whole spec and understanding the syntaxes).

```
.<.F:ids..:.x = B:ids..,0;.2: + B:ids..,1;.3:> s<{h = .F:0:}>
```

### 5.2 Arity, promotion, and number literals

Each capital letter has fixed arity (0-ary or 1-ary) per the registry.

Number literals in vector value calculation contexts act exclusively as 1-ary functions that denote scaling. To express a constant valued array e.g. for use as the exponent in `**`, use the syntax `2K` (`K` is the constant 1s 0-ary function available in the builtin Color (§B) and Test (§C) domains).

There is a promotion rule applicable in operation context only. A 0-ary function that appears in a 1-ary slot inside an operation expression is implicitly promoted to "ignore input, return the 0-ary value." For example, in `SZ` parsed as an operation, `Z` (a 0-ary random source in typical usage) is promoted to "discard input, return `Z`," and then `S` is applied to that. In a value context (`a = HJ`), no promotion occurs; here `H` must be 1-ary and `J` must be 0-ary.

### 5.3 Componentwise vs vector-native

Each function registry classifies each function as one of:

- **Componentwise** — applies per-coord. Works at any coord system; broadcasts at vector level.
- **Vector-native** — requires the full vector (e.g. `N` is a vector norm-normalize, `M` is a magnitude). Vector-level only; cannot appear inside a coord-level expression.

Most user-facing functions are componentwise. Vector-native functions are an explicit exception that the registry calls out.

---

## 6. Operation pipeline

As array values are pipelined by postfix constructs, its valuation tracks state continuously: `(subarray_extent, segmentation)`. The **segmentation** is what determines whether a "bare" op acts whole-subarray or per-segment.

### 6.1 Sort keys

`!k` sorts ascending by key `k`. `'` flips to descending: `!'k` sorts descending. `!` distributes onto each following lowercase-letter (each can be prefixed with `.` and/or `'`), then stops: `!.ab'c` ≡ `!.a!b!'c`.

A key is one of:

- A lowercase coord letter or `'`-coord letter: `!a`, `!'b`.
- A helper value or `'`-helper: `!.x`, `!'.y`.
- `!{expr}` — a coord-level value expression as the sort key. The value expression is evaluated as if it were acting as a transform (§7.6) on the immediate vector array value being sorted. The `{expr}` brace must be lexically prefixed by `!` (this is what flags it as a sort-key expression rather than a transform operation).
- `![expr]` — a coord-level operation expression as the sort key. Same as `!{expr}` syntax except `[expr]` is defined using operation expression syntax.
- `!1` / `!'1` — sort the present (current) values of the subarray, ascending / descending. This is the only sort form allowed at coord level (see §7.8).

All key-based sorts are stable: ties preserve pre-existing order.

### 6.2 Bare per-segment ops

Three operations are **bare** (no `!` prefix) and apply per-segment by default:

- `` (this is the empty string) — identity (preserve current order).
- `@` — reverse current order.
- `~` — random permutation (uses the RNG; see §10.1).

Stable sorts and `~` both respect segment boundaries when applied per-segment.

Example trace: `simple<~>` on `[1, 2, 3]` with one segment shuffles all three elements. `simple<#3~>` on `[1, 2, 3, 4, 5, 6]` first defines three segments via `#3` (`{1,2}, {3,4}, {5,6}`), then `~` shuffles within each independently — say, `{2,1}, {4,3}, {6,5}` → `[2, 1, 4, 3, 6, 5]`.

### 6.3 Wrappers

Three bracket forms wrap an inner reorder/operation expression, each with different semantics for the segmentation it operates on:

- `[inner]` — resets segmentation to one whole subarray, runs `inner`, leaves a single whole segment (actually this is a special case of §6.6 piecewise syntax with the inner having only one piecewise expression).
- `(inner)` — runs `inner` per segment; result is the concatenation of per-segment outputs, with segmentation being the concatenation of per-segment post-segmentations.
- `[(inner)]` — treats segments themselves as objects; runs `inner` on the segment list (e.g. `[(@)]` reverses the order of segments). Since this is acting on segments, only "dumb" resequencing `inner` expressions are allowed.

### 6.4 Blocking and striding

**Blocking** and **striding** operations redefine segmentation, ignoring prior structure:

- `#n` — consecutive blocks of size `n`.
- `#/n` — same as `#` followed by array length divided by `n`.
- `$n` — strided blocks: in Python notation, `order[0::n]`, `order[1::n]`, …, `order[n-1::n]`, concatenated.
- `$/n` — same as `$` followed by array length divided by `n`.

In all of them, the input array length must be divisible by `n`.

**Intergroup** variants combine blocking with a per-block-list operation: `#~n` ≡ `#n[(~)]` (block then shuffle blocks); `#@n` ≡ `#n[(@)]` (block then reverse blocks); same for `$`.

Example trace: `simple<#3@>` on `[a, b, c, d, e, f]`: `#3` segments into `{a,b,c}, {d,e,f}`, then bare `@` reverses each segment (per-segment) → `[c, b, a, f, e, d]`. Compare `simple<#@3>`: `#@3` is `#3[(@)]`, which segments into `{a,b,c}, {d,e,f}` then reverses the _segment list_ → `[d, e, f, a, b, c]`.

### 6.5 Rotation

`^n` **rotates** left by integer `n`. `^m/n` and `^.f` rotate by ratio (must resolve to an integer index — see §6.6 for the same exact-integer rule on fractional indices). Negating the number using `'` reverses direction: `^'3` rotates right by 3.

Rotation resets segmentation to one whole segment. (Per-segment rotation is achieved with `(^…)`.)

### 6.6 Piecewise

Iris has a **piecewise** construct. `[op_0;n_1;op_1;n_2;…;n_k;op_k]` (operation form) — or `{v_0;n_1;v_1;n_2;…;n_k;v_k}` in value form — has `k+1` slots separated by `k` numeric markers. Each `n_i` is a cumulative prefix endpoint: `op_i` operates on the slice beginning at index `n_i` and ending at index `n_(i+1)` (exclusive). The first slot's beginning index is 0 and the trailing slot's ends at the end of the array.

Markers, as numerical values, must be strictly increasing along the chain. After this op, segmentation is exactly the slices defined by the markers.

A marker may be:

- An integer (absolute index).
- A ratio `m/n` ∈ (0, 1) or decimal `.f` ∈ (0, 1). The ratio resolves to the integer index `ratio × length`, which must come out to an integer exactly; otherwise it is an error.
- A `'`-prefixed integer (complement: `length − n`).

A slot may be empty (`[t0;5;]` or `[;5;t1]`) — the empty slot is identity.

Examples:

- `[!a;3;@]` on length-6 input applies `!a` to the first 3 elements and reverses the last 3.
- `{1K;1/3;2K;2/3;3K}` ≡ `{1K;1/3}_{2K;1/3}_{3K;1/3}` (three thirds: constant 1, constant 2, constant 3).

A piecewise group and explicit `_` concatenation may not be mixed at the same level — pick one form.

### 6.7 Resequencing

A **resequence** body produces a new array out of an existing one by selecting items by index. Wrapped in one of three delimiters:

- `[reseq]` — resequences elements of the whole subarray.
- `(reseq)` — resequences each segment independently.
- `[(reseq)]` — resequences the segment list (segments treated as items).

Body terms (comma-separated):

- Integer index: `0`, `3`, `'1` (last). Negative-style indexing via `'`-prefix.
- Fractional index: `1/2`, `.5` — the index is `ratio × length`, which must come out to an integer exactly. (No rounding or truncation: a non-integer is an error.)
- Slice: `start:stop` (Python semantics, stop exclusive). Either endpoint optional. Endpoints may be integer, fractional (with the same exact-integer requirement), or `'`-prefixed.
- `*` — random index, with replacement. Each `*` is an independent uniform draw.
- `+` — random index, drawn without replacement from the complementary pool: the set `[0, length)` minus the indices that are _explicitly_ picked by integer, fractional, or slice terms elsewhere in the body. The random `*` terms do not constrain the pool (they are themselves random and may collide with `+` draws or each other). If there are `k` `+` terms, the collection of all `+` results together is a uniform random sample without replacement of size `k` from the complementary pool.

  Worked examples:
  - `[0, +, +]` on length-4 input: explicit picks `{0}`; the two `+` terms are drawn without replacement from `{1, 2, 3}` (e.g. `{2, 1}` or `{3, 1}` or swap their orders too).
  - `[+, +, +]` on length-3 input: no explicit picks; the three `+` terms together are a uniform random permutation of `{0, 1, 2}`.
  - `[:2, +, +]` on length-5 input: explicit picks `{0, 1}` (from the slice); the two `+` terms are drawn without replacement from `{2, 3, 4}`.
  - `[*, +, +]` on length-3 input: no explicit picks (the `*` term doesn't constrain); the two `+` terms are drawn without replacement from `{0, 1, 2}`. The `*` term is an independent draw, possibly colliding with one of the `+` draws.

Repetition is permitted (`1,1,1`). Items not referenced are dropped. The output length need not match the input length.

In strict reordering contexts (e.g. the permutation-only API, §9.3), only resequences provably equivalent to a permutation of the input items are accepted.

Resequencing is not allowed nakedly inside nontrivial piecewise bodies — `[2,1,3;1/2;]` is not allowed but `[[2,1,3];1/2;]` is.

### 6.8 Segmentation state model

The full table of how each construct affects segmentation:

| Construct                | Segmentation after                                                    |
| ------------------------ | --------------------------------------------------------------------- |
| Initial state            | one whole segment                                                     |
| `!k`                     | refines: each segment is further subdivided into `k`-tie sub-segments |
| `@`, `~`                 | structure preserved but rearranged                                    |
| `[inner]`                | one whole segment                                                     |
| `(inner)`                | concatenation of per-segment post-segmentations                       |
| `[(inner)]`              | the segment list as resequenced (`inner` has to be a resequencing)    |
| `#n`, `#/n`, `$n`, `$/n` | redefined to those blocks                                             |
| `#~n`, `#@n`, …          | redefined to blocks, then per-segment-list reorder applied            |
| `^…` rotation            | resets to one whole segment                                           |
| Piecewise                | the slices defined by the markers                                     |
| `[reseq]`                | one whole segment                                                     |
| `(reseq)`                | preserves same segments                                               |
| `[(reseq)]`              | resequenced segment list                                              |
| `\`, `\\`                | resets to one whole segment                                           |

The segmentation is a property of the _current state_, not of the next operation. It does not depend on how the next operation will be applied.

### 6.9 Chain operators

- `\` joins **units** into **terms** (higher precedence; sequential apply).
- `\\` joins **unit expressions** into **expressions** (lower precedence; sequential apply across full unit expressions).

Both reset segmentation. See §8.4 for the full precedence ladder relative to binary value-based operators. See §8 in general to understand the full context behind these operators.

---

## 7. Initial value and transformation

Iris distinguishes between **value context** (an expression that produces an array) and **operation context** (an expression that produces an operation applied to an implicit input). More details about them in §8.

This section talks about the value context. Value contexts can be separated further into two kinds of contexts (that can be nested within each other; see §8.6):

### 7.0 Initial value

An **initial value** is one of the following:

- a 0-ary function
- a helper value e.g. `.x`
- a 0-ary helper function e.g. `.A`
- a coord e.g. `h` or `??h`
- a coord-assignment block
- `{value-expr}` — a parenthesized value expression

The level directly under `{…}` for an initial value (includes coord assignment and parenthesized value expression), before any further nesting, is called an **initial value context** (even if it could be nested inside another context).

### 7.1 Coord assignment

A **coord assignment** block `{a=expr_a, b=expr_b, …}` declares the coords of an output array. Each `expr_i` is a coord-level value expression evaluating to a 1-D coord array. Rules:

- Letters must come from a single registered coord-name tuple in the active coord system (you cannot mix `rgb` and `hsv` letters in one block). They are lowercase.
- The author writes assignments in an order that already satisfies the dependency DAG of output coords plus helper values `.x`, `.y`, …. Implementations evaluate strictly left-to-right; if a left-to-right reading would reference a name not yet defined, that is a compile error.
- No coord letter or helper may be redefined within a scope.
- Self-reference (`{a = … a …}`, referencing `a` inside its own RHS) is a compile error.
- Unassigned coords take their declared default (e.g. `0` for most coords; `h` has no default and must be assigned if using a coord system with `h`).
- Helpers can be defined here too.

Example: `{a=1, b=2, c=3}` produces vectors `(1, 2, 3)` understood as being in the `abc` coord system.

### 7.2 Piecewise body and concatenation `_`

Arrays may be described in pieces that are concatenated after. There are two syntaxes for this:

- Explicit `_`-**concatenation** chain: `{expr0;len0}_{expr1;len1}_…` — each piece is `{expr;len}`; pieces are joined by `_`.
- `;`-**piecewise** body form: `{expr0;n1;expr1;n2;…;n_k;expr_k}` — same cumulative-prefix-endpoint convention as §6.6. Trailing slot is the remainder.

Each expression above can be any compound value expression or naked coord-assignment or coord-override body.

`_` form and piecewise form cannot be mixed at the same level.

The `;`s within piecewise bodies are the topmost syntax markers inside `{…}`; i.e., the following forms (not all-inclusive, just the possibly surprising ones) all fit in-between the `;`s independently:

- Compound value expressions, which are just value expressions augmented with helper definitions.
- Coord-assignment and coord-override bodies.

These two particular constructs above all have the `something=definition` form; they are only allowed inside `{…}`, not `[…]` or `(…)`

Length-marker rules:

- Positive integer: absolute count/index.
- `'`-prefixed positive integer: complement count.
- Ratio in `(0, 1)`: fractional length; must resolve to an integer.

Fixed length vs ratio length regimes:

- Fixed-length regime: If any segment's marker is an integer, all must be integer or `'`-integer, and they must sum to the target length exactly.
- Ratio regime: All markers are ratios; the emitter picks the smallest target length compatible with all ratios (LCM of denominators), propagated upward.

Initial value vs transform value context:

- In an initial value context, the length of the piecewise components are derived backward from the target length of the resulting array.
- In transform value context and operation context, `_` is plain concatenation; length is inherited from the input and therefore are not included.

`_` is strictly a binary infix; `_` does not appear in piecewise tail position or as a literal.

### 7.3 Grouping operator taxonomy

See §8 for details on what an expression entails.

There are six contextual uses of `{…}`:

| Variety                        | Pattern                                     | Counts as transform level (§7.5)? | Allows multiple inside content defined piecewise (§6.6) |
| ------------------------------ | ------------------------------------------- | --------------------------------- | ------------------------------------------------------- |
| 1. Coord-assignment block      | `{a=…, b=…, …}` vector initial value        | no                                | yes                                                     |
| 2. Coord-override block        | `input{a_=…, b_=…, …}` used in vector level | yes                               | yes                                                     |
| 3. Vector-level value grouping | `{expr}` for grouping in vector level       | no                                | yes                                                     |
| 4. Vector-level transform      | `input{…?…}` inside vector level            | yes                               | yes                                                     |
| 5. Coord-level value grouping  | `{expr}` for grouping in coord level        | no                                | yes                                                     |
| 6. Coord-level transform       | `input{…?…}` inside coord level             | yes                               | yes                                                     |

There are four contextual uses of `[…]`:

| Variety                      | Pattern                            | Allows multiple inside content defined piecewise (§6.6) |
| ---------------------------- | ---------------------------------- | ------------------------------------------------------- |
| 1. Vector-level operation    | `input[expr]` inside vector level  | yes                                                     |
| 2. Coord-level operation     | `input[expr]` inside coord level   | yes                                                     |
| 3. Vector-level resequencing | `input[reseq]` inside vector level | no                                                      |
| 4. Coord-level resequencing  | `input[reseq]` inside coord level  | no                                                      |

`[…]` supports piecewise grouping inside for the operation varieties.

Four uses of `(…)` mirror that of `[…]`, except no piecewise body is allowed:

| Variety                      | Pattern                            | Allows multiple inside content defined piecewise (§6.6) |
| ---------------------------- | ---------------------------------- | ------------------------------------------------------- |
| 1. Vector-level operation    | `input(expr)` inside vector level  | no                                                      |
| 2. Coord-level operation     | `input(expr)` inside coord level   | no                                                      |
| 3. Vector-level resequencing | `input(reseq)` inside vector level | no                                                      |
| 4. Coord-level resequencing  | `input(reseq)` inside coord level  | no                                                      |

Finally there is `[(…)]`. For it to be recognized as its own distinct operator, there has to be a resequencing inside (§6.7). In particular if the `(` and `)` do not match at the outer level, e.g. we had something like `[(…)…(…)]`, the `(…)` and `[…]` would be interpreted as their own operators.

The `input` part to all the above can be implicit, i.e. appear as an empty string.

### 7.4 Coord-override transforms

Inside `{a_=expr_a, b_=expr_b, …}`, a **coord-override block**:

- The bare letters `a`, `b`, `c`, … denote input snapshots at block entry — equivalent to `?a`, `?b`, … in this context. Bare form is preferred.
- The `_`-suffixed letter `a_` denotes the freshly overridden `a` (per the DAG of intra-block dependencies).
- Bare letters never refer to overridden `_`-suffixed values; they always refer to the input snapshot. This is what makes the bare-letter form unambiguous.
- An override may reference earlier overrides in the same block by their `_`-suffixed name: `b_ = a_ + 1` reads the overridden `a`.
- The final value of a coord is the longest-`_`-suffixed override.
- Helpers can be defined here too.

In general, a transform body (which uses `{…}`) must contain at least one bare-letter reference, one `?`-bearing reference, or one coord override; an empty / no-op body is a compile error (otherwise the grammar would accept programs that the user almost certainly did not mean).

The same DAG / no-self-reference / left-to-right-must-respect-DAG rules from §7.1 apply.

Example trace: `simple<{a_=a+1, b_=a+2, c_=a+3}>` on `[100, 200, 300]`. For element `100`: bare `a = 1`, so `a_ = 2`, `b_ = 3`, `c_ = 4` → vector `(2, 3, 4)` = display `234`. Element `200` → `(3, 4, 5)` = `345`. Element `300` → `(4, 5, 6)` = `456`. Final `[234, 345, 456]`. (If bare `a` had picked up `a_`, we would have gotten `[245, 356, 467]` instead.)

### 7.5 Transform input accessors `?`, `??`, …

`?` and its repetitions count enclosing transform braces only, walking outward from the use site, skipping value-grouping braces and coord assignment blocks.

- `?` — input to the immediate enclosing transform.
- `??`, `???`, … — input one, two, … levels further up the nesting chain.
- The shape of `?`, whether vector or coord array, depends on the enclosing transform (see §7.3 table).
- **Coord extraction**: `?a`, `??a`, … extract the `a` coordinate of the corresponding `?` — only valid when that `?` is a vector array.
  - <!--Extracting helper values like `??.x` is allowed. The `.x` must be defined within the coord--> TODO I think this should be removed.
- Bare letters at coord level are the preferred form for input-coord access: `a` ≡ `?a` inside any coord-level block, with the snapshot semantics of §7.4. `?a` (verbose) is permitted.
- Negating `?` as `'?` works; so does negating an extracted coordinate like `??'a`, and this is preferred over `'??a`, which is also legal.
- Length-changing operations between `?` levels require the user to re-align lengths before combining; the emitter enforces compatibility.
- Depth-exceeding references are a compile error.
- `{?}` is a valid identity transform.

Top-level `?`:

- 0-ary mode: `?` at the top level is a compile error (no input).
- 1-ary and permutation-only mode: `?` at the top level refers to the function input.

Trace — `simple<{a=1,b=0,c=0}{?{a_=a+1}{a_=??a+2}}>`:

- `{a=1,b=0,c=0}` is variety 2 (coord assignment block) — not a transform, not counted.
- `{?{a_=a+1}{a_=??a+2}}` is variety 1 (vector-level transform). Its body is the value expression `?{a_=a+1}{a_=??a+2}` — take `?` (the base array), apply coord-override `{a_=a+1}`, then apply coord-override `{a_=??a+2}`.
- Inside the second coord-override `{a_=??a+2}`: `??` skips past the inner coord-override (level 1) to the vector-level transform (level 2), whose input is the base array. So `??a` is the base array's `a`, which is `1`.
- Result: `a_ = 1 + 2 = 3` per element → `[300, 300, …, 300]`.

### 7.6 Transforms

A vector-level or coord-level **transform** `{…?…}` (including coord-override transform (§7.4)) is a postfix unary operator on its left operand. Composition is by juxtaposition: `input{…?…}{…?…}` applies left-to-right.

A piecewise transform is `input{trans0;n1;trans1;…;n_k;trans_k}` with the same cumulative-prefix-endpoint convention as §6.6.

These count as a postfix operator as a building block of unit operation terms (§8.1).

The level directly under `{…}` for a transform, before any further nesting, is called a **transform context** (even if it could be nested inside another context).

### 7.8 No coord-letter sort keys at coord level

Inside a coord-level expression (the RHS of `{a=…}` or `{a_=…}`, the body of `!{…}` at coord level, or any coord-level operation expression), only `!1`, `!'1`, the bare per-segment ops (empty / `@` / `~`), and structural reorder ops are allowed as reorderings. Coord-letter sort keys (`!a`, `!{a+b}`, …) are forbidden at coord level; they are valid only at vector level.

---

## 8. Unified value/operation syntax

Iris programs are built up from **units**, **terms**, and **expressions** using two chain operators (§8.4). Both **operation** and **value** flavors exist; the surrounding context picks the flavor.

### 8.1 Operation flavor

- **Operation unit**: has the form `functions postfix-ops` (either may be empty). `functions` is a juxtaposed sequence of capitals or numeric-literal scalings.
- **Operation term**: one or more `\`-joined operation units.
- **Operation unit-expression**: operation terms possibly joined by binary value-based operators.
- **Operation expression**: one or more `\\`-joined operation unit-expressions. An entire operation expression may be wrapped in `[…]` or `(…)` to form an operation unit again. Multiple operation expressions can be placed inside `[…]` as a piecewise body (§6.6).

Evaluation order within a single operation unit (potentially surprising) inside `functions postfix-ops`:

- Function juxtaposition associates **right-to-left**: in `SQF`, the rightmost function applies first, so the unit means "apply `F`, then `Q`, then `S`." This matches the mathematical reading `S(Q(F(x)))`.
- Postfix operations associate **left-to-right**: in `… !a@~`, the leftmost postfix applies first.

So within an operation unit, you read functions right-to-left up to the value/operation seed, then read postfix ops left-to-right out from the seed. This split is the only place in Iris where adjacent constructs are evaluated in opposite directions. Across `\` and `\\` chains, application is always left-to-right.

### 8.2 Value flavor

The value flavor mirrors the operation flavor's four-level structure (unit / term / unit-expression / expression). Each level corresponds to its operation-flavor counterpart with a small added constraint or a different grouping delimiter.

- **Value unit**: `functions value postfix-ops`.
  - The new ingredient is the **value seed** in the middle, which is any initial value (§7.0)
  - `functions` (a juxtaposed sequence of 1-ary capitals and/or numeric scalings) and `postfix-ops` are optional; the value seed is the only mandatory ingredient.
- **Value term**: one or more `\`-joined units. The first unit of the term must be a value unit; later units in the chain must be operation units (since by then there is a value flowing through the chain).
- **Value unit-expression**: value terms joined by binary value-based operators (§8.4).
- **Value expression**: one or more `\\`-joined unit-expressions. The first unit-expression in the chain must be a value unit-expression; later slots in the chain must be operation unit-expressions.
- **Compound value expression**: a value expression can be optionally prepended with helper definitions. An entire compound value expression may be wrapped in `{…}` to form a value unit again. Multiple compound value expressions can be placed inside `{…}` as a piecewise body (§6.6).

The same right-to-left function / left-to-right postfix evaluation order from §8.1 applies inside each value unit.

A value expression is the form that ultimately specifies the output of an Iris program.

### 8.3 Why two flavors share so much

Operation-flavor and value-flavor expressions are structurally near-identical because they describe the same kind of computation tree — the only differences are (a) where the input comes from (an explicit value seed vs an implicit input) and (b) which delimiter signals grouping (`{…}` vs `[…]`). Sharing the chain operators `\` and `\\`, the postfix-op set, the function-application rules, and the precedence ladder lets users transfer their intuition between contexts without learning two parallel syntaxes.

### 8.4 Operator precedence

The full precedence ladder under regular expression contexts (e.g. function-option-specification context is excluded), high → low:

```
function juxtaposition / postfix-ops       (within a unit; §8.1)
\                                          (term-level chain)
**                                         (right-associative)
* / // %
+ -
&
|
_                                          (concatenation)
\\                                         (expression-level chain)
,                                          (within a compound expression)
;                                          (piecewise separator)
```

Within the binary value-based operator block: all are left-associative except `**`, which is right-associative; `&` (elementwise minimum) binds tighter than `|` (elementwise maximum); `_` (concatenation) is the lowest of the value-based operators.

To reiterate in another way: the chain operators `\` and `\\` bracket the binary operators on both sides:

- `\` is tighter than every binary value-based operator. Units are first joined by `\` into terms; the binary operators then combine terms into unit-expressions. So in `A \ B + C \ D`, the term `A \ B` and the term `C \ D` are formed first, and `+` then combines them into a unit-expression.
- `\\` is looser than every binary value-based operator. Binary operators first combine terms into unit-expressions; `\\` then chains those unit-expressions. So in `A + B \\ C + D`, the unit-expression `A + B` and the unit-expression `C + D` are formed first, and `\\` then sequences them.

Grouping (`[…]` or `(…)` for operation context, `{…}` for value context) overrides this precedence as usual.

### 8.5 Grouping operator taxonomy

TODO move tables here.

TODO add taxonomy for , and ;

### 8.6 Context nesting

Different contexts (a very broad term) can be nested inside each other. When we talk about the context we are talking about the current level of nesting only. TODO provide a simple example.

---

## 12. Helpers

**Helpers** are like what other programming languages call variables.

The most important distinction to be made is between helper values and helper functions:

- A **helper value** has its value evaluated at the definition site and subsequent references reference that locked value.
- A **helper function** (one of 0-ary function, 1-aray function, or binary operator) has its value evaluated each time at each call site using the call site's ambient context.

We expand on this difference in this section.

### 12.1 Helper syntax

Helpers can be defined in any brace `{…}` block. They act like `let` bindings — they are scoped to the brace block where they are defined, and cannot be redefined. Anything that uses them have to appear after their definition in the same brace block.

They come in four forms:

- `.v = expr` — value definition.
- `.F = expr` — 0-ary function (a named expression with no formal parameter).
- `.F.x = expr` — 1-ary function with input bound to the **helper argument** `.x` (`x` can be any lowercase letter).
- `.l .op .r = expr` — custom binary operator. `.op` is a `.`-prefixed token matching some existing built-in operator symbol (`.+`, `.-`, `.*`, …); the new operator inherits that symbol's precedence and associativity. The user writes `.+` in source — there is no `+` override at the symbol level itself. Similar to `.F.x`, `.l` and `.r` are called helper arguments and can use any two distinct letters.

In all the above, `expr` must be a value expression.

Definitions may reference earlier definitions in the same brace block; resolution is by DAG over the helpers' definitions. Self-reference and reference cycles are compile errors. The top level program body counts as a brace block for helpers to be defined in.

### 12.2 Helper values

**Helper values** appear as lowercase letters prefixed by `.`. Their values are frozen upon finishing their assignment and are scoped to the enclosing block.

Examples:

- For example in this coord-assignment block `{.x=R, h=.x, s=R, v=1}`, `.x` is defined as a helper value sampled randomly, then references it for `h`.
- Compound value expression: `D{.x=R,2.x}`.

Compound value expressions can be put inside one of the segments of a piecewise body, e.g. `{.x=R,D.x;1/2;K}`. So can coord-assignment or coord-override bodies! `{.x=R,h=H.x;1/2;r=K}` defines an array using coord-assignment separately in two sections.

### 12.3 Helper functions

Helper-function (0-ary, 1-ary, or binary operator) definitions combine two kinds of scope.

1. Names are lexically scoped. Every identifier mentioned in a helper-function body resolves against the surrounding lexical environment at definition time, not against the lexical environment at the call site (note that the `?` family of tokens are not identifiers). A helper value `.x` declared in a coord-assignment block at the call site is invisible to the helper-function (unless directly passed in as helper argument). This is conventional lexical scope and matches how identifiers behave in any function-defining language.

2. The ambient context is dynamically scoped. Iris programs carry a body of implicit context that is not named by any identifier — it is read from the surrounding evaluation state. This includes:
   - The active array length.
     - As an example, a helper-function body that uses `I` without any nesting produces a linspace of the call-site length.
   - The active segmentation.
     - As an example, a helper-function body that uses bare `@` on a helper argument reverses according to the call-site segmentation of the value for that helper parameter.
   - The transform-brace stack used to resolve `?`, `??`, `???`, … (see §7.5). A reference to `?` (or `??`, `???`, …) inside a helper-function body walks the transform-brace stack of the dynamic call site, exactly as if the body had been written directly in place of the call. A helper-function call does not push a frame onto the transform-brace stack — only transform braces do. Transform braces within the helper-function body need to be traversed up first before exiting the definition body into the call site's transform-brace stack.
   - The active vector space and coord system.
     - As an example, a helper-function body that reads coord letter `a` reads it from the call site's active coord system.
   - The RNG salt path used to derive stream identities (see §10).

When a helper function is invoked, its body sees the ambient context of the call site, not the definition site. Equivalently, you can think of every helper function as having a hidden additional parameter — the ambient context — that is automatically supplied by the caller. The helper-function body reads from that hidden parameter, and any reference to context-dependent constructs (`?`, `I`, `R`, bare `@`, …) resolves against it. Shape compatibility, slot arity, variadic resolution, and mode-polymorphism checks are performed against the expanded form. The resulting analysis is identical regardless of whether the implementation actually inlines the definition body or emits a function call in the generated code; that choice affects only emitted-code size and JIT compilation time, not language semantics.

Note that value of the argument(s) passed in to a helper function retains its original shape, so these definitions are generic over shapes; they can produce different shapes depending on the argument shape.

---

## 9. Compilation APIs

Three top-level compile entry points produce numba-compatible Python functions from Iris source.

### 9.1 `compile_generator` — 0-ary

Signature of returned function: `(length: int, rng_key: int) → vector_array`.

The DSL body is generative — there is no `?` at top level. Length is target-driven: the emitter computes `length_base` as the LCM of divisibility constraints (blocking, stride, fixed-length concat, length-changing resequencing) propagated backward from the intrinsically variable target length. The caller's `length` must be a multiple of `length_base`; the function checks this on entry.

Compiled-function metadata: `f.length_base : int`.

A generator program's body must be wrapped in a top-level vector space. This lets the compiler know in which vector-space coord system should the output array be returned in.

### 9.2 `compile_transformer` — 1-ary

Signature of returned function: `(input_array: vector_array, rng_key: int) → vector_array`.

The DSL body is a value expression applied to the implicit input; `?` at top level refers to the input. The body almost acts semantically as if wrapped in a top-level `{…}` which is then placed to the right of a value term producing the input array; this analogy is broken only by the vector-space wrapping behavior (see a few paragraphs below).

Length is forward-facing: input length determines the start, and operations propagate length forward. Length-changing ops (concat, fixed-length piecewise, length-changing resequencing) are allowed; their output length is computed from the input. The only divisibility constraints are those imposed by operations that read divided segments of the input (e.g. `#/3` requires input length divisible by 3).

Compiled-function metadata: `f.input_length_base : int` (LCM of input-side divisibility constraints; `1` if there are none).

A transformer program's body does not have to be wrapped in a top-level vector space. If no top-level vector space is given, the input vector array's vector space is used for the output. This is the only behavior deviance from seeing the top-level body as being wrapped in a `{…}` block.

### 9.3 `compile_permuter` — permutation-only

Signature of returned function: `(input_array: vector_array, rng_key: int) → int_array`.

Returns an integer index array `idx` of length `N` (input length) such that the equivalent transformer would produce `arr[idx]` for any input `arr`. The input array itself is required (not just its length) because sort-key reorder ops (`!a`, etc.) read coord values from the input to determine the resulting permutation.

The semantic pass enforces compile-time permutation purity:

Allowed:

- All reorder ops in §6 (sort keys, bare ops, blocking, stride, intergroup variants, rotation, piecewise of permutation-valid pieces, chain operators).
- Resequencing only when provably a permutation of `[0..N−1]` (see below).
- Vector-space switching `vectorspace<…>` — different vector spaces may share coord-letter names that need disambiguation for sort-key resolution.
- `~` — always a permutation by definition.

Forbidden:

- Coord-assignment blocks `{a=…}` and coord-override blocks `{a_=…}` (they change vector values, not just order).
- Concatenation `_` (changes length).
- 1-ary value functions (`D`, `H`, `T:n:`, …) used as value transforms (they are allowed inside `!{…}`).
- Length-changing resequencing.

A resequence is "provably a permutation" iff for an input subarray of length `N` the output has length exactly `N`, every term resolves to a distinct integer in `[0, N)`, and no `*` (random-with-replacement) appears. `+` (random-without-replacement) terms count toward length; `+,+,…,+` of length `N` is a permutation. Fractional and slice terms are accepted when they resolve (compile-time if length is known, runtime otherwise) to a permutation: e.g. `(.4:.6,:.4,.6:)` is a valid per-segment permutation.

The vector-space wrap is optional for permutation-only programs whose operations never read a coord value (e.g. just `~`, `@`, `^3`).

### 9.4 `determine_function`

Takes in Iris source and returns a enum value from {Generator, Transformer, Permuter}. Generator is mutually incompatible with Transformer and Permuter; `compile_permuter` can only be fed a Permuter, but `compile_transformer` can be fed a Permuter too.

### 9.5 Length propagation summary

| API         | Length determined by | Constraint propagation | Caller-facing metadata |
| ----------- | -------------------- | ---------------------- | ---------------------- |
| Generator   | caller (`length`)    | backward (LCM)         | `length_base`          |
| Transformer | input array          | forward                | `input_length_base`    |
| Permuter    | input array          | forward                | `input_length_base`    |

### 9.6 Dtype parameters

Each compiled function has two dtypes set at code-generation time:

- `count_dtype` — integer type for counters, lengths, indices. Default `int64`.
- `value_dtype` — floating type for vector coordinates. Default `float64`.

These are not runtime arguments; choosing `float32`/`int32` produces a different compiled function.

---

## 10. RNG

### 10.1 Stream identity

The primitive RNG is **SplitMix64**, a counter-based generator deterministic in `(rng_key, *stream_ids, index)`. Each random-using construct in the program has a stable stream identity:

- If the construct is given `:ids..:` options (e.g. `R:0:`, `~:2,3:`) at the call site, those ids pin the stream.
- Otherwise the emitter assigns a stable syntactic hash of the call site, so cosmetic edits don't change the stream. TODO expand on this.

Why counter-based? SplitMix64 is fast, has good statistical properties, and lets us index a stream by integer position rather than stepping a state — which makes parallelism trivial and reproducibility unbreakable.

### 10.2 No cross-N coherence

There is no cross-N coherence. Two calls of the same compiled function with different array lengths produce independent random patterns. There is no attempt to make the i-th draw at N=10 match anything specific at N=100, and no proportional-position rule.

Proportional locking would not be observable as "the same shape" because changing N adds elements at intermediate positions whose neighbors will be different draws regardless of whether some specific indices are aligned. So a proportional-position rule wouldn't deliver a useful guarantee, and the simpler "every length is its own world" model is more honest.

### 10.3 Random primitives

`R`, `U`, `Z`, `B` (registry-defined random functions TODO edit this after clarifying domains) and `~` (random reorder) all draw from the same RNG mechanism. The resequencing terms `*` and `+` are RNG-driven (§6.7).

---

## 11. Disambiguation rules

The grammar is unambiguous after whitespace stripping. The following rules resolve cases that would otherwise have two valid parse trees.

### 11.1 Bracketed singleton: op-wrap by default

`[X]` and `(X)` always parse as a wrapper around an operation expression, not as a single-element resequence. To denote a single-element resequence, use a trailing comma: `[1,]`, `(1,)`. Multi-element resequences `[1,2]` and `(1,2)` are unambiguous (the `,` distinguishes them from any operation expression).

### 11.2 `/` between digit sequences

`/` joins two adjacent digit sequences into a fractional literal at literal-parse precedence. `1/2` is the literal 0.5. `/` with at least one non-digit operand is the binary division operator: `1/I` is integer literal divided by `I`. `(1)/(2)` is binary division (the parentheses make the left operand non-digit).

### 11.3 Whitespace cannot disambiguate

Whitespace is stripped (§2.1). Two surface forms differing only in whitespace are identical to the parser. Programs that would only be unambiguous with whitespace must be rewritten with explicit grouping.

---

## 14. Domain binding (TODO insert after section 8)

---

## Appendix B: Color domain

### B.1 Standard color space `s<>`

Standard RGB, range `[0, 1]` per coordinate (however float values are not clamped, either during processing or on output). Base coord system: linear `rgb`. Alternate coord systems: `rgb`, `hsv`, `htl`. Chroma `c` is readable in any expression but assignable only in coord systems that register it.

Coord letters and defaults:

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

The HSL view is named `htl` (rather than the common `hsl`) and uses `t` for its saturation rather than `s`, because HSV's saturation and HSL's saturation are different quantities — both letters live in the default color space simultaneously, so `s` and `t` had to be distinct letters. (`t` is therefore an Iris-specific naming choice, not a standard color-science letter.)

Now for the functions. Each entry shows the symbol with its options (defaults in parentheses) and semantics. Functions are componentwise unless explicitly grouped under "vector-native" below; componentwise functions broadcast independently across coords, vector-native functions require the full vector and are vector-level only.

0-ary functions — by itself produce an array of the target length:

| Symbol       | Semantics                                                                                 |
| ------------ | ----------------------------------------------------------------------------------------- |
| `I`          | Closed linear ramp `[0, 1/(N−1), 2/(N−1), …, 1]` (i.e. `numpy.linspace(0, 1, N)`).        |
| `J`          | Right-open linear ramp `[0, 1/N, 2/N, …, (N−1)/N]` (`linspace(0, 1, N, endpoint=False)`). |
| `O`          | Both-open ramp: `[0, 1]`-spaced as if `N+2` then dropping both endpoints.                 |
| `R:ids..:`   | i.i.d. uniform on `[0, 1)`. `:ids..:` pins the RNG stream (§10).                          |
| `U:ids..:`   | i.i.d. uniform on `(−1, 1)` (rejection sampling on `[0, 1)`, then scaled and shifted).    |
| `Z:ids..:`   | i.i.d. standard normal.                                                                   |
| `B:ids..;p:` | i.i.d. Bernoulli with success probability `p` (default `0.5`).                            |
| `K`          | Constant `1`.                                                                             |

1-ary functions, waveforms — period 1, amplitude 1:

| Symbol    | Semantics                                                                                                                                                                                                                                |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `S`       | Sine of period 1: `sin(2π x)`.                                                                                                                                                                                                           |
| `Q:duty:` | Square wave of period 1, amplitude 1. Transitions from `−1` to `+1` at `0`; stays `+1` until dropping to `−1` at `duty`. With `duty = 0.5` (default) the function is odd except at the discontinuities, which take the right-hand value. |
| `W:rise:` | Sawtooth of period 1, amplitude 1. Value `0` at `0`. It is rising over fraction `rise` of the period. `rise = 0.5` is default. Function is always odd. At `rise = 0` or `1`, the discontinuity takes value `0`.                          |

1-ary functions, noises — semantics intentionally underspecified within these contracts:

| Symbol                        | Semantics                                                                           |
| ----------------------------- | ----------------------------------------------------------------------------------- |
| `X:id..;octaves,persistence:` | Simplex / fBm noise, optionally combined across octaves with the given persistence. |
| `F:id..;alpha:`               | FFT / spectral noise with spectral exponent `alpha`.                                |

1-ary functions, shaping:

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

1-ary functions, nonlocal:

| Symbol | Semantics                                          |
| ------ | -------------------------------------------------- |
| `C`    | Count: returns the array length, broadcast. (TODO) |
| `P`    | Sum of the input array elements, broadcast. (TODO) |

1-ary functions, vector-native (require the full vector; vector-level only):

| Symbol | Semantics                                                   |
| ------ | ----------------------------------------------------------- |
| `N:p:` | Per-element `p`-norm-normalized vector. `p = 2` by default. |
| `M:p:` | Per-element `p`-norm magnitude. `p = 2` by default. (TODO)  |

Now binary value-based operators. All apply elementwise across operand arrays except `_` (concatenation, which joins arrays end-to-end). Precedence ladder is in §8.4; semantics:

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

### B.2 OK color space `ok<>`

OKLAB. Base coord system: `lab`. Alternate coord systems: `lab`, `lch`. Coordinate conversions (between `lab` and `lch`, and between `lab` and the default sRGB base) are implemented in our own numba-compatible kernels, not by an external library.

The functions and binary operator definitions are shared with standard color space.

---

## Append C: Test domain

### C.1 Ten vector space `ten<>`

A deterministic space designed for hand-traceable testing of every Iris feature.

- Coord systems:
  - `abc` (base), three coords each in `[0, 9]`.
  - `aqr` (alternate) related to `abc` by the cumulative-sum transformation:
    - **Forward (`abc → aqr`)**:
      - `q = (a + b) mod 10`
      - `r = (a + b + c) mod 10`
    - **Inverse (`aqr → abc`)** (the differences):
      - `b = (q − p) mod 10`
      - `c = (r − q) mod 10`

  This pair is a bijection on `[0, 9]^3`.

- Vectors are stored internally as 3-tuples of floats. In all examples, however, the values per coordinate are kept as integers in `[0, 9]`, so each vector is unambiguously displayed as a 3-digit integer `abc ∈ [000, 999]` (or `aqr ∈ [000, 999]`).
- All arithmetic is mod-10 (wrapping). Binary operators `+`, `-`, `*`, `&`, `|` apply coordinate-wise mod-10.
- Function definitions:

| Function | Semantics                                  |
| -------- | ------------------------------------------ |
| `A`      | mirror: `x if x ≤ 5 else 10 − x`           |
| `C`      | `len(array) mod 10` (per coord) (TODO)     |
| `D`      | double: `(2x) mod 10`                      |
| `E`      | `(2**x) mod 10`                            |
| `H`      | half: `x // 2`                             |
| `I`      | integer linspace `[0, 1, …, (N−1) mod 10]` |
| `K`      | constant 1 (0-ary)                         |
| `L`      | bit length of `x`                          |
| `M`      | `(a+b+c) mod 10` (vector-native)           |
| `P`      | per-coord sum across length, mod 10        |
| `T:y:`   | translation: `(x+y) mod 10`                |
| `Y`      | negate: `(10−x) mod 10`                    |

### C.2 Sten vector space `sten<>`

Another vector space, `sten<>`, allows us to exercise vector-space conversion. Sten is defined via the 3-digit integer-display interpretation:

- Forward (`ten → sten`):
  1. Interpret the Ten vector as `ten_int = 100·a + 10·b + c ∈ [0, 999]`.
  2. Multiply by 7, mod 1000: `sten_int = (7 · ten_int) mod 1000`.
  3. Decompose `sten_int` into hundreds, tens, and ones digits, which become the Sten vector `(a, b, c)`.

- Inverse (`sten → ten`): the same shape with multiplier `143` (since `7 · 143 = 1001 ≡ 1 mod 1000`):
  1. `sten_int = 100·a + 10·b + c`.
  2. `ten_int = (143 · sten_int) mod 1000`.
  3. Decompose into digits to get the Ten `(a, b, c)`.

This is a bijection on `[0, 9]^3` because `gcd(7, 1000) = 1`.

Worked example: Ten `(1, 2, 3)` displays `123`; `7 · 123 = 861`; Sten displays `861`. Round trip: `143 · 861 = 123123`; `123123 mod 1000 = 123` ✓.

Sten registers the same two coord-system names as simple (`abc` base, `aqr` view) with the same forward/inverse formulas linking them. As a distinct vector space, its coord letters do not collide with Ten's. Mod-10 arithmetic and the overridden function table of §B.3 apply identically inside Sten.

---

_End of Iris Specification, v0_

```

```
