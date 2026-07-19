---
title: Iris Language Specification
version: 0.4
status: stable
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

_Italics_ are used for two purposes: prose emphasis (sparingly), and marking a section, subsection, or appendix when referenced by name from elsewhere in the spec. The italicized fragment is exactly the heading text (or the meaningful part of it; "Appendix: " prefixes are dropped in favor of the trailing word "appendix"). For example, _Coord assignment_, the _Color domain_ appendix, or the _Piecewise_ subsection of _Operations_.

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

Within a coord-assignment block, a lowercase coord letter may be followed by one or more `_` assignment-version markers (`a_`, `a__`, …). These are immutable successive versions of the one-letter coord, not additional identifiers or a general identifier-suffix syntax.

### Number literals

**Number literals** come in three forms:

- Integer: `0`, `45`, `100`.
- Decimal: `.5` or `0.5` are both legal — the leading `0` is allowed but not required. Trailing `.` is illegal (`5.` is not a valid literal). Disallowing trailing `.` frees up `.` as a universal prefix for other syntaxes.
- Fraction: `m/n` where `m` and `n` are integer-literal digit sequences. The `/` between two adjacent digit sequences binds at literal-parse precedence — tighter than any binary operator. Outside a literal context, `/` is the binary division operator.

Fraction literals use IEEE floating-point division. A zero denominator is therefore permitted: `0/0` is `nan`, while a nonzero numerator over `0` is infinite. These static results participate in the compile-time `nan` analysis described below.

Negation of a number literal is by the postfix `'` marker (see below): `5'` is the literal −5, `1/2'` is the literal −0.5. The negation is a postfix operator, not part of the literal token.

Convention: In any context where only values with absolute value in `(0, 1)` are admissible (piecewise markers, ratio rotations), dropping the leading `0` from a decimal is encouraged for visual neatness — `.5` reads more cleanly than `0.5` when only fractional values can occur. This is style, not enforcement.

The dual role of number literals (as value literals and scaling literals) is covered in the _Number literals as values and scaling_ section.

### Negation marker `'`

`'` is the only negation syntax in Iris. It is a **postfix** marker that applies to whatever value sits to its immediate left:

- After a number literal: `5'` is −5, `1/2'` is −0.5.
- After a coord extractor: `a'` is the negative of coord `a`.
- After a function (with its options, if any): `F'` and `F:o:'` are `F` with its output negated.
- After any expression: `expr'` is `expr` with its result negated. Use grouping if `expr` is more than a single primary.

`'` chains on every primary. `''` is double negation (equivalent to identity); longer chains are legal but pointless.

There is no unary `-` operator. `-` is strictly binary.

The negation marker is glued to the token it follows; nothing about it depends on whitespace (recall that whitespace is stripped before parsing).

`'` may not appear on the left-hand side of an assignment (e.g. `a' = expr` or `a_' = expr` are not legal). It only modifies value-producing expressions.

## Program structure

A complete piece of Iris source has the shape:

```
[ :environment: ] compound-expression
```

The `[` and `]` are not part of Iris — they mean the contained component is optional. The plain words (including the `-` symbol) are placeholders for valid Iris code. Everything else except the whitespace appears literally.

The environment (below) is optional — if not provided it should be expected that the source will be compiled by the latest version of the default environment.

### Environment

The environment can be any string not containing `:`. It's not specified how an implementation of Iris should handle the environment string, but this feature is at least present to allow Iris source to specify which environment (includes version) the code should be compiled against.

## Vector spaces and coord systems

A **vector space** has a fixed-arity coordinate tuple (typically 3) and one or more **coord systems**, each a named representation. One coord system per space is the **base**: linear operations (`+`, scalar multiply) and vector-native functions (`N`, `M`) are defined natively in the base. Other coord systems are called **alternate**.

Each coord system registers a tuple of single-letter coord names — typically length three (RGB, HSV, OKLAB, abc, …), but the tuple size is possibly variable, even within the same vector space. Coord letters from different tuples cannot mix in one coord assignment block.

A coord not assigned in a coord assignment retains its value from the block's input. There are no per-coord defaults.

`c` (chroma) in the default color space illustrates a special case: it is readable at vector level (e.g. as a sort key `!c`) because the runtime computes it on the fly, but it is not assignable in any coord system that does not register `c` in its coord-name tuple.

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

Vectors can be changed coordinate-wise under any coord system in the surrounding vector-space context (see _Coord assignment_). The block input is mapped into that coord system if necessary, assigned and reassigned coords replace the corresponding input coords, and the resulting vector is mapped back on exit when required.

### Coord system mapping determination

Although suppliers of Iris domains should take care that mapping-inverse-mapping pairs between coord systems faithfully recover the original data on a round trip, this is practically impossible in floating-point computing. Therefore Iris has a need to provide deterministic conditions under which mappings are used.

- **Direct mappings** between any two coord systems are freely defined by the domain. This way it's up to the domain definition to solve the problem of quadratic blowup of pairs of coord systems, e.g. by using paths in a tree to represent all direct mappings.
- If the Iris code enters a vector-space wrap or a different coord system block (even if within the same vector space) and values from the new coord system are used, the direct mapping from the previous coord system to the new one is applied and the direct inverse is applied again on exit.

### Numerical dtypes

Two distinct numeric kinds coexist in Iris, and they don't get coerced into each other:

- Vector coordinate values are IEEE floating-point (default `float64`; the `value_dtype` parameter). Anything appearing as the value of a coord — RGB channels, OKLAB axes, the `[0, 9]` Ten coords as they appear inside vector arrays, the result of every coord-level expression — is float.
- Indices, lengths, and other bookkeeping are integers (default `int64`; the `count_dtype` parameter). This includes array lengths, segment boundaries, resequence index arrays, slice endpoints, RNG counter positions, and the `int_array` returned by `compile_permuter`.

A scalar expression used in an argument slot produces `value_dtype` values. When an operation requires a bookkeeping integer from such an argument, that operation validates and converts the selected runtime float to `count_dtype` according to the slot's contract. Numeric-kind conversion occurs only at argument slots whose contracts declare it.

### NaN values and output policy

`nan` is an ordinary possible coordinate value while an expression is evaluated. It may come from an input, from the implicit input used by generator compilation, from a coord-system mapping (for example, an undefined achromatic hue), or from an indeterminate numerical form such as `0 / 0` or `inf - inf`.

Value-producing functions and operators propagate `nan` rather than raising merely because their computation involves a comparison. For example, `G`, `&`, and `|` produce `nan` at entries where a required operand is `nan`. Sorting is the exception: because `nan` has no ordering or equality relation, attempting to use it as a sort key is always an error (see _Sort keys_). Positive and negative infinity are ordered values and are valid sort keys.

Generator and transformer compilation have a **NaN-output policy** with values `allow`, `warn`, and `error`; the default is `error`.

- `allow` returns outputs containing `nan` without a diagnostic.
- `warn` emits a runtime warning when the output contains `nan`, then returns it.
- `error` raises a runtime error when the output contains `nan`.

The check is applied only to the final vector values after they have been represented in the base coord system of the output vector space. Intermediate `nan` values, including `nan` coords in alternate coord systems, are therefore harmless when the final base coords are not `nan`. Infinite base-coordinate values are not rejected by this policy.

If the compiler can prove that the final base-coordinate output contains `nan`, it applies the policy at compile time as well: `warn` emits a compile-time warning and `error` rejects compilation. This requirement concerns proven results, not merely operations that might produce `nan` for some runtime inputs. Runtime validation remains present for compiled programs under `warn` and `error`.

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

Some functions have configurable **item** and **scope** division levels. The `item` and `scope` settings select levels in the current division. The division units at the item level are the individual items processed by the function. The division units at the scope level are the independent scopes within which those items are enumerated. The **item count** for one scope is the number of item-level units it contains. Both levels are interpreted in the current division, and `item` must be less than or equal to `scope`. When they are equal, each scope contains one item.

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

`++` (concatenation; see _Concatenation_ and the _Color domain_ appendix) joins separately defined partitions independently within each input partition.

### Division effect of operations

Ordinary operations leave partitioning alone and act on the current atoms within each partition, using segmentation when relevant. The full table:

| Construct                                                                     | Effect on division                                                                                                  |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Initial state (on entry to a partition)                                       | one segment spanning the partition; one atom per entry                                                              |
| `!k` (sort)                                                                   | refines: each segment is further subdivided into `k`-tie segments; atoms preserved                                  |
| `@` (bare reverse)                                                            | segment boundaries preserved; atom order reversed within each segment                                               |
| `~` (bare random shuffle)                                                     | segment boundaries preserved; atoms randomly permuted within each segment                                           |
| `#n`, `#/n`, `$n`, `$/n` (blocking / striding)                                | segmentation redefined to those blocks of atoms                                                                     |
| `#~n`, `#@n`, `$~n`, `$@n` (intergroup variants)                              | segmentation redefined to those blocks, then `[(…)]` reorders the resulting block segments                          |
| `^…` (rotation)                                                               | rotates atoms, then resets segmentation to one segment spanning the partition                                       |
| Piecewise inside `{…}`                                                        | (see _Grouping operators_)                                                                                          |
| Piecewise inside `[…]`                                                        | (see _Grouping operators_)                                                                                          |
| Piecewise inside `(…)`                                                        | (see _Grouping operators_)                                                                                          |
| Piecewise inside `[(…)]`                                                      | markers count the atoms created on entry; output atoms expand as segments                                           |
| `[reseq]`                                                                     | indices select atoms within each partition; output has one segment per partition                                    |
| `(reseq)`                                                                     | indices select atoms independently within each segment; segment boundaries preserved                                |
| `[(reseq)]`                                                                   | current segments become atoms, then indices select those atoms within each partition                                |
| `\`, `\\` (chains)                                                            | resets segmentation to one segment spanning the partition                                                           |
| Value-based binary operators (`+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, `\|`) | TODO — to be filled in by the spec author                                                                           |
| `++` (concatenation)                                                          | within each input partition, appends the right operand result after the left; result partition boundaries preserved |
| Function application (postfix function on a value)                            | preserves division; generated or selected values are broadcast within their item or scope units                     |
| Coord extractor (postfix coord letter)                                        | TODO                                                                                                                |
| Coord assignment (inside `{…}` / `[…]` / `(…)` / `[(…)]`)                     | TODO                                                                                                                |
| `[(expr)]` atomizing grouping                                                 | atomizes current segments; body result expands each output atom as one segment                                      |

Segmentation is a property of the current state, not of the next operation. It does not depend on how the next operation will be applied.

Except for `++`, the value-based binary operators have their array-division semantics fixed as part of their definitions in the domain registry rather than the language core; for the built-in Color domain they are tabulated in the _Color domain_ appendix. Concatenation has the core division behavior specified above.

## Values, resolution, uniformity, and reads

The term **value** means either a **vector** or a **scalar**. Every Iris expression produces an array value: an ordered array whose entries are values, together with the array's division.

### Argument contracts

Each Iris source construct argument position has an **argument contract**, which states:

- the accepted source form, such as a literal, primary, expression, or option value;
- the context, if any, against which the argument is evaluated;
- whether its value must be present in source, statically known, or may be determined at runtime;
- its value kind and operation-specific numeric interpretation;
- its representative-read level and representative-read behavior, when it is read from an array value;
- its valid range and compile-time or runtime validation.

These properties are independent. For example, the `item` and `scope` contracts require integer literals, while a rotation amount may be a runtime-evaluated primary.

### Value shape, resolution, and uniformity

Every expression has a **shape**. Shape has two compile-time axes:

- **Value kind** — either vector or scalar.
- **Value resolution** — the value's guaranteed compile-time granularity: the coarsest division level at which the compiler guarantees uniform runtime values.

Value resolutions are:

- **Array-resolved** — guaranteed uniform across the array.
- **Partition-resolved** — guaranteed uniform within every partition.
- **Segment-resolved** — guaranteed uniform within every segment.
- **Atom-resolved** — guaranteed uniform within every atom.
- **Entry-resolved** — no nontrivial cross-entry uniformity is guaranteed.

A concrete runtime array value is **L-uniform** when all entries within every division unit at level L have equal values. Its **uniformity level** is its actual runtime granularity: the coarsest level at which it is uniform. Uniformity may vary between executions of the same expression. For uniformity only, scalar equality is exact `value_dtype` equality with all `nan` values treated as equal to one another; vectors are compared coordinate by coordinate. This special `nan` equivalence does not make `nan` an ordered value or a valid sort key. Empty and one-entry units are vacuously uniform, but an empty unit still has no representative.

Every runtime result of an L-resolved expression is L-uniform, but it may happen to be uniform at a coarser level. For example, an entry-resolved transformer input may be array-uniform on one invocation because that particular input contains the same value in every entry. This does not change the expression's compile-time resolution.

A **static value** is a value whose numeric content is known at compile time. Static knowledge and resolution are independent: an array-resolved random draw is not static, while a source literal is static.

Item counts at nested evaluation levels may not be known until runtime, but the value kind and resolution of each expression after all helper-function expansions are known at compile time. Values retain the coarsest resolution the compiler can guarantee when combined or operated on. Values are freely broadcast in the vector dimension (scalars broadcast to each coordinate in the base coord system) and across contained division units (for example, a partition-resolved scalar can be used where a segment-resolved or atom-resolved scalar is needed within that partition). Operations derive their value kind and resolution from the value they are attached to.

### Representative reads

Some operations require one specific value from an array, partition, segment, or atom. These operations use the division unit's **representative value**, defined as the value of its first entry in current array order. The representative of an entry is the entry's value itself.

An argument slot's **representative-read level**, usually shortened to **read level**, is the division level at which it consumes representative values. For example, a partition-read argument consumes one representative per current partition, while an atom-read sort key consumes one key representative per current atom. Reading a value whose resolution is coarser than the read level reuses or broadcasts that value; reading one at the same resolution consumes its naturally corresponding value. Reading a finer-resolved value performs a **representative collapse**: potentially distinct values are discarded in favor of the read unit's representative.

A representative read always selects the first entry, but one global compiler-configured **representative-read policy** controls what validation surrounds every representative read at every division level and in every argument position. It has one of four values:

- `allow` — select the representative without compile-time diagnostics or runtime validation.
- `warn` — if the value's resolution does not guarantee uniformity at the read level, emit a compile-time warning explaining that runtime nonuniformity will warn, then test the read units at runtime. Warn on a nonuniform unit and continue using its representative.
- `error` — if the value's resolution does not guarantee uniformity at the read level, emit a compile-time warning explaining that runtime nonuniformity will be an error, then test the read units at runtime and fail on a nonuniform unit.
- `strict` — require the value's resolution to guarantee uniformity at the read level. If it does not, compilation fails. No runtime validation is needed.

The compile-time decision is conservative. For example, if an operation needs one scalar per segment and its argument is atom-resolved, segment-uniformity is not guaranteed. The `warn` and `error` policies still compile such a program and test its actual segment-uniformity at runtime; `strict` rejects it. A particular runtime value may nevertheless be segment-uniform and pass the runtime check.

Argument evaluation may be lazy: an implementation may compute only the representatives that can affect the result. Under `warn` or `error`, however, every value needed to test uniformity within a read unit must be computed when read-level uniformity is not guaranteed by the resolution. Laziness must not change representative values, diagnostics, RNG identities, or any other observable result.

Resolution alone does not establish correspondence between an argument result and the subject it controls. An argument is **read-compatible** when it provides exactly one corresponding, nonempty result unit for every subject unit at its read level. A partition-read argument must provide one corresponding scalar-bearing result partition per subject partition; an item-read option must do the same per subject item; and an atom-read sort key must provide one corresponding scalar-bearing atom per subject atom. A required result unit may contain additional entries, which are handled by representative reads. A missing or empty required unit is an unconditional runtime error; if incompatibility is provable statically, compilation fails.

For example, if `x` has eight atoms, `x!{h[0,]}` is not sort-key-compatible because it produces only one key atom. The analogous partition-read rotation argument `x^{h[0,]}` can be compatible because rotation requires only one nonempty scalar-bearing argument result per partition.

## Functions

A **function** is a built-in capital letter (from the function registry of the active domain) or a user-defined helper function (a `.`-prefixed capital). Coord extractors (lowercase coord letters) are _not_ functions — they are described separately in _Coord extractors_.

### Surface syntax

A function appears postfix. Its general form is

```
function:semantic-options;call-site-identity;division-options:'…
```

where:

- `function` is the function name (a single capital, possibly with `.` prefix for user helpers).
- `semantic-options` is a `,`-separated row of scalar option values defined individually by the function registry. An option value may be a literal or, when its registry entry permits, an expression containing none of the characters `:`, `,`, or `;`. Blank slots use registry-declared defaults or are disallowed by the function definition.
- `call-site-identity` is an optional nonnegative integer literal overriding the identity used to fix RNG generation (see _RNG_). It is blank for calls that do not override their identity.
- `division-options` is a `,`-separated row of division-level values in the positional order declared by the function registry. The currently defined slots are `item` followed, where supported, by `scope`.
- `'…` is an optional chain of one or more negation markers, applied after the function has been evaluated.

The rows are separated by `;`. Trailing blank rows may be omitted, so existing short forms do not need empty separators. The fixed identity row separates the primary semantic parameters from the extensible behavioral-option rows that follow it; future option-row families are appended after the division row.

Division levels are integer literals from `0` through `4`. Blank division slots use their registry-declared defaults. A function rejects division slots it does not support, and a call specifying both levels requires `item <= scope`.

The call-site identity and division settings use their literal source values directly.

Function options do not have keyword-style call syntax. Spellings such as `item=1` and `scope=3` are used only as informative notation in prose and tables; they are not valid Iris source.

The function registry declares each semantic option's value domain, whether it accepts only a literal or also a delimiter-free scalar expression, and the division level at which the option is read. A nonliteral option expression is evaluated against the function's pre-call subject, even for a 0-ary function that subsequently replaces that subject. All value resolutions are admissible; reading a value finer than the option's read level is governed by the global representative-read policy. Option results must be read-compatible with the subject at that level.

Option-bearing non-function constructs use the same row positions. For example, `~:;1:` and `[0,+,+]:;2:` put their call-site identities in the second row; neither construct currently accepts division options.

The function is applied to whatever value sits to its immediate left:

```
value F                         — apply F to value
value F:o0,o1:                  — semantic options o0, o1
value F:o0,,o2:                 — blank semantic slot uses its default
value F:o0;id:                  — explicit call-site identity
value F:o0;;1:                  — item level 1 with blank identity row
value F:o0;id;1,3:              — semantic option, identity, item 1, scope 3
value F'                        — F's output negated
value F:o:'                     — F with options, output negated
```

Application is by juxtaposition. There are no parentheses around function arguments.

### Reading direction

In a postfix juxtaposition like `value F G H`, the leftmost element comes first and each subsequent token is applied to whatever the running result is at that point. So `value F G H` is `H(G(F(value)))` in conventional notation. All juxtaposed components within a unit term — functions, postfix coord extractors, scaling literals, the negation marker, and postfix operations with their arguments — have the same tight precedence and associate left to right.

### Arity and input replacement

Each capital letter has fixed arity (0-ary or 1-ary) per the registry.

Every expression has an input flowing through it. A 0-ary function ignores the current values and replaces them with its generated value while retaining the division needed to determine its item and scope units. This rule is the same whether the call starts an expression or follows an explicitly written value. For example, `value Z` applies the 0-ary random source `Z`; its result replaces `value` while retaining its division.

Linear-ramp 0-ary functions support both `item` and `scope`. They generate one ramp independently within each scope, using that scope's item count as the ramp length, and broadcast each generated ramp value to every entry of its corresponding item. Their defaults are `item=1,scope=3`: one value per atom and one independent ramp per partition.

Random-generator 0-ary functions support `item`. They sample once for each item-level unit and broadcast that sample to every entry in the unit. Their default is `item=1`. Inside `[(…)]`, this specifically means one random sample per newly created atom, broadcast to all entries carried by that atom so that the result fills the array.

All local 1-ary functions support `item`, with default `item=0`. At the default, they apply entry by entry: atomization does not collapse distinct entry values inside an atom. At a coarser item level, a function reads each item's representative, applies the function once, and broadcasts the result to all entries in that item. The applicable representative-read policy governs that read.

Non-local 1-ary functions support both `item` and `scope`, with defaults `item=1,scope=3`. They treat each item-level unit as one input to an aggregation performed independently within each scope, then broadcast the aggregate result to every entry in that scope. Whether an aggregation reads item representatives depends on the function; for example, a sum does, while a count does not.

The results of ramp, random-generator, and local 1-ary calls are no finer than item-resolved. The result of a non-local 1-ary call is no finer than scope-resolved. A compiler retains a coarser resolution when it can guarantee one.

### Componentwise vs vector-native

Each function registry classifies each function as one of:

- **Componentwise** — applies per-coord. Works at any coord system; broadcasts at vector level.
- **Vector-native** — requires the full vector (e.g. `N` is a vector norm-normalize, `M` is a magnitude). Vector-level only; cannot appear inside a coord-level expression.

Most user-facing functions are componentwise. Vector-native functions are an explicit exception that the registry calls out.

## Number literals as values and scaling

Number literals (possibly negated) have three contextually determined roles:

- A literal occupying a dedicated semantic-option, postfix-argument, piecewise-marker, resequence-index, or slice-endpoint slot takes that slot's declared semantics instead of either value/scaling role.
- Otherwise, a literal with an application predecessor in the same term is a **scaling literal**: it multiplies the running value by the literal's numeric value. A preceding `\` remains within the same term and therefore supplies an application predecessor.
- Otherwise, it is a **value literal**: it stands for its numeric value and replaces the input values.

A value literal produces an array with the same length and division as its input, replacing every entry with the literal's value. It is therefore not a singleton value merely because only one literal appears in source. The resulting value is static and array-resolved.

For example, in `something[5P]`, the value literal `5` first fills an array with the same division as `something` after entry into `[…]`. `P` then sums one representative `5` from every atom in each partition under its default atom item level and partition scope level, rather than summing a single `5`. With ordinary one-entry atoms, the result in each partition is `5 × partition_atom_count`, broadcast throughout that partition.

For example:

- `5` standalone — the scalar value literal 5.
- `(5)` — a grouping whose body is the scalar value literal 5.
- `K 2` — apply the linspace ramp `K`, then scale the result by 2. Equivalent in value terms to `2 * K`.
- `value F 3 G` — apply `F` to `value`, scale by 3, apply `G`.
- `value\5` — scale `value` by 5 because `\` joins unit terms within one term.
- `value\\5` — replace every entry of `value` with 5 because `\\` begins a new unit expression and therefore a new term.
- `value + 5\2` — the binary right operand is a new term: it starts with value literal 5 and then scales that value by 2, so the expression is `value + 10`.
- `value^5` — the `5` is the rotation's postfix argument, not a scaling literal.
- `.a5` and `a'5` — scale the preceding helper value or negated coord value by 5.
- `value\(5)` and `value\{5}` — the literal begins the nested grouping's own term as a value literal, so either grouping replaces every input entry with 5.

Two adjacent number literals cannot juxtapose freely as separate primaries: `x^34` parses the `34` as a single integer literal (so "rotate `x` by 34"). To express "rotate by 3, then scale by 4," use a `\` between them: `x^3\4`.

A value literal may itself be followed by application components: `5 K` parses as "value literal 5, then `K` applied." Because `K` is a 0-ary linspace ramp and ignores the current values, the result is just `K`'s linspace ramp.

## Coord extractors

A **coord extractor** is a lowercase coord letter used postfix on a value. It extracts the named coord from each vector in the value's vector array, producing a scalar array with the same division.

- `v a` — extract coord `a` from each vector in `v`.
- `v a'` — extract coord `a`, then negate.

A coord extractor is _not_ a function (it is not registered in the function registry). It is kept syntactically distinct so that the spec's notion of "function" stays tightly scoped to registered callables.

Any coord from any coord system in the currently active vector space can be extracted from a vector. The runtime applies whatever coord-system mapping is needed.

The bare or `_`-suffixed lowercase name on the left-hand side of an assignment (e.g. `{a = expr}` or `{a_ = expr}`) is _not_ a coord extractor — it is the assignment target. The parser distinguishes the two by the presence of `=`.

## Operations

This section describes the postfix operations that act on a value flowing through an expression. Grouping operators (`{}`, `[]`, `()`, `[(…)]`) are covered in _Grouping operators_; they too are postfix operations but warrant separate treatment.

As a value flows through postfix operations, its valuation tracks division state continuously. Segmentation determines whether a fixed-level "bare" operation acts on a partition or independently within each segment. Atomization determines the units indexed, sorted, shuffled, rotated, blocked, or selected by a resequence. These operations have the fixed division behavior defined below; they do not accept division options.

For a postfix operation, the value on the left is its **subject** and an explicit value on the right is its **postfix argument**. A postfix argument is a primary unless the operation explicitly permits a full expression, as piecewise markers do. The subject is evaluated first; a nonliteral postfix argument is then evaluated with the completed subject as its implicit input. The operation consumes the subject and the selected argument representatives. This is different from a value-based binary operator: its left and right operands are both evaluated against the binary expression's incoming input, and the completed left operand does not become the right operand's implicit input.

Function application and all postfix operations have the same tight precedence and associate left to right. For example, `x#I5` parses as `(x#I)5`: `I` is the blocking argument and `5` subsequently scales the operation result. To use `I5` as one compound argument, group it with the segmentation-transparent `{…}` operator, as in `x#{I5}`.

Unless stated otherwise, scalar expressions used as postfix arguments may have any value resolution. The operation reads them at its declared read level, and the global representative-read policy governs any representative collapse. Each argument contract defines its own numeric validity rules.

### Sort keys

`!k` sorts ascending by key `k`. `'` flips to descending: `!k'` sorts descending. Its postfix argument `k` must be a scalar primary. Multi-letter sort-key distribution (e.g. `!ab` meaning `!a!b`) is _not_ supported — each sort is a separate `!k`.

A key `k` is one of:

- A coord extractor: `!a`, `!a'`.
- A helper value or function reference: `!.x`, `!.x'`, `!.F`, `!.F'`.
- `!{expr}` — an expression whose evaluation against the left operand produces the sort key.
- `![expr]` — same, but using `[]` segmentation behavior for the evaluation.
- `!(expr)` — same, but using `()` segmentation behavior.
- `!I` / `!I'` — on a scalar subject, sort by the present representative values of the partition's atoms, ascending / descending. This relies on `I` being the identity function in the Color domain; in other domains, the corresponding identity function (if any) plays this role. It is invalid on a vector subject.

The key is evaluated against the completed subject. When it is a grouped expression (`{…}`, `[…]`, `(…)`), an empty input reference inside the grouping (see _Empty input_) resolves to that subject.

The sort-key value must be read-compatible at the atom read level: it provides one corresponding scalar-bearing atom for every atom in the subject partition. If the key value has finer resolution than atom-resolved, the global representative-read policy applies. The key's deeper array division is otherwise ignored — only its representative atom values matter. Vector values cannot be used as keys; vectors have no canonical coord ordering, so lexicographic vector sorts are not a concept in Iris.

Every representative key used by the sort must be non-`nan`; positive and negative infinity are allowed and sort according to IEEE ordering. If any key is `nan`, sorting fails before any atoms are reordered or tie segments are formed. This error is unconditional and is not affected by the NaN-output policy. If the compiler can prove that a sort key will be `nan`, compilation fails; otherwise the emitted program checks the keys at runtime.

Sorting has fixed division behavior: it stably sorts atoms independently within each segment. Ties preserve pre-existing atom order. After sorting by `k`, each pre-existing segment is further subdivided into `k`-tie segments. `!` does not accept `item` or `scope` options.

`!` binds tightly: `x ! a + b` parses as `(x ! a) + b`. To sort by `a + b`, write `x !{a + b}`.

> **TODO:** the v0.1 spec restricted coord-letter sort keys at coord level (only `!I` / `!I'` were allowed). The intent for v0.4 is to lift that restriction, but the exact semantics need to be filled in. For now, treat coord-level sort keys as restricted to `!I` and `!I'`.

### Bare per-segment ops

Three operations are **bare** (no `!` prefix) and apply per-segment by default:

- `` (empty string) — identity (preserve current order). Note this is also the empty-input reference (see _Empty input_); context disambiguates.
- `@` — reverse current order.
- `~` — random permutation (uses the RNG). Accepts an explicit integer-literal call-site id option: e.g. `~:;1:`.

Stable sorts and `~` both respect segment boundaries when applied per-segment.

### Blocking and striding

**Blocking** and **striding** operations redefine segmentation, ignoring prior structure:

- `#n` — consecutive blocks of size `n`.
- `#/n` — same as `#` followed by the partition's atom count divided by `n`.
- `$n` — strided blocks: in Python notation, `order[0::n]`, `order[1::n]`, …, `order[n-1::n]`, concatenated.
- `$/n` — same as `$` followed by the partition's atom count divided by `n`.

In these forms, `n` may be a positive integer literal or a scalar primary. A nonliteral primary is evaluated against the completed subject and is partition-read. Its representative runtime float must be finite, positive, exactly integral, and representable by `count_dtype`; otherwise the operation fails. In all forms, the partition's atom count must be divisible by the resolved `n`.

**Intergroup** variants combine blocking with an atomizing operation over the block list: `#~n` ≡ `#n[(~)]` (block then shuffle blocks); `#@n` ≡ `#n[(@)]` (block then reverse blocks); same for `$`.

The intergroup variants accept the same literal or primary `n`, evaluated and validated in the same way.

### Rotation

`^n` **rotates** left by integer literal `n`. `^m/n` and `^.f` use a ratio literal; postfix-negating the literal using `'` reverses direction. The postfix argument may instead be any scalar primary. A nonliteral primary is evaluated against the completed subject, is partition-read, and is always interpreted as a ratio of the partition's atom count, regardless of whether its runtime value happens to be integral.

For a nonempty partition containing `N` atoms, an integer-literal amount is reduced modulo `N` without using the inexact-index policy. For a ratio `q`, rotation computes `q × N`, applies the inexact-index policy and Python ties-to-even rounding, and then reduces the resulting integer modulo `N`. Ratios of any finite magnitude are accepted, so values outside `[−1, 1]` wrap repeatedly. An empty partition is unchanged.

Rotation resets segmentation to one segment spanning the partition. (Per-segment rotation is achieved with `(^…)`.)

### Piecewise

Iris has a **piecewise** construct, used as the body of any of the four grouping operators. The body has the form

```
expr_0 ; n_1 ; expr_1 ; n_2 ; … ; n_k ; expr_k
```

with `k + 1` slots separated by `k` markers. Each `n_i` is a cumulative prefix endpoint in atom coordinates: `expr_i` operates on the slice beginning at atom index `n_i` and ending at atom index `n_(i+1)` (exclusive). The first slot's beginning index is 0 and the trailing slot ends at the end of the partition. Inside `[(…)]`, these coordinates count the atoms newly created from the input segments on entry.

Each marker may be one of the literal forms below or a scalar expression. Every nonliteral marker expression is evaluated independently against the same completed pre-piecewise subject, before any slot body is evaluated. Marker expressions are partition-read; the global representative-read policy governs representative collapse.

A literal marker may be:

- An integer (absolute index).
- A ratio `m/n` ∈ (0, 1) or decimal `.f` ∈ (0, 1). The ratio resolves to `ratio × partition_atom_count` and uses the inexact-index policy.
- A `'`-negated integer (complement: `partition_atom_count − n`), e.g. `3'`.

A nonliteral marker is always interpreted as a floating-point ratio of the partition atom count. Ratio markers use the inexact-index policy when their product with the count is not integral. Every resolved boundary is then clamped to `[0, partition_atom_count]`.

The final resolved boundaries must be nondecreasing. A decrease is unconditionally invalid: compilation fails when it is statically provable, and otherwise evaluation fails at runtime. Equal adjacent boundaries are valid and make the intervening slot empty. After the operation, segmentation is exactly the possibly empty atom slices defined by the resolved boundaries (see _Grouping operators_ for which grouping retains this and which converts it).

A slot may be empty — by the empty-input rule (see _Empty input_) the empty slot is just the input value flowing through unchanged.

Examples:

- `[!a;3;@]` on an input with six one-entry atoms applies `!a` to the first three atoms and reverses the last three.
- `{K1;1/3;K2;2/3;K3}` is three thirds: a ramp scaled by 1, a ramp scaled by 2, and a ramp scaled by 3.

Piecewise always distributes the current input atoms across its slots. Concatenation (`++`) instead evaluates its operands against their inputs and joins the resulting arrays. Generator compilation reasons backward from the requested output length through both constructs, whereas transformer compilation propagates the concrete input length forward; the constructs themselves do not have separate value and operation meanings. See _Concatenation_ and _Compilation APIs_.

### Resequencing

A **resequence** body produces a new array from an existing one by selecting atoms by index. Its grouping determines the selection scope and which atoms the indices name:

- `[reseq]` — within each partition, indices select that partition's atoms.
- `(reseq)` — within each segment, indices select that segment's atoms independently.
- `[(reseq)]` — within each partition, the current segments first become atoms and the indices then select those atoms.

Body terms (comma-separated):

- Integer index: `0`, `3`, `1'` (last). Negative-style indexing via `'`-negation.
- Fractional index: `1/2`, `.5` — the index is `ratio × input_atom_count` and uses the inexact-index policy.
- Dynamic index: any scalar primary in place of an integer or fractional literal. It is always interpreted as a floating-point ratio, is evaluated against the completed resequence subject, and is partition-read in the grouping's current division. Thus `(reseq)` reads independently from the current partitions promoted from the input segments.
- Slice: `start:stop` (Python semantics, stop exclusive). Either endpoint is optional. An endpoint may be integer, fractional, `'`-negated, or a scalar primary. A nonliteral endpoint is always interpreted as a floating-point ratio. Ratio endpoints use the inexact-index policy, after which all endpoints are clamped to `[0, input_atom_count]`.
- `*` — random index, with replacement. Each `*` is an independent uniform draw.
- `+` — random index, drawn without replacement from the complementary pool: the set `[0, input_atom_count)` minus the indices that are _explicitly_ picked by integer, fractional, or slice terms elsewhere in the body. The random `*` terms do not constrain the pool (they are themselves random and may collide with `+` draws or each other). If there are `k` `+` terms, the collection of all `+` results together is a uniform random sample without replacement of size `k` from the complementary pool.

Every nonliteral index or endpoint primary is evaluated against the same completed resequence subject before selection begins. Its argument result must be read-compatible with the subject's current partitions, and the global representative-read policy governs representative collapse.

After literal interpretation, ratio resolution, and inexact-index handling, every point index must lie in `[0, input_atom_count − 1]`; otherwise evaluation fails. Point indices are never clamped. On an empty selection scope no point index is valid.

Repetition is permitted (`1,1,1`). Atoms not referenced are dropped. The output atom count need not match the input atom count. Length-changing resequences in generators are subject to the backward-deduction requirement in _`compile_generator`_.

In a permuter context (see the _`compile_permuter`_ subsection of _Compilation APIs_), the complete program must produce a permutation of the array's entries on every successful call. Emitted runtime validation may establish this guarantee.

Resequencing is not allowed nakedly inside nontrivial piecewise bodies — `[2,1,3;1/2;]` is not allowed but `[[2,1,3];1/2;]` is.

A resequence can get an integer-literal call-site id override option: `[0,+,+]:;2:`.

Disambiguation: `[X]` and `(X)` always parse as a wrapper around an expression, not as a single-element resequence. To denote a single-element resequence, use a trailing comma: `[1,]`, `(1,)`. Multi-element resequences `[1,2]` and `(1,2)` are unambiguous (the `,` distinguishes them from any expression).

### Chain operators

- `\` joins **unit terms** into **terms** (higher precedence; sequential apply).
- `\\` joins **unit expressions** into **expressions** (lower precedence; sequential apply across full unit expressions).

Both reset segmentation. See _Operator precedence_ for the full precedence ladder relative to binary value-based operators.

## Grouping operators

The four grouping operators `{}`, `[]`, `()`, and `[(…)]` differ in array-division behavior (see _Array division_). This section covers their other roles.

### `{…}`

`{…}` is a segmentation-transparent grouping. Its body can be an expression, a coord-assignment block (`{a=expr_a, b=expr_b, …}`), an expression with helper definitions, or a piecewise body. `value{expr}` evaluates the body against `value`; when no value appears immediately to the left, the grouping consumes the implicit input of the enclosing expression.

Empty `{}` is identity. It returns its input values and division unchanged, including when that input is the implicit all-`nan` input supplied during generator compilation.

### `[…]`

Grouping that **forgets segmentation** on entry. Its body may contain an expression, a piecewise body, a coord assignment, helper definitions, or a resequence. It consumes the value immediately to its left when one is present and otherwise consumes the implicit input.

### `(…)`

Grouping that **refines partitioning from segments** by promoting each input segment to its own partition on entry. Its body may contain an expression, a piecewise body, a coord assignment, helper definitions, or a resequence. It consumes the value immediately to its left when one is present and otherwise consumes the implicit input.

### `[(…)]` atomizing grouping

`[(…)]` is its own distinct grouping operator (it is _not_ literally a `[…]` wrapping a `(…)`; for it to be recognized as `[(…)]`, the parens and brackets must match at the outer level). It atomizes segments: on entry, each current segment becomes one atom. If a segment contains multiple entries, the resulting atom carries all of those entries as one indivisible item while the body runs.

Inside the body, fixed atom-based operations such as blocking, striding, sorting, rotation, and resequencing use the newly created atoms as their individual items. Functions using their default atom-level item setting, including `K`, `J`, and `R`, likewise produce one result per new atom. Because the entries inside an atom stay attached to that atom, reordering atoms reorders their carried entry spans as units.

The body may contain any expression, piecewise body, coord assignment, helper definitions, or resequence that is otherwise valid in a grouping. Piecewise markers count the atoms created on entry. All operations remain available in nested children. Atomizing groupings may nest arbitrarily with one another and with `{…}`, `[…]`, and `(…)`; each `[(…)]` turns the segments present at its own entry point into the atoms of its body.

When an expression inside the body generates one value per atom, that value is broadcast to every entry carried by the atom, filling the result array when the atoms are expanded. Local 1-ary function application retains its entry-level default, so it preserves distinct values inside a multi-entry atom unless a coarser `item` option is explicitly requested. When an operation needs one value from a multi-entry atom, it uses the atom's representative value (see _Representative reads_).

When a ramp scope contains only one atom-level item, its item count is 1. The standard `numpy.linspace` behavior applies: a length-1 linear ramp gives just the starting point.

`[(…)]` may consume a value immediately to its left or the implicit input, like the other grouping operators.

### What can go inside each grouping

| Body form                                     | `{…}`                                                                 | `[…]`                                                                 | `(…)`                                                                 | `[(…)]`                                                               |
| --------------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------------- | --------------------------------------------------------------------- |
| Expression                                    | ✓                                                                     | ✓                                                                     | ✓                                                                     | ✓                                                                     |
| Piecewise body                                | ✓                                                                     | ✓                                                                     | ✓                                                                     | ✓                                                                     |
| Coord assignment                              | ✓                                                                     | ✓                                                                     | ✓                                                                     | ✓                                                                     |
| Helper definitions (prefix-only, before body) | ✓                                                                     | ✓                                                                     | ✓                                                                     | ✓                                                                     |
| Resequencing                                  | —                                                                     | ✓                                                                     | ✓                                                                     | ✓                                                                     |
| Empty body                                    | identity values; the grouping's fixed division behavior still applies | identity values; the grouping's fixed division behavior still applies | identity values; the grouping's fixed division behavior still applies | identity values; the grouping's fixed division behavior still applies |

A single grouping body cannot mix a coord-assignment list with an ordinary expression. To do both, chain groupings: `x{a_=a+1}{F G}`. A grouping may still start with helper definitions before either kind of body.

## Empty input

Every expression is evaluated against an input. In any position where an expression is expected and the slot is parsed as empty (between delimiters, before or after an operator, etc.), the empty slot denotes the input value to the enclosing expression. This is the **empty input** rule. It replaces the `?` family from v0.1.

Examples:

- `something{.x=, H .x}` — inside the `{}`, the helper `.x` is defined as the empty input, i.e. the value flowing into the block. Subsequent uses of `.x` reference that frozen snapshot.
- `{+ 4}` — inside the `{}`, the expression starts with `+`. The left operand of `+` is empty (= input); the right operand is `4`. So `{+4}` adds 4 to the input.
- Empty slot inside a piecewise body — just the input flowing through (identity on that slice).

At the outermost level, the compilation mode supplies the input. A transformer or permuter uses the caller's vector array. A generator uses a virtual vector array whose every base coord is `nan`; its length and division are determined by generator compilation's backward length analysis.

Only the input to the _enclosing_ expression is accessible by empty input. There is no way to reach further outward to an ancestor's input via syntax alone. To use an outer input deeper inside, capture it explicitly with a helper value at the outer scope before entering the inner block.

## Coord assignment

A **coord assignment** block assigns or successively reassigns coords of its vector-array input. Each right-hand side is a coord-level expression evaluating to a 1-D coord array. For one coord, the assignment names are its bare letter followed by successively longer `_` postfixes: `a`, `a_`, `a__`, and so on.

- Letters must come from a single registered coord-name tuple in the active coord system (you cannot mix `rgb` and `hsv` letters in one block). They are lowercase.
- Each exact assignment name may appear at most once. Assignment names for a coord must occur in textual order and without gaps.
- A coord's sequence may start with its bare name (`a`, then optionally `a_`, `a__`, …) or, when retaining the input as the initial version, with one underscore (`a_`, then optionally `a__`, …). It may not start with `a__` or skip a later version.
- If bare `a` is assigned anywhere in the block, it denotes that first assigned version. It may not be referenced before or inside its own assignment. Afterward, `a` continues to denote that immutable first version even if `a_` or later versions are assigned.
- If bare `a` is not assigned in the block, every bare `a` reference denotes the `a` coord of the block's input snapshot. This remains true even after `a_` or a later version is assigned.
- A suffixed version may be referenced only after its assignment. Self-reference and forward reference are compile errors.
- Assignments of different coords and helper definitions also evaluate strictly left-to-right. Helpers must appear before any coord assignments and may not be redefined.
- The longest assigned version of each coord supplies that coord in the block's result. A coord with no assignment retains the corresponding coord from the input snapshot.

For example:

- `{a=1, a_=a+1, a__=a_*2}` constructs `a` without reading input `a`; the final value is `a__`.
- `{a_=a+1, a__=a_*2}` starts from input `a`; the final value is again `a__`.
- `{a__=1}` is invalid because `a_` was skipped.
- `{a=a+1}` is invalid because bare `a` is referenced inside its own assignment.
- `{b=a, a=1}` is invalid because bare `a` is referenced before its assignment.
- `{b=a}` reads input `a`, because bare `a` is not assigned in the block.

The block operates in the coord system named by its assignment letters. Its input is mapped into that coord system if necessary. The assigned versions and retained input coords form the result in that coord system, which is mapped back on leaving the coord-system context when required.

Coord assignments may appear inside any of the four grouping operators. Their value semantics are identical across the groupings; only the grouping's array-division behavior differs. With a generator's all-`nan` input, omitted coords remain `nan` unless coord-system mapping and the assigned coords make the final base coords non-`nan`.

### Concatenation

`++` is always a binary infix concatenation. It is parsed as one token, not as two `+` operators.

Concatenation operates independently within each input partition. For each partition, both operands are independently evaluated against that same partition input. The complete right-operand result is appended after the complete left-operand result, preserving any partition boundaries produced by either operand; evaluation then proceeds to the next input partition. Concatenation never gathers operand results across distinct input partitions.

The operands supply their complete results after being applied to the input partition. There is no syntax for assigning custom lengths or weights to concatenation operands. The concatenated entry count is the sum of the two result entry counts.

Piecewise syntax remains `expr_0;n_1;expr_1;n_2;…;n_k;expr_k` and always uses the cumulative input-atom endpoints defined in _Piecewise_. A piecewise body and `++` cannot be mixed at the same syntactic level without grouping.

During generator compilation, length constraints from concatenation, piecewise, and their nested expressions are propagated backward from the requested output length to determine the virtual all-`nan` input length. During transformer and permuter compilation, they are propagated forward from the concrete input length.

`++` is strictly a binary infix; it does not appear in piecewise tail position or as a literal.

## Helpers

**Helpers** are like what other programming languages call variables. The important distinction is between helper values and helper functions:

- A **helper value** has its value evaluated at the definition site and subsequent references reference that locked value.
- A **helper function** (one of 0-ary function, 1-ary function, or binary operator) has its value evaluated each time at each call site using the call site's ambient context.

### Helper syntax

Helpers can be defined in any grouping `{…}`, `[…]`, `(…)`, or `[(…)]` body, at the front of the body (before the main body content). They act like `let` bindings — they are scoped to the grouping where they are defined, and cannot be redefined. Anything that uses them has to appear after their definition in the same grouping.

They come in four forms:

- `.v = expr` — value definition.
- `.F = expr` — a helper function with no named argument. Its body is evaluated against the call site's ambient input.
- `.x .F = expr` — strictly 1-ary function. The bound argument is `.x`; the function name is `.F` (any letter). The argument-name-then-function-name order matches the postfix call convention.
- `.l .op .r = expr` — custom binary operator. `.op` is a `.`-prefixed token matching some existing built-in operator symbol (`.+`, `.-`, `.*`, …); the new operator inherits that symbol's precedence and associativity. `.l` and `.r` are the left and right helper arguments and can use any two distinct letters.

In all the above, `expr` must be an expression.

A 0-ary helper (`.F = expr`) and a strictly 1-ary helper (`.x .F = expr`) are distinguished by their definition form, not by the call surface — both look like `.F` standalone or `x .F` postfix at a call site.

Definitions may reference earlier definitions in the same grouping; resolution is by DAG over the helpers' definitions. Self-reference and reference cycles are compile errors. The top-level source body counts as a grouping for helpers to be defined in.

### Helper values

Helper values appear as lowercase letters prefixed by `.`. Their values are frozen upon finishing their assignment and are scoped to the enclosing grouping.

Examples:

- In the coord-assignment block `{.x=R, h=.x, s=R, v=1}`, `.x` is defined as a helper value sampled randomly, then referenced for `h`.
- Compound expression: `{.x=R, .x 2}` defines `.x`, then returns `.x` scaled by 2.

Compound expressions can be put inside the slots of a piecewise body, e.g. `{.x=R, .x D;1/2;K}`. So can coord-assignment bodies — `{.x=R, h=H .x;1/2;r=K}` assigns coords separately in two sections.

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

## Expression syntax

Iris source is built up from **primaries**, **unit terms**, **terms**, **unit expressions**, and **expressions** using two chain operators. There is one expression flavor. Every expression receives an implicit input and produces an array value.

- A **primary** is one restricted, self-delimiting value form usable as a postfix argument. It is one of: a number literal; a helper value; a coord extractor; one complete built-in or helper-function token group, including any options; or one of the four grouping-operator forms `{…}`, `[…]`, `(…)`, and `[(…)]`. Any primary may carry one or more trailing negation markers.
- A **unit term** is a juxtaposed sequence of application components. It starts with the implicit input unless its first component independently produces replacement values; a leading number literal's value-versus-scaling role additionally depends on whether the unit term has an application predecessor in the same term. Each subsequent component consumes the running value and produces the next. Functions, coord extractors, scaling literals, the negation marker, vector-space wraps, grouping operators, and postfix operations with their argument primaries can participate according to their syntax. Function application and postfix operations have equal precedence and associate left to right within the unit term.
- A **term** is one or more `\`-joined unit terms. The output of each unit term becomes the input of the next. A number literal beginning a later unit term in the same term has an application predecessor and therefore scales that input; see _Number literals as values and scaling_.
- A **unit expression** is one or more terms joined by binary value-based operators. Each operand expression receives the input available at its position.
- An **expression** is one or more `\\`-joined unit expressions. The output of each unit expression becomes the input of the next.
- A **compound expression** is an expression optionally preceded by helper definitions. Multiple compound expressions may occupy the slots of a piecewise body.

A grouped expression consumes the value immediately to the grouping's left when one is written and otherwise consumes its enclosing expression's implicit input. At the top level, the compilation mode supplies that input. Consequently there is only one expression context.

The operands of a value-based binary operator branch from the same incoming input. The completed left operand is not supplied as the right operand's implicit input. In contrast, a nonliteral postfix argument is evaluated after its subject and receives that completed subject as its implicit input.

### Operator precedence

The full precedence ladder under regular expression contexts (e.g. function-option-specification context is excluded), high → low:

```
function juxtaposition / postfix-ops    (within a unit term; equal precedence, left-associative)
\                                       (term-level chain)
**                                      (right-associative)
* / // %
+ -
&
|
++                                      (concatenation)
\\                                      (expression-level chain)
,                                       (within a compound expression)
;                                       (piecewise separator)
```

Within the binary value-based operator block: all are left-associative except `**`, which is right-associative; `&` (elementwise minimum) binds tighter than `|` (elementwise maximum); `++` (concatenation) is the lowest of the value-based operators.

To reiterate in another way: the chain operators `\` and `\\` bracket the binary operators on both sides:

- `\` is tighter than every binary value-based operator. Unit terms are first joined by `\` into terms; the binary operators then combine terms into unit expressions. So in `A \ B + C \ D`, the term `A \ B` and the term `C \ D` are formed first, and `+` then combines them into a unit expression.
- `\\` is looser than every binary value-based operator. Binary operators first combine terms into unit expressions; `\\` then chains those unit expressions.

Grouping overrides this precedence as usual.

## Compilation APIs

Three top-level compile entry points produce numba-compatible Python functions from Iris source.

### `compile_generator` — 0-ary

Signature of returned function: `(length: int, rng_key: int) → vector_array`.

The source is generative. Compilation supplies its top-level expression with a virtual vector array whose every coord in the active vector space's base coord system is `nan`. The caller's `length` is the requested output length; it is not necessarily the length of this virtual input.

Length is target-driven. The compiler propagates statically known length relations and divisibility constraints backward from the requested output, determining the required virtual-input length and computing `length_base` as their LCM. Relevant static constraints include literal-argument blocking and stride, concatenation, piecewise branches, and length-changing resequencing. The caller's `length` must be a multiple of `length_base`; the function checks this on entry. Value-dependent divisibility constraints cannot contribute to this static LCM and are checked within their current partitions at runtime.

Generator compilation is valid only when the requested output length uniquely determines the virtual-input length as a symbolic function of that output length, and when every permitted runtime evaluation from that input length is guaranteed to produce the requested output length. Dynamic blocking, rotation, and piecewise boundaries are allowed when this condition continues to hold. A runtime-dependent resequence or other length-changing construct is rejected when its requested output length does not uniquely determine the virtual-input length. Divisibility constraints are permitted and may be checked at runtime. Intermediate division-unit counts and boundaries need not be known at compile time when they do not make the input length or guaranteed output length ambiguous.

For example, `something[(:0.5,)]` is generally invalid in a generator. The `[(…)]` grouping turns the current segments into atoms, `:0.5` retains the first half of those segment-atoms, and the selected atoms then expand back into their carried entries. The requested final entry count does not determine how many entries were carried by the discarded segments, so it does not uniquely determine the input length. The construct is valid only if earlier static structure removes that ambiguity. The same source may still be valid as a transformer, where concrete input division flows forward.

Compiled-function metadata: `f.length_base : int`.

A generator source's top-level expression must be wrapped in a vector-space wrap. This lets the compiler know which vector-space coord system the output array should be returned in.

### `compile_transformer` — 1-ary

Signature of returned function: `(input_array: vector_array, rng_key: int) → vector_array`.

Compilation supplies the caller's vector array as the top-level expression's input. An empty-input reference at the top resolves directly to that array.

Length is forward-facing: the concrete input length determines the start, and operations propagate length forward. Length-changing operations, including concatenation, length-changing piecewise branches, and length-changing resequencing, are allowed; their output length is computed from the input and may itself depend on runtime argument values. Divisibility constraints are imposed by operations that read divided segments of the input (e.g. `#/3` requires input length divisible by 3). Statically known constraints contribute to `input_length_base`; value-dependent constraints are checked at runtime.

Compiled-function metadata: `f.input_length_base : int` (LCM of statically known input-side divisibility constraints; `1` if there are none).

A transformer source does not have to be wrapped in a top-level vector-space wrap. If no top-level wrap is given, the input vector array's vector space is used for the output.

### `compile_permuter` — permutation-only

Signature of returned function: `(input_array: vector_array, rng_key: int) → int_array`.

Returns an integer index array `idx` of length `N` (input length) such that the equivalent transformer would produce `arr[idx]` for any input `arr`. The input array itself is required (not just its length) because sort-key reorder ops read coord values from the input to determine the resulting permutation.

The semantic pass enforces **unchanged-entry provenance**: every candidate output entry must be an unchanged reference to some input entry. Intermediate operations may duplicate, omit, concatenate, or reorder those references and may change candidate length. Operations and constructs that change vector values or produce new values rather than input-entry references (for example, coord assignment or a 1-ary function used as a transform) are rejected except in argument positions whose results affect only the candidate index calculation. The final candidate is validated as described below.

Value-producing constructs are still allowed in such argument positions, including sort keys and dynamic reorder arguments, because their results determine the candidate index calculation rather than replacing or modifying the referenced input entries.

A resequence is locally permutation-pure iff, for an input selection scope containing `N` atoms, its output also contains `N` atoms and every resolved index is a distinct integer in `[0, N)`. `+` (random-without-replacement) terms count toward the output count; `+,+,…,+` with `N` terms is a permutation. A `*` term prevents static proof because it draws with replacement, but does not by itself prevent compilation when runtime validation is available. Fractional, dynamic, and slice terms are accepted when they can be evaluated as a candidate permutation: e.g. `(.4:.6,:.4,.6:)` is a valid per-segment permutation. Inside `[(…)]`, a valid permutation moves multi-entry atoms as indivisible units, so selecting every atom exactly once still selects every carried array entry exactly once.

A compile-time permutation proof permits omission of runtime permutation validation. Otherwise the emitted permuter computes a candidate index array and, before returning, validates that its length is exactly `N`, every index lies in `[0, N)`, and every index occurs exactly once. A failed validation raises a runtime error. Thus every successful `compile_permuter` call returns a genuine permutation.

The vector-space wrap is optional for permutation-only sources whose operations never read a coord value (e.g. just `~`, `@`, `^3`).

### `determine_function`

Takes Iris source and returns the set of valid classifications drawn from `{Generator, Transformer, Permuter}`. It accepts the compile-time settings relevant to those classifications, with the same defaults as the compile entry points.

Generator and Transformer are tested independently and may both be present. They still represent fundamentally different compilation: Generator validity uses backward length deduction and an all-`nan` virtual input, while Transformer validity uses forward length propagation from a caller-supplied input. Permuter applies unchanged-entry provenance and final-permutation validation to transformer semantics; therefore Permuter implies Transformer, although `compile_permuter` still requires Permuter specifically.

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

### Inexact-index policy

Each compile entry point accepts one global **inexact-index policy**, `inexact_index_policy`, controlling proportional rotation amounts, piecewise markers, resequence point indices, and resequence slice endpoints whose resolved floating-point position is not exactly integral. The setting is one of:

- `allow` — apply Python ties-to-even rounding without a diagnostic.
- `warn` — emit a warning, then apply Python ties-to-even rounding.
- `error` — fail instead of using a rounded index.

The default is `allow`. If non-integrality is provable at compile time, `warn` warns during compilation and `error` rejects compilation. Otherwise the emitted program performs the corresponding runtime check. Operation-specific modulo, clamping, and bounds rules are applied in the order stated by the operation. This policy does not govern block or stride arguments, which always require exact positive integers, or unconditional failures such as `nan`, infinity, `count_dtype` overflow, and absence of a required representative.

### Representative-read parameter

Each compile entry point accepts one global compile-time `representative_read_policy` setting. It is one of `allow`, `warn`, `error`, or `strict`, with the behavior defined in _Representative reads_, and applies to all representative reads at every division level. It controls emitted validation but is not an argument of the compiled function.

### NaN-output policy

The compile-time configuration for `compile_generator` and `compile_transformer` includes the NaN-output policy defined in _NaN values and output policy_. The policy controls compile-time diagnostics and emitted output validation; it is not an argument of the compiled function. `compile_permuter` returns indices rather than vector values and therefore has no NaN-output check, but its sort keys remain subject to the unconditional `nan` prohibition in _Sort keys_.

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

Concretely, when `{R}++{R}` is compiled as a generator of output length `N`, backward length deduction gives each concatenated partition entry count `N/2`. The calls have distinct call-site identities and their item indices come from their positions in the combined array. With one-entry atoms, the first call uses `0..N/2−1` and the second uses `N/2..N−1`. Compiled as a transformer, the same source instead gives each call the concrete input length and therefore produces output length `2N`.

### No cross-N coherence

There is no cross-N coherence. Two calls of the same compiled function with different array lengths produce independent random patterns. There is no attempt to make the i-th draw at N=10 match anything specific at N=100, and no proportional-position rule.

Proportional locking would not be observable as "the same shape" because changing N adds elements at intermediate positions whose neighbors will be different draws regardless of whether some specific indices are aligned. So a proportional-position rule wouldn't deliver a useful guarantee, and the simpler "every length is its own world" model is more honest.

### Random primitives

The specific random primitives (`R`, `U`, `Z`, `B`) and the random reorder `~`, as well as the resequencing terms `*` and `+`, all draw from this RNG mechanism. The primitives' specific distributions are domain-defined; see the _Color domain_ appendix for the built-in set.

## Domain binding

The Iris core language is **domain-agnostic**: it defines the grammar, expression syntax, array-division model, compilation APIs, and RNG mechanism, all without committing to any specific vector spaces or function letters. A **domain** supplies the missing concrete pieces and is **bound** to the core to instantiate an **environment** in which actual Iris source compiles.

### What a domain supplies

A domain supplies:

- A set of **vector spaces**, each with a name (used in the `name<…>` wrap syntax).
- For each vector space, one or more **coord systems** with their coord-name tuples.
- Cross-coord-system **mappings** within each vector space, and cross-vector-space mappings between base coord systems.
- A **function registry**: the assignments of capital letters to functions, with each function's arity, semantic-option contracts, supported division options and defaults, and classification (componentwise, vector-native, or non-local). Each semantic-option contract states its default and value domain, whether it accepts only a literal or also a delimiter-free scalar expression, and the division level at which it reads that expression.
- A **binary-operator registry**: the elementwise semantics of `+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, and `|`. The array-division behavior of each of these operators is part of its definition here. Concatenation (`++`) is defined by the core.
- Implementations of the random primitive distributions (`R`, `U`, `Z`, `B`) — the RNG _mechanism_ is core, but which distributions are exposed and how they map output bytes to values is domain.

### Core / domain boundary

What is core:

- Grammar (lexical structure, identifiers, number literals, the negation marker, the empty-input rule).
- Array division (array / partition / segment / atom / entry levels, division units, partitioning, segmentation, atomization).
- Grouping operator semantics (`{}`, `[]`, `()`, `[(…)]`).
- Sort keys, bare per-segment ops, blocking and striding, rotation, piecewise, resequencing, concatenation, and chain operators.
- NaN propagation, final-output validation, and the prohibition on `nan` sort keys.
- Function-call syntax (postfix application, option rows, negation marker), division-option behavior, representative reads, and the rules of arity and componentwise vs vector-native treatment.
- Coord extractor syntax.
- Helpers (values, functions, binary operators).
- Expression syntax and operator precedence.
- Compilation APIs.
- The RNG mechanism (SplitMix64, stream identity, counter indices from array positions, no cross-N coherence).

What is domain:

- Which letters are functions and what they compute.
- Which vector spaces exist and what their coord systems are.
- Coord-system and vector-space mappings.
- Non-concatenating binary-operator semantics and array-division behavior.
- Random primitive distributions.

### Binding and versioning

A bound environment is the pairing of the core language with one (or more — _TODO if multiple are ever to be supported_) domain. The optional `:environment:` prefix on an Iris source identifies which environment the source expects to be compiled against. Domains can be versioned independently of the core language; the environment string is the place where a domain version is selected.

The concrete API by which a domain is described and registered to the implementation is outside the scope of this spec.

## Appendix: Color domain

### Standard color space `s<>`

Standard RGB, range `[0, 1]` per coordinate (however float values are not clamped, either during processing or on output). Base coord system: linear `rgb`. Alternate coord systems: `rgb`, `hsv`, `htl`. Chroma `c` is readable in any expression but assignable only in coord systems that register it.

Coord letters:

| Letter | Meaning          | Coord systems               |
| ------ | ---------------- | --------------------------- |
| `r`    | red              | `rgb`                       |
| `g`    | green            | `rgb`                       |
| `b`    | blue             | `rgb`                       |
| `h`    | hue              | `hsv`, `htl`                |
| `s`    | saturation (HSV) | `hsv`                       |
| `v`    | value (HSV)      | `hsv`                       |
| `t`    | saturation (HSL) | `htl`                       |
| `l`    | lightness (HSL)  | `htl`                       |
| `c`    | chroma           | (read-only; not assignable) |

The HSL view is named `htl` (rather than the common `hsl`) and uses `t` for its saturation rather than `s`, because HSV's saturation and HSL's saturation are different quantities — both letters live in the default color space simultaneously, so `s` and `t` had to be distinct letters.

Hue `h` may be `nan` for an achromatic color, even when all base `rgb` coords are non-`nan`. Coord-system mappings must preserve the defined base color in such cases; an intermediate `nan` hue does not itself trigger the NaN-output policy.

Now for the functions. Each entry shows the symbol with its semantic and identity options and its semantics. The optional division row follows those rows. Functions are componentwise unless explicitly grouped under "non-local" or "vector-native" below.

The following table lists the division-option families and defaults. The `item=…` and `scope=…` spellings in the Defaults column are informative labels, not Iris call syntax.

| Function family                             | Supported division options | Defaults         |
| ------------------------------------------- | -------------------------- | ---------------- |
| Linear-ramp 0-ary (`K`, `J`, `O`)           | `item`, `scope`            | `item=1,scope=3` |
| Random-generator 0-ary (`R`, `U`, `Z`, `B`) | `item`                     | `item=1`         |
| Local 1-ary                                 | `item`                     | `item=0`         |
| Non-local 1-ary (`C`, `P`)                  | `item`, `scope`            | `item=1,scope=3` |

For example, `K:;;2,4:` makes one array-wide ramp whose values correspond to segments, `R:;id;2:` samples once per segment, `I:;;1:` applies identity to each atom representative and broadcasts it within that atom, and `C:;;1,2:` counts atoms independently in each segment. Sorting remains fixed and accepts no division options.

Every Color-domain semantic option accepts either a number literal or a delimiter-free scalar expression and is read at the function's item level, unless its table entry states a stronger restriction. The expression is evaluated against the function's pre-call subject as defined in _Surface syntax_. The global representative-read policy applies. Option ranges and exceptional values are checked at compile time when statically known and otherwise at runtime.

0-ary functions:

| Symbol    | Semantics                                                                                                                                                          |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `K`       | Closed linear ramp `[0, 1/(N−1), 2/(N−1), …, 1]` for the `N` items in each scope (i.e. `numpy.linspace(0, 1, N)`). Each value is broadcast within its item.        |
| `J`       | Right-open linear ramp `[0, 1/N, 2/N, …, (N−1)/N]` for the `N` items in each scope (`linspace(0, 1, N, endpoint=False)`). Each value is broadcast within its item. |
| `O`       | Both-open ramp for the `N` items in each scope: `[0, 1]`-spaced as if `N+2`, dropping both endpoints, and broadcast within each item.                              |
| `R:;id:`  | Independent uniform samples on `[0, 1)`, one per item and broadcast within it. `;id` pins the RNG stream.                                                          |
| `U:;id:`  | Independent uniform samples on `(−1, 1)`, one per item and broadcast within it (rejection sampling on `[0, 1)`, then scaled and shifted).                          |
| `Z:;id:`  | Independent standard-normal samples, one per item and broadcast within it.                                                                                         |
| `B:p;id:` | Independent Bernoulli samples with success probability `p` in `[0, 1]` (default `0.5`), one per item and broadcast within it.                                      |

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

| Symbol                      | Semantics                                                                                                                                                                                              |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `X:octaves,persistence;id:` | Simplex / fBm noise, optionally combined across octaves with the given persistence. `octaves` must resolve to a finite, positive, exact integer representable by `count_dtype`; it need not be static. |
| `F:alpha;id:`               | FFT / spectral noise with spectral exponent `alpha`.                                                                                                                                                   |

1-ary functions, shaping:

| Symbol | Semantics                                           |
| ------ | --------------------------------------------------- |
| `A`    | Absolute value: `\|x\|`.                            |
| `E`    | `exp(x)`.                                           |
| `L`    | `log(x)`.                                           |
| `G`    | Gate: `1` if `x ≥ 0` else `0`; `nan` maps to `nan`. |
| `T:a:` | Translation: `x + a`. `a` is required.              |
| `Y`    | Negate: `−x`.                                       |
| `V`    | One-minus: `1 − x`.                                 |
| `H`    | Half: `0.5 x + 0.5` (maps `[−1, 1]` to `[0, 1]`).   |
| `D`    | Double: `2 x − 1` (maps `[0, 1]` to `[−1, 1]`).     |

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

Now binary value-based operators. All apply entry by entry across operand arrays except `++` (concatenation, which joins arrays end-to-end within each input partition). Precedence ladder is in the _Operator precedence_ subsection; semantics:

| Symbol | Semantics                            | Notes                                                                                                    |
| ------ | ------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| `**`   | Exponentiation (float power).        | Right-associative.                                                                                       |
| `*`    | Multiplication.                      |                                                                                                          |
| `/`    | Division (float).                    |                                                                                                          |
| `//`   | Floor division (still float-typed).  |                                                                                                          |
| `%`    | Remainder (Python semantics).        |                                                                                                          |
| `+`    | Addition.                            |                                                                                                          |
| `-`    | Subtraction.                         | Strictly binary; no unary `−` exists.                                                                    |
| `&`    | Elementwise minimum.                 | Tighter than `\|`; `nan` in either operand produces `nan`.                                               |
| `\|`   | Elementwise maximum.                 | `nan` in either operand produces `nan`.                                                                  |
| `++`   | Partition-local array concatenation. | Lowest precedence; joins separately defined partitions within each input partition. See _Concatenation_. |

### OK color space `ok<>`

OKLAB. Base coord system: `lab`. Alternate coord systems: `lab`, `lch`. Coordinate conversions (between `lab` and `lch`, and between `lab` and the default sRGB base) are implemented in our own numba-compatible kernels, not by an external library.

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

- Vectors are stored internally as 3-tuples of floats. In all examples, however, the values per coordinate are kept as integers in `[0, 9]`, so each vector is unambiguously displayed as a 3-digit integer `abc ∈ [000, 999]` (or `aqr ∈ [000, 999]`).
- All arithmetic on non-`nan` values is mod-10 (wrapping). Binary operators `+`, `-`, `*`, `&`, `|` apply coordinate-wise mod-10; the core `nan`-propagation rules apply first.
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

---

_End of Iris Specification, v0.4 draft._
