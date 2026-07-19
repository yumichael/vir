---
title: Iris Language Specification
version: 0.6a
status: stable
---

# Iris Language Specification

## Overview

Iris is a small, declarative DSL for generating, transforming, and reordering arrays of vectors. Its primary intended domain is color (arrays of colors in named color spaces), but the language is agnostic to such interpretation at the syntactic and semantic core. Any **domain** implementation can be **bound** to the core language features to instantiate an Iris **environment**. A domain comprises **vector spaces**, each of which has one or more **coord systems**, registries of function and binary-operator bindings, and a pipeline segmentation profile. The arrays of vectors that flow as inputs and outputs are tagged with information on what vector space their coordinates are based on.

A piece of Iris **source** compiles to one of three Python function shapes — a **generator**, a **transformer**, or a **permuter**. These are produced by the three compile entry points described in the _Compilation APIs_ section. The resulting compiled Python function is what is meant when this spec says "an Iris **program**."

One goal of Iris is to encode generated arrays as human-readable filenames. An implementation may expose a Unicode display mapping for this purpose, but canonical Iris source uses only ASCII and the display mapping is outside this spec.

Throughout this spec, examples use the built-in **Color domain** (the sRGB, linear-light RGB, and OKLAB vector spaces described in the _Color domain_ appendix). When an example uses a letter like `R`, `H`, `D`, `K`, or `I`, that letter has the Color-domain meaning unless the surrounding context identifies another domain.

## Notation conventions

Code in `monospace` is usually literal Iris source, but the same monospace formatting in this document is also used for:

- English metavariable names standing in for arbitrary subexpressions: e.g. `inner`, `expr`, `length`, `idx`.
- Semantic hints like `…`.
- Python-flavored pseudocode and slice notation: e.g. `arr[idx]`, `len(arr)`, `numpy.linspace(0, 1, N)`.
- Mathematical notation: e.g. `[0, 9]`, `(0, 1)`, `mod 10`.

You can tell which is which from context: anything that could not parse as Iris source (English words, Python operators, mathematical relations) is descriptive prose dressed up in monospace for legibility.

**Bolded** words are technical terms in the Iris language definition. Bolding is used only for technical terms, not for emphasis or sectioning. Each bolded term is defined in the spec, though not necessarily on first use. Inflected, hyphenated, singular, and plural forms refer to the same term.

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

`'` is the only negation syntax in Iris. It is a **postfix** marker that applies to the primary immediately to its left:

- After a number literal: `5'` is −5, `1/2'` is −0.5.
- After a coord extractor: `a'` is the negative of coord `a`.
- After a function (with its options, if any): `F'` and `F:o:'` are `F` with its output negated.
- After a grouped expression: `{expr}'` is `expr` with its result negated.

`'` chains on every primary. An even-length chain is equivalent to identity and an odd-length chain is equivalent to one negation.

There is no unary `-` operator. `-` is strictly binary.

The negation marker is glued to the token it follows; nothing about it depends on whitespace (recall that whitespace is stripped before parsing).

`'` may not appear on the left-hand side of an assignment (e.g. `a' = expr` or `a_' = expr` are not legal). It only modifies value-producing expressions.

## Program structure

A complete piece of Iris source has the shape:

```
[ :environment: ] compound-expression
```

The `[` and `]` are not part of Iris — they mean the contained component is optional. The plain words (including the `-` symbol) are placeholders for valid Iris code. Everything else except the whitespace appears literally.

The environment prefix is optional. Without it, compilation uses the implementation's configured default environment. Because that default may change, source intended for durable reproduction should name an environment explicitly.

### Environment

The environment is any nonempty string not containing `:` after whitespace removal. An implementation resolves it to a registered core-and-domain binding, including the binding's version, and rejects an unknown environment at compile time. The registry and version-resolution API are outside this spec.

## Vector spaces and coord systems

A **vector space** has a fixed arity (typically 3) and one or more **coord systems**, each a named representation with a coord-name tuple of that arity. One coord system per space is the **base**: scalar broadcast, vector-level componentwise operations, and vector-native functions consume or produce vectors in that representation. Other coord systems are called **alternate**.

Each coord system registers an ordered tuple of single-letter coord names. Coord letters from different tuples cannot mix in one coord assignment block. To select the target system for a coord assignment, the compiler collects the registered coord systems whose tuples contain every target letter and chooses the earliest registered candidate. The block is invalid only when there is no candidate. Coord-system registration order is therefore normative environment data; the base system should normally be registered first.

A production domain should give a shared coord letter the same update meaning in every coord system that registers it: updating any shared targets while retaining the other coords should produce the same base-space vector regardless of which matching system is selected, apart from floating-point error and explicitly documented singular values. Equivalently, conversion between the systems' nonshared coords should not depend on the shared coords. Registration order still makes behavior deterministic for a domain that intentionally does not provide this guarantee.

A domain may also register **derived readable coords** that do not belong to an assignable coord tuple. Such a coord can be extracted and used as a sort key but cannot be an assignment target.

An updater coord assignment retains unassigned input coords. A constructor coord assignment instead initializes every coord to `nan`; see _Coord assignment_.

`c` (chroma) in the standard color space illustrates a special case: it is readable at vector level (e.g. as a sort key `!c`) because the runtime computes it on the fly, but it is not assignable in any coord system that does not register `c` in its coord-name tuple.

### Vector-space wrap

Vector spaces are specified by a `name<>` **wrap** and supply its body as an expression evaluated in that space:

- `s<expr>` — transfer-encoded sRGB (see the _Color domain_ appendix).
- `lin<expr>` — linear-light RGB with sRGB primaries and white point (see the _Color domain_ appendix).
- `ok<expr>` — the OKLAB color space (see the _Color domain_ appendix).
- `ten<expr>` — the Ten space for testing (see the _Test domain_ appendix) (not exposed in production usage).
- `name<expr>` — any registered vector space.

Vector-space wraps may nest: `s<… ok<…> …>` is well-formed.

A vector-space wrap is a primary. It may appear wherever a primary is accepted, including as the first or a later application component of a unit term and as the argument of a construct whose argument contract accepts a primary. It may also stand as an expression or participate in a larger expression. A slot restricted to a narrower source form, such as a literal-only slot, does not accept a wrap merely because it accepts a value derived from one.

When a wrap is the first application component of a unit term, its body receives that unit term's implicit input. When it follows another application component, its body receives the running value produced by the component to its left. In a postfix-argument position, the usual argument-evaluation rule determines the implicit input, including the rule that a nonliteral postfix argument receives the completed subject. It acts as if wrapping the inside expression in `{}`.

After whitespace is stripped, each `<` in expression source claims the maximal contiguous run of ASCII letters immediately to its left as its vector-space name. That run is one indivisible, case-sensitive token, and recognizing it takes precedence over tokenizing any of its letters as one-letter identifiers. The parser never shortens the run or retries a registered suffix. Therefore `Dok<expr>` names the vector space `Dok`; it never parses as function `D` followed by `ok<expr>`. Since whitespace is stripped first, `D ok<expr>` has the same parse. Source is invalid if there is no such run, the captured name is not registered, or the run begins at a position where a primary is not permitted.

The body between `<` and its matching `>` is a compound expression. It may be empty: under the empty-input rule, `name<>` evaluates the input available to the wrap in `name`. Because a wrap is a primary, it may carry trailing negation markers.

Every expression is evaluated in one **active vector space**. A transformer or permuter begins in its input array's vector space. A generator's root wrap establishes its initial active space. Within a vector-space wrap, vector values not further nested in another wrap are represented in that space's base coord system.

A **root wrap** is the sole top-level main expression and encloses the entire top-level compound expression, including its helper definitions. Any other wrap is **temporary**. A wrap is a semantic conversion boundary:

- On entry, a vector implicit input from a different vector space is mapped into the named space before the body is evaluated. A scalar input is not mapped.
- On exit from a temporary wrap, a vector result is mapped back into the immediately surrounding active space. A scalar result leaves the wrap unchanged.
- On exit from a root wrap, a vector result remains in the named space; that name selects the compiled program's output vector space. A scalar result is broadcast in that named space when required by the compilation API.

Consequently, an empty temporary `name<>` performs a round trip through `name`, while an empty root `name<>` converts its input to `name` and returns it there. These conversions are part of the language semantics even when the body later ignores or replaces the converted value. An implementation may omit a conversion only when it can prove that doing so cannot change values, diagnostics, lineage-visible coord reads, or any other observable result.

Cross-vector-space mappings operate between the base coord systems of their spaces. Temporary wraps convert only across their own boundary; they do not change the representation rules of an enclosing expression. More generally, whenever a vector value tagged with another space reaches a construct that consumes vectors in the active space, it is mapped into the active space before that construct runs. This applies to helper-value references, function subjects, coord assignments, binary joins, and piecewise recombination. Source requiring an unsupported mapping is rejected at compile time.

### Coord systems

Vectors can be changed coordinate-wise under any coord system in the surrounding vector-space context (see _Coord assignment_). Assignment targets select one coord system by the ordered candidate rule above. An updater's original snapshot is mapped into that system once before right-hand sides are evaluated, and its completed result is mapped back to the surrounding representation once on exit. A constructor begins directly in its selected coord system because it discards its entering value, then maps its completed result to the surrounding representation on exit. A base-system block therefore uses identity mappings at both boundaries.

### Coord system mapping determination

Mapping/inverse-mapping pairs should recover the original data as closely as their numeric representation permits, but floating-point round trips need not be exact. Mapping boundaries are therefore semantic rather than implementation-selected.

- A domain supplies one deterministic **direct mapping** for each supported ordered pair of coord systems or vector spaces. The implementation of that direct mapping may internally follow a fixed path through other representations, but the path and numeric result are properties of the bound environment. Source requiring an unsupported mapping is rejected at compile time.
- Entering and leaving a vector-space wrap applies the mappings specified under _Vector-space wrap_. Entering and leaving a coord assignment applies the mappings specified under _Coord systems_. These rules do not depend on whether an optimizer considers the converted value "needed."
- A coord extractor for an alternate coord system maps its vector subject to that system to read the coord. If a scalar subject follows its lineage to a vector layer in a different vector space, that vector is first mapped into the active vector space and then into the coord's system. Because the extractor returns a scalar, it does not map that scalar back. The vector subject itself remains unchanged in its input lineage.

### Numerical dtypes

Two distinct numeric kinds coexist in Iris and are not implicitly coerced into each other:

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

Partition and atom behavior are fixed by core Iris. Segmentation behavior is fixed for core structural operations and declared by the active domain for registered functions, registered binary operators, and the two pipeline operators. The complete effects are:

| Construct                                                                      | Effect on division                                                                                                                     |
| ------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- |
| Initial division of a newly introduced array                                   | one segment spanning the partition; one atom per entry                                                                                 |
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
| Scaling literal                                                                | division preserved                                                                                                                     |
| Registered pipeline `\` or `\\`                                                | domain declares `preserve_running` or `reset`                                                                                          |
| Registered binary operator                                                     | domain declares `preserve_input` or `reset`                                                                                            |
| Registered built-in function application                                       | domain declares `preserve_subject` or `reset`                                                                                          |
| Helper-function application                                                    | division effect of the expanded helper body                                                                                            |
| Custom helper binary operator                                                  | division effect of the expanded helper body                                                                                            |
| Coord extractor (postfix coord letter)                                         | division preserved                                                                                                                     |
| Coord assignment (combining the different coord assigned values into a vector) | resets segmentation                                                                                                                    |

For a registered function, `preserve_subject` retains the subject's segmentation and `reset` creates one segment spanning each partition. For a registered pipeline operator, `preserve_running` passes the left side's output segmentation to the right side and `reset` first replaces it with one segment per partition.

Both operands of a registered binary operator branch from the same incoming division. Before their values are combined, their dense per-entry results are positionally recontextualized onto that common incoming division, discarding division changes local to either branch. `preserve_input` retains that common incoming segmentation; `reset` replaces it with one segment per partition. It does not attempt to preserve two possibly different operand-result segmentations.

Division is a property of the current state, not of the next operation. The active environment's declared segmentation effects are known at compile time and participate in division and resolution inference.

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

### Argument-result recontextualization

Unless an argument contract explicitly says otherwise, an argument expression is evaluated against the context named by its contract and then its dense per-entry result is positionally recontextualized onto the consuming subject's division within each corresponding partition. Its entry order and values are retained; its temporary segmentation and atomization are discarded. Its resolution is rebased onto the consuming division before the declared representative read occurs.

Consequently, an atom-read argument always reads one value per subject atom, a segment-read argument reads against the subject's segments, and a partition-read argument reads against the subject's partitions even when the argument expression used grouping, resequencing, or another operation that changed its own temporary division. The representative-read policy applies after recontextualization. This rule covers sort keys, function options, nonliteral postfix arguments, piecewise markers, and dynamic resequence indices and endpoints.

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

Division-unit counts at nested evaluation levels may not be known until runtime, but the value kind and resolution of each expression after all helper-function expansions are known at compile time. A scalar broadcasts to a vector only when a consuming construct requires one, filling every coord of the active vector space's base coord system. The broadcast is an ordinary vector value. There is no implicit vector-to-scalar conversion. An input-ignoring construct does not trigger broadcasting of its subject. Values also broadcast across contained division units (for example, a partition-resolved scalar can be used where a segment-resolved or atom-resolved scalar is needed within that partition).

### Resolution inference

From coarsest to finest, the resolution order is array, partition, segment, atom, entry. The **finest of** several resolutions is the finest member of that ordered set. Unless a rule establishes equality between independently computed values, combining those values takes the finest of their resolutions.

A representative read changes the read value's effective resolution to the coarser of its source resolution and the read level. Thus an array-resolved value remains array-resolved when partition-read, while an atom-resolved value becomes partition-resolved when partition-read. The representative-read policy decides whether the latter collapse is permitted; it does not change the inferred effective resolution.

When a construct changes division, its incoming resolution is **rebased** onto the output division. Rebasing chooses the coarsest output level for which every unit at that level is guaranteed to draw all of its values from at most one uniform unit guaranteed by the incoming resolution. For example, if segmentation is reset while atoms are preserved, a segment-resolved value becomes atom-resolved when a new segment may combine atoms from different old segments. Array- and partition-resolution survive any operation that does not combine partitions. This containment rule applies to reordered and duplicated atoms as well as to atoms that remain in place.

The normative inference rules are:

| Construct                                                       | Result resolution before any required rebasing                                                    |
| --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| Transformer or permuter input                                   | entry-resolved                                                                                    |
| Generator virtual all-`nan` input; value literal                | array-resolved                                                                                    |
| Coord extractor; negation; vector-space or coord-system mapping | subject resolution                                                                                |
| Scaling; binary operator; local 1-ary function                  | finest of every subject, operand, and effective option value that determines the result           |
| Registry-defined 0-ary function                                 | resolution declared by the registry; ramps and random generators are atom-resolved                |
| Non-local 1-ary function                                        | partition-resolved                                                                                |
| Reordering or selection operation                               | subject resolution, then rebased onto the output division                                         |
| Piecewise body                                                  | finest of partition-resolution and all slot resolutions in the temporary child-partition division |
| Constructor coord assignment                                    | finest of its completed coord resolutions; every unassigned `nan` coord is array-resolved         |
| Updater coord assignment                                        | finest of its completed coord resolutions and the original resolutions of retained coords         |
| Helper function                                                 | resolution of its expanded body at that call site                                                 |
| Chain expression                                                | resolution of its final component                                                                 |

A scalar-to-vector broadcast preserves the scalar's resolution. Scaling and coord extraction preserve division. A registered function, binary operator, or pipeline boundary applies its environment-declared segmentation effect and then rebases the result when that effect changes segmentation. For example, if a binary operator is declared `reset`, a segment-resolved pre-reset result becomes atom-resolved when the new segment combines atoms from different former segments. A coord assignment applies its segmentation reset after combining coords, so its table result is then rebased onto that output division. Ordinary grouping first uses the body's resolution and then rebases it across the grouping's exit division. A piecewise grouping performs the piecewise rule before its exit conversion of child partitions into segments.

On entry to `[(…)]`, representative collapse makes each new body atom uniform. On exit, each output body atom becomes a segment and its value is broadcast through the restored atoms and entries. The result is therefore at least segment-resolved, and it retains a coarser resolution when the body establishes one. Helper-value references use the separate recontextualization rule in _Helper values_ before applying these inference rules.

### Representative reads

Some operations require one specific value from an array, partition, segment, or atom. These operations use the division unit's **representative value**, defined as the value of its first entry in current array order. The representative of an entry is the entry's value itself.

An argument slot's **representative-read level**, usually shortened to **read level**, is the division level at which it consumes representative values. For example, a partition-read argument consumes one representative per current partition, while an atom-read sort key consumes one key representative per current atom. Reading a value whose resolution is coarser than the read level reuses or broadcasts that value; reading one at the same resolution consumes its naturally corresponding value. Reading a finer-resolved value performs a **representative collapse**: potentially distinct values are discarded in favor of the read unit's representative.

A representative read always selects the first entry, but one global compiler-configured **representative-read policy** controls what validation surrounds every representative read at every division level and in every argument position. It has one of four values, with the default being `strict`:

- `allow` — select the representative without compile-time diagnostics or runtime validation.
- `warn` — if the value's resolution does not guarantee uniformity at the read level, emit a compile-time warning explaining that runtime nonuniformity will warn, then test the read units at runtime. Warn on a nonuniform unit and continue using its representative.
- `error` — if the value's resolution does not guarantee uniformity at the read level, emit a compile-time warning explaining that runtime nonuniformity will be an error, then test the read units at runtime and fail on a nonuniform unit.
- `strict` — require the value's resolution to guarantee uniformity at the read level. If it does not, compilation fails. No runtime validation is needed.

The compile-time decision is conservative. For example, if an operation needs one scalar per segment and its argument is atom-resolved, segment-uniformity is not guaranteed. The `warn` and `error` policies still compile such a program and test its actual segment-uniformity at runtime; `strict` rejects it. A particular runtime value may nevertheless be segment-uniform and pass the runtime check.

Argument evaluation may be lazy: an implementation may compute only the representatives that can affect the result. Under `warn` or `error`, however, every value needed to test uniformity within a nonempty read unit must be computed when read-level uniformity is not guaranteed by the resolution. Laziness must not change representative values, diagnostics, RNG identities, or any other observable result.

### Empty division units

Piecewise boundaries and nested grouping can produce empty division units. Empty units remain present in the division and partition-scope structures, but they contain no value to read. A representative read over an empty unit is skipped when its result could affect only that empty unit. No runtime argument validation, uniformity diagnostic, or RNG draw is performed for the skipped read; compile-time-invalid source remains invalid regardless of runtime emptiness.

In particular, a dynamic block size or function option need not be read for an empty partition, and representative collapse of an empty atom in `[(…)]` leaves that atom empty. A random generator makes no draw for an empty atom. `P` gives an empty atom the explicitly defined additive contribution `0`, while `C` counts the atom itself.

Constructs that explicitly select or order atoms retain their own stricter rules. A point resequence index is invalid in an empty partition, and a sort key may not contain an empty atom even when the corresponding subject atom is also empty. These failures are structural requirements of those constructs, not representative-read-policy failures.

## Functions

A **function** is a built-in capital letter (from the function registry of the active domain) or a user-defined helper function (a `.`-prefixed capital). Coord extractors (lowercase coord letters) are not considered functions — they are described separately in _Coord extractors_.

### Surface syntax

A function appears postfix. Its general form is

```
function:semantic-options;call-site-identity:'…
```

where:

- `function` is the function name (a single capital, possibly with `.` prefix for user helpers).
- `semantic-options` is a `,`-separated row of scalar option values declared by the built-in function registry or a helper-function definition. An option value may be a literal or, when its declaration permits, an expression containing none of the characters `:`, `,`, or `;`. Blank slots use declared defaults or are disallowed by the function definition.
- `call-site-identity` is an optional nonnegative integer literal overriding the identity used to fix RNG generation (see _RNG_). It is blank for calls that do not override their identity.
- `'…` is an optional chain of one or more negation markers, applied after the function has been evaluated.

The rows are separated by `;`. The semantic row comes first and the call-site identity row comes second. A trailing blank identity row may be omitted. Future option-row families, if any, are appended after the fixed identity row.

The call-site identity uses its literal source value directly. Function options are positional and do not have keyword-style call syntax.

For a built-in function, the function registry declares each semantic option's value domain, whether it accepts only a literal or also a delimiter-free scalar expression, and the division level of the subject at which the option is read. A nonliteral option expression is evaluated against the function's pre-call subject, even for a 0-ary function that subsequently replaces that subject. All value resolutions are admissible; reading a value finer than the option's read level is governed by the global representative-read policy.

A helper function may declare positional semantic-option parameters as described under _Helper syntax_. Explicit option expressions are evaluated against the helper's pre-call subject and positionally recontextualized onto its division. Each scalar result is bound as a locked helper value in the expanded body; helper options do not perform an implicit representative collapse at the call boundary. Blank slots use declared defaults. Helper functions accept the identity row even when they declare no semantic options; the identity salts random-using constructs reached through the helper body.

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

Every expression has an input flowing through it. A built-in 0-ary function ignores both the current values and their kind and returns its declared kind while retaining the subject's length, partition scope, and atom structure; its declared segmentation effect then preserves or resets segmentation. Its input predecessor remains its pre-call subject. This rule is the same whether the call starts an expression or follows an explicitly written value. For example, `value Z` applies the 0-ary random source `Z`; its result replaces `value` while retaining the core structural context.

A helper function defined without a named subject parameter is an **implicit-subject helper function**. Its body is evaluated against the call site's ambient input and may depend on that input. Its accepted and output kinds are determined after expansion at each call site. It may still declare semantic-option parameters.

Linear-ramp 0-ary functions generate one ramp independently within each partition, using the partition's atom count as the ramp length. They generate one value per atom and broadcast that value to every entry carried by the atom. Their results are atom-resolved.

Random-generator 0-ary functions sample once per nonempty atom and broadcast that sample to every entry carried by the atom. Empty atoms make no draw. Their results are atom-resolved.

Local 1-ary functions apply entry by entry. Componentwise functions are normally kind-preserving; vector-native functions explicitly declare their input and output kinds. Their result resolution is the finest resolution among the input values that determine the result. Inside `[(…)]`, every entry carried by one atom has the same atom-resolved input value, so applying a local 1-ary function entry by entry is equivalent to applying it once per atom and broadcasting the result. Local function application therefore cannot reintroduce entry-level distinctions inside an atomizing grouping.

Non-local 1-ary functions operate independently within each partition. They treat each atom as one aggregation input and broadcast the result to every entry in the partition. Whether an aggregation reads atom representatives depends on the function; for example, a sum does, while a count does not. Their results are partition-resolved.

### Function classification

Each 1-ary function registry entry declares two independent classifications in addition to its accepted and output kinds. A 0-ary entry instead declares its output kind, result resolution, and generation behavior because it has no value input to classify.

Its **locality** is one of:

- **Local** — applies entry by entry.
- **Non-local** — aggregates the atoms of each partition and broadcasts one result through that partition.

Its **coordinate behavior** is one of:

- **Componentwise** — applies the scalar operation independently to each coord and is normally kind-preserving. At vector level it uses the active vector space's base coord system.
- **Vector-native** — consumes or produces the vector as a whole and therefore declares its input and output kinds explicitly (for example, `N` is vector-to-vector and `M` is vector-to-scalar).

The axes are orthogonal. For example, a per-coord partition sum is non-local and componentwise, while a local norm magnitude is local and vector-native. Most user-facing functions are local and componentwise; every exception is explicit in the registry.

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

A value literal may itself be followed by application components: `5 K` parses as "value literal 5, then `K` applied." Because `K` is a 0-ary linspace ramp and ignores the current values, the result is `K`'s linspace ramp.

## Coord extractors

A **coord extractor** is a lowercase coord letter used postfix on a value. It extracts the named coord from each vector in the **subject** value's vector array, producing a scalar array with the same division.

- `v a` — extract coord `a` from each vector in `v`.
- `v a'` — extract coord `a`, then negate.

A coord extractor is not a function (it is not registered in the function registry). It is kept syntactically distinct so that the spec's notion of "function" stays tightly scoped to registered callables.

Any coord from any coord system in the currently active vector space, and any derived readable coord registered by the domain, can be extracted from a vector. The runtime applies whatever coord-system mapping or derived-coord computation is needed.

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

The key expression's temporary division is discarded under _Argument-result recontextualization_. After its dense values adopt the subject's division, the sort reads one representative key from each subject atom. A recontextualized key atom cannot be empty, even if the corresponding subject atom is also empty.

Vector values cannot be used as keys; vectors have no canonical coord ordering, so lexicographic vector sorts are not a concept in Iris.

Every representative key used by the sort must be non-`nan`; positive and negative infinity are allowed and sort according to IEEE ordering. If any key is `nan`, sorting fails before any atoms are reordered or tie segments are formed. This error is unconditional and is not affected by the NaN-output policy. If the compiler can prove that a sort key will be `nan`, compilation fails; otherwise the emitted program checks the keys at runtime.

Sorting has fixed division behavior: it stably sorts atoms independently within each segment of the subject. Ties preserve pre-existing atom order. After sorting by `k`, each pre-existing segment is further subdivided into `k`-tie segments.

`!` binds tightly: `x ! a .B` parses as `(x ! a) .B`. To sort by `a .B`, write `x !{a.B}`. For readability's sake it is recommended to use `x ! a \ .B` over the equivalent `x ! a .B`.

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

A **piecewise body**, which may be used as the body of `[…]`, `(…)`, or `[(…)]`, has the form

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
- `[K1;1/3;K2;2/3;K3]` is three thirds: a ramp scaled by 1, a ramp scaled by 2, and a ramp scaled by 3.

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
- `+` — random index drawn without replacement from the complementary pool. Before random selection, every nonrandom term is resolved, including dynamic point indices and dynamic slice endpoints. The pool is `[0, input_atom_count)` minus the union of every index selected by integer, fractional, dynamic-point, or slice terms elsewhere in the body. The random `*` terms do not constrain it. The `+` positions are then filled from left to right by uniform draws without replacement; evaluation fails if the pool is exhausted. Equivalently, `k` plus terms produce a uniformly random ordered `k`-tuple of distinct complementary indices.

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

See _Operator precedence_ for the full precedence ladder relative to binary operators. Their segmentation effects are supplied by the active domain's pipeline segmentation profile; precedence and sequential value flow remain core semantics.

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

Before a value enters the body, one representative is read from each nonempty newly created atom and broadcast to every entry in that atom; an empty atom remains empty under the rule in _Empty division units_. This applies to the grouping's subject, helper-value references, postfix arguments, and values produced by nested children. The resulting values are guaranteed uniform within every atom. Their recorded resolution is the coarsest guarantee that remains valid in the body's division, so a value is classified as atom-resolved only when no coarser uniformity is guaranteed. The representative-read policy governs every such collapse. A helper-value reference first adopts the current partition scope and ambient division, then undergoes this atom-level representative read.

Inside the body, fixed atom-based operations such as blocking, striding, sorting, rotation, and resequencing operate on the newly created atoms. `K`, `J`, and random generators produce one value per new atom and broadcast it to every entry carried by that atom. Because the entries inside an atom stay attached to that atom, reordering atoms reorders their carried entry spans as units.

The body may contain a piecewise body consisting of compound-expression or coord-assignment slots, or it may contain a resequence. Piecewise markers count the atoms created on entry. All operations remain available in nested children. Atomizing groupings may nest arbitrarily with one another and with `{…}`, `[…]`, and `(…)`; each `[(…)]` turns the segments present at its own entry point into the atoms of its body.

Local 1-ary functions continue to apply entry by entry. Since every value inside the grouping is uniform within each atom, this is equivalent to applying the function once per atom and broadcasting its result.

On exit, each output atom becomes one segment by restoring the atom structure it carries from this grouping's input. The output atom's value is broadcast through those restored atoms and their entries. Nested atomizing groupings therefore unwind one layer at a time; an inner `[(…)]` does not necessarily restore one-entry atoms.

Even an empty `[(…)]` performs the representative collapse and exit broadcast. In the restored output division, every body atom has become a segment whose entries share one value, so the result is at least segment-resolved. It retains any coarser guarantee established by the body.

`[(…)]` may consume a value immediately to its left or the implicit input, like the other grouping operators.

### What can go inside each grouping

A single grouping body or piecewise slot cannot mix a coord-assignment list with an ordinary expression. To do both, chain groupings: `x{a_=a+1}{F G}`. A grouping may still start with helper definitions before either kind of body, within each slot if piecewise is allowed.

A grouping operator cannot straddle a piecewise body's semicolon operators.

## Empty input

Every expression is evaluated against an input. In any position where an expression is expected and the slot is parsed as empty (between delimiters, before or after an operator, etc.), the empty slot denotes the input value to the enclosing expression. This is the **empty input** rule.

Constructor coord-assignment bodies and their right-hand sides are the exception: their entering value has been discarded and is unavailable through empty input. Input-independent forms, including literals, built-in 0-ary functions, helper-value references, explicit vector references, and previously assigned coordinates, remain usable.

Constructor validity is determined by static input-dependency analysis after helper expansion, not by textual evaluation order. A value-producing path is valid only if it begins from an input-independent form or a previously completed coord. A postfix component inherits the dependency of its subject unless it ignores and replaces that subject. The two operands of a binary operator are checked independently because they branch from the same unavailable input; an input-independent left operand does not establish an input for an empty right operand. Helper-function bodies, explicit option expressions, and defaults are checked under the same rules as directly written source at that call site.

Examples:

- `something{.x=,.xH}` — inside the `{}`, the helper `.x` is defined as the empty input, i.e. the value flowing into the block. Subsequent uses of `.x` reference that frozen snapshot.
- `{+4}` — inside the `{}`, the expression starts with `+`. The left operand of `+` is empty (= input); the right operand is `4`. So `{+4}` adds 4 to the input.
- Empty slot inside a piecewise body — returns the input flowing through that slot's scope.

At the outermost level, the compilation mode supplies the input. A transformer or permuter uses the caller's vector array. A generator uses a virtual vector array whose every base coord is `nan` and whose length is the caller's requested output length.

Only the input to the _enclosing_ expression is accessible by empty input. There is no way to reach further outward to an ancestor's input via syntax alone. To use an outer input deeper inside, capture it explicitly with a helper value at the outer scope before entering the inner block.

## Coord assignment

A **coord assignment** block is either a constructor, containing only bare targets, or an updater, containing only `_`-suffixed targets. The two forms cannot mix, even across different coords. Each right-hand side is a coord-level expression evaluating to a 1-D coord array. The target letters must all occur in at least one registered coord-name tuple in the active vector space; the earliest matching tuple selects the target system. Assignments and preceding helper definitions evaluate left-to-right, and helpers may not be redefined.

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

An updater coord assignment acts as a vector-to-vector 1-ary function. It requires vector input, so a scalar subject is first broadcast in the active vector space. It preserves an original input-vector snapshot and the incoming division while its right-hand sides are evaluated; combining the completed coords into the result resets segmentation as specified in _Division effect of operations_. Bare coords always refer to the original snapshot, including coords obtained by mapping it to another coord system. Completed suffixed versions are added incrementally to an assignment frame and may be read by later right-hand sides. All suffixed target letters must occur in the selected coord system.

For each coord, targets must begin at `a_`, continue without gaps (`a__`, …), and occur in textual order. Each exact target may appear only once; self-reference and forward reference are invalid. The longest completed version supplies an assigned output coord, while every unassigned coord retains its original input value.

For example, in `{r_=r2,g_=r_+g}`, bare `r` and `g` come from the original input and `r_` from the assignment frame. In `{r_=K,g_=.v r F r_}`, lookup of `r_` reaches the ordinary vector layer introduced by `.v` and fails there rather than falling back to the updater frame.

The updater operates in the coord system selected by its target letters and registration order. Its original input is mapped into that system once on entry, and the result is mapped back to the surrounding representation once on exit; either mapping is the identity when both representations are already the same.

Coord assignments may appear inside any of the four grouping operators. Their value semantics are identical across the groupings; only the grouping's array-division behavior differs.

With a generator's all-`nan` input, omitted coords remain `nan` unless coord-system mapping and the assigned coords make the final base coords non-`nan`.

## Helpers

**Helpers** are like what other programming languages call variables. The important distinction is between helper values and helper functions:

- A **helper value** has its value evaluated at the definition site and subsequent references reference that locked value.
- A **helper function** (an implicit-subject function, strictly 1-ary function, or binary operator) has its value evaluated each time at each call site using the call site's ambient context.

### Helper syntax

Helpers can be defined in any grouping `{…}`, `[…]`, `(…)`, or `[(…)]` body (within a piecewise slot if that is allowed), at the front of the compound expression (before the main expression content). They act like `let` bindings — they are scoped to the grouping or more specifically piecewise slot where they are defined, and cannot be redefined. Anything that uses them has to appear after their definition in the same grouping slot.

They come in these forms:

- `.v = expr` — value definition.
- `.F = expr` — an implicit-subject helper function with no semantic options. Its body is evaluated against the call site's ambient input and may depend on that input.
- `.F:.x,.y=default: = expr` — an implicit-subject helper function with semantic-option parameters. `.x` is required; `.y` uses `default` when its call slot is blank.
- `.x .F = expr` — strictly 1-ary function. The bound argument is `.x`; the function name is `.F` (any letter). The argument-name-then-function-name order matches the postfix call convention.
- `.x .F:.o=default: = expr` — strictly 1-ary function with a semantic-option parameter `.o`.
- `.l .op .r = expr` — custom binary operator. `.op` is a `.`-prefixed token matching some existing built-in operator symbol (`.+`, `.-`, `.*`, …); the new operator inherits that symbol's precedence and associativity. `.l` and `.r` are the left and right helper arguments and can use any two distinct letters.

In all the above, `expr` must be an expression.

Whitespace is removed before parsing, so the option-bearing definition examples canonically contain `:=` at the boundary between the closing option-row `:` and the definition `=`. For example:

```
.F:.x:=.x2                    required option .x
.F:.x=.5:=.xD                .x defaults to .5
.v.F:.x=.5:=.vT:.x:          subject .v and option .x
```

An option declaration row is a comma-separated list of distinct dot-lowercase names. A name alone declares a required slot; `name=default` declares a defaulted slot. A default is a delimiter-free scalar expression with the same lexical name resolution as the helper body and the call site's dynamic ambient context. Defaults may reference surrounding lexical helpers but not the function's subject parameter, another option parameter, or the function itself. Option names must be distinct from the subject parameter. Explicit call-site option expressions instead use the caller's lexical environment.

At a call, option expressions and defaults are evaluated against the same completed pre-call subject before the helper body begins. Their scalar dense results are recontextualized onto the call-site division and bound as helper values with the declared names. The expanded body then uses them exactly like other helper values. Calls use the ordinary function syntax: `value.F:.25:` supplies an option, plain `value.F` uses every declared default, and `value.F:.25;7:` also supplies an identity.

Definitions may reference earlier definitions in the same grouping. Self-reference is a compile error. Shadowing definitions from a parent lexical scope is allowed, but discouraged. The top-level source body counts as a grouping slot for helpers to be defined in.

### Helper values

Helper values appear as lowercase letters prefixed by `.`. A helper-value definition freezes its dense raw per-entry values over every partition in its definition partition scope. The name is lexically scoped to the enclosing grouping slot.

At each reference, every partition in the current partition scope corresponds to exactly one partition in the definition partition scope from which it was formed. Grouping and piecewise evaluation preserve this correspondence, including for empty partitions. A nonempty current partition's index span is contained within its corresponding definition partition's span. The reference positionally selects the frozen entries corresponding to each current partition's span, then adopts the division of the ambient input. The helper expression is not reevaluated, and any random values sampled by its definition remain frozen. Helper values are fixed to positions in their definition partitions, not attached to entries that later move through those positions; reordering the running value does not apply the same reordering to a previously defined helper value. Its resolution is the coarsest uniformity guarantee established for the adopted division.

Inside `[(…)]`, this recontextualization occurs before the grouping's atom-level representative collapse. A helper value can therefore be referenced inside a piecewise slot or a differently divided child without creating a length or division mismatch.

Examples:

- In the coord-assignment block `{.x=R, h=.x, s=R, v=1}`, `.x` is defined as a helper value sampled randomly, then referenced for `h`.
- Compound expression: `{.x=R, .x 2}` defines `.x`, then returns `.x` scaled by 2.
- `{.x=K,.x~\.x}` returns the original unshuffled ramp from the second `.x` reference; the shuffle applies only to the running value.

Compound expressions can occupy piecewise slots; for example, `[.x=R,.xD;1/2;K]` defines and uses `.x` in the first slot. Coord-assignment bodies can also occupy slots: `[.x=R,h=.xH;1/2;r=K]` assigns coords separately in two sections.

### Helper functions

Helper-function (implicit-subject, strictly 1-ary, or binary operator) definitions combine two kinds of scope.

Names are lexically scoped. Every identifier mentioned in a helper-function body resolves against the surrounding lexical environment at definition time, not against the lexical environment at the call site. A helper value `.x` declared in a coord-assignment block at the call site is invisible to the helper function (unless directly passed in as a helper argument). This is conventional lexical scope and matches how identifiers behave in any function-defining language.

The **ambient context** is dynamically scoped. Iris source carries a body of implicit context that is not named by any identifier — it is read from the surrounding evaluation state. This includes:

- The current partition scope and array division (an implicit-subject helper function whose body uses `K` without any nesting produces ramps over the atoms of each call-site partition).
  - That includes the current segmentation (a helper-function body that uses bare `@` on a helper argument reverses according to the call-site segmentation of the value for that helper parameter).
- The empty-input reference: an empty slot inside a helper-function body resolves against the call site's input at the position the body is inlined.
- The active vector space and coord system (a helper-function body that reads coord letter `a` reads it from the call site's active vector space).
- The RNG salt path used to derive stream identities (see _RNG_).

When a helper function is invoked, its body sees the ambient context of the call site, not the definition site. Equivalently, you can think of every helper function as having a hidden additional parameter — the ambient context — that is automatically supplied by the caller. The helper-function body reads from that hidden parameter, and any reference to context-dependent constructs resolves against it. The resulting analysis is identical regardless of whether the implementation actually inlines the body or emits a function call in the generated code; that choice affects only emitted-code size and JIT compilation time, not language semantics.

Helper-function subject and option parameters are bound in the call site's ambient partition scope and division. Their value kind and resolution are analyzed after expansion, so one helper function may be valid for calls with different value kinds or resolutions.

## Expression syntax

Iris source is built up from **primaries**, **unit terms**, **terms**, **unit expressions**, and **expressions** using two chain operators. There is one expression flavor. Every expression receives an implicit input and produces an array value.

- A **primary** is one restricted, self-delimiting value form, notable for being usable as a postfix argument. It is one of: a number literal; a helper value; a coord extractor; one complete built-in or helper-function token group, including any options; a vector-space wrap; or one of the four grouping-operator forms `{…}`, `[…]`, `(…)`, and `[(…)]`. Any primary may carry one or more trailing negation markers.
- A **unit term** is a juxtaposed sequence of application components. It starts with the implicit input. Each subsequent component consumes the running value and produces the next. Functions, coord extractors, scaling literals, the negation marker, vector-space wraps, grouping operators, and postfix operations with their argument primaries can participate according to their syntax. Function application and postfix operations have equal precedence and associate left to right within the unit term.
- A **term** is one or more `\`-joined unit terms. The output of each unit term becomes the input of the next. A number literal beginning a later unit term in the same term has an application predecessor and therefore scales that input; see _Number literals as values and scaling_.
- A **unit expression** is one or more terms joined by binary operators. Each operand expression receives the input available at its position.
- An **expression** is one or more `\\`-joined unit expressions. The output of each unit expression becomes the input of the next.
- A **compound expression** is an expression optionally preceded by helper definitions. A compound expression may occupy a slot of a piecewise body.

A **binary operator** is an infix operator whose two operand expressions are evaluated against the same incoming input. The reserved built-in binary-operator symbols are `+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, and `|`; a domain may bind any subset of them. Using a symbol that is bound by neither the active environment nor an in-scope custom helper definition is a compile-time error. Custom helper binary operators belong to the same operator class. Postfix operations and the chain operators `\` and `\\` are not binary operators.

The operands of a binary operator branch from the same incoming input. The completed left operand is not supplied as the right operand's implicit input. Before combination, both dense operand values are positionally recontextualized onto the common incoming division. Vector operands are mapped into the expression's active vector space, and a scalar operand is broadcast there when the other operand is vector. The result is therefore tagged with the active vector space. In contrast, a nonliteral postfix argument is evaluated after its subject and receives that completed subject as its implicit input.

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

The virtual input has exactly the caller's requested length. Since every expression preserves the entry count of every partition in its partition scope, the result has that same length. The compiler computes `length_base` as the LCM of statically known divisibility constraints, such as those imposed by literal blocking and striding. The caller's `length` must be a multiple of `length_base`; the function checks this on entry. This condition is necessary, not sufficient: constraints on nested or piecewise-created partitions need not reduce to divisibility of the outer length. A statically impossible nested constraint rejects compilation; constraints that depend on runtime partition sizes or values are checked in their current partitions at runtime.

Compiled-function metadata: `f.length_base : int`.

A generator source must consist of one root vector-space wrap enclosing the entire top-level compound expression, including helper definitions. The root name establishes the generator's active and output vector space. If the completed result is vector-valued, it is represented in that output space before return; if it is scalar-valued, it is broadcast there.

### `compile_transformer` — 1-ary

Signature of returned function: `(input_array: vector_array, rng_key: int) → vector_array`.

Compilation supplies the caller's vector array as the top-level expression's input. An empty-input reference at the top resolves directly to that array.

Every expression preserves the entry count of every partition in its partition scope, so the output length equals the caller's input length. Divisibility constraints are imposed by operations that divide the input (for example, `#/3` requires the relevant partition's atom count to be divisible by 3). Statically known outer-length constraints contribute to `input_length_base`; the metadata is a necessary divisibility condition rather than a complete characterization of valid inputs. Constraints on runtime-created partitions are checked where they apply.

Compiled-function metadata: `f.input_length_base : int` (LCM of statically known input-side divisibility constraints; `1` if there are none).

A transformer source need not have a root vector-space wrap. Without one, the input vector array's vector space is the active and output space. With one, the wrap must enclose the entire top-level compound expression and its name selects the output space. Before return, a vector result is mapped into the selected output space and a scalar result is broadcast there.

### `compile_permuter` — permutation-only

Signature of returned function: `(input_array: vector_array, rng_key: int) → int_array`.

For the supplied `input_array` and `rng_key`, returns an integer index array `idx` of length `N` such that

```
equivalent_transformer(input_array, rng_key) == input_array[idx]
```

The input array itself is required, rather than only its length, because sort-key reorder operations may read its coord values to determine the permutation. The returned `idx` may also be applied to another positionally aligned array to reuse that already determined permutation; rerunning the equivalent transformer on the other array may choose a different permutation.

The semantic pass enforces **unchanged-entry provenance**: every candidate output entry must be an unchanged reference to some input entry. Operations and constructs that change vector values or produce new values rather than input-entry references (for example, coord assignment or a 1-ary function used as a transform) are rejected except in argument positions whose results affect only the candidate index calculation.

Value-producing constructs are still allowed in such argument positions, including sort keys and dynamic reorder arguments, because their results determine the candidate index calculation rather than replacing or modifying the referenced input entries.

Every resequence that contributes to the candidate output must be a permutation of its input entries independently within each partition of its partition scope. Since resequencing selects whole atoms, selecting every input atom exactly once within each partition is sufficient. `+` (random-without-replacement) terms count toward the selection; `+,+,…,+` with one term per input atom is a permutation. A `*` term prevents static proof because it draws with replacement, but does not by itself prevent compilation when runtime validation is available. Fractional, dynamic, and slice terms are accepted when they can be evaluated as candidate permutations: for example, `(.4:.6,:.4,.6:)` is a valid per-segment permutation. Inside `[(…)]`, a valid permutation moves multi-entry atoms as indivisible units.

A compile-time proof permits omission of runtime validation for a resequence or for the final result. Otherwise the emitted permuter validates each partition's relevant candidate index array: its length must equal that input partition's entry count, every index must lie in that partition, and every input entry must occur exactly once. A failed validation raises a runtime error. Thus every successful `compile_permuter` call returns a genuine permutation.

The vector-space wrap is optional for permutation-only sources whose operations never read a coord value (e.g. just `~`, `@`, `^3`).

### `determine_function`

Takes Iris source and returns the set of valid classifications drawn from `{Generator, Transformer, Permuter}`. It accepts the compile-time settings relevant to those classifications, with the same defaults as the compile entry points.

Generator and Transformer are tested independently and may both be present. Generator validity uses an all-`nan` virtual input and requires a root vector-space wrap enclosing the complete compound expression, while Transformer validity uses a caller-supplied input. Permuter applies unchanged-entry provenance and permutation validation to transformer semantics; therefore Permuter implies Transformer, although `compile_permuter` still requires Permuter specifically.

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

The primitive RNG is **SplitMix64**, used as a counter-based generator deterministic in `(rng_key, array_length, *stream_ids, index)`. Here `array_length` is the length of the complete array supplied to or requested from the compiled function. Each random-using construct in the source has a stable stream identity:

- the call to the random-using construct consists of a callstack of helper-function call sites leading up to the final call;
- each call site either gets an implementation-defined stable syntactic hash for its id, or gets an explicitly provided id as part of the option list: `R:;id:`;
- together these ids form the `stream_ids` tuple (fixed length after compilation).

Counter-based generation permits parallel evaluation without making results depend on execution order.

Exact random outputs are guaranteed only for the same Iris implementation and bound environment, including their versions, with the same source, compile settings, inputs, `rng_key`, and array length. The packing and hashing of stream identities, conversion of generator words to distributions, shuffle/sampling algorithms, and other low-level choices are implementation details within that guarantee. A different implementation or environment version may produce different random values while still conforming to this spec. An explicit call-site identity replaces the implementation's automatic identity for that site, but does not create a cross-implementation bitstream contract.

### Random counter indices use array positions

For each random-using construct, the index supplied to the SplitMix64 generator is based on the current dense position in the complete array at the point of the draw, not a position local to a partition and not the entry's original provenance. This prevents draws in different partitions of one array from reusing the same indices and producing synchronized patterns.

A random generator makes one draw per nonempty atom using the array index of that atom's representative entry, then broadcasts the result to every entry in the atom. An empty atom makes no draw, as specified under _Empty division units_.

For example, in `[R;1/2;R]` over an even-length array with one partition and one-entry atoms, the two calls have distinct call-site identities. The first uses array indices `0..N/2−1`, and the second uses `N/2..N−1`. The same indices apply in every compilation mode because the piecewise slots preserve and recombine the input partition.

### No cross-N coherence

There is no cross-N coherence. Two calls of the same compiled function with different array lengths produce independent random patterns because `array_length` participates in every RNG invocation. There is no attempt to make the i-th draw at N=10 match anything specific at N=100, and no proportional-position rule.

Changing `N` therefore establishes a distinct random world; the language defines no proportional-position correspondence between results at different lengths.

### Random primitives

Every domain-defined random primitive, together with the core random reorder `~` and resequencing terms `*` and `+`, draws from this RNG mechanism. The Color domain defines `R`, `U`, `Z`, and `B`; another domain may expose a different set of letters and distributions.

## Domain binding

The Iris core language is **domain-agnostic**: it defines the grammar, expression syntax, array-division model, compilation APIs, and RNG mechanism, all without committing to any specific vector spaces or function letters. A **domain** supplies the missing concrete pieces and is **bound** to the core to instantiate an **environment** in which actual Iris source compiles.

### What a domain supplies

A domain supplies:

- A set of **vector spaces**, each with a name (used in the `name<…>` wrap syntax).
- For each vector space, an ordered list of one or more **coord systems** with their coord-name tuples, plus any derived readable coords.
- Cross-coord-system **mappings** within each vector space, and cross-vector-space mappings between base coord systems.
- A **function registry**: the assignments of capital letters to functions, with each function's arity, accepted and output value kinds, semantic-option contracts, segmentation effect, and the classifications required by its arity: locality and coordinate behavior for 1-ary functions, or generation behavior and result resolution for 0-ary functions. Each semantic-option contract states its default and value domain, whether it accepts only a literal or also a delimiter-free scalar expression, and the division level at which it reads that expression. A function's segmentation effect is `preserve_subject` or `reset`.
- A **binary-operator registry**: the elementwise semantics and `preserve_input`/`reset` segmentation effect of any subset of the reserved symbols `+`, `-`, `*`, `/`, `//`, `%`, `**`, `&`, and `|`. An unbound symbol remains syntactically reserved but cannot be used in that environment.
- A **pipeline segmentation profile** declaring `preserve_running` or `reset` independently for `\` and `\\`.
- Implementations of the domain's random primitive distributions — the RNG _mechanism_ is core, but which letters and distributions are exposed and how they map output bytes to values is domain.

### Core / domain boundary

What is core:

- Grammar (lexical structure, identifiers, number literals, the negation marker, the empty-input rule).
- Array division (array / partition / segment / atom / entry levels, division units, partitioning, segmentation, atomization).
- Grouping operator semantics (`{}`, `[]`, `()`, `[()]`).
- Sort keys, bare per-segment ops, blocking and striding, rotation, piecewise, resequencing, and pipeline syntax and precedence.
- NaN propagation, final-output validation, and the prohibition on `nan` sort keys.
- Function-call syntax (postfix application, option rows, negation marker), representative reads.
- Coord extractor syntax and input lineage.
- Helpers (values, functions, binary operators).
- Expression syntax and operator precedence.
- Compilation APIs.
- The RNG mechanism (SplitMix64, stream identity, counter indices from array positions, no cross-N coherence).

What is domain:

- Which letters are functions, what they compute, their segmentation effects, and their arity-specific classifications.
- Which vector spaces exist and what their coord systems are.
- Coord-system and vector-space mappings.
- Which reserved binary operators are bound, what they compute, and their segmentation effects.
- The segmentation effects of `\` and `\\`.
- Random primitive distributions.

### Binding and versioning

A bound environment pairs a specific core-language version with a specific domain version. The optional `:environment:` prefix identifies that binding. Core and domain versions may evolve independently; the environment registry resolves the string to both.

The concrete API by which a domain is described and registered to the implementation is outside the scope of this spec.

## Appendix: Color domain

### Standard color space `s<>`

Transfer-encoded sRGB, with nominal range `[0, 1]` per coord. Values are not clamped during processing or on output. The base coord system is `rgb`; alternate coord systems are `hsv` and `htl`. The RGB, HSV, HSL, and derived-chroma formulas in this section operate on encoded sRGB values.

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

The coord tuples are `rgb = (r, g, b)`, `hsv = (h, s, v)`, and `htl = (h, t, l)`. Chroma `c` is the read-only derived coord `max(r, g, b) - min(r, g, b)`; it is not an assignment target.

For both alternate systems, let `M = max(r, g, b)`, `m = min(r, g, b)`, and `c = M - m`. Hue is measured in turns and normalized to `[0, 1)`. When `c != 0`, define

```
h = (((g - b) / c) mod 6) / 6       if M = r
    (((b - r) / c) + 2) / 6         otherwise, if M = g
    (((r - g) / c) + 4) / 6         otherwise
```

The ordered cases above resolve ties deterministically. Equivalent tied cases have the same numeric result. When `c = 0`, `h = nan`.

The forward `rgb → hsv` mapping uses `v = M` and `s = 0 if M = 0 else c / M`. The forward `rgb → htl` mapping uses `l = (M + m) / 2` and `t = 0 if c = 0 else c / (1 - abs(2l - 1))`.

For either inverse mapping, first compute the requested chroma `c`, `x = c * (1 - abs((6h mod 2) - 1))`, and the usual six hue sectors `(c,x,0)`, `(x,c,0)`, `(0,c,x)`, `(0,x,c)`, `(x,0,c)`, `(c,0,x)` selected by `floor(6h mod 6)`. For `hsv`, `c = v*s` and the offset added to all three sector coords is `v-c`. For `htl`, `c = (1 - abs(2l - 1))*t` and the offset is `l-c/2`. If `s = 0` or `t = 0`, the inverse returns `(v,v,v)` or `(l,l,l)` respectively without reading `h`; an achromatic `nan` hue therefore round-trips to defined base coords.

These formulas use `value_dtype` IEEE operations outside the nominal coord ranges as well. They do not clamp or substitute alternate out-of-range conventions, so singular inputs may produce `nan` or infinity under the ordinary numeric rules.

The shared `h` coord is update-compatible between `hsv` and `htl` wherever both mappings are defined and round-trippable. Retaining either `(s,v)` or `(t,l)` retains the same chroma and RGB offset, so assigning only `h` produces the same base RGB vector apart from floating-point error. With registration order `rgb`, `hsv`, `htl`, an `h`-only assignment selects `hsv`.

### Linear RGB color space `lin<>`

Linear-light RGB with the sRGB primaries and D65 white point, with nominal range `[0, 1]` per coord. Its only coord system is the base `rgb = (r, g, b)`. Values are not clamped.

The direct `s<> → lin<>` mapping applies the inverse sRGB transfer function independently to each encoded coord `e`:

```
linear(e) = e / 12.92                         if e <= 0.04045
            ((e + 0.055) / 1.055) ** 2.4     otherwise
```

The inverse `lin<> → s<>` mapping applies:

```
encoded(u) = 12.92 * u                        if u <= 0.0031308
             1.055 * u ** (1 / 2.4) - 0.055  otherwise
```

These branches also define the environment's deterministic extension outside the nominal range. In particular, all negative values use the linear branch, making the two mappings inverse there without a sign-preserving fractional power convention.

### Color functions and operators

The following registry is shared by `s<>`, `lin<>`, and `ok<>`. Each entry shows the symbol with its semantic and identity options. Componentwise functions accept scalar or vector input and preserve its kind unless stated otherwise.

Every Color-domain semantic option accepts either a number literal or a delimiter-free scalar expression unless its table entry states a stronger restriction. Options of functions are atom-read. The expression is evaluated against the function's pre-call subject as defined in _Surface syntax_, and the global representative-read policy applies whenever the level requires representative collapse. Option ranges and exceptional values are checked at compile time when statically known and otherwise at runtime.

The Color segmentation profile declares `preserve_subject` for every built-in function, `reset` for every bound binary operator, `preserve_running` for `\`, and `reset` for `\\`.

Semantic-option contracts:

| Function option | Required/default | Value domain                                                 |
| --------------- | ---------------- | ------------------------------------------------------------ |
| `B.p`           | default `0.5`    | finite value in `[0, 1]`                                     |
| `Q.duty`        | default `0.5`    | finite value in `[0, 1]`                                     |
| `W.rise`        | default `0.5`    | finite value in `[0, 1]`                                     |
| `X.octaves`     | default `1`      | finite positive exact integer representable by `count_dtype` |
| `X.persistence` | default `0.5`    | finite value in `[0, 1]`                                     |
| `F.alpha`       | required         | finite value                                                 |
| `T.a`           | required         | any `value_dtype` value; `nan` propagates                    |
| `N.p`, `M.p`    | default `2`      | finite value in `[1, +inf)`                                  |

0-ary functions (ignored input → scalar):

| Symbol    | Semantics                                                                                                                                                                                                                                       |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `K`       | Closed linear ramp `[0, 1/(N−1), 2/(N−1), …, 1]` over the `N` atoms in each partition (i.e. `numpy.linspace(0, 1, N)`). Explicitly, `N=0` produces `[]` and `N=1` produces `[0]`. Each generated value is broadcast to every entry in its atom. |
| `J`       | Right-open linear ramp `[0, 1/N, 2/N, …, (N−1)/N]` over the `N` atoms in each partition (`linspace(0, 1, N, endpoint=False)`). Explicitly, `N=0` produces `[]` and `N=1` produces `[0]`. Each generated value is broadcast through its atom.    |
| `O`       | Both-open ramp over the `N` atoms in each partition: `[0, 1]`-spaced as if `N+2`, dropping both endpoints. Explicitly, `N=0` produces `[]` and `N=1` produces `[0.5]`. Each generated value is broadcast through its atom.                      |
| `R:;id:`  | Independent uniform samples on `[0, 1)`, one per nonempty atom and broadcast through it. `;id` pins the RNG stream.                                                                                                                             |
| `U:;id:`  | Independent uniform samples on `(−1, 1)`, one per nonempty atom and broadcast through it (rejection sampling on `[0, 1)` to exclude 0, then scaled and shifted).                                                                                |
| `Z:;id:`  | Independent standard-normal samples, one per nonempty atom and broadcast through it.                                                                                                                                                            |
| `B:p;id:` | Independent Bernoulli samples with success probability `p` in `[0, 1]` (default `0.5`), one per nonempty atom and broadcast through it.                                                                                                         |

1-ary functions, identity:

| Symbol | Semantics                                                                                                               |
| ------ | ----------------------------------------------------------------------------------------------------------------------- |
| `I`    | Identity: returns its input unchanged. Primarily a hook for scaling literals (e.g. `[I5]` multiplies every entry by 5). |

1-ary functions, waveforms — period 1, amplitude 1:

| Symbol    | Semantics                                                                                                                                                                                |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `S`       | Sine of period 1: `sin(2π x)`.                                                                                                                                                           |
| `Q:duty:` | Let `z = x mod 1`. Returns `+1` when `z < duty` and `−1` otherwise. Thus it takes the right-hand value at each discontinuity. With `duty = 0.5` it is odd except at its discontinuities. |
| `W:rise:` | The centered-rise piecewise-linear sawtooth defined below. It has period 1, range `[−1, 1]`, value `0` at every integer, and is odd for every permitted `rise`.                          |

For `W`, let `r = rise` and `t = ((x + 1/2) mod 1) - 1/2`, so `t ∈ [−1/2, 1/2)`. For `0 < r < 1`:

```
W(x) = 2*t/r                                      if abs(t) <= r/2
       sign(t) * (1 - 2*abs(t)) / (1-r)           otherwise
```

The central rising interval has total length `r`; the complementary interval is falling. Both pieces agree at values `−1` and `+1`, and the formula satisfies `W(-x) = -W(x)`. At `r = 0`, the rising interval collapses to a jump at each integer and the discontinuity value is defined as `0`. At `r = 1`, the falling interval collapses to a jump at each half-integer and that discontinuity value is also `0`.

1-ary functions, noises — semantics intentionally underspecified within these contracts:

| Symbol                      | Semantics                                                                                                                                                                                 |
| --------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `X:octaves,persistence;id:` | Simplex / fBm noise combined across the requested octaves with the given persistence. The precise noise construction remains implementation-defined within the reproducibility guarantee. |
| `F:alpha;id:`               | FFT / spectral noise with spectral exponent `alpha`; the precise spectral construction remains implementation-defined within the reproducibility guarantee.                               |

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

| Symbol | Kinds           | Semantics                                                                                                                     |
| ------ | --------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `N:p:` | vector → vector | Per-element `p`-norm-normalized vector. A zero-magnitude vector produces `nan` coords under ordinary zero-division semantics. |
| `M:p:` | vector → scalar | Per-element `p`-norm magnitude; a zero vector has magnitude `0`.                                                              |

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

OKLAB with base coord system `lab = (l, a, b)` and alternate coord system `lch = (l, c, h)`. Hue is measured in turns. The `lab → lch` mapping is

```
c = hypot(a, b)
h = nan                              if c = 0
    (atan2(b, a) / (2*pi)) mod 1     otherwise
```

The inverse is `a = c*cos(2*pi*h)`, `b = c*sin(2*pi*h)`. When `c = 0`, the inverse returns `a = b = 0` without reading `h`.

The direct cross-vector-space mapping from `lin<>` coords `(r, g, b)` to `ok<>` coords `(l, a, b)` is the standard OKLAB transform:

```
u = 0.4122214708*r + 0.5363325363*g + 0.0514459929*b
v = 0.2119034982*r + 0.6806995451*g + 0.1073969566*b
w = 0.0883024619*r + 0.2817188376*g + 0.6299787005*b

u_ = cbrt(u)
v_ = cbrt(v)
w_ = cbrt(w)

l = 0.2104542553*u_ + 0.7936177850*v_ - 0.0040720468*w_
a = 1.9779984951*u_ - 2.4285922050*v_ + 0.4505937099*w_
b = 0.0259040371*u_ + 0.7827717662*v_ - 0.8086757660*w_
```

Here `cbrt` is the sign-preserving real cube root. The direct inverse mapping is

```
u_ = l + 0.3963377774*a + 0.2158037573*b
v_ = l - 0.1055613458*a - 0.0638541728*b
w_ = l - 0.0894841775*a - 1.2914855480*b

u = u_**3
v = v_**3
w = w_**3

r =  4.0767416621*u - 3.3077115913*v + 0.2309699292*w
g = -1.2684380046*u + 2.6097574011*v - 0.3413193965*w
b = -0.0041960863*u - 0.7034186147*v + 1.7076147010*w
```

No transfer curve or gamut clipping is applied between `lin<>` and `ok<>`. The fixed `s<> ↔ ok<>` mapping path is `s<> ↔ lin<> ↔ ok<>`. The shared Color function, operator, and segmentation registries are defined above.

The shared `l` coord is update-compatible between `lab` and `lch`: conversion between `(a,b)` and `(c,h)` is independent of `l`, so assigning only `l` produces the same base LAB vector apart from floating-point error. With registration order `lab`, `lch`, an `l`-only assignment selects `lab`.

## Appendix: Test domain

### Ten vector space `ten<>`

A deterministic space designed for hand-traceable testing of every Iris feature.

The Test domain is specified only for the exact integer coord values in `[0, 9]` used by its conformance tests. All Test-domain inputs and intermediate vectors in those tests stay in that set. Behavior for other coordinate values is outside the Test-domain contract and may be implementation-defined; core Iris performs no Test-specific validation.

- Coord systems:
  - `abc` (base), three coords each in `[0, 9]`.
  - `pqr` (alternate) related to `abc` by the cumulative-sum transformation:
    - Forward (`abc → pqr`):
      - `p = a`
      - `q = (a + b) mod 10`
      - `r = (a + b + c) mod 10`
    - Inverse (`pqr → abc`) (the differences):
      - `a = p`
      - `b = (q − p) mod 10`
      - `c = (r − q) mod 10`

  This pair is a bijection on `[0, 9]^3`.

- Vectors are stored internally as 3-tuples of floats. In all specified tests, however, the values per coordinate are integers in `[0, 9]`, so each vector is unambiguously displayed as a 3-digit integer `abc ∈ [000, 999]` (or `pqr ∈ [000, 999]`).
- All arithmetic on non-`nan` values is mod-10 (wrapping). The Test domain binds only `+`, `-`, `*`, `&`, and `|`, which apply coordinate-wise mod-10; the core `nan`-propagation rules apply first. The other reserved binary-operator symbols are unbound and produce a compile-time error if used.
- The Test segmentation profile is the same as the Color profile: functions use `preserve_subject`, bound binary operators use `reset`, `\` uses `preserve_running`, and `\\` uses `reset`.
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
| `L`      | bit length of `x`; `x` must be a finite, nonnegative, exact integer              |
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

Sten registers the same two coord-system names as Ten (`abc` base, `pqr` view) with the same forward/inverse formulas linking them. As a distinct vector space, its coord letters do not collide with Ten's. Mod-10 arithmetic and the function table of Ten apply identically inside Sten.

---

_End of Iris Specification, v0.6a draft._
