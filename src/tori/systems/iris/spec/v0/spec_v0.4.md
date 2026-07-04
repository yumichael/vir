---
title: Iris Language Specification
version: 0.4
status: draft
---

# Iris Language Specification

## Overview

Iris is a small, declarative DSL for generating, transforming, and reordering arrays of vectors. Its primary intended domain is color (arrays of colors in named color spaces), but the language is agnostic to such interpretation at the syntactic and semantic core. Any **domain** implementation can be **bound** to the core language features to instantiate an Iris **environment**. A domain comprises **vector spaces**, each of which has one or more **coord systems** and a **registry** of function and binary-operator definition bindings. The arrays of vectors that flow as inputs and outputs are tagged with information on what vector space their coordinates are based on.

A piece of Iris **source** compiles to one of three Python function shapes — a **generator**, a **transformer**, or a **permuter**. These are produced by the three compile entry points described in the _Compilation APIs_ section. The resulting compiled Python function is what is meant when this spec says "an Iris **program**."

One of the goals of Iris is to be able to encode generated arrays as filenames in a human-readable way. This is possible with an appropriate Unicode mapping of Iris source; Iris source itself consists of only standard ASCII characters. The filename Unicode mapping is not part of the spec but is probably exposed as part of the actual implementation.

Throughout this spec, examples use the built-in **Color domain** (the standard sRGB and OKLAB vector spaces described in the _Color domain_ appendix). When an example uses a letter like `R`, `H`, `D`, `K`, `I`, etc., that letter's meaning is the one given in the Color domain registry unless the surrounding context makes it clear that some other domain is in use.

## Notation conventions

Code in `monospace` is usually literal Iris source, but the same monospace formatting in this document is also used for:

- English metavariable names standing in for arbitrary subexpressions: e.g. `inner`, `expr`, `length`, `idx`.
- Semantic hints like `…`.
- Python-flavored pseudocode and slice notation: e.g. `arr[idx]`, `len(arr)`, `numpy.linspace(0, 1, N)`.
- Mathematical notation: e.g. `[0, 9]`, `(0, 1)`, `mod 10`.

You can tell which is which from context: anything that could not parse as Iris source (English words, Python operators, mathematical relations) is descriptive prose dressed up in monospace for legibility.

**Bolded** words are technical terms in the Iris language definition. Bolding is used solely for this purpose — never for emphasis and never for sectioning. Each bolded term is defined somewhere in the spec (not necessarily on first use). When you see a bolded word it is worthwhile to search the spec for variants of it. Beware that bolded terms may change form, e.g. get hyphenated when used as adjectives, turned into verbs/nouns, or made plural/singular.

_Italics_ are used for two purposes: prose emphasis (sparingly), and marking a section, subsection, or appendix when referenced by name from elsewhere in the spec. The italicized fragment is exactly the heading text (or the meaningful part of it; "Appendix: " prefixes are dropped in favor of the trailing word "appendix"). For example, _Coord assignment and override_, the _Color domain_ appendix, or the _Piecewise_ subsection of _Operations_.

This spec does not use numbered sections, numbered subsections, or numbered listings. Numbered lists appear only when describing a sequence in which the order matters (e.g. step-by-step traces). To find a topic, search for the italicized name or any keyword.

## Lexical structure

### Whitespace

All whitespace (spaces, tabs, newlines) is stripped before parsing. Whitespace is purely cosmetic; the parser sees no whitespace at all.

This rule means a single canonical form exists per piece of source. Two surface forms differing only in whitespace must produce identical parses. As a consequence, whitespace cannot be used to disambiguate.

### Identifiers

Iris uses an intentionally minimal **identifier** alphabet. Except vector space names, every identifier is exactly one letter.

- A lowercase letter (`a`–`z`) names a **coord** (within a coord system) or a sort key.
- A capital letter (`A`–`Z`) names a built-in **function**. Each capital is fixed-arity (0-ary or 1-ary) per the function registry.
- A dot-prefixed lowercase letter (`.x`, `.y`, …) names a **helper value**, scoped to its enclosing block.
- A dot-prefixed capital letter (`.X`, `.Y`, …) names a user-defined **helper function**, also scoped to its enclosing block.

Identifiers are exactly one letter. Multi-letter names (`.FOO`), digit suffixes (`.F1`), and mixed-case (`.Fa`) are not legal. User-defined `.X` and built-in `X` coexist — the dot prefix distinguishes them.

### Number literals

**Number literals** come in three forms:

- Integer: `0`, `45`, `100`.
- Decimal: `.5` or `0.5` are both legal — the leading `0` is allowed but not required. Trailing `.` is illegal (`5.` is not a valid literal). Disallowing trailing `.` frees up `.` as a universal prefix for other syntaxes.
- Fraction: `m/n` where `m` and `n` are integer-literal digit sequences. The `/` between two adjacent digit sequences binds at literal-parse precedence — tighter than any binary operator. Outside a literal context, `/` is the binary division operator.

Negation of a number literal is by the postfix `'` marker (see below): `5'` is the literal −5, `1/2'` is the literal −0.5. The negation is a postfix operator, not part of the literal token.

Convention: In any context where only values with absolute value in `(0, 1)` are admissible (piecewise markers, ratio rotations), dropping the leading `0` from a decimal is encouraged for visual neatness — `.5` reads more cleanly than `0.5` when only fractional values can occur. This is style, not enforcement.

The dual role of number literals (as constants and as scaling functions) is covered in the _Number literals as constants and scaling_ section.

### Negation marker `'`

`'` is the only negation syntax in Iris. It is a **postfix** marker that applies to whatever value sits to its immediate left:

- After a number literal: `5'` is −5, `1/2'` is −0.5.
- After a coord extractor: `a'` is the negative of coord `a`.
- After a function (with its options, if any): `F'` and `F:o:'` are `F` with its output negated.
- After any value expression: `expr'` is `expr` with its result negated. Use grouping if `expr` is more than a single unit.

`'` chains. `''` is double negation (equivalent to identity); longer chains are legal but pointless.

There is no unary `-` operator. `-` is strictly binary.

The negation marker is glued to the token it follows; nothing about it depends on whitespace (recall that whitespace is stripped before parsing).

`'` may not appear on the left-hand side of an assignment (e.g. `a' = expr` or `a_' = expr` are not legal). It only modifies value-producing expressions.

## Program structure

A complete piece of Iris source has the shape:

```
[ :environment: ] compound-value-expression
```

The `[` and `]` are not part of Iris — they mean the contained component is optional. The plain words (including the `-` symbol) are placeholders for valid Iris code. Everything else except the whitespace appears literally.

The environment (below) is optional — if not provided it should be expected that the source will be compiled by the latest version of the default environment.

### Environment

The environment can be any string not containing `:`. It's not specified how an implementation of Iris should handle the environment string, but this feature is at least present to allow Iris source to specify which environment (includes version) the code should be compiled against.

## Vector spaces and coord systems

A **vector space** has a fixed-arity coordinate tuple (typically 3) and one or more **coord systems**, each a named representation. One coord system per space is the **base**: linear operations (`+`, scalar multiply) and vector-native functions (`N`, `M`) are defined natively in the base. Other coord systems are called **alternate**.

Each coord system registers a tuple of single-letter coord names — typically length three (RGB, HSV, OKLAB, abc, …), but the tuple size is possibly variable, even within the same vector space. Coord letters from different tuples cannot mix in one coord assignment block.

A coord letter not assigned in a coord assignment takes the coord-system-declared default (typically `0`; some letters, like `h`, have no default and must be assigned).

`c` (chroma) in the default color space illustrates a special case: it is readable at vector level (e.g. as a sort key `!c`) because the runtime computes it on the fly, but it is not assignable in any coord system that does not register `c` in its coord-name tuple.

Each vector space must also declare a **default vector**, used as the value of an empty grouping `{}` (see _Grouping operators_). The default vector cannot be assumed to be the vector produced by filling in each coord system's per-coord defaults — defaults across coord systems may conflict — so the domain states it directly.

### Vector-space wrap

Vector spaces are specified by a `name<>` **wrap** and supply its body as an expression evaluated in that space:

- `s<expr>` — the standard sRGB color space (see the _Color domain_ appendix).
- `ok<expr>` — the OKLAB color space (see the _Color domain_ appendix).
- `ten<expr>` — the Ten space for testing (see the _Test domain_ appendix) (not exposed in production usage).
- `name<expr>` — any registered vector space.

Vector-space wraps may nest: `s<… ok<…> …>` is well-formed.

> **TODO:** specify exactly where in the grammar a vector-space wrap may appear. (Originally permitted at the top of the source and as a value seed within an expression; the v0.4 restructuring may want to broaden or pin this down.)

Within a vector-space wrap, vector values not further nested in another vector-space wrap are computed and represented in the base coord system. On nesting vector-space wraps, if values specific to the nested vector space are needed, the cross-vector-space **mapping** specified under the domain is applied to get the values, possibly change them, and then mapped back to the original vector space on leaving the nested wrap. Working at the vector space level, the cross-vector-space mappings are between the base coord systems of the vector spaces.

### Coord systems

In short, vectors can be initially defined as coordinate-wise arrays under any coord system in the surrounding vector-space context (see _Coord assignment and override_); or they can be defined using a coord override of a previously defined vector, under different coord systems.

### Coord system mapping determination

Although suppliers of Iris domains should take care that mapping-inverse-mapping pairs between coord systems faithfully recover the original data on a round trip, this is practically impossible in floating-point computing. Therefore Iris has a need to provide deterministic conditions under which mappings are used.

- **Direct mappings** between any two coord systems are freely defined by the domain. This way it's up to the domain definition to solve the problem of quadratic blowup of pairs of coord systems, e.g. by using paths in a tree to represent all direct mappings.
- If the Iris code enters a vector-space wrap or a different coord system block (even if within the same vector space) and values from the new coord system are used, the direct mapping from the previous coord system to the new one is applied and the direct inverse is applied again on exit.

### Numerical dtypes

Two distinct numeric kinds coexist in Iris, and they don't get coerced into each other:

- Vector coordinate values are IEEE floating-point (default `float64`; the `value_dtype` parameter). Anything appearing as the value of a coord — RGB channels, OKLAB axes, the `[0, 9]` Ten coords as they appear inside vector arrays, the result of every coord-level expression — is float.
- Indices, lengths, and other bookkeeping are integers (default `int64`; the `count_dtype` parameter). This includes array lengths, segment boundaries, resequence index arrays, slice endpoints, RNG counter positions, and the `int_array` returned by `compile_permuter`.

## Array division

Every Iris **array value** carries a **division**. A division describes how the array's entries are organized into a hierarchy of five **division levels**:

| Level | Division unit |
| ----- | ------------- |
| `4`   | array         |
| `3`   | partition     |
| `2`   | segment       |
| `1`   | atom          |
| `0`   | entry         |

An array is **partitioned** into **partitions**; each partition is **segmented** into **segments**; and each segment is **atomized** into **atoms**. The array, partitions, segments, atoms, and entries are collectively **division units**. Except for the array itself, each division unit is a contiguous part of its parent in the current array order.

Outside `[(…)]`, every atom consists of one entry. An atom may carry multiple entries only while evaluating an atomizing grouping; see _`[(…)]` atomizing grouping_.

The initial division for a newly introduced array value is one partition spanning the array, one segment spanning that partition, and one atom per entry.

Some functions have configurable **item** and **scope** division levels. The division units at the item level are the individual items processed by the function. The division units at the scope level are the independent scopes within which those items are enumerated. The **item count** for one scope is the number of item-level units it contains. Both levels are interpreted in the current division, and `item` must be less than or equal to `scope`. When they are equal, each scope contains one item.

Unless stated otherwise, operations run independently over partitions. A configurable scope overrides that default; in particular, an array-level scope may process items from multiple partitions together. Functions that produce one result for an item or scope broadcast that result to every entry in that division unit. They do not otherwise change the division.

### How grouping operators affect array division

There are four postfix grouping operators — `{…}`, `[…]`, `(…)`, and `[(…)]` — and they differ precisely in how they affect the division on entry and exit. Each may contain piecewise markers (see _Piecewise_) inside its body.

Grouping operators do not accept `item` or `scope` options. Their division-level behavior is fixed:

- `(…)` **refines partitioning from segments**. On entry, each input segment becomes its own partition. Piecewise markers and nested operations may further refine partitioning and segmentation. On exit, the temporary partitioning is undone, and all partitioning and segmentation refinements defined inside are retained as segmentation of the result.
- `[…]` **forgets segmentation**. On entry, input segmentation is ignored; each partition has one segment spanning it. Piecewise markers further partition. On exit, the temporary partition refinement is undone, but the piecewise refinement is converted into segmentation.
- `{…}` **lets array division pass through**. On entry, input segmentation is preserved. Piecewise markers further partition. On exit, the temporary partition refinement is converted into segmentation while any deeper segmentation defined inside is kept.
- `[(…)]` atomizes segments. On entry, each current segment becomes one atom carrying all of that segment's entries. Piecewise markers count these newly created atoms and further partition the body. On exit, each output atom becomes one segment and its carried entries return to one-entry atoms.

When a grouping has no piecewise content, it introduces no additional piecewise partitioning.

When operations do not care about segmentation or atomization, use `{…}` by default.

`_` (concatenation; see the entry under _Operations_ and the _Color domain_ appendix) joins separately defined partitions. This is true both in value-seed context and in operation context.

### Division effect of operations

Ordinary operations leave partitioning alone and act on the current atoms within each partition, using segmentation when relevant. The full table:

| Construct                                                                     | Effect on division                                                                              |
| ----------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Initial state (on entry to a partition)                                       | one segment spanning the partition; one atom per entry                                          |
| `!k` (sort)                                                                   | refines: each segment is further subdivided into `k`-tie segments; atoms preserved              |
| `@` (bare reverse)                                                            | segment boundaries preserved; atom order reversed within each segment                           |
| `~` (bare random shuffle)                                                     | segment boundaries preserved; atoms randomly permuted within each segment                       |
| `#n`, `#/n`, `$n`, `$/n` (blocking / striding)                                | segmentation redefined to those blocks of atoms                                                 |
| `#~n`, `#@n`, `$~n`, `$@n` (intergroup variants)                              | segmentation redefined to those blocks, then `[(…)]` reorders the resulting block segments      |
| `^…` (rotation)                                                               | rotates atoms, then resets segmentation to one segment spanning the partition                   |
| Piecewise inside `{…}`                                                        | (see _Grouping operators_)                                                                      |
| Piecewise inside `[…]`                                                        | (see _Grouping operators_)                                                                      |
| Piecewise inside `(…)`                                                        | (see _Grouping operators_)                                                                      |
| Piecewise inside `[(…)]`                                                      | markers count the atoms created on entry; output atoms expand as segments                       |
| `[reseq]`                                                                     | indices select atoms within each partition; output has one segment per partition                |
| `(reseq)`                                                                     | indices select atoms independently within each segment; segment boundaries preserved            |
| `[(reseq)]`                                                                   | current segments become atoms, then indices select those atoms within each partition            |
| `\`, `\\` (chains)                                                            | resets segmentation to one segment spanning the partition                                       |
| Value-based binary operators (`+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, `\|`) | TODO — to be filled in by the spec author                                                       |
| `_` (concatenation)                                                           | TODO                                                                                            |
| Function application (postfix function on a value)                            | preserves division; generated or selected values are broadcast within their item or scope units |
| Coord extractor (postfix coord letter)                                        | TODO                                                                                            |
| Coord override (inside `{…}` / `[…]` / `(…)` / `[(…)]`)                       | TODO                                                                                            |
| `[(value_or_op_expr)]` atomizing grouping                                     | atomizes current segments; body result expands each output atom as one segment                  |

Segmentation is a property of the current state, not of the next operation. It does not depend on how the next operation will be applied.

The value-based binary operators have their array-division semantics fixed as part of their definitions in the domain registry rather than the language core; for the built-in Color domain they are tabulated in the _Color domain_ appendix.

## Value kind and resolution

The term **value** means either a **vector** or a **scalar**. Every Iris expression produces an array value: an ordered array whose entries are values, together with the array's division.

Every expression has a **shape**. Shape has two compile-time axes:

- **Value kind** — either vector or scalar.
- **Value resolution** — the finest division level at which evaluation may produce independently determined values.

Value resolutions are:

- **Array-resolved** — one independently determined value for the array.
- **Partition-resolved** — one independently determined value per partition.
- **Segment-resolved** — one independently determined value per segment.
- **Atom-resolved** — one independently determined value per atom.
- **Entry-resolved** — one independently determined value per entry.

A **constant value** at a division level is a value determined once for each unit at that level and broadcast to all entries in that unit. Constant vectors and scalars may therefore be array-resolved, partition-resolved, segment-resolved, or atom-resolved.

Value resolution describes evaluation structure, not the equality of runtime results. An entry-resolved computation may happen to produce equal values for every entry in an atom, segment, partition, or array. Static resolution remains entry-resolved unless the compiler can prove a coarser resolution.

Item counts at nested evaluation levels may not be known until runtime, but the value kind and value resolution of each expression after all helper-function expansions are known at compile time. Values retain the coarsest resolution the compiler can guarantee when combined or operated on. Values are freely broadcast in the vector dimension (scalars broadcast to each coordinate in the base coord system) and across contained division units (for example, a partition-resolved scalar can be used where a segment-resolved or atom-resolved scalar is needed within that partition). Operations derive their value kind and value resolution from the value they are attached to.

### Representative reads

Some operations require one specific value from an array, partition, segment, or atom. These operations use the division unit's **representative value**, defined as the value of its first entry in current array order. The representative of an entry is the entry's value itself.

A representative read always selects the first entry, but a compiler-configured **representative-read policy** controls what validation surrounds that selection. A policy is configured independently for each non-entry level (`array`, `partition`, `segment`, and `atom`) and has one of four values:

- `allow` — select the representative without compile-time diagnostics or runtime validation.
- `warn` — if equality is not statically guaranteed, emit a compile-time warning explaining that runtime inequality will warn. At runtime, validate the entries in every read unit; warn on an unequal unit, then continue using its representative.
- `error` — if equality is not statically guaranteed, emit a compile-time warning explaining that runtime inequality will be an error. At runtime, validate the entries in every read unit and fail on an unequal unit.
- `strict` — require the compiler to guarantee that every entry in each read unit equals its representative. If it cannot, compilation fails. No runtime validation is needed.

The compile-time decision is conservative. For example, if an operation needs one scalar per segment and its argument is atom-resolved, equality within each segment is not guaranteed merely because a particular runtime input may happen to contain equal atom values. The `warn` and `error` policies still compile such a program and perform their respective runtime checks; `strict` rejects it unless some stronger static analysis proves equality.

## Functions

A **function** is a built-in capital letter (from the function registry of the active domain) or a user-defined helper function (a `.`-prefixed capital). Coord extractors (lowercase coord letters) are _not_ functions — they are described separately in _Coord extractors_.

### Surface syntax

A function appears postfix. Its general form is

```
function:semantic-options;call-site-identity;division-options:'
```

where:

- `function` is the function name (a single capital, possibly with `.` prefix for user helpers).
- `semantic-options` is a `,`-separated row of scalar values defined by the function registry. Blank slots use registry-declared defaults or are disallowed by the function definition.
- `call-site-identity` is an optional explicit override for the identity used to fix RNG generation (see _RNG_). It is blank for calls that do not override their identity.
- `division-options` is a `,`-separated row of named division settings. The currently defined names are `item` and `scope`.
- `'` is an optional negation marker, applied after the function has been evaluated.

The rows are separated by `;`. Trailing blank rows may be omitted, so existing short forms do not need empty separators. The fixed identity row separates the primary semantic parameters from the extensible behavioral-option rows that follow it; future option-row families are appended after the division row.

Division levels are integer literals from `0` through `4`. A function rejects division names it does not support, and a call specifying both levels requires `item <= scope`.

Option-bearing non-function constructs use the same row positions. For example, `~:;1:` and `[0,+,+]:;2:` put their call-site identities in the second row; neither construct currently accepts division options.

The function is applied to whatever value sits to its immediate left:

```
value F                         — apply F to value
value F:o0,o1:                  — semantic options o0, o1
value F:o0,,o2:                 — blank semantic slot uses its default
value F:o0;id:                  — explicit call-site identity
value F:o0;;item=1:             — division option with blank identity row
value F:o0;id;item=1,scope=3:   — all three currently defined rows
value F'                        — F's output negated
value F:o:'                     — F with options, output negated
```

Application is by juxtaposition. There are no parentheses around function arguments.

### Reading direction

In a postfix juxtaposition like `value F G H`, the leftmost element comes first and each subsequent token is applied to whatever the running result is at that point. So `value F G H` is `H(G(F(value)))` in conventional notation. All juxtaposed components within a unit — functions, postfix coord extractors, scaling literals, the negation marker — read left to right.

### Arity, promotion, and operation context

Each capital letter has fixed arity (0-ary or 1-ary) per the registry.

In operation context, a 0-ary function that appears in a postfix slot is implicitly promoted to "ignore input, return the 0-ary value." Operation context always has an input flowing through it, so even a 0-ary function used in a postfix position still receives that input and discards it. For example, `value Z` applies the 0-ary random source `Z` and the result replaces the input while retaining its division.

Linear-ramp 0-ary functions support both `item` and `scope`. They generate one ramp independently within each scope, using that scope's item count as the ramp length, and broadcast each generated ramp value to every entry of its corresponding item. Their defaults are `item=1,scope=3`: one value per atom and one independent ramp per partition.

Random-generator 0-ary functions support `item`. They sample once for each item-level unit and broadcast that sample to every entry in the unit. Their default is `item=1`. Inside `[(…)]`, this specifically means one random sample per newly created atom, broadcast to all entries carried by that atom so that the result fills the array.

All local 1-ary functions support `item`, with default `item=0`. At the default, they apply entry by entry: atomization does not collapse distinct entry values inside an atom. At a coarser item level, a function reads each item's representative, applies the function once, and broadcasts the result to all entries in that item. The applicable representative-read policy governs that read.

Non-local 1-ary functions support both `item` and `scope`, with defaults `item=1,scope=3`. They treat each item-level unit as one input to an aggregation performed independently within each scope, then broadcast the aggregate result to every entry in that scope. Whether an aggregation reads item representatives depends on the function; for example, a sum does, while a count does not.

The results of ramp, random-generator, and local 1-ary calls are no finer than item-resolved. The result of a non-local 1-ary call is no finer than scope-resolved. A compiler retains a coarser resolution when it can guarantee one.

In value context (e.g. when assigning to a helper or coord), no such promotion occurs; a 0-ary function used there just produces its value.

### Componentwise vs vector-native

Each function registry classifies each function as one of:

- **Componentwise** — applies per-coord. Works at any coord system; broadcasts at vector level.
- **Vector-native** — requires the full vector (e.g. `N` is a vector norm-normalize, `M` is a magnitude). Vector-level only; cannot appear inside a coord-level expression.

Most user-facing functions are componentwise. Vector-native functions are an explicit exception that the registry calls out.

## Number literals as constants and scaling

Number literals (possibly negated) have dual roles. The role is determined purely by what sits to the literal's immediate left in the expression:

- If a number literal is _not_ applied to anything to its immediate left, it is a **constant**: it stands for the value it represents. This applies in both value and operation context.
- If a number literal is applied in a postfix manner to a term to its left, it acts as a 1-ary **scaling function**: it multiplies that term by itself.

The evaluation context determines the constant's value resolution and broadcasts it through the corresponding division units.

For example:

- `5` standalone — the constant scalar 5.
- `K 2` — apply the linspace ramp `K`, then scale the result by 2. Equivalent in value terms to `2 * K`.
- `value F 3 G` — apply `F` to `value`, scale by 3, apply `G`.

Two adjacent number literals cannot juxtapose freely as separate units: `x^34` parses the `34` as a single integer literal (so "rotate `x` by 34"). To express "rotate by 3, then scale by 4," use a `\` between them: `x^3\4`.

A scaled standalone literal is just a literal: `5 K` parses as "constant 5, scaling-function `K` applied" — but `K` is the linspace ramp and ignores the value it scales (it's a 1-ary function in operation context that doesn't read its input), so the result is just `K`'s linspace ramp.

## Coord extractors

A **coord extractor** is a lowercase coord letter used postfix on a value. It extracts the named coord from each vector in the value's vector array, producing a scalar array with the same division.

- `v a` — extract coord `a` from each vector in `v`.
- `v a'` — extract coord `a`, then negate.

A coord extractor is _not_ a function (it is not registered in the function registry). It is kept syntactically distinct so that the spec's notion of "function" stays tightly scoped to registered callables.

Any coord from any coord system in the currently active vector space can be extracted from a vector. The runtime applies whatever coord-system mapping is needed.

The bare lowercase letter on the left-hand side of an assignment or override (e.g. `{a = expr}` or `{a_ = expr}`) is _not_ a coord extractor — it is the assignment target. The parser distinguishes the two by the presence of `=`.

## Operations

This section describes the postfix operations that act on a value flowing through an expression. Grouping operators (`{}`, `[]`, `()`, `[(…)]`) are covered in _Grouping operators_; they too are postfix operations but warrant separate treatment.

As a value flows through postfix operations, its valuation tracks division state continuously. Segmentation determines whether a fixed-level "bare" operation acts on a partition or independently within each segment. Atomization determines the units indexed, sorted, shuffled, rotated, blocked, or selected by a resequence. These operations have the fixed division behavior defined below; they do not accept division options.

### Sort keys

`!k` sorts ascending by key `k`. `'` flips to descending: `!k'` sorts descending. Multi-letter sort-key distribution (e.g. `!ab` meaning `!a!b`) is _not_ supported — each sort is a separate `!k`.

A key `k` is one of:

- A coord extractor: `!a`, `!a'`.
- A helper value or function reference: `!.x`, `!.x'`, `!.F`, `!.F'`.
- `!{expr}` — an operation expression whose evaluation against the left operand produces the sort key.
- `![expr]` — same, but using `[]` segmentation behavior for the evaluation.
- `!(expr)` — same, but using `()` segmentation behavior.
- `!I` / `!I'` — sort by the present representative values of the partition's atoms, ascending / descending. This relies on `I` being the identity function in the Color domain; in other domains, the corresponding identity function (if any) plays this role.

When the right argument is a grouped expression (`{…}`, `[…]`, `(…)`), the inside is evaluated as an operation expression against the left operand. An empty input reference inside the grouping (see _Empty input_) resolves to that left operand.

The sort-key value itself must be scalar and provide one representative key per atom in the operand partition. If the key value has finer resolution than atom-resolved, the representative-read policy for atoms applies. The key's own array division is otherwise ignored — only its representative atom values matter. Vector values cannot be used as keys; vectors have no canonical coord ordering, so lexicographic vector sorts are not a concept in Iris.

Sorting has fixed division behavior: it stably sorts atoms independently within each segment. Ties preserve pre-existing atom order. After sorting by `k`, each pre-existing segment is further subdivided into `k`-tie segments. `!` does not accept `item` or `scope` options.

`!` binds tightly: `x ! a + b` parses as `(x ! a) + b`. To sort by `a + b`, write `x !{a + b}`.

> **TODO:** the v0.1 spec restricted coord-letter sort keys at coord level (only `!I` / `!I'` were allowed). The intent for v0.4 is to lift that restriction, but the exact semantics need to be filled in. For now, treat coord-level sort keys as restricted to `!I` and `!I'`.

### Bare per-segment ops

Three operations are **bare** (no `!` prefix) and apply per-segment by default:

- `` (empty string) — identity (preserve current order). Note this is also the empty-input reference (see _Empty input_); context disambiguates.
- `@` — reverse current order.
- `~` — random permutation (uses the RNG). Accepts an explicit call-site id option: e.g. `~:;1:`.

Stable sorts and `~` both respect segment boundaries when applied per-segment.

### Blocking and striding

**Blocking** and **striding** operations redefine segmentation, ignoring prior structure:

- `#n` — consecutive blocks of size `n`.
- `#/n` — same as `#` followed by the partition's atom count divided by `n`.
- `$n` — strided blocks: in Python notation, `order[0::n]`, `order[1::n]`, …, `order[n-1::n]`, concatenated.
- `$/n` — same as `$` followed by the partition's atom count divided by `n`.

In all of them, the partition's atom count must be divisible by `n`.

**Intergroup** variants combine blocking with an atomizing operation over the block list: `#~n` ≡ `#n[(~)]` (block then shuffle blocks); `#@n` ≡ `#n[(@)]` (block then reverse blocks); same for `$`.

### Rotation

`^n` **rotates** left by integer `n`. `^m/n` and `^.f` rotate by ratio (must resolve to an integer index — see _Piecewise_ for the same exact-integer rule on fractional indices). Postfix-negating the number using `'` reverses direction: `^3'` rotates right by 3.

Rotation resets segmentation to one segment spanning the partition. (Per-segment rotation is achieved with `(^…)`.)

### Piecewise

Iris has a **piecewise** construct, used as the body of any of the four grouping operators. The body has the form

```
expr_0 ; n_1 ; expr_1 ; n_2 ; … ; n_k ; expr_k
```

with `k + 1` slots separated by `k` numeric markers. Each `n_i` is a cumulative prefix endpoint in atom coordinates: `expr_i` operates on the slice beginning at atom index `n_i` and ending at atom index `n_(i+1)` (exclusive). The first slot's beginning index is 0 and the trailing slot ends at the end of the partition. Inside `[(…)]`, these coordinates count the atoms newly created from the input segments on entry.

Markers, as numerical values, must be strictly increasing along the chain. After this op, segmentation is exactly the atom slices defined by the markers (see _Grouping operators_ for which grouping retains this and which converts it).

A marker may be:

- An integer (absolute index).
- A ratio `m/n` ∈ (0, 1) or decimal `.f` ∈ (0, 1). The ratio resolves to `ratio × partition_atom_count`, which must be an integer exactly; otherwise it is an error.
- A `'`-negated integer (complement: `partition_atom_count − n`), e.g. `3'`.

A slot may be empty — by the empty-input rule (see _Empty input_) the empty slot is just the input value flowing through unchanged.

Examples:

- `[!a;3;@]` on an input with six one-entry atoms applies `!a` to the first three atoms and reverses the last three.
- `{1K;1/3;2K;2/3;3K}` is three thirds: constant 1 ramp, constant 2 ramp, constant 3 ramp (each `K` scaled by a different constant). Equivalent to `{1K} _ {2K} _ {3K}` (where each `_`-joined piece's length is determined by the surrounding value-seed length rules — see the _Color domain_ appendix's `_` entry).

Note that piecewise and concatenation (`_`) interact differently with value vs operation context: in value-seed context, piecewise distributes the target entry count across slots; in operation context, piecewise distributes the input atom count across slots and `_` joins differently-shaped partitions. See the _Color domain_ appendix's `_` entry, the _Piecewise_ subsection of _Operations_, and the _Concatenation of value-seed pieces_ subsection of _Coord assignment and override_ for the details. _Be aware of this when mixing the two contexts._

### Resequencing

A **resequence** body produces a new array from an existing one by selecting atoms by index. Its grouping determines the selection scope and which atoms the indices name:

- `[reseq]` — within each partition, indices select that partition's atoms.
- `(reseq)` — within each segment, indices select that segment's atoms independently.
- `[(reseq)]` — within each partition, the current segments first become atoms and the indices then select those atoms.

Body terms (comma-separated):

- Integer index: `0`, `3`, `1'` (last). Negative-style indexing via `'`-negation.
- Fractional index: `1/2`, `.5` — the index is `ratio × input_atom_count`, which must be an integer exactly. (No rounding or truncation: a non-integer is an error.)
- Slice: `start:stop` (Python semantics, stop exclusive). Either endpoint optional. Endpoints may be integer, fractional (with the same exact-integer requirement), or `'`-negated.
- `*` — random index, with replacement. Each `*` is an independent uniform draw.
- `+` — random index, drawn without replacement from the complementary pool: the set `[0, input_atom_count)` minus the indices that are _explicitly_ picked by integer, fractional, or slice terms elsewhere in the body. The random `*` terms do not constrain the pool (they are themselves random and may collide with `+` draws or each other). If there are `k` `+` terms, the collection of all `+` results together is a uniform random sample without replacement of size `k` from the complementary pool.

Repetition is permitted (`1,1,1`). Atoms not referenced are dropped. The output atom count need not match the input atom count.

In strict reordering contexts (see the _`compile_permuter`_ subsection of _Compilation APIs_), the complete program must be provably equivalent to a permutation of the array's entries.

Resequencing is not allowed nakedly inside nontrivial piecewise bodies — `[2,1,3;1/2;]` is not allowed but `[[2,1,3];1/2;]` is.

A resequence can get a call-site id override option: `[0,+,+]:;2:`.

Disambiguation: `[X]` and `(X)` always parse as a wrapper around an operation expression, not as a single-element resequence. To denote a single-element resequence, use a trailing comma: `[1,]`, `(1,)`. Multi-element resequences `[1,2]` and `(1,2)` are unambiguous (the `,` distinguishes them from any operation expression).

### Chain operators

- `\` joins **units** into **terms** (higher precedence; sequential apply).
- `\\` joins **unit expressions** into **expressions** (lower precedence; sequential apply across full unit expressions).

Both reset segmentation. See _Operator precedence_ for the full precedence ladder relative to binary value-based operators.

## Grouping operators

The four grouping operators `{}`, `[]`, `()`, and `[(…)]` differ in array-division behavior (see _Array division_). This section covers their other roles.

### `{…}`

Three distinct uses of `{…}`:

- As a **value seed**: an initial value at the leftmost position of a value expression. The body can be a coord-assignment block (`{a=expr_a, b=expr_b, …}`), a compound value expression with helpers (`{.x=expr, value-expr}`), or a piecewise of value expressions for value-seed context. Empty `{}` is a special value seed: it produces a constant vector whose value is the active vector space's default vector.
- As a **postfix segmentation-transparent grouping**: `value{op_expr}` runs `op_expr` on `value`, passing array division through.
- As a **postfix piecewise**: `value{op_0;n_1;op_1;…;n_k;op_k}` (with at least one piecewise marker `n_i`).

What disambiguates value-seed from postfix `{}`: whether something appears to the immediate left of `{`. If yes, it's postfix; if no, it's a value seed. (Empty `{}` likewise disambiguates: with no left operand, it is the default-vector seed; with a left operand it is segmentation-transparent identity.)

### `[…]`

Postfix grouping that **forgets segmentation** on entry. Its body may contain an operation expression, a piecewise of operation expressions, a coord override, helper definitions, or a resequence.

### `(…)`

Postfix grouping that **refines partitioning from segments** by promoting each input segment to its own partition on entry. Its body may contain an operation expression, a piecewise of operation expressions, a coord override, helper definitions, or a resequence.

### `[(…)]` atomizing grouping

`[(…)]` is its own distinct grouping operator (it is _not_ literally a `[…]` wrapping a `(…)`; for it to be recognized as `[(…)]`, the parens and brackets must match at the outer level). It atomizes segments: on entry, each current segment becomes one atom. If a segment contains multiple entries, the resulting atom carries all of those entries as one indivisible item while the body runs.

Inside the body, fixed atom-based operations such as blocking, striding, sorting, rotation, and resequencing use the newly created atoms as their individual items. Functions using their default atom-level item setting, including `K`, `J`, and `R`, likewise produce one result per new atom. Because the entries inside an atom stay attached to that atom, reordering atoms reorders their carried entry spans as units.

The body may contain any operation expression, piecewise body, coord override, helper definitions, or resequence that is otherwise valid in a postfix grouping. Piecewise markers count the atoms created on entry. All operations remain available in nested children. Atomizing groupings may nest arbitrarily with one another and with `{…}`, `[…]`, and `(…)`; each `[(…)]` turns the segments present at its own entry point into the atoms of its body.

When an expression inside the body generates one value per atom, that value is broadcast to every entry carried by the atom, filling the result array when the atoms are expanded. Local 1-ary function application retains its entry-level default, so it preserves distinct values inside a multi-entry atom unless a coarser `item` option is explicitly requested. When an operation needs one value from a multi-entry atom, it uses the atom's representative value (see _Representative reads_).

When a ramp scope contains only one atom-level item, its item count is 1. The standard `numpy.linspace` behavior applies: a length-1 linear ramp gives just the starting point.

`[(…)]` may appear anywhere a postfix grouping may appear.

### What can go inside each grouping

| Body form                                     | `{…}`                                             | `[…]`               | `(…)`               | `[(…)]`             |
| --------------------------------------------- | ------------------------------------------------- | ------------------- | ------------------- | ------------------- |
| Operation expression                          | ✓                                                 | ✓                   | ✓                   | ✓                   |
| Piecewise body                                | ✓                                                 | ✓                   | ✓                   | ✓                   |
| Coord assignment                              | ✓ (value seed only)                               | —                   | —                   | —                   |
| Coord override                                | ✓                                                 | ✓                   | ✓                   | ✓                   |
| Helper definitions (prefix-only, before body) | ✓                                                 | ✓                   | ✓                   | ✓                   |
| Resequencing                                  | (n/a)                                             | ✓                   | ✓                   | ✓                   |
| Empty body                                    | default vector (value seed) or identity (postfix) | TODO if any meaning | TODO if any meaning | TODO if any meaning |

A single grouping body cannot mix a coord-assignment / coord-override list with an operation expression. To do both, chain groupings: `x{a_=a+1}{F G}`. (A grouping may still start with helper definitions before either kind of body.)

Value expressions cannot appear in a postfix position. They live only inside `{…}` as a value seed. The `[…]`, `(…)`, and `[(…)]` operators are strictly postfix.

## Empty input

In any position where a value expression is expected and the slot is parsed as empty (between delimiters, before or after an operator, etc.), the empty slot denotes the input value to the enclosing operation. This is the **empty input** rule. It replaces the `?` family from v0.1.

Examples:

- `something{.x=, H .x}` — inside the `{}`, the helper `.x` is defined as the empty input, i.e. the value flowing into the block. Subsequent uses of `.x` reference that frozen snapshot.
- `{+ 4}` — inside the `{}`, the operation expression starts with `+`. The left operand of `+` is empty (= input); the right operand is `4`. So `{+4}` adds 4 to the input.
- Empty slot inside a piecewise body — just the input flowing through (identity on that slice).

Only the input to the _enclosing_ operation is accessible by empty input. There is no way to reach further outward to an ancestor's input via syntax alone. To use an outer input deeper inside, capture it explicitly with a helper value at the outer scope before entering the inner block.

## Coord assignment and override

### Coord assignment

A **coord assignment** block `{a=expr_a, b=expr_b, …}` declares the coords of an output array. It is a value seed: it produces an array of vectors from nothing. Each `expr_i` is a coord-level value expression evaluating to a 1-D coord array. Rules:

- Letters must come from a single registered coord-name tuple in the active coord system (you cannot mix `rgb` and `hsv` letters in one block). They are lowercase.
- The author writes assignments in an order that already satisfies the dependency DAG of output coords plus helper values. Implementations evaluate strictly left-to-right; if a left-to-right reading would reference a name not yet defined, that is a compile error.
- No coord letter or helper may be redefined within a scope.
- Self-reference (`{a = … a …}`, referencing `a` inside its own RHS) is a compile error.
- Unassigned coords take their declared default (e.g. `0` for most coords; `h` has no default and must be assigned if using a coord system with `h`).
- Helpers can be defined here too (before any coord assignment in the comma list).

Example: `{a=1, b=2, c=3}` produces vectors `(1, 2, 3)` understood as being in the `abc` coord system.

Because coord assignments are value seeds, they appear only inside `{…}`. They cannot appear inside `[…]`, `(…)`, or `[(…)]`. These postfix groupings can contain coord overrides, but not coord assignments.

### Coord override

A **coord override** block `{a_=expr_a, b_=expr_b, …}` is a postfix operation on its left operand (a vector array). It produces a new vector array with the named coords overridden.

- The bare letters `a`, `b`, `c`, … denote coord extractors on the input — equivalent to writing the input followed by the coord letter.
- The `_`-suffixed letter `a_` denotes the freshly overridden `a` (per the DAG of intra-block dependencies).
- Bare letters never refer to overridden `_`-suffixed values; they always refer to the input snapshot. This is what makes the bare-letter form unambiguous.
- An override may reference earlier overrides in the same block by their `_`-suffixed name: `b_ = a_ + 1` reads the overridden `a`.
- The final value of a coord is the longest-`_`-suffixed override.
- Helpers can be defined here too (before any override in the comma list).

Coord overrides may appear inside any of the four grouping operators. The override semantics are identical across them; the difference is only the array-division behavior of the grouping.

The same DAG / no-self-reference / left-to-right-must-respect-DAG rules from coord assignment apply.

### Concatenation of value-seed pieces

Arrays may be described in pieces that are concatenated. There are two syntaxes for this in value-seed context:

- Explicit `_`-**concatenation** chain: `{expr_0;len_0}_{expr_1;len_1}_…` — each piece is `{expr;len}`; pieces are joined by `_`.
- `;`-**piecewise** body form: `{expr_0;n_1;expr_1;n_2;…;n_k;expr_k}` — same cumulative-prefix-endpoint convention as a piecewise op.

Each expression above can be any compound value expression or naked coord-assignment body.

`_` form and piecewise form cannot be mixed at the same level.

The `;`s within piecewise bodies are the topmost syntax markers inside `{…}`; the following constructs may sit between them: compound value expressions, coord-assignment bodies. These two particular constructs have the `something=definition` form; they are only allowed inside `{…}`, not `[…]` or `(…)`.

Length-marker rules:

- Positive integer: absolute count/index.
- `'`-negated positive integer: complement count.
- Ratio in `(0, 1)`: fractional length; must resolve to an integer.

Fixed length vs ratio length regimes:

- Fixed-length regime: If any segment's marker is an integer, all must be integer or `'`-negated integer, and they must sum to the target length exactly.
- Ratio regime: All markers are ratios; the emitter picks the smallest target length compatible with all ratios (LCM of denominators), propagated upward.

In value-seed context, the length of the piecewise components is derived backward from the target length of the resulting array.

In operation context, `_` is plain concatenation; lengths are inherited from the input and therefore are not included.

`_` is strictly a binary infix; `_` does not appear in piecewise tail position or as a literal.

## Helpers

**Helpers** are like what other programming languages call variables. The important distinction is between helper values and helper functions:

- A **helper value** has its value evaluated at the definition site and subsequent references reference that locked value.
- A **helper function** (one of 0-ary function, 1-ary function, or binary operator) has its value evaluated each time at each call site using the call site's ambient context.

### Helper syntax

Helpers can be defined in any grouping `{…}`, `[…]`, `(…)`, or `[(…)]` body, at the front of the body (before the main body content). They act like `let` bindings — they are scoped to the grouping where they are defined, and cannot be redefined. Anything that uses them has to appear after their definition in the same grouping.

They come in four forms:

- `.v = expr` — value definition.
- `.F = expr` — a flexible-arity function: 0-ary in value context, behaves as 1-ary in operation context (ignoring its input).
- `.x .F = expr` — strictly 1-ary function. The bound argument is `.x`; the function name is `.F` (any letter). The argument-name-then-function-name order matches the postfix call convention.
- `.l .op .r = expr` — custom binary operator. `.op` is a `.`-prefixed token matching some existing built-in operator symbol (`.+`, `.-`, `.*`, …); the new operator inherits that symbol's precedence and associativity. `.l` and `.r` are the left and right helper arguments and can use any two distinct letters.

In all the above, `expr` must be a value expression.

A 0-ary helper (`.F = expr`) and a strictly 1-ary helper (`.x .F = expr`) are distinguished by their definition form, not by the call surface — both look like `.F` standalone or `x .F` postfix at a call site.

Definitions may reference earlier definitions in the same grouping; resolution is by DAG over the helpers' definitions. Self-reference and reference cycles are compile errors. The top-level source body counts as a grouping for helpers to be defined in.

### Helper values

Helper values appear as lowercase letters prefixed by `.`. Their values are frozen upon finishing their assignment and are scoped to the enclosing grouping.

Examples:

- In the coord-assignment block `{.x=R, h=.x, s=R, v=1}`, `.x` is defined as a helper value sampled randomly, then referenced for `h`.
- Compound value expression: `D{.x=R, .x 2}` (define `.x`, then return `.x` scaled by 2 — wait, actually `D` here would be the double function from the Color domain applied to the result of `{…}`).

Compound value expressions can be put inside one of the slots of a piecewise body, e.g. `{.x=R, .x D;1/2;K}`. So can coord-assignment or coord-override bodies — `{.x=R, h=H .x;1/2;r=K}` defines an array using coord-assignment separately in two sections.

### Helper functions

Helper-function (0-ary, strictly 1-ary, or binary operator) definitions combine two kinds of scope.

Names are lexically scoped. Every identifier mentioned in a helper-function body resolves against the surrounding lexical environment at definition time, not against the lexical environment at the call site. A helper value `.x` declared in a coord-assignment block at the call site is invisible to the helper function (unless directly passed in as a helper argument). This is conventional lexical scope and matches how identifiers behave in any function-defining language.

The **ambient context** is dynamically scoped. Iris source carries a body of implicit context that is not named by any identifier — it is read from the surrounding evaluation state. This includes:

- The current array division and division options (a 0-ary function whose body uses `K` without any nesting produces ramps using the call site's item and scope levels).
- The current segmentation (a helper-function body that uses bare `@` on a helper argument reverses according to the call-site segmentation of the value for that helper parameter).
- The empty-input reference: an empty slot inside a helper-function body resolves against the call site's input at the position the body is inlined.
- The active vector space and coord system (a helper-function body that reads coord letter `a` reads it from the call site's active coord system).
- The RNG salt path used to derive stream identities (see _RNG_).

When a helper function is invoked, its body sees the ambient context of the call site, not the definition site. Equivalently, you can think of every helper function as having a hidden additional parameter — the ambient context — that is automatically supplied by the caller. The helper-function body reads from that hidden parameter, and any reference to context-dependent constructs resolves against it. Shape compatibility, slot arity, variadic resolution, and mode-polymorphism checks are performed against the expanded form. The resulting analysis is identical regardless of whether the implementation actually inlines the body or emits a function call in the generated code; that choice affects only emitted-code size and JIT compilation time, not language semantics.

Note that the value of the argument(s) passed in to a helper function retains its original shape, so these definitions are generic over shapes; they can produce different shapes depending on the argument shape.

## Unified value/operation syntax

Iris source is built up from **units**, **terms**, and **expressions** using two chain operators. Both **operation** and **value** flavors exist; the surrounding context picks the flavor.

### Operation flavor

- **Operation unit**: a juxtaposed sequence of postfix operations applied to an implicit input. Each component (function, coord extractor, scaling literal, negation marker) consumes the running value and produces the next.
- **Operation term**: one or more `\`-joined operation units.
- **Operation unit-expression**: operation terms possibly joined by binary value-based operators.
- **Operation expression**: one or more `\\`-joined operation unit-expressions. An entire operation expression may be wrapped in `[…]`, `(…)`, `[(…)]`, or `{…}` to form an operation unit again. Multiple operation expressions may be placed inside a grouping as a piecewise body.

### Value flavor

The value flavor mirrors the operation flavor with the addition of a **value seed** at the very front.

- **Value unit**: `seed postfix-ops`. The seed (any value seed — coord assignment, helper value reference, 0-ary function, parenthesized value expression, etc.) is the only mandatory ingredient; the postfix-ops part is optional.
- **Value term**: one or more `\`-joined units. The first unit must be a value unit; later units in the chain are operation units (a value is now flowing).
- **Value unit-expression**: value terms joined by binary value-based operators.
- **Value expression**: one or more `\\`-joined unit-expressions. The first must be a value unit-expression; later slots are operation unit-expressions.
- **Compound value expression**: a value expression optionally prepended with helper definitions. A compound value expression may be wrapped in `{…}` to form a value unit again. Multiple compound value expressions may be placed inside `{…}` as a piecewise body.

A value expression is the form that ultimately specifies the output of an Iris source.

Value expressions cannot appear in a postfix position. They exist only inside `{…}` as value seeds (or at the top of source).

### Why two flavors share so much

Operation- and value-flavor expressions are structurally near-identical because they describe the same kind of computation tree — the only difference is where the input comes from (an explicit value seed vs an implicit input from the enclosing operation). Sharing the chain operators `\` and `\\`, the postfix-op set, the function-application rules, and the precedence ladder lets users transfer their intuition between contexts without learning two parallel syntaxes.

### Operator precedence

The full precedence ladder under regular expression contexts (e.g. function-option-specification context is excluded), high → low:

```
function juxtaposition / postfix-ops    (within a unit)
\                                       (term-level chain)
**                                      (right-associative)
* / // %
+ -
&
|
_                                       (concatenation)
\\                                      (expression-level chain)
,                                       (within a compound expression)
;                                       (piecewise separator)
```

Within the binary value-based operator block: all are left-associative except `**`, which is right-associative; `&` (elementwise minimum) binds tighter than `|` (elementwise maximum); `_` (concatenation) is the lowest of the value-based operators.

To reiterate in another way: the chain operators `\` and `\\` bracket the binary operators on both sides:

- `\` is tighter than every binary value-based operator. Units are first joined by `\` into terms; the binary operators then combine terms into unit-expressions. So in `A \ B + C \ D`, the term `A \ B` and the term `C \ D` are formed first, and `+` then combines them into a unit-expression.
- `\\` is looser than every binary value-based operator. Binary operators first combine terms into unit-expressions; `\\` then chains those unit-expressions.

Grouping overrides this precedence as usual.

## Compilation APIs

Three top-level compile entry points produce numba-compatible Python functions from Iris source.

### `compile_generator` — 0-ary

Signature of returned function: `(length: int, rng_key: int) → vector_array`.

The source is generative — its top level is a value expression that produces an array from scratch. Length is target-driven: the emitter computes `length_base` as the LCM of divisibility constraints (blocking, stride, fixed-length concat, length-changing resequencing) propagated backward from the intrinsically variable target length. The caller's `length` must be a multiple of `length_base`; the function checks this on entry.

Compiled-function metadata: `f.length_base : int`.

A generator source's top-level expression must be wrapped in a vector-space wrap. This lets the compiler know which vector-space coord system the output array should be returned in.

### `compile_transformer` — 1-ary

Signature of returned function: `(input_array: vector_array, rng_key: int) → vector_array`.

The source's top level is a value expression where the empty-input reference at the top is permitted (and resolves to the function's input argument). The body almost acts semantically as if wrapped in a top-level `{…}` placed to the right of a value term producing the input array; this analogy is broken only by the vector-space wrapping behavior (see below).

Length is forward-facing: input length determines the start, and operations propagate length forward. Length-changing ops (concat, fixed-length piecewise, length-changing resequencing) are allowed; their output length is computed from the input. The only divisibility constraints are those imposed by operations that read divided segments of the input (e.g. `#/3` requires input length divisible by 3).

Compiled-function metadata: `f.input_length_base : int` (LCM of input-side divisibility constraints; `1` if there are none).

A transformer source does not have to be wrapped in a top-level vector-space wrap. If no top-level wrap is given, the input vector array's vector space is used for the output. This is the only behavior deviation from seeing the top-level body as being wrapped in a `{…}`.

### `compile_permuter` — permutation-only

Signature of returned function: `(input_array: vector_array, rng_key: int) → int_array`.

Returns an integer index array `idx` of length `N` (input length) such that the equivalent transformer would produce `arr[idx]` for any input `arr`. The input array itself is required (not just its length) because sort-key reorder ops read coord values from the input to determine the resulting permutation.

The semantic pass enforces compile-time permutation purity: the source must be derivable to a permutation of the input array's entries only. Operations and constructs that change vector values (coord assignment, coord override anywhere), change array length (concatenation, length-changing piecewise, length-changing resequencing), duplicate or drop entries, or otherwise produce new values rather than reorder existing entries (for example, 1-ary value functions used as transforms) are rejected.

Value-producing constructs are still allowed in positions where they only contribute keys (e.g. inside `!{…}` sort keys), since the surrounding `!` reorders rather than transforms.

A resequence is locally permutation-pure iff, for an input selection scope containing `N` atoms, its output also contains `N` atoms, every term resolves to a distinct integer in `[0, N)`, and no `*` (random-with-replacement) appears. `+` (random-without-replacement) terms count toward the output count; `+,+,…,+` with `N` terms is a permutation. Fractional and slice terms are accepted when they resolve (at compile time if the count is known, otherwise at runtime) to a permutation: e.g. `(.4:.6,:.4,.6:)` is a valid per-segment permutation. Inside `[(…)]`, such a permutation moves multi-entry atoms as indivisible units, so selecting every atom exactly once still selects every carried array entry exactly once.

The vector-space wrap is optional for permutation-only sources whose operations never read a coord value (e.g. just `~`, `@`, `^3`).

### `determine_function`

Takes Iris source and returns an enum value from {Generator, Transformer, Permuter}. Generator is mutually incompatible with Transformer and Permuter; `compile_permuter` can only be fed a Permuter, but `compile_transformer` can be fed a Permuter too.

### Length propagation summary

| API         | Length determined by | Constraint propagation | Caller-facing metadata |
| ----------- | -------------------- | ---------------------- | ---------------------- |
| Generator   | caller (`length`)    | backward (LCM)         | `length_base`          |
| Transformer | input array          | forward                | `input_length_base`    |
| Permuter    | input array          | forward                | `input_length_base`    |

### Dtype parameters

Each compiled function has two dtypes set at code-generation time:

- `count_dtype` — integer type for counters, lengths, indices. Default `int64`.
- `value_dtype` — floating type for vector coordinates. Default `float64`.

These are not runtime arguments; choosing `float32`/`int32` produces a different compiled function.

### Representative-read parameters

Each compile entry point accepts compile-time representative-read policy settings for the array, partition, segment, and atom levels. Each setting is one of `allow`, `warn`, `error`, or `strict`, with the behavior defined in _Representative reads_. These settings control emitted validation but are not arguments of the compiled function.

## RNG

### Stream identity

The primitive RNG is **SplitMix64**, a counter-based generator deterministic in `(rng_key, *stream_ids, index)`. Each random-using construct in the source has a stable stream identity:

- the call to the random-using construct consists of a callstack of helper-function call sites leading up to the final call;
- each call site either gets an auto-generated stable syntactic hash for its id, or gets an explicitly provided id as part of the option list: `R:;id:`;
- together these ids form the `stream_ids` tuple (fixed length after compilation).

Why counter-based? SplitMix64 is fast, has good statistical properties, and lets us index a stream by integer position rather than stepping a state — which makes parallelism trivial and reproducibility unbreakable.

### Random counter indices use array positions

For each random-using construct, the index supplied to the SplitMix64 generator is based on the current array position at the point of the draw, not a position local to a partition. This prevents draws in different partitions of one array from reusing the same indices and producing synchronized patterns.

A random generator with `item=0` uses each entry's array index. At a coarser item level, it makes one draw for the division unit using the array index of that unit's representative entry, then broadcasts the result to every entry in the unit. Thus the default `item=1` uses the first entry's array index for each atom.

Concretely: if two `R` calls each produce one of two concatenated partitions of entry count `N/2` (e.g. `{R}_{R}`), the calls have distinct call-site identities and their item indices come from their positions in the combined array. With one-entry atoms, the first call uses `0..N/2−1` and the second uses `N/2..N−1`.

### No cross-N coherence

There is no cross-N coherence. Two calls of the same compiled function with different array lengths produce independent random patterns. There is no attempt to make the i-th draw at N=10 match anything specific at N=100, and no proportional-position rule.

Proportional locking would not be observable as "the same shape" because changing N adds elements at intermediate positions whose neighbors will be different draws regardless of whether some specific indices are aligned. So a proportional-position rule wouldn't deliver a useful guarantee, and the simpler "every length is its own world" model is more honest.

### Random primitives

The specific random primitives (`R`, `U`, `Z`, `B`) and the random reorder `~`, as well as the resequencing terms `*` and `+`, all draw from this RNG mechanism. The primitives' specific distributions are domain-defined; see the _Color domain_ appendix for the built-in set.

## Domain binding

The Iris core language is **domain-agnostic**: it defines the grammar, the array-division model, the unified value/operation syntax, the compilation APIs, and the RNG mechanism, all without committing to any specific vector spaces or function letters. A **domain** supplies the missing concrete pieces and is **bound** to the core to instantiate an **environment** in which actual Iris source compiles.

### What a domain supplies

A domain supplies:

- A set of **vector spaces**, each with a name (used in the `name<…>` wrap syntax).
- For each vector space, one or more **coord systems** with their coord-name tuples, per-coord defaults, and a **default vector**.
- Cross-coord-system **mappings** within each vector space, and cross-vector-space mappings between base coord systems.
- A **function registry**: the assignments of capital letters to functions, with each function's arity, semantic options, supported division options and defaults, and classification (componentwise, vector-native, or non-local).
- A **binary-operator registry**: the elementwise semantics of `+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, `|`, and `_`. The array-division behavior of each binary operator is part of its definition here, not in the core.
- Implementations of the random primitive distributions (`R`, `U`, `Z`, `B`) — the RNG _mechanism_ is core, but which distributions are exposed and how they map output bytes to values is domain.

### Core / domain boundary

What is core:

- Grammar (lexical structure, identifiers, number literals, the negation marker, the empty-input rule).
- Array division (array / partition / segment / atom / entry levels, division units, partitioning, segmentation, atomization).
- Grouping operator semantics (`{}`, `[]`, `()`, `[(…)]`).
- Sort keys, bare per-segment ops, blocking and striding, rotation, piecewise, resequencing, chain operators.
- Function-call syntax (postfix application, option rows, negation marker), division-option behavior, representative reads, and the rules of arity promotion and componentwise vs vector-native treatment.
- Coord extractor syntax.
- Helpers (values, functions, binary operators).
- Value and operation expression flavors, operator precedence.
- Compilation APIs.
- The RNG mechanism (SplitMix64, stream identity, counter indices from array positions, no cross-N coherence).

What is domain:

- Which letters are functions and what they compute.
- Which vector spaces exist and what their coord systems are.
- Coord-system and vector-space mappings.
- Binary-operator semantics and array-division behavior.
- Random primitive distributions.
- Default vectors.

### Binding and versioning

A bound environment is the pairing of the core language with one (or more — _TODO if multiple are ever to be supported_) domain. The optional `:environment:` prefix on an Iris source identifies which environment the source expects to be compiled against. Domains can be versioned independently of the core language; the environment string is the place where a domain version is selected.

The concrete API by which a domain is described and registered to the implementation is outside the scope of this spec.

## Appendix: Color domain

### Standard color space `s<>`

Standard RGB, range `[0, 1]` per coordinate (however float values are not clamped, either during processing or on output). Base coord system: linear `rgb`. Alternate coord systems: `rgb`, `hsv`, `htl`. Chroma `c` is readable in any expression but assignable only in coord systems that register it.

Default vector: `(0, 0, 0)` in the base `rgb` system (black).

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

The HSL view is named `htl` (rather than the common `hsl`) and uses `t` for its saturation rather than `s`, because HSV's saturation and HSL's saturation are different quantities — both letters live in the default color space simultaneously, so `s` and `t` had to be distinct letters.

Now for the functions. Each entry shows the symbol with its semantic and identity options and its semantics. The optional division row follows those rows. Functions are componentwise unless explicitly grouped under "non-local" or "vector-native" below.

The division-option families and defaults are:

| Function family                             | Supported division options | Defaults         |
| ------------------------------------------- | -------------------------- | ---------------- |
| Linear-ramp 0-ary (`K`, `J`, `O`)           | `item`, `scope`            | `item=1,scope=3` |
| Random-generator 0-ary (`R`, `U`, `Z`, `B`) | `item`                     | `item=1`         |
| Local 1-ary                                 | `item`                     | `item=0`         |
| Non-local 1-ary (`C`, `P`)                  | `item`, `scope`            | `item=1,scope=3` |

For example, `K:;;item=2,scope=4:` makes one array-wide ramp whose values correspond to segments, `R:;id;item=2:` samples once per segment, `I:;;item=1:` applies identity to each atom representative and broadcasts it within that atom, and `C:;;item=1,scope=2:` counts atoms independently in each segment. Sorting remains fixed and accepts no division options.

0-ary functions:

| Symbol    | Semantics                                                                                                                                                          |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `K`       | Closed linear ramp `[0, 1/(N−1), 2/(N−1), …, 1]` for the `N` items in each scope (i.e. `numpy.linspace(0, 1, N)`). Each value is broadcast within its item.        |
| `J`       | Right-open linear ramp `[0, 1/N, 2/N, …, (N−1)/N]` for the `N` items in each scope (`linspace(0, 1, N, endpoint=False)`). Each value is broadcast within its item. |
| `O`       | Both-open ramp for the `N` items in each scope: `[0, 1]`-spaced as if `N+2`, dropping both endpoints, and broadcast within each item.                              |
| `R:;id:`  | Independent uniform samples on `[0, 1)`, one per item and broadcast within it. `;id` pins the RNG stream.                                                          |
| `U:;id:`  | Independent uniform samples on `(−1, 1)`, one per item and broadcast within it (rejection sampling on `[0, 1)`, then scaled and shifted).                          |
| `Z:;id:`  | Independent standard-normal samples, one per item and broadcast within it.                                                                                         |
| `B:p;id:` | Independent Bernoulli samples with success probability `p` (default `0.5`), one per item and broadcast within it.                                                  |

1-ary functions, identity:

| Symbol | Semantics                                                                                                                                                   |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `I`    | Identity: returns its selected input unchanged. Primarily a hook for scaling literals (e.g. `[I5]` multiplies every entry by 5 under the default `item=0`). |

1-ary functions, waveforms — period 1, amplitude 1:

| Symbol    | Semantics                                                                                                                                                                                                                                |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `S`       | Sine of period 1: `sin(2π x)`.                                                                                                                                                                                                           |
| `Q:duty:` | Square wave of period 1, amplitude 1. Transitions from `−1` to `+1` at `0`; stays `+1` until dropping to `−1` at `duty`. With `duty = 0.5` (default) the function is odd except at the discontinuities, which take the right-hand value. |
| `W:rise:` | Sawtooth of period 1, amplitude 1. Value `0` at `0`. It is rising over fraction `rise` of the period. `rise = 0.5` is default. Function is always odd. At `rise = 0` or `1`, the discontinuity takes value `0`.                          |

1-ary functions, noises — semantics intentionally underspecified within these contracts:

| Symbol                      | Semantics                                                                           |
| --------------------------- | ----------------------------------------------------------------------------------- |
| `X:octaves,persistence;id:` | Simplex / fBm noise, optionally combined across octaves with the given persistence. |
| `F:alpha;id:`               | FFT / spectral noise with spectral exponent `alpha`.                                |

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

1-ary functions, non-local:

| Symbol | Semantics                                                                                                               |
| ------ | ----------------------------------------------------------------------------------------------------------------------- |
| `C`    | Count: returns the item count independently for each scope and broadcasts it to every entry in that scope.              |
| `P`    | Sum: sums the item representatives independently for each scope and broadcasts the result to every entry in that scope. |

1-ary functions, vector-native (require the full vector; vector-level only):

| Symbol | Semantics                                                   |
| ------ | ----------------------------------------------------------- |
| `N:p:` | Per-element `p`-norm-normalized vector. `p = 2` by default. |
| `M:p:` | Per-element `p`-norm magnitude. `p = 2` by default.         |

Now binary value-based operators. All apply entry by entry across operand arrays except `_` (concatenation, which joins arrays end-to-end). Precedence ladder is in the _Operator precedence_ subsection; semantics:

| Symbol | Semantics                           | Notes                                                                                                                                                                                                  |
| ------ | ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `**`   | Exponentiation (float power).       | Right-associative.                                                                                                                                                                                     |
| `*`    | Multiplication.                     |                                                                                                                                                                                                        |
| `/`    | Division (float).                   |                                                                                                                                                                                                        |
| `//`   | Floor division (still float-typed). |                                                                                                                                                                                                        |
| `%`    | Remainder (Python semantics).       |                                                                                                                                                                                                        |
| `+`    | Addition.                           |                                                                                                                                                                                                        |
| `-`    | Subtraction.                        | Strictly binary; no unary `−` exists.                                                                                                                                                                  |
| `&`    | Elementwise minimum.                | Tighter than `\|`.                                                                                                                                                                                     |
| `\|`   | Elementwise maximum.                |                                                                                                                                                                                                        |
| `_`    | Array concatenation (end-to-end).   | Lowest precedence; joins separately-defined partitions. Note: piecewise and `_` behave differently in value vs operation context — see _Coord assignment and override_ and the _Piecewise_ subsection. |

### OK color space `ok<>`

OKLAB. Base coord system: `lab`. Alternate coord systems: `lab`, `lch`. Coordinate conversions (between `lab` and `lch`, and between `lab` and the default sRGB base) are implemented in our own numba-compatible kernels, not by an external library.

Default vector: `(0, 0, 0)` in the base `lab` system.

The functions and binary-operator definitions are shared with the standard color space.

## Appendix: Test domain

### Ten vector space `ten<>`

A deterministic space designed for hand-traceable testing of every Iris feature.

- Coord systems:
  - `abc` (base), three coords each in `[0, 9]`.
  - `aqr` (alternate) related to `abc` by the cumulative-sum transformation:
    - Forward (`abc → aqr`):
      - `q = (a + b) mod 10`
      - `r = (a + b + c) mod 10`
    - Inverse (`aqr → abc`) (the differences):
      - `b = (q − a) mod 10`
      - `c = (r − q) mod 10`

  This pair is a bijection on `[0, 9]^3`.

- Default vector: `(0, 0, 0)`.

- Vectors are stored internally as 3-tuples of floats. In all examples, however, the values per coordinate are kept as integers in `[0, 9]`, so each vector is unambiguously displayed as a 3-digit integer `abc ∈ [000, 999]` (or `aqr ∈ [000, 999]`).
- All arithmetic is mod-10 (wrapping). Binary operators `+`, `-`, `*`, `&`, `|` apply coordinate-wise mod-10.
- Function definitions:

| Function | Semantics                                                       |
| -------- | --------------------------------------------------------------- |
| `A`      | mirror: `x if x ≤ 5 else 10 − x`                                |
| `C`      | item count within each scope, mod 10 (per coord)                |
| `D`      | double: `(2x) mod 10`                                           |
| `E`      | `(2**x) mod 10`                                                 |
| `H`      | half: `x // 2`                                                  |
| `K`      | integer linspace `[0, 1, …, (N−1) mod 10]`                      |
| `I`      | identity                                                        |
| `L`      | bit length of `x`                                               |
| `M`      | `(a+b+c) mod 10` (vector-native)                                |
| `P`      | per-coord sum of item representatives within each scope, mod 10 |
| `T:y:`   | translation: `(x+y) mod 10`                                     |
| `Y`      | negate: `(10−x) mod 10`                                         |

### Sten vector space `sten<>`

Another vector space, `sten<>`, allows us to exercise vector-space conversion. Sten is defined via the 3-digit integer-display interpretation:

- Forward (`ten → sten`):
  1. Interpret the Ten vector as `ten_int = 100·a + 10·b + c ∈ [0, 999]`.
  2. Multiply by 7, mod 1000: `sten_int = (7 · ten_int) mod 1000`.
  3. Decompose `sten_int` into hundreds, tens, and ones digits, which become the Sten vector `(a, b, c)`.
- Inverse (`sten → ten`): the same procedure with multiplier `143` (since `7 · 143 = 1001 ≡ 1 mod 1000`):
  1. `sten_int = 100·a + 10·b + c`.
  2. `ten_int = (143 · sten_int) mod 1000`.
  3. Decompose into digits to get the Ten `(a, b, c)`.

This is a bijection on `[0, 9]^3` because `gcd(7, 1000) = 1`.

Worked example: Ten `(1, 2, 3)` displays `123`; `7 · 123 = 861`; Sten displays `861`. Round trip: `143 · 861 = 123123`; `123123 mod 1000 = 123`.

Sten registers the same two coord-system names as Ten (`abc` base, `aqr` view) with the same forward/inverse formulas linking them. As a distinct vector space, its coord letters do not collide with Ten's. Mod-10 arithmetic and the function table of Ten apply identically inside Sten.

Default vector: `(0, 0, 0)`.

---

_End of Iris Specification, v0.4 draft._
