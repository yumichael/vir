---
title: Iris Language Specification
version: 0.5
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

Iris uses an intentionally minimal **identifier** alphabet. Except vector-space names, every identifier is exactly one letter.

- A lowercase letter (`a`–`z`) names a **coord** (within a coord system) or a sort key.
- A capital letter (`A`–`Z`) names a built-in **function**. Each capital is fixed-arity (0-ary or 1-ary) per the function registry.
- A dot-prefixed lowercase letter (`.x`, `.y`, …) names a **helper value**, scoped to its enclosing block.
- A dot-prefixed capital letter (`.X`, `.Y`, …) names a user-defined **helper function**, also scoped to its enclosing block.

Identifiers are exactly one letter. Multi-letter names (`.FOO`), digit suffixes (`.F1`), and mixed-case (`.Fa`) are not legal: if they were used, they would mean something else. User-defined `.X` and built-in `X` coexist — the dot prefix distinguishes them.

Vector-space names are case-sensitive, nonempty sequences of ASCII letters (`A`–`Z`, `a`–`z`). Their multi-letter tokenization is specified under _Vector-space wrap_.

Within an updater coord-assignment block, a lowercase coord letter may be followed by one or more `_` assignment-version markers (`a_`, `a__`, …). These are immutable successive versions of the one-letter coord, not additional identifiers or a general identifier-suffix syntax. Suffixed coord names are legal only as updater assignment targets and references to completed updater versions.

### Number literals

**Number literals** come in three forms:

- Integer: `0`, `45`, `100`.
- Decimal: `.5` or `0.5` are both legal — the leading `0` is allowed but not required. Trailing `.` is illegal (`5.` is not a valid literal). Disallowing trailing `.` frees up `.` as a universal prefix for other syntaxes.
- Fraction: `m/n` where `m` and `n` are integer-literal digit sequences. The `/` between two adjacent digit sequences binds at literal-parse precedence — tighter than any binary operator. Outside a literal context, `/` is the binary division operator.

Fraction literals use IEEE floating-point division, except for syntaxes that explicitly accept a fraction literal for marking array index: in these special cases integer multiplication followed by integer division will be used to deduce the index, but the final division step must be an exact quotient in the case of a particular compile-time setting (see _Inexact-index policy_). A zero denominator is therefore permitted: `0/0` is `nan`, while a nonzero numerator over `0` is infinite. These static results participate in the compile-time `nan` analysis described below.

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

Each coord system registers a tuple of single-letter coord names — typically length three (RGB, HSV, OKLAB, abc, …), but the tuple size is possibly variable, even within the same vector space. Coord letters from different tuples cannot mix in one coord assignment block. The assignment-target letters in a block must collectively identify exactly one registered coord-name tuple; otherwise the block is invalid.

An updater coord assignment retains unassigned input coords. A constructor coord assignment instead initializes every coord to `nan`; see _Coord assignment_.

`c` (chroma) in the standard color space illustrates a special case: it is readable at vector level (e.g. as a sort key `!c`) because the runtime computes it on the fly, but it is not assignable in any coord system that does not register `c` in its coord-name tuple.

### Vector-space wrap

Vector spaces are specified by a `name<>` **wrap** and supply its body as an expression evaluated in that space:

- `s<expr>` — the standard sRGB color space (see the _Color domain_ appendix).
- `ok<expr>` — the OKLAB color space (see the _Color domain_ appendix).
- `ten<expr>` — the Ten space for testing (see the _Test domain_ appendix) (not exposed in production usage).
- `name<expr>` — any registered vector space.

Vector-space wraps may nest: `s<… ok<…> …>` is well-formed.

A vector-space wrap is a primary. It may appear wherever a primary is accepted, including as the first or a later application component of a unit term and as the argument of a construct whose argument contract accepts a primary. It may also stand as an expression or participate in a larger expression. A slot restricted to a narrower source form, such as a literal-only slot, does not accept a wrap merely because it accepts a value derived from one.

When a wrap is the first application component of a unit term, its body receives that unit term's implicit input. When it follows another application component, its body receives the running value produced by the component to its left. In a postfix-argument position, the usual argument-evaluation rule determines the implicit input, including the rule that a nonliteral postfix argument receives the completed subject. It acts as if wrapping the inside expression in `{}`.

After whitespace is stripped, each `<` in expression source claims the maximal contiguous run of ASCII letters immediately to its left as its vector-space name. That run is one indivisible, case-sensitive token, and recognizing it takes precedence over tokenizing any of its letters as one-letter identifiers. The parser never shortens the run or retries a registered suffix. Therefore `Dok<expr>` names the vector space `Dok`; it never parses as function `D` followed by `ok<expr>`. Since whitespace is stripped first, `D ok<expr>` has the same parse. Source is invalid if there is no such run, the captured name is not registered, or the run begins at a position where a primary is not permitted.

The body between `<` and its matching `>` is an expression. It may be empty: under the empty-input rule, `name<>` evaluates the input available to the wrap in `name`. Because a wrap is a primary, it may carry trailing negation markers.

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

Value-producing functions and operators propagate `nan` rather than raising. Sorting is the exception: because `nan` has no ordering or equality relation, attempting to use it as a sort key is always an error (see _Sort keys_). Positive and negative infinity are ordered values and are valid sort keys.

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

Every expression occurrence has one **partition scope**: the possibly disconnected union of the partitions over which it is evaluated. Its constituent partitions are nonoverlapping and remain ordered in current array order, and each partition is contiguous even when their union is not. Empty partitions remain distinct constituents of the scope despite contributing no entries. Partition scope is semantic and is distinct from lexical scope.

Every expression preserves the entry count of each partition in its partition scope. Within a partition, it may reorder entries, duplicate some while omitting others, or replace their values, but it produces exactly as many entries as that partition received. Operations run independently over the partitions in the current partition scope and do not move entries between them.

### How grouping operators affect array division

There are four postfix grouping operators — `{…}`, `[…]`, `(…)`, and `[(…)]` — and they differ precisely in how they affect the division on entry and exit. Each except `{}` may contain piecewise markers (see _Piecewise_) inside its body.

- `{…}` evaluates an expression on the input and lets array division pass through both entry and exit.
- `[…]` forgets segmentation. On entry, input segmentation is ignored; each partition has one segment spanning it. Piecewise markers further partition. On exit, the temporary partition refinement is undone, but the piecewise refinement is converted into segmentation.
- `(…)` refines partitioning from segments. On entry, each input segment becomes its own partition. Piecewise markers and nested operations may further refine partitioning and segmentation. On exit, the temporary partitioning is undone, and all partitioning and segmentation refinements defined inside are retained as segmentation of the result.
- `[(…)]` atomizes segments. On entry, each current segment becomes one atom, latently carrying that segment's previous atom structure. Entries within the new atoms are replaced using the atom representatives. Piecewise markers count these newly created atoms and further partition the body. On exit, each output atom becomes one segment by restoring the atom structure it carries. The markers do not affect exit.

When `(…)` contains a piecewise body, each input segment is promoted to a partition before that piecewise body is applied. The promoted partitions together form the partition scope of the body. In other words, the piecewise slots are created independently under each segment-turned-partition, not directly under the original input partitions.

When a grouping has no piecewise content, it introduces no additional piecewise partitioning.

When operations do not care about segmentation or atomization, prefer to use `{…}` by default.

### Division effect of operations

Ordinary operations leave partitioning alone and act on the current atoms within each partition, using segmentation when relevant. The full table:

| Construct                                                                      | Effect on division                                                                                                                     |
| ------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| Initial state (on entry to a partition)                                        | one segment spanning the partition; one atom per entry                                                                                 |
| `!k` (sort)                                                                    | refines: each segment is further subdivided into `k`-tie segments; atoms preserved                                                     |
| `@` (bare reverse)                                                             | segment boundaries preserved; atom order reversed within each segment                                                                  |
| `~` (bare random shuffle)                                                      | segment boundaries preserved; atoms randomly permuted within each segment                                                              |
| `#n`, `#/n`, `$n`, `$/n` (blocking / striding)                                 | segmentation redefined to those blocks of atoms                                                                                        |
| `#~n`, `#@n`, `$~n`, `$@n` (intergroup variants)                               | segmentation redefined to those blocks, then `[(…)]` reorders the resulting block segments                                             |
| `^…` (rotation)                                                                | rotates atoms, then resets segmentation to one segment spanning the partition                                                          |
| Grouping only `{…}`                                                            | lets division pass through                                                                                                             |
| Piecewise inside `[…]`                                                         | markers add partitioning and resets segmentation within; exit turns markers into segment markers                                       |
| Piecewise inside `(…)`                                                         | turns segments into partitions, then additionally partition using markers; exit makes partitions segments and keeps inner segments too |
| Piecewise inside `[(…)]`                                                       | markers count the atoms created on entry, adding partitioning; exit restores the input segment and atom structures                     |
| `[reseq]`                                                                      | indices select atoms within each partition; output has one segment per partition                                                       |
| `(reseq)`                                                                      | indices select atoms independently within each segment; segment boundaries preserved                                                   |
| `[(reseq)]`                                                                    | current segments become atoms, then indices select those atoms within each partition                                                   |
| `\` (high-precedence chain)                                                    | does not change division (subject to change depending on the domain)                                                                   |
| `\\` (low-precedence chain)                                                    | resets segmentation to one segment spanning the partition (subject to change depending on the domain)                                  |
| Binary operators (`+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, `\|`)              | resets segmentation to one segment spanning the partition (subject to change depending on the domain)                                  |
| Function application (postfix function on a value)                             | division preserved (subject to change depending on the domain)                                                                         |
| Coord extractor (postfix coord letter)                                         | division preserved                                                                                                                     |
| Coord assignment (combining the different coord assigned values into a vector) | resets segmentation                                                                                                                    |

Division is a property of the current state, not of the next operation. It does not depend on how the next operation will be applied.

## Values, resolution, uniformity, and reads

The term **value** means an ordered array of either a **vector** or a **scalar**. Every Iris expression produces a value, together with the value's array division.

### Argument contracts

Each Iris source construct argument position has an **argument contract**, which states:

- the accepted source form, such as a literal, primary, expression, or option value;
- the context, if any, against which the argument is evaluated;
- whether its value must be present in source, statically known, or may be determined at runtime;
- its value kind and operation-specific numeric interpretation;
- its representative-read level and representative-read behavior, when it is read from an array value;
- its valid range and compile-time or runtime validation.

These properties are independent. For example, an explicit RNG call-site identity requires a nonnegative integer literal, while a rotation amount may be a runtime-evaluated primary.

### Value shape, resolution, and uniformity

Every expression has a **shape**. Shape has two compile-time axes:

- **Value kind** — either vector or scalar.
- **Value resolution** — the value's guaranteed compile-time granularity: the coarsest division level at which the compiler guarantees uniform runtime values.

Value resolutions are:

- **Array-resolved** — guaranteed uniform throughout the partition scope.
- **Partition-resolved** — guaranteed uniform within every partition in the partition scope.
- **Segment-resolved** — guaranteed uniform within every segment in the partition scope.
- **Atom-resolved** — guaranteed uniform within every atom in the partition scope.
- **Entry-resolved** — no nontrivial cross-entry uniformity is guaranteed in the partition scope.

A concrete runtime value is **L-uniform** when all entries within every division unit at level L in the partition scope have equal values. Its **uniformity level** is its actual runtime granularity: the coarsest level at which it is uniform. Uniformity may vary between executions of the same expression. For uniformity only, scalar equality is exact `value_dtype` equality with all `nan` values treated as equal to one another; vectors are compared coordinate by coordinate. This special `nan` equivalence does not make `nan` an ordered value or a valid sort key. Empty and one-entry units are vacuously uniform, but an empty unit still has no representative.

Every runtime result of an L-resolved expression is L-uniform, but it may happen to be uniform at a coarser level. Resolution records the coarsest level whose uniformity is established by static analysis; it does not reflect equalities that happen only for particular runtime values. For example, an entry-resolved transformer input may be array-uniform on one invocation because that particular input contains the same value in every entry. This does not change the expression's compile-time resolution.

A **static value** is a value whose numeric content is known at compile time. Static knowledge and resolution are independent: an atom-resolved random sample is not static, while a source literal is static.

Division-unit counts at nested evaluation levels may not be known until runtime, but the value kind and resolution of each expression after all helper-function expansions are known at compile time. A scalar broadcasts to a vector only when a consuming construct requires one, filling every coord of the active vector space's base coord system. The broadcast is an ordinary vector value. There is no implicit vector-to-scalar conversion. An input-ignoring construct does not trigger broadcasting of its subject. Values also broadcast across contained division units (for example, a partition-resolved scalar can be used where a segment-resolved or atom-resolved scalar is needed within that partition). Each construct defines how it derives or assigns the resolution of its result.

### Representative reads

Some operations require one specific value from an array, partition, segment, or atom. These operations use the division unit's **representative value**, defined as the value of its first entry in current array order. The representative of an entry is the entry's value itself.

An argument slot's **representative-read level**, usually shortened to **read level**, is the division level at which it consumes representative values. For example, a partition-read argument consumes one representative per current partition, while an atom-read sort key consumes one key representative per current atom. Reading a value whose resolution is coarser than the read level reuses or broadcasts that value; reading one at the same resolution consumes its naturally corresponding value. Reading a finer-resolved value performs a **representative collapse**: potentially distinct values are discarded in favor of the read unit's representative.

A representative read always selects the first entry, but one global compiler-configured **representative-read policy** controls what validation surrounds every representative read at every division level and in every argument position. It has one of four values, with the default being `strict`:

- `allow` — select the representative without compile-time diagnostics or runtime validation.
- `warn` — if the value's resolution does not guarantee uniformity at the read level, emit a compile-time warning explaining that runtime nonuniformity will warn, then test the read units at runtime. Warn on a nonuniform unit and continue using its representative.
- `error` — if the value's resolution does not guarantee uniformity at the read level, emit a compile-time warning explaining that runtime nonuniformity will be an error, then test the read units at runtime and fail on a nonuniform unit.
- `strict` — require the value's resolution to guarantee uniformity at the read level. If it does not, compilation fails. No runtime validation is needed.

The compile-time decision is conservative. For example, if an operation needs one scalar per segment and its argument is atom-resolved, segment-uniformity is not guaranteed. The `warn` and `error` policies still compile such a program and test its actual segment-uniformity at runtime; `strict` rejects it. A particular runtime value may nevertheless be segment-uniform and pass the runtime check.

Argument evaluation may be lazy: an implementation may compute only the representatives that can affect the result. Under `warn` or `error`, however, every value needed to test uniformity within a read unit must be computed when read-level uniformity is not guaranteed by the resolution. Laziness must not change representative values, diagnostics, RNG identities, or any other observable result.

In rare cases (e.g. runtime piecewise markers being equal) a division unit may end up being empty. This is allowed. They will just remain empty whenever that makes sense. The case where they are not allowed is sort keys with empty atoms, even if the subject's atoms that the empty keys correspond to are also empty.

## Functions

A **function** is a built-in capital letter (from the function registry of the active domain) or a user-defined helper function (a `.`-prefixed capital). Coord extractors (lowercase coord letters) are not considered functions — they are described separately in _Coord extractors_.

### Surface syntax

A function appears postfix. Its general form is

```
function:semantic-options;call-site-identity:'…
```

where:

- `function` is the function name (a single capital, possibly with `.` prefix for user helpers).
- `semantic-options` is a `,`-separated row of scalar option values defined individually by the function registry. An option value may be a literal or, when its registry entry permits, an expression containing none of the characters `:`, `,`, or `;`. Blank slots use registry-declared defaults or are disallowed by the function definition.
- `call-site-identity` is an optional nonnegative integer literal overriding the identity used to fix RNG generation (see _RNG_). It is blank for calls that do not override their identity.
- `'…` is an optional chain of one or more negation markers, applied after the function has been evaluated.

The rows are separated by `;`. The semantic row comes first and the call-site identity row comes second. A trailing blank identity row may be omitted. Future option-row families, if any, are appended after the fixed identity row.

The call-site identity uses its literal source value directly. Function options are positional and do not have keyword-style call syntax.

The function registry declares each semantic option's value domain, whether it accepts only a literal or also a delimiter-free scalar expression, and the division level of the subject at which the option is read. A nonliteral option expression is evaluated against the function's pre-call subject, even for a 0-ary function that subsequently replaces that subject. All value resolutions are admissible; reading a value finer than the option's read level is governed by the global representative-read policy.

Option-bearing non-function constructs use the same row positions. For example, `~:;1:` and `[0,+,+]:;2:` put their call-site identities in the second row.

The function is applied to whatever value sits to its immediate left. That value is called its **subject**.

```
value F                         — apply F to value
value F:o0,o1:                  — semantic options o0, o1
value F:o0,,o2:                 — blank semantic slot uses its default
value F:o0;id:                  — explicit call-site identity
value F'                        — F's output negated
value F:o:'                     — F with options, output negated
```

Application is by juxtaposition. There are no parentheses around function arguments.

### Reading direction

In a postfix juxtaposition like `value F G H`, the leftmost element comes first and each subsequent token is applied to whatever the running result is at that point. So `value F G H` is `H(G(F(value)))` in conventional notation. All juxtaposed components within a unit term — functions, postfix coord extractors, scaling literals, the negation marker, and postfix operations with their arguments — have the same tight precedence and associate left to right.

### Arity and input replacement

Each built-in function registry entry declares fixed arity (0-ary or 1-ary), accepted input kind, and output kind.

Every expression has an input flowing through it. A built-in 0-ary function ignores both the current values and their kind and returns its declared kind while retaining the subject's length, partition scope, and division; its input predecessor remains its pre-call subject. This rule is the same whether the call starts an expression or follows an explicitly written value. For example, `value Z` applies the 0-ary random source `Z`; its result replaces `value` while retaining its structural context.

A helper function defined without a named argument is instead a **zero-parameter helper function**. Its body is evaluated against the call site's ambient input and may depend on that input. Its accepted and output kinds are determined after expansion at each call site.

Linear-ramp 0-ary functions generate one ramp independently within each partition, using the partition's atom count as the ramp length. They generate one value per atom and broadcast that value to every entry carried by the atom. Their results are atom-resolved.

Random-generator 0-ary functions sample once per atom and broadcast that sample to every entry carried by the atom. Their results are atom-resolved.

Local 1-ary functions apply entry by entry. Componentwise functions are normally kind-preserving; vector-native functions explicitly declare their input and output kinds. Their result resolution is the finest resolution among the input values that determine the result. Inside `[(…)]`, every entry carried by one atom has the same atom-resolved input value, so applying a local 1-ary function entry by entry is equivalent to applying it once per atom and broadcasting the result. Local function application therefore cannot reintroduce entry-level distinctions inside an atomizing grouping.

Non-local 1-ary functions operate independently within each partition. They treat each atom as one aggregation input and broadcast the result to every entry in the partition. Whether an aggregation reads atom representatives depends on the function; for example, a sum does, while a count does not. Their results are partition-resolved.

### Componentwise vs vector-native

Each function registry classifies each function as one of:

- **Componentwise** — applies per-coord and is normally kind-preserving. Applies to the base coord system if applied at the vector level.
- **Vector-native** — has explicitly declared input and output kinds (e.g. `N` is vector-to-vector and `M` is vector-to-scalar).

Most user-facing functions are componentwise. Vector-native functions are an explicit exception that the registry calls out.

## Number literals as values and scaling

Number literals (possibly negated) have three contextually determined roles:

- A literal occupying a dedicated semantic-option, postfix-argument, piecewise-marker, resequence-index, or slice-endpoint slot takes that slot's declared semantics instead of either value/scaling role.
- Otherwise, a literal with an application predecessor in the same term is a **scaling literal**: it multiplies the running value by the literal's numeric value. A preceding `\` remains within the same term and therefore supplies an application predecessor.
- Otherwise, it is a **value literal**: it stands for its numeric value and replaces the input values.

A value literal produces an array with the same length and division as its input, replacing every entry with the literal's value. The resulting value is static and array-resolved.

For example, in `something[5P]`, the value literal `5` first fills an array with the same division as `something` after entry into `[…]`. `P` then sums one representative `5` from every atom in each partition, rather than summing a single `5`. With ordinary one-entry atoms, the result in each partition is `5 × partition_atom_count`, broadcast throughout that partition.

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

A **coord extractor** is a lowercase coord letter used postfix on a value. It extracts the named coord from each vector in the **subject** value's vector array, producing a scalar array with the same division.

- `v a` — extract coord `a` from each vector in `v`.
- `v a'` — extract coord `a`, then negate.

A coord extractor is not a function (it is not registered in the function registry). It is kept syntactically distinct so that the spec's notion of "function" stays tightly scoped to registered callables.

Any coord from any coord system in the currently active vector space can be extracted from a vector. The runtime applies whatever coord-system mapping is needed.

A coord extractor's subject may be scalar. It then follows the subject's input lineage to the nearest vector layer and extracts there.

The bare or `_`-suffixed lowercase name on the left-hand side of an assignment (e.g. `{a = expr}` or `{a_ = expr}`) is not a coord extractor — it is the assignment target. The parser distinguishes the two by the presence of `=`.

### Input lineage

Except for lineage roots, every evaluated value has one **input predecessor**, forming a linear **input lineage**. Unless stated otherwise, a result's predecessor is the input against which it was evaluated. Coord lookup on a scalar follows predecessors to the nearest vector layer. Lookup stops there even if the requested coord or assignment version is unavailable; it never skips that layer for an older one.

- A postfix result's predecessor is its subject. A built-in 0-ary function uses its pre-call subject despite ignoring that subject's values and kind.
- Both operands of a binary operator receive the same incoming input, and the result's predecessor is that common input rather than either operand result.
- A scalar helper reference uses the lineage at its reference site. A vector helper reference introduces a vector layer containing the helper's value.
- The transformer input and the generator's virtual all-`nan` input are vector lineage roots. Scalar-to-vector broadcasting also introduces an ordinary vector layer.

An ordinary vector layer permits bare coord extraction, including mapping to another coord system in its vector space, but has no `_`-suffixed assignment versions. Coord-assignment layers impose the additional lookup rules in _Coord assignment_.

## Operations

This section describes the postfix operations that act on a value flowing through an expression. Grouping operators (`{}`, `[]`, `()`, `[()]`) are covered in _Grouping operators_; they too are postfix operations but warrant separate treatment.

As a value flows through postfix operations, its valuation tracks division state continuously. Segmentation determines whether a fixed-level "bare" operation acts on a partition or independently within each segment. Atomization determines the units indexed, sorted, shuffled, rotated, blocked, or selected by a resequence. These operations have the fixed division behavior defined below.

For a postfix operation, the value on the left is its **subject** and an explicit value on the right is its **postfix argument**. A postfix argument is a primary unless the operation explicitly permits a full expression, as piecewise markers do. The subject is evaluated first; a nonliteral postfix argument is then evaluated with the completed subject as its implicit input. The operation consumes the subject and the selected argument representatives. This is different from a binary operator: its left and right operands are both evaluated against the binary expression's incoming input, and the completed left operand does not become the right operand's implicit input.

A postfix operation is not a binary operator, even when it has both a left-hand subject and an explicit right-hand argument.

Function application and all postfix operations have the same tight precedence and associate left to right. For example, `x#I5` parses as `(x#I)5`: `I` is the blocking argument and `5` subsequently scales the operation result. To use `I5` as one compound argument, group it with the segmentation-transparent `{…}` operator, as in `x#{I5}`.

Unless stated otherwise, scalar expressions used as postfix arguments may have any value resolution. The operation reads them at its declared read level, and the global representative-read policy governs any representative collapse. Each argument contract defines its own numeric validity rules.

### Sort keys

`!k` sorts ascending by key `k`. `'` flips to descending: `!k'` sorts descending. Its postfix argument `k` must be a scalar primary. Multi-letter sort-key distribution (e.g. `!ab` meaning `!a!b`) is not supported — each sort is a separate `!k`.

A key `k` can be any primary. The key is evaluated against the completed subject. When it is a grouped expression (`{…}`, `[…]`, `(…)`), an empty input reference inside the grouping (see _Empty input_) resolves to that subject.

The key's segmentation is ignored — only its representative atom values within each partition matter. However, the key cannot have empty atoms, even if the subject's atoms that the empty key atoms correspond to are also empty.

Vector values cannot be used as keys; vectors have no canonical coord ordering, so lexicographic vector sorts are not a concept in Iris.

Every representative key used by the sort must be non-`nan`; positive and negative infinity are allowed and sort according to IEEE ordering. If any key is `nan`, sorting fails before any atoms are reordered or tie segments are formed. This error is unconditional and is not affected by the NaN-output policy. If the compiler can prove that a sort key will be `nan`, compilation fails; otherwise the emitted program checks the keys at runtime.

Sorting has fixed division behavior: it stably sorts atoms independently within each segment of the subject. Ties preserve pre-existing atom order. After sorting by `k`, each pre-existing segment is further subdivided into `k`-tie segments.

`!` binds tightly: `x ! a .B` parses as `(x ! a) .B`. To sort by `a .B`, write `x !{a + .B}`. For readability's sake it is recommended to use `x ! a \ .B` over the equivalent `x ! a .B`.

### Bare per-segment ops

Three operations are **bare** (no `!` prefix) and apply per-segment by default:

- `` (empty string) — identity (preserve current order). Note this is also the empty-input reference (see _Empty input_).
- `@` — reverse current order.
- `~` — random permutation (uses the RNG). Accepts an explicit integer-literal call-site id option: e.g. `~:;1:`.

Stable sorts and `~` both respect segment boundaries when applied per-segment.

### Blocking and striding

**Blocking** and **striding** operations redefine segmentation, ignoring prior segmentation:

- `#n` — consecutive blocks of `n` atoms.
- `#/n` — the same as `#` followed by the partition's atom count divided by `n`.
- `$n` — reorders atoms in strided blocks: in Python notation, `atoms[0::n]`, `atoms[1::n]`, …, `atoms[n-1::n]`, concatenated.
- `$/n` — same as `$` followed by the partition's atom count divided by `n`.

In these forms, `n` may be a positive integer literal or a scalar primary. A nonliteral primary is evaluated against the completed subject and is partition-read. Its representative runtime float must be finite, positive, exactly integral, and representable by `count_dtype`; otherwise the operation fails. In all forms, the partition's atom count must be divisible by the resolved `n`.

**Intergroup** variants combine blocking with an atomizing operation over the block list: `#~n` ≡ `#n[(~)]` (block then shuffle blocks); `#@n` ≡ `#n[(@)]` (block then reverse blocks); same for `$`.

The intergroup variants accept the same literal or primary `n`, evaluated and validated in the same way.

### Rotation

`^n` **rotates** left by integer literal `n`. `^m/n` and `^.f` use a ratio literal; postfix-negating the literal using `'` reverses direction. The postfix argument may instead be any scalar primary. A nonliteral primary is evaluated against the completed subject, is partition-read, and is always interpreted as a ratio of the partition's atom count, regardless of whether its runtime value happens to be integral.

For a nonempty partition containing `N` atoms, an integer-literal amount is reduced modulo `N` without using the inexact-index policy. For a ratio `q`, rotation computes `q × N`, applies the inexact-index policy and Python ties-to-even rounding, and then reduces the resulting integer modulo `N`. For fraction `q` in particular, the `q × N` is not computed as floating point but rather computed using `N * m / n`, although the inexact-index policy is still nonetheless applied. Ratios of any finite magnitude are accepted, so values outside `[−1, 1]` wrap repeatedly. An empty partition is unchanged.

Rotation resets segmentation to one segment spanning the partition. (Per-segment rotation is achieved with `(^…)`.)

### Piecewise

A **piecewise body**, which may be used as the body of any of three grouping operators, has the form

```
expr_0 ; n_1 ; expr_1 ; n_2 ; … ; n_k ; expr_k
```

Each of the `k + 1` expressions occupies a **piecewise slot**, and the slots are separated by `k` markers. Within every partition of the current partition scope, the markers divide that parent partition into contiguous child partitions. For a given slot, the child partitions from all parent partitions together form the partition scope of the slot expression; this scope may therefore be disconnected. Each slot expression must preserve the entry count of each of its child partitions. After all slots have been evaluated, the child partitions are recombined in order within each parent partition.

After helper-function expansion, if every slot is scalar-valued, the piecewise result is scalar-valued. If any slot is vector-valued, the result is vector-valued in the vector space enclosing the piecewise body grouping. Before recombination, vector-valued slots are represented in that enclosing vector space and scalar-valued slots are broadcast to its base coord system. Slots therefore need not originate in the same vector space. For example, `[r=1,g=0,b=0;1/2;K]` broadcasts the second slot's scalar `K` into the enclosing vector space.

Each `n_i` is a cumulative prefix endpoint in atom coordinates: `expr_i` operates on the slice beginning at atom index `n_i` (inclusive) and ending at atom index `n_(i+1)` (exclusive) in each parent partition. The first slot begins at atom index 0, and the trailing slot ends at the end of that partition. Inside `[(…)]`, these coordinates count the atoms newly created from the input segments on entry.

Each marker may be one of the literal forms below or a scalar expression. Within each parent partition, every nonliteral marker expression is evaluated independently against the same completed pre-piecewise subject for that partition, before any slot body is evaluated. Marker expressions are partition-read; the global representative-read policy governs representative collapse.

A literal marker may be:

- An integer (absolute index).
- A ratio `m/n` ∈ (0, 1) or decimal `.f` ∈ (0, 1). The ratio resolves to `ratio × partition_atom_count` and uses the inexact-index policy. Similar to rotation, fraction literal ratio resolution is calculated exactly by remembering the numerator and denominator separately.
- A `'`-negated integer (complement: `partition_atom_count − n`), e.g. `3'`.

A nonliteral marker is always interpreted as a floating-point ratio of the parent partition's atom count. Ratio markers use the inexact-index policy when their (theoretical real number) product with the count is not integral. Every resolved boundary is then clamped to `[0, partition_atom_count]`. Marker values and boundaries are resolved separately for every parent partition.

Within each parent partition, the final resolved boundaries must be nondecreasing. A decrease is unconditionally invalid: compilation fails when it is statically provable, and otherwise evaluation fails at runtime. Equal adjacent boundaries are valid and make the intervening slot empty. After the operation, segmentation within each parent partition is considered added by the possibly empty atom slices defined by its resolved boundaries (see _Grouping operators_ for exactly how each grouping handles this on exit).

A slot expression may be empty. By the empty-input rule (see _Empty input_), that slot returns each child partition in its partition scope unchanged.

Note that under `(…)`, each input segment is first promoted to a partition and the piecewise body is then evaluated independently within each such partition.

Examples:

- `[!a;3;@]` on an input with six one-entry atoms applies `!a` to the first three atoms and reverses the last three.
- `{K1;1/3;K2;2/3;K3}` is three thirds: a ramp scaled by 1, a ramp scaled by 2, and a ramp scaled by 3.

### Resequencing

A **resequence** body produces a new array from an existing one by selecting atoms by index. Its grouping determines the partitions over which selection runs and which atoms the indices name; those partitions together form the resequence's partition scope:

- `[reseq]` — within each partition, indices select that partition's atoms.
- `(reseq)` — within each segment, indices select that segment's atoms independently.
- `[(reseq)]` — within each partition, the current segments first become atoms and the indices then select those atoms.

Body terms (comma-separated):

- Integer index: `0`, `3`, `1'` (`1'` means last). Negative-style indexing via `'`-negation.
- Fractional index: `1/2`, `.5` — the index is `ratio × input_atom_count` and uses the inexact-index policy and also the exact fraction resolved index calculation.
- Dynamic index: any scalar primary in place of an integer or fractional literal. It is always interpreted as a floating-point ratio, is evaluated against the completed resequence subject, and is partition-read in the grouping's current division. Thus `(reseq)` reads independently from the current partitions promoted from the input segments.
- Slice: `start:stop` (Python semantics, stop exclusive). Either endpoint is optional. An endpoint may be integer, fractional, `'`-negated, or a scalar primary. A nonliteral endpoint is always interpreted as a floating-point ratio. Ratio endpoints use the inexact-index policy and exact fraction resolution calculation, after which all endpoints are clamped to `[0, input_atom_count]`.
- `*` — random index, with replacement. Each `*` is an independent uniform draw.
- `+` — random index, drawn without replacement from the complementary pool: the set `[0, input_atom_count)` minus the indices that are _explicitly_ picked by integer, fractional, or slice terms elsewhere in the body. The random `*` terms do not constrain the pool (they are themselves random and may collide with `+` draws or each other). If there are `k` `+` terms, the collection of all `+` results together is a uniform random sample without replacement of size `k` from the complementary pool.

Every nonliteral index or endpoint primary is evaluated against the same completed resequence subject before selection begins. Its argument result must be read-compatible with the subject's current partitions, and the global representative-read policy governs representative collapse.

After literal interpretation, ratio resolution, and inexact-index handling, every point index must lie in `[0, input_atom_count − 1]`; otherwise evaluation fails. Point indices are never clamped. In an empty partition no point index is valid.

Repetition is permitted (`1,1,1`), and atoms not referenced are dropped. However, every resequence must preserve the entry count independently in each partition of its input partition scope. A partition's output atom count may differ from its input atom count because atoms may carry different numbers of entries. Compilation rejects a statically provable entry-count mismatch; otherwise evaluation validates each partition's count at runtime.

In a permuter context (see the _`compile_permuter`_ subsection of _Compilation APIs_), every resequence that contributes to the candidate output must additionally produce a permutation of the input entries independently within each partition of its partition scope. A resequence used only to compute a key, argument, or other non-output value need not satisfy this extra condition. Emitted runtime validation may establish the required permutations.

Resequencing is not allowed nakedly inside nontrivial piecewise bodies — `[2,1,3;1/2;]` is not allowed but `[[2,1,3];1/2;]` is.

A resequence can get an integer-literal call-site id override option: `[0,+,+]:;2:`.

Disambiguation: `[X]` and `(X)` always parse as a wrapper around an expression, not as a single-element resequence. To denote a single-element resequence, use a trailing comma: `[1,]`, `(1,)`. Multi-element resequences `[1,2]` and `(1,2)` are unambiguous (the `,` and lack of `=` distinguishes them from any expression).

### Chain operators

- `\` joins **unit terms** into **terms** (higher precedence; sequential apply).
- `\\` joins **unit expressions** into **expressions** (lower precedence; sequential apply across full unit expressions).

See _Operator precedence_ for the full precedence ladder relative to binary operators.

## Grouping operators

The four grouping operators `{}`, `[]`, `()`, and `[()]` differ in array-division behavior (see _Array division_). This section covers their other roles.

### `{…}`

`{…}` is a segmentation-transparent grouping. Its body can be a compound expression or a coord-assignment block. `value{expr}` evaluates the body against `value`; when no value appears immediately to the left, the grouping consumes the implicit input of the enclosing expression.

Empty `{}` is identity. It returns its input values and division unchanged, including when that input is the implicit all-`nan` input supplied during generator compilation.

### `[…]`

Grouping that forgets segmentation on entry. Its body may contain a piecewise body consisting of compound-expression or coord-assignment slots, or it may contain a resequence. It consumes the value immediately to its left when one is present and otherwise consumes the implicit input.

### `(…)`

Grouping that refines partitioning from segments by promoting each input segment to its own partition on entry. Its body may contain a piecewise body consisting of compound-expression or coord-assignment slots, or it may contain a resequence. It consumes the value immediately to its left when one is present and otherwise consumes the implicit input.

### `[(…)]` atomizing grouping

`[(…)]` is its own distinct grouping operator (it is not literally a `[…]` wrapping a `(…)`; for it to be recognized as `[(…)]`, the parens and brackets must match at the outer level). It atomizes segments: on entry, each current segment becomes one atom carrying that segment's previous atom structure and entries.

Before a value enters the body, one representative is read from each newly created atom and broadcast to every entry in that atom. This applies to the grouping's subject, helper-value references, postfix arguments, and values produced by nested children. The resulting values are guaranteed uniform within every atom. Their recorded resolution is the coarsest guarantee that remains valid in the body's division, so a value is classified as atom-resolved only when no coarser uniformity is guaranteed. The representative-read policy governs every such collapse. A helper-value reference first adopts the current partition scope and ambient division, then undergoes this atom-level representative read.

Inside the body, fixed atom-based operations such as blocking, striding, sorting, rotation, and resequencing operate on the newly created atoms. `K`, `J`, and random generators produce one value per new atom and broadcast it to every entry carried by that atom. Because the entries inside an atom stay attached to that atom, reordering atoms reorders their carried entry spans as units.

The body may contain a piecewise body consisting of compound-expression or coord-assignment slots, or it may contain a resequence. Piecewise markers count the atoms created on entry. All operations remain available in nested children. Atomizing groupings may nest arbitrarily with one another and with `{…}`, `[…]`, and `(…)`; each `[(…)]` turns the segments present at its own entry point into the atoms of its body.

Local 1-ary functions continue to apply entry by entry. Since every value inside the grouping is uniform within each atom, this is equivalent to applying the function once per atom and broadcasting its result.

On exit, each output atom becomes one segment by restoring the atom structure it carries from this grouping's input. The output atom's value is broadcast through those restored atoms and their entries. Nested atomizing groupings therefore unwind one layer at a time; an inner `[(…)]` does not necessarily restore one-entry atoms.

Even an empty `[(…)]` performs the representative collapse and exit broadcast, so appending it to a term guarantees atom-level uniformity. On exit, the result's resolution is the coarsest guarantee valid in the restored division.

`[(…)]` may consume a value immediately to its left or the implicit input, like the other grouping operators.

### What can go inside each grouping

A single grouping body or piecewise slot cannot mix a coord-assignment list with an ordinary expression. To do both, chain groupings: `x{a_=a+1}{F G}`. A grouping may still start with helper definitions before either kind of body, within each slot if piecewise is allowed.

A grouping operator cannot straddle a piecewise body's semicolon operators.

## Empty input

Every expression is evaluated against an input. In any position where an expression is expected and the slot is parsed as empty (between delimiters, before or after an operator, etc.), the empty slot denotes the input value to the enclosing expression. This is the **empty input** rule.

Constructor coord-assignment bodies and their right-hand sides are the exception: their entering value has been discarded and is unavailable through empty input. Input-independent forms, including literals, built-in 0-ary functions, helper-value references, explicit vector references, and previously assigned coordinates, remain usable. Helper-function calls are permitted in constructor bodies and right-hand sides. After expansion at the call site, their bodies are checked under the same rules as directly written source: no operation may consume the unavailable constructor input before an input-independent form establishes a value.

Examples:

- `something{.x=,.xH}` — inside the `{}`, the helper `.x` is defined as the empty input, i.e. the value flowing into the block. Subsequent uses of `.x` reference that frozen snapshot.
- `{+4}` — inside the `{}`, the expression starts with `+`. The left operand of `+` is empty (= input); the right operand is `4`. So `{+4}` adds 4 to the input.
- Empty slot inside a piecewise body — just the input flowing through (identity on that slot's scope).

At the outermost level, the compilation mode supplies the input. A transformer or permuter uses the caller's vector array. A generator uses a virtual vector array whose every base coord is `nan` and whose length is the caller's requested output length.

Only the input to the _enclosing_ expression is accessible by empty input. There is no way to reach further outward to an ancestor's input via syntax alone. To use an outer input deeper inside, capture it explicitly with a helper value at the outer scope before entering the inner block.

## Coord assignment

A **coord assignment** block is either a constructor, containing only bare targets, or an updater, containing only `_`-suffixed targets. The two forms cannot mix, even across different coords. Each right-hand side is a coord-level expression evaluating to a 1-D coord array. Target letters must come from one registered coord-name tuple in the active vector space; assignments and preceding helper definitions evaluate left-to-right, and helpers may not be redefined.

### Constructor coord assignment

A constructor coord assignment acts as a vector-valued 0-ary function. It ignores the entering value and kind while retaining its length, partition scope, active vector-space context, and incoming division while its right-hand sides are evaluated. Combining the completed coords into the result resets segmentation as specified in _Division effect of operations_. All coords in the target system begin as `nan`; assignments replace them, and unassigned coords remain `nan`.

Although the entering value is unavailable, the partially constructed vector is the ambient lineage layer for every constructor right-hand side. An input-independent form that begins a right-hand side, such as a literal, built-in 0-ary function, or helper reference, has that layer as its input predecessor. A leading bare coord extractor may read a previously completed target-system assignment from that layer.

Completed bare assignments are available to later right-hand sides. A bare coord not yet assigned is unavailable, including within its own assignment. The partially constructed vector cannot be mapped for cross-coord-system extraction; an explicit ordinary vector such as a vector helper can still be mapped normally. Empty input cannot recover the discarded entering value, as specified in _Empty input_.

For example:

- `{r=K,g=r,b=g}` is valid.
- `{r=g,g=K}` is invalid because `g` is not yet assigned.
- `{r=K,g=h}` is invalid if `h` requires mapping the partial vector.
- `{r=.v h,g=.v s,b=.v v}` is valid when `.v` is a vector helper.
- `{r=}` is invalid because constructor input is unavailable.

The constructor result is a vector lineage layer. At that layer, only previously completed bare assignments in the target coord system are readable while the block is being evaluated.

### Updater coord assignment

An updater coord assignment acts as a vector-to-vector 1-ary function. It requires vector input, so a scalar subject is first broadcast in the active vector space. It preserves an original input-vector snapshot and the incoming division while its right-hand sides are evaluated; combining the completed coords into the result resets segmentation as specified in _Division effect of operations_. Bare coords always refer to the original snapshot, including coords obtained by mapping it to another coord system. Completed suffixed versions are added incrementally to an assignment frame and may be read by later right-hand sides. All the suffixed definitions must belong to one coord system.

For each coord, targets must begin at `a_`, continue without gaps (`a__`, …), and occur in textual order. Each exact target may appear only once; self-reference and forward reference are invalid. The longest completed version supplies an assigned output coord, while every unassigned coord retains its original input value.

For example, in `{r_=r2,g_=r_+g}`, bare `r` and `g` come from the original input and `r_` from the assignment frame. In `{r_=K,g_=.v r F r_}`, lookup of `r_` reaches the ordinary vector layer introduced by `.v` and fails there rather than falling back to the updater frame.

The updater operates in the coord system named by its targets. Its original input is mapped into that system if necessary, and the result is mapped back on exit when required.

Coord assignments may appear inside any of the four grouping operators. Their value semantics are identical across the groupings; only the grouping's array-division behavior differs.

With a generator's all-`nan` input, omitted coords remain `nan` unless coord-system mapping and the assigned coords make the final base coords non-`nan`.

## Helpers

**Helpers** are like what other programming languages call variables. The important distinction is between helper values and helper functions:

- A **helper value** has its value evaluated at the definition site and subsequent references reference that locked value.
- A **helper function** (one of zero-parameter function, strictly 1-ary function, or binary operator) has its value evaluated each time at each call site using the call site's ambient context.

### Helper syntax

Helpers can be defined in any grouping `{…}`, `[…]`, `(…)`, or `[(…)]` body (within a piecewise slot if that is allowed), at the front of the compound expression (before the main expression content). They act like `let` bindings — they are scoped to the grouping or more specifically piecewise slot where they are defined, and cannot be redefined. Anything that uses them has to appear after their definition in the same grouping slot.

They come in four forms:

- `.v = expr` — value definition.
- `.F = expr` — a zero-parameter helper function. Its body is evaluated against the call site's ambient input and may depend on that input.
- `.x .F = expr` — strictly 1-ary function. The bound argument is `.x`; the function name is `.F` (any letter). The argument-name-then-function-name order matches the postfix call convention.
- `.l .op .r = expr` — custom binary operator. `.op` is a `.`-prefixed token matching some existing built-in operator symbol (`.+`, `.-`, `.*`, …); the new operator inherits that symbol's precedence and associativity. `.l` and `.r` are the left and right helper arguments and can use any two distinct letters.

In all the above, `expr` must be an expression.

Definitions may reference earlier definitions in the same grouping. Self-reference is a compile error. Shadowing definitions from a parent lexical scope is allowed, but discouraged. The top-level source body counts as a grouping slot for helpers to be defined in.

### Helper values

Helper values appear as lowercase letters prefixed by `.`. A helper-value definition freezes its dense raw per-entry values over every partition in its definition partition scope. The name is lexically scoped to the enclosing grouping slot.

At each reference, every partition in the current partition scope corresponds to exactly one partition in the definition partition scope from which it was formed. Grouping and piecewise evaluation preserve this correspondence, including for empty partitions. A nonempty current partition's index span is contained within its corresponding definition partition's span. The reference positionally selects the frozen entries corresponding to each current partition's span, then adopts the division of the ambient input. The helper expression is not reevaluated, and any random values sampled by its definition remain frozen. Helper values are fixed to positions in their definition partitions, not attached to entries that later move through those positions; reordering the running value does not apply the same reordering to a previously defined helper value. Its resolution is the coarsest uniformity guarantee established for the adopted division.

Inside `[(…)]`, this recontextualization occurs before the grouping's atom-level representative collapse. A helper value can therefore be referenced inside a piecewise slot or a differently divided child without creating a length or division mismatch.

Examples:

- In the coord-assignment block `{.x=R, h=.x, s=R, v=1}`, `.x` is defined as a helper value sampled randomly, then referenced for `h`.
- Compound expression: `{.x=R, .x 2}` defines `.x`, then returns `.x` scaled by 2.
- `{.x=K,.x~\.x}` returns the original unshuffled ramp from the second `.x` reference; the shuffle applies only to the running value.

Compound expressions can be put inside the slots of a piecewise body, e.g. `{.x=R, .xD ;1/2; K}`. So can coord-assignment bodies — `{.x=R, h=.xH ;1/2; r=K}` assigns coords separately in two sections.

### Helper functions

Helper-function (zero-parameter, strictly 1-ary, or binary operator) definitions combine two kinds of scope.

Names are lexically scoped. Every identifier mentioned in a helper-function body resolves against the surrounding lexical environment at definition time, not against the lexical environment at the call site. A helper value `.x` declared in a coord-assignment block at the call site is invisible to the helper function (unless directly passed in as a helper argument). This is conventional lexical scope and matches how identifiers behave in any function-defining language.

The **ambient context** is dynamically scoped. Iris source carries a body of implicit context that is not named by any identifier — it is read from the surrounding evaluation state. This includes:

- The current partition scope and array division (a zero-parameter helper function whose body uses `K` without any nesting produces ramps over the atoms of each call-site partition).
  - That includes the current segmentation (a helper-function body that uses bare `@` on a helper argument reverses according to the call-site segmentation of the value for that helper parameter).
- The empty-input reference: an empty slot inside a helper-function body resolves against the call site's input at the position the body is inlined.
- The active vector space and coord system (a helper-function body that reads coord letter `a` reads it from the call site's active vector space).
- The RNG salt path used to derive stream identities (see _RNG_).

When a helper function is invoked, its body sees the ambient context of the call site, not the definition site. Equivalently, you can think of every helper function as having a hidden additional parameter — the ambient context — that is automatically supplied by the caller. The helper-function body reads from that hidden parameter, and any reference to context-dependent constructs resolves against it. The resulting analysis is identical regardless of whether the implementation actually inlines the body or emits a function call in the generated code; that choice affects only emitted-code size and JIT compilation time, not language semantics.

Helper-function parameters are bound in the call site's ambient partition scope and division. Their value kind and resolution are analyzed after expansion, so one helper function may be valid for calls with different value kinds or resolutions.

## Expression syntax

Iris source is built up from **primaries**, **unit terms**, **terms**, **unit expressions**, and **expressions** using two chain operators. There is one expression flavor. Every expression receives an implicit input and produces an array value.

- A **primary** is one restricted, self-delimiting value form, notable for being usable as a postfix argument. It is one of: a number literal; a helper value; a coord extractor; one complete built-in or helper-function token group, including any options; a vector-space wrap; or one of the four grouping-operator forms `{…}`, `[…]`, `(…)`, and `[(…)]`. Any primary may carry one or more trailing negation markers.
- A **unit term** is a juxtaposed sequence of application components. It starts with the implicit input. Each subsequent component consumes the running value and produces the next. Functions, coord extractors, scaling literals, the negation marker, vector-space wraps, grouping operators, and postfix operations with their argument primaries can participate according to their syntax. Function application and postfix operations have equal precedence and associate left to right within the unit term.
- A **term** is one or more `\`-joined unit terms. The output of each unit term becomes the input of the next. A number literal beginning a later unit term in the same term has an application predecessor and therefore scales that input; see _Number literals as values and scaling_.
- A **unit expression** is one or more terms joined by binary operators. Each operand expression receives the input available at its position.
- An **expression** is one or more `\\`-joined unit expressions. The output of each unit expression becomes the input of the next.
- A **compound expression** is an expression optionally preceded by helper definitions. A compound expression may occupy a slot of a piecewise body.

A **binary operator** is an infix operator whose two operand expressions are evaluated against the same incoming input. The built-in binary operators are `+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, and `|`; custom helper binary operators belong to the same operator class. Postfix operations and the chain operators `\` and `\\` are not binary operators.

The operands of a binary operator branch from the same incoming input. The completed left operand is not supplied as the right operand's implicit input. In contrast, a nonliteral postfix argument is evaluated after its subject and receives that completed subject as its implicit input.

A grouped expression or vector-space wrap consumes the value immediately to its left when one is written and otherwise consumes its enclosing expression's implicit input. At the top level, the compilation mode supplies that input. Consequently there is only one expression context.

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
\\                                      (expression-level chain)
,                                       (within a compound expression)
;                                       (piecewise separator)
```

Within the binary operator block, all are left-associative except `**`, which is right-associative; `&` (elementwise minimum) binds tighter than `|` (elementwise maximum).

To reiterate in another way: the chain operators `\` and `\\` bracket the binary operators on both sides:

- `\` is tighter than every binary operator. Unit terms are first joined by `\` into terms; the binary operators then combine terms into unit expressions. So in `A \ B + C \ D`, the term `A \ B` and the term `C \ D` are formed first, and `+` then combines them into a unit expression.
- `\\` is looser than every binary operator. Binary operators first combine terms into unit expressions; `\\` then chains those unit expressions.

Grouping overrides this precedence as usual.

## Compilation APIs

Three top-level compile entry points produce Python functions from Iris source.

### `compile_generator` — 0-ary

Signature of returned function: `(length: int, rng_key: int) → vector_array`.

The source is generative. Compilation supplies its top-level expression with a virtual vector array whose every coord in the active vector space's base coord system is `nan`. This virtual input has the caller's requested `length`.

The virtual input has exactly the caller's requested length. Since every expression preserves the entry count of every partition in its partition scope, the result has that same length. The compiler computes `length_base` as the LCM of statically known divisibility constraints, such as those imposed by literal blocking and striding. The caller's `length` must be a multiple of `length_base`; the function checks this on entry. Value-dependent divisibility constraints cannot contribute to the static LCM and are checked within their current partitions at runtime.

Compiled-function metadata: `f.length_base : int`.

A generator source's top-level expression must be wrapped in a vector-space wrap. This lets the compiler know which vector space the output array should be returned in. If the completed top-level result is scalar-valued, it is broadcast to that vector space before the function returns.

### `compile_transformer` — 1-ary

Signature of returned function: `(input_array: vector_array, rng_key: int) → vector_array`.

Compilation supplies the caller's vector array as the top-level expression's input. An empty-input reference at the top resolves directly to that array.

Every expression preserves the entry count of every partition in its partition scope, so the output length equals the caller's input length. Divisibility constraints are imposed by operations that divide the input (for example, `#/3` requires the relevant partition's atom count to be divisible by 3). Statically known constraints contribute to `input_length_base`; value-dependent constraints are checked at runtime.

Compiled-function metadata: `f.input_length_base : int` (LCM of statically known input-side divisibility constraints; `1` if there are none).

A transformer source does not have to be wrapped in a top-level vector-space wrap. If no top-level wrap is given, the input vector array's vector space is used for the output. If the completed top-level result is scalar-valued, it is broadcast to the selected output vector space before the function returns.

### `compile_permuter` — permutation-only

Signature of returned function: `(input_array: vector_array, rng_key: int) → int_array`.

Returns an integer index array `idx` of length `N` (input length) such that the equivalent transformer would produce `arr[idx]` for any input `arr`. The input array itself is required (not just its length) because sort-key reorder ops read coord values from the input to determine the resulting permutation.

The semantic pass enforces **unchanged-entry provenance**: every candidate output entry must be an unchanged reference to some input entry. Operations and constructs that change vector values or produce new values rather than input-entry references (for example, coord assignment or a 1-ary function used as a transform) are rejected except in argument positions whose results affect only the candidate index calculation.

Value-producing constructs are still allowed in such argument positions, including sort keys and dynamic reorder arguments, because their results determine the candidate index calculation rather than replacing or modifying the referenced input entries.

Every resequence that contributes to the candidate output must be a permutation of its input entries independently within each partition of its partition scope. Since resequencing selects whole atoms, selecting every input atom exactly once within each partition is sufficient. `+` (random-without-replacement) terms count toward the selection; `+,+,…,+` with one term per input atom is a permutation. A `*` term prevents static proof because it draws with replacement, but does not by itself prevent compilation when runtime validation is available. Fractional, dynamic, and slice terms are accepted when they can be evaluated as candidate permutations: for example, `(.4:.6,:.4,.6:)` is a valid per-segment permutation. Inside `[(…)]`, a valid permutation moves multi-entry atoms as indivisible units.

A compile-time proof permits omission of runtime validation for a resequence or for the final result. Otherwise the emitted permuter validates each partition's relevant candidate index array: its length must equal that input partition's entry count, every index must lie in that partition, and every input entry must occur exactly once. A failed validation raises a runtime error. Thus every successful `compile_permuter` call returns a genuine permutation.

The vector-space wrap is optional for permutation-only sources whose operations never read a coord value (e.g. just `~`, `@`, `^3`).

### `determine_function`

Takes Iris source and returns the set of valid classifications drawn from `{Generator, Transformer, Permuter}`. It accepts the compile-time settings relevant to those classifications, with the same defaults as the compile entry points.

Generator and Transformer are tested independently and may both be present. Generator validity uses an all-`nan` virtual input and requires a top-level vector-space wrap, while Transformer validity uses a caller-supplied input. Permuter applies unchanged-entry provenance and permutation validation to transformer semantics; therefore Permuter implies Transformer, although `compile_permuter` still requires Permuter specifically.

### Length summary

| API         | Input and output length | Static constraints | Caller-facing metadata |
| ----------- | ----------------------- | ------------------ | ---------------------- |
| Generator   | caller's `length`       | divisibility LCM   | `length_base`          |
| Transformer | input-array length      | divisibility LCM   | `input_length_base`    |
| Permuter    | input-array length      | divisibility LCM   | `input_length_base`    |

### Dtype parameters

Each compiled function has two dtypes set at code-generation time:

- `count_dtype` — integer type for counters, lengths, indices. Default `int64`.
- `value_dtype` — floating type for vector coordinates. Default `float64`.

These are not runtime arguments; choosing `float32`/`int32` produces a different compiled function.

### Inexact-index policy

Each compile entry point accepts one global **inexact-index policy**, `inexact_index_policy`, controlling proportional rotation amounts, piecewise markers, resequence point indices, and resequence slice endpoints whose resolved floating-point or theoretical fractional position is not exactly integral. The setting is one of:

- `allow` — apply Python ties-to-even rounding without a diagnostic.
- `warn` — emit a warning, then apply Python ties-to-even rounding.
- `error` — fail instead of using a rounded index.

The default is `allow`. If non-integrality is provable at compile time, `warn` warns during compilation and `error` rejects compilation. Otherwise the emitted program performs the corresponding runtime check. Operation-specific modulo, clamping, and bounds rules are applied in the order stated by the operation. This policy does not govern block or stride arguments, which always require exact positive integers, or unconditional failures such as `nan`, infinity, `count_dtype` overflow, and absence of a required representative.

### Representative-read policy

Each compile entry point accepts one global compile-time `representative_read_policy` setting. It is one of `allow`, `warn`, `error`, or `strict`, with the behavior defined in _Representative reads_, and applies to all representative reads at every division level. It controls emitted validation but is not an argument of the compiled function.

### NaN-output policy

The compile-time configuration for `compile_generator` and `compile_transformer` includes the NaN-output policy defined in _NaN values and output policy_. The policy controls compile-time diagnostics and emitted output validation; it is not an argument of the compiled function. `compile_permuter` returns indices rather than vector values and therefore has no NaN-output check, but its sort keys remain subject to the unconditional `nan` prohibition in _Sort keys_.

## RNG

### Stream identity

The primitive RNG is **SplitMix64**, a counter-based generator deterministic in `(rng_key, array_length, *stream_ids, index)`. Here `array_length` is the length of the complete array supplied to or requested from the compiled function. Each random-using construct in the source has a stable stream identity:

- the call to the random-using construct consists of a callstack of helper-function call sites leading up to the final call;
- each call site either gets an auto-generated stable syntactic hash for its id, or gets an explicitly provided id as part of the option list: `R:;id:`;
- together these ids form the `stream_ids` tuple (fixed length after compilation).

Why counter-based? SplitMix64 is fast, has good statistical properties, and lets us index a stream by integer position rather than stepping a state — which makes parallelism trivial and reproducibility unbreakable.

### Random counter indices use array positions

For each random-using construct, the index supplied to the SplitMix64 generator is based on the current array position at the point of the draw, not a position local to a partition. This prevents draws in different partitions of one array from reusing the same indices and producing synchronized patterns.

A random generator makes one draw per atom using the array index of that atom's representative entry, then broadcasts the result to every entry in the atom.

For example, in `{R;1/2;R}` over an even-length array with one partition and one-entry atoms, the two calls have distinct call-site identities. The first uses array indices `0..N/2−1`, and the second uses `N/2..N−1`. The same indices apply in every compilation mode because the piecewise slots preserve and recombine the input partition.

### No cross-N coherence

There is no cross-N coherence. Two calls of the same compiled function with different array lengths produce independent random patterns because `array_length` participates in every RNG invocation. There is no attempt to make the i-th draw at N=10 match anything specific at N=100, and no proportional-position rule.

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
- A **function registry**: the assignments of capital letters to functions, with each function's arity, accepted and output value kinds, semantic-option contracts, segmentation behavior (partition and atom behaviors are core and fixed), and classification (componentwise, vector-native, or non-local). Each semantic-option contract states its default and value domain, whether it accepts only a literal or also a delimiter-free scalar expression, and the division level at which it reads that expression.
- A **binary-operator registry**: the elementwise semantics of `+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, and `|`. The segmentation behavior of each of these operators is part of its definition here.
- A **special semantics registry**: specifies semantics of special operators not belonging to the previous groups. For now this only includes the segmentation behavior for `\` and `\\`.
- Implementations of the random primitive distributions (`R`, `U`, `Z`, `B`) — the RNG _mechanism_ is core, but which distributions are exposed and how they map output bytes to values is domain.

### Core / domain boundary

What is core:

- Grammar (lexical structure, identifiers, number literals, the negation marker, the empty-input rule).
- Array division (array / partition / segment / atom / entry levels, division units, partitioning, segmentation, atomization).
- Grouping operator semantics (`{}`, `[]`, `()`, `[()]`).
- Sort keys, bare per-segment ops, blocking and striding, rotation, piecewise, resequencing, and chain operators.
- NaN propagation, final-output validation, and the prohibition on `nan` sort keys.
- Function-call syntax (postfix application, option rows, negation marker), representative reads.
- Coord extractor syntax and input lineage.
- Helpers (values, functions, binary operators).
- Expression syntax and operator precedence.
- Compilation APIs.
- The RNG mechanism (SplitMix64, stream identity, counter indices from array positions, no cross-N coherence).

What is domain:

- Which letters are functions and what they compute, including their segmentation behavior.
- Which vector spaces exist and what their coord systems are.
- Coord-system and vector-space mappings.
- Binary-operator semantics and array-division behavior.
- Segmentation behavior for `\` and `\\`.
- Random primitive distributions.

### Binding and versioning

A bound environment is the pairing of the core language with one domain. The optional `:environment:` prefix on an Iris source identifies which environment the source expects to be compiled against. Domains can be versioned independently of the core language; the environment string is the place where a domain version is selected.

The concrete API by which a domain is described and registered to the implementation is outside the scope of this spec.

## Appendix: Color domain

### Standard color space `s<>`

Standard RGB, range `[0, 1]` per coordinate (however float values are not clamped, either during processing or on output). Base coord system: linear `rgb`. Alternate coord systems: `hsv`, `htl`. Chroma `c` is readable in any expression but assignable only in coord systems that register it.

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

The HSL view is named `htl` (rather than the common `hsl`) and uses `t` for its saturation rather than `s`, because HSV's saturation and HSL's saturation are different quantities — both letters live in the standard color space simultaneously, so `s` and `t` had to be distinct letters.

Hue `h` may be `nan` for an achromatic color, even when all base `rgb` coords are non-`nan`. Coord-system mappings must preserve the defined base color in such cases; an intermediate `nan` hue does not itself trigger the NaN-output policy.

Now for the functions. Each entry shows the symbol with its semantic and identity options and its semantics. Componentwise functions accept scalar or vector input and preserve its kind unless stated otherwise.

Every Color-domain semantic option accepts either a number literal or a delimiter-free scalar expression unless its table entry states a stronger restriction. Options of functions are atom-read. The expression is evaluated against the function's pre-call subject as defined in _Surface syntax_, and the global representative-read policy applies whenever the level requires representative collapse. Option ranges and exceptional values are checked at compile time when statically known and otherwise at runtime.

0-ary functions (ignored input → scalar):

| Symbol    | Semantics                                                                                                                                                                             |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `K`       | Closed linear ramp `[0, 1/(N−1), 2/(N−1), …, 1]` over the `N` atoms in each partition (i.e. `numpy.linspace(0, 1, N)`). Each generated value is broadcast to every entry in its atom. |
| `J`       | Right-open linear ramp `[0, 1/N, 2/N, …, (N−1)/N]` over the `N` atoms in each partition (`linspace(0, 1, N, endpoint=False)`). Each generated value is broadcast through its atom.    |
| `O`       | Both-open ramp over the `N` atoms in each partition: `[0, 1]`-spaced as if `N+2`, dropping both endpoints, with each generated value broadcast through its atom.                      |
| `R:;id:`  | Independent uniform samples on `[0, 1)`, one per atom and broadcast through it. `;id` pins the RNG stream.                                                                            |
| `U:;id:`  | Independent uniform samples on `(−1, 1)`, one per atom and broadcast through it (rejection sampling on `[0, 1)` to exclude 0, then scaled and shifted).                               |
| `Z:;id:`  | Independent standard-normal samples, one per atom and broadcast through it.                                                                                                           |
| `B:p;id:` | Independent Bernoulli samples with success probability `p` in `[0, 1]` (default `0.5`), one per atom and broadcast through it.                                                        |

1-ary functions, identity:

| Symbol | Semantics                                                                                                               |
| ------ | ----------------------------------------------------------------------------------------------------------------------- |
| `I`    | Identity: returns its input unchanged. Primarily a hook for scaling literals (e.g. `[I5]` multiplies every entry by 5). |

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

| Symbol | Semantics                                                                                                                                                                                         |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `C`    | Count: returns the atom count (includes empty atoms) independently for each partition and broadcasts it to every entry in that partition.                                                         |
| `P`    | Sum: sums the atom representatives (0 if atom is empty, so having a representative is not mandatory) independently for each partition and broadcasts the result to every entry in that partition. |

1-ary functions, vector-native:

| Symbol | Kinds           | Semantics                                                   |
| ------ | --------------- | ----------------------------------------------------------- |
| `N:p:` | vector → vector | Per-element `p`-norm-normalized vector. `p = 2` by default. |
| `M:p:` | vector → scalar | Per-element `p`-norm magnitude. `p = 2` by default.         |

The binary operators are listed below. All apply entry by entry across operand arrays. When either operand is vector, the operator requires a vector pair and broadcasts a scalar operand. The precedence ladder is in the _Operator precedence_ subsection; semantics:

| Symbol | Semantics                           | Notes                                                      |
| ------ | ----------------------------------- | ---------------------------------------------------------- |
| `**`   | Exponentiation (float power).       | Right-associative.                                         |
| `*`    | Multiplication.                     |                                                            |
| `/`    | Division (float).                   |                                                            |
| `//`   | Floor division (still float-typed). |                                                            |
| `%`    | Remainder (Python semantics).       |                                                            |
| `+`    | Addition.                           |                                                            |
| `-`    | Subtraction.                        | Strictly binary; no unary `−` exists.                      |
| `&`    | Elementwise minimum.                | Tighter than `\|`; `nan` in either operand produces `nan`. |
| `\|`   | Elementwise maximum.                | `nan` in either operand produces `nan`.                    |

### OK color space `ok<>`

OKLAB. Base coord system: `lab`. Alternate coord systems: `lab`, `lch`.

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
- Function definitions (all are kind-preserving 1-ary functions except scalar-output 0-ary `K` and vector-to-scalar 1-ary `M`):

| Function | Semantics                                                                        |
| -------- | -------------------------------------------------------------------------------- |
| `A`      | mirror: `x if x ≤ 5 else 10 − x`                                                 |
| `C`      | atom count (includes empty atoms) within each partition, mod 10 (per coord)      |
| `D`      | double: `(2x) mod 10`                                                            |
| `E`      | `(2**x) mod 10`                                                                  |
| `H`      | half: `x // 2`                                                                   |
| `K`      | integer linspace `[0, 1, …, (N−1) mod 10]`                                       |
| `I`      | identity                                                                         |
| `L`      | bit length of `x`                                                                |
| `M`      | `(a+b+c) mod 10` (vector-native)                                                 |
| `P`      | per-coord sum of atom representatives (0 if empty) within each partition, mod 10 |
| `T:y:`   | translation: `(x+y) mod 10`                                                      |
| `Y`      | negate: `(10−x) mod 10`                                                          |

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

_End of Iris Specification, v0.5 draft._
