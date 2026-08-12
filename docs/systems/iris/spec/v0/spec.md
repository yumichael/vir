---
title: Iris Language Specification
version: 0.11
status: draft
---

# Iris Language Specification

## Overview

Iris is a small, declarative DSL for generating, transforming, and reordering arrays of vectors. Its primary intended domain is color (arrays of colors in named color spaces), but the language is agnostic to such interpretation at the syntactic and semantic core. Any **domain** implementation can be **bound** to the core language features to instantiate an Iris **environment**. A domain comprises **vector spaces**, each of which has one or more **coord systems**, together with domain-wide registries of operation behavior and any helpers the domain supplies. The vector arrays that flow as inputs, intermediates, and outputs are self-contained values carrying a vector space tag, per-entry base-coordinate data, and array division data.

A piece of Iris **source** is compiled under one of three modes — a **generator**, a **transformer**, or a **permuter** — through the entry points described in the _Compilation APIs_ section. An Iris **program** is the source-defined computation under its selected compilation mode and settings. Compilation returns an ordinary Python runtime object representing that program; this object is the **compilation result**. A compilation result stores metadata and exposes execution with the shape defined by its mode. It is not required to be a bare Python or Numba function, and its internal execution machinery is outside this specification.

One goal of Iris is that the source generating an array be short enough to serve as that array's human-readable filename. An implementation may expose a Unicode display mapping for this purpose, but canonical Iris source uses only ASCII and the display mapping is outside this spec.

Throughout this spec, examples use the built-in **Color domain** (the sRGB, subtractive sRGB, linear-light RGB, and OKLAB vector spaces described in the _Color domain_ appendix). When an example uses a letter like `R`, `H`, `D`, `K`, or `I`, that letter has the Color-domain meaning unless the surrounding context identifies another domain.

## Notation conventions

Code in `monospace` is usually literal Iris source, but the same monospace formatting in this document is also used for:

- Metavariable names standing in for arbitrary subexpressions: e.g. `inner`, `expr`, `length`, `idx`, and the conventional `value` and `x` for an arbitrary subject.
- Semantic hints like `…`, as in `{…}` when referring to any valid grouping body.
- Python-flavored pseudocode and slice notation: e.g. `arr[idx]`, `len(arr)`, `numpy.linspace(0, 1, N)`.
- Mathematical notation: e.g. `[0, 9]`, `(0, 1)`, `mod 10`.

You can tell which is which from context: anything that could not parse as Iris source (English words, Python operators, mathematical relations) is descriptive prose dressed up in monospace for legibility.

**Bolded** words are technical terms in the Iris language definition. Bolding is used only for technical terms, not for emphasis or sectioning. Each bolded term is defined in the spec, though not necessarily on first use. Inflected, hyphenated, singular, and plural forms refer to the same term.

_Italics_ are used for two purposes: prose emphasis (sparingly), and marking a section, subsection, or appendix when referenced by name from elsewhere in the spec. The italicized fragment is exactly the heading text (or the meaningful part of it; "Appendix: " prefixes are dropped in favor of the trailing word "appendix"). For example, _Coord assignment_, the _Color domain_ appendix, or the _Piecewise_ subsection of _Operations_.

The _Design rationale_ appendix collects explanations of why a rule is as it is, where the explanation is long enough to interrupt the surrounding definition. It carries no normative content; the body always states what the language is.

This spec does not use numbered sections, numbered subsections, or numbered listings. Numbered lists appear only when describing a sequence in which the order matters (e.g. step-by-step traces). To find a topic, search for the italicized name or any keyword.

## Lexical structure

### Whitespace

All whitespace (spaces, tabs, newlines) is stripped before parsing. Whitespace is purely cosmetic; the parser sees no whitespace at all.

This rule means a single canonical form exists per piece of source. Two surface forms differing only in whitespace must produce identical parses. As a consequence, whitespace cannot be used to disambiguate.

### Identifiers

Iris uses an intentionally minimal **identifier** alphabet. Except vector-space names, every identifier is exactly one letter.

- A lowercase letter (`a`–`z`) names a **coord** within a coord system.
- A capital letter (`A`–`Z`) names a built-in **function**. Each capital is fixed-arity (0-ary or 1-ary) per the function registry.
- A dot-prefixed lowercase letter (`.x`, `.y`, …) names a **helper value**.
- A dot-prefixed capital letter (`.X`, `.Y`, …) names a **helper function**.

A helper is either in-source and scoped to the block that defines it, or domain-supplied and visible throughout the program; see _Helpers_.

The `.` prefix is not exclusive to identifiers: the dotted reserved operator tokens, such as `.+` and `.//`, are also `.`-prefixed and are defined under _Expression syntax_. They are operator tokens rather than identifiers, and the longest-token rule below is what separates them from a helper name followed by an undotted operator, since the `.` in `.x//y` is consumed by the helper name while `x.//y` takes `.//` whole.

Outside wrap-name position, every identifier is exactly one letter. A sequence such as `.FOO`, `.F1`, or `.Fa` is not one longer identifier: it tokenizes as the one-letter helper function `.F` followed by further application components. Helper `.X` and built-in `X` coexist — the dot prefix distinguishes them.

Registered vector-space names are nonempty sequences of lowercase ASCII letters (`a`–`z`). In wrap syntax, an empty name is additionally reserved to mean the original runtime input vector space of a transformer or permuter. Registered-name and empty-name tokenization are specified under _Vector-space wrap_.

Within an updater coord-assignment block, a lowercase coord letter may be followed by one or more `_` assignment-version markers (`a_`, `a__`, …). These are immutable successive versions of the one-letter coord, not additional identifiers or a general identifier-suffix syntax. Suffixed coord names are legal only as updater assignment targets and references to completed updater versions.

### Number literals

**Number literals** come in three forms:

- Integer: `0`, `45`, `100`.
- Decimal: `.5` or `0.5` are both legal — the leading `0` is allowed but not required. Trailing `.` is illegal (`5.` is not a valid literal). Disallowing trailing `.` frees up `.` as a universal prefix for other syntaxes.
- Fraction: `m/n` where `m` and `n` are unsigned integer-literal digit sequences. A fraction contains exactly one `/` and is one numeric primary, recognized before postfix application or expression operators. Apart from a `/` that belongs to an operator token, a bare `/` is legal only in a fraction.

When more than one operator token could begin at the same position, the longest one is taken. Operator recognition also takes precedence over treating an adjacent `.` or `/` as part of numeric-looking text. Thus `1./2` contains the `./` operator, `.//` is not split into `./` and `/`, and `.**` is not split into `.*` and `*`.

Decimal operands are not permitted inside a fraction: `1/2.5`, `1.5/2`, and `.5/2` are invalid. A malformed contiguous numeric-looking cluster is rejected as a whole rather than split into valid prefixes; this includes `1.2.3` and `1/2.5`. Two numeric primaries cannot be directly juxtaposed. Additional bare slashes do not chain fractions, so `1/2/3` is invalid. Binary division is explicit: `1/2./3` divides a fraction by `3`, while `1./2/3` divides `1` by the fraction `2/3`. Thus `2**3/4` is `2**(3/4)`, whereas `2**3./4` is `(2**3)./4`.

Every number literal evaluates to a `value_dtype` value, and `count_dtype` is reached only through an argument contract that converts one, as described under _Numerical dtypes_. A literal whose value `value_dtype` cannot represent exactly is rounded to the nearest representable value, as any other inexact numeric result would be. The exact treatment defined next is what recovers precision where it matters.

For a nonzero denominator, a fraction-literal primary used directly in a structural argument slot is a **direct structural fraction**. Its numerator and denominator remain available to that argument contract for exact validation and count-relative conversion. A trailing postfix-negation marker remains part of the direct structural fraction and uses the domain's exact-rational lift of postfix negation when that lift is available. If the lift is unavailable, the contract uses the evaluated `value_dtype` value instead.

After that lift, the exact rational is reduced to lowest terms and normalized to a positive denominator, so any sign is carried by the numerator. Its numerator and denominator must each be representable by `count_dtype`, and so must the product of their magnitudes, which is what bounds the largest intermediate that count-relative conversion forms; see _Ratio-to-count conversion_ for the evaluation this permits. A fraction exceeding these bounds is rejected at compile time. The bounds constrain only the exact path: the same fraction used as an ordinary value carries no such requirement and rounds like any other literal.

This exact treatment is local to the structural source slot. Ordinary Iris values contain only their evaluated `value_dtype` numeric content. A fraction that passes through a grouping, helper or semantic-option parameter binding, function, operator, or other expression evaluation therefore reaches a later structural contract only as `value_dtype`. Thus `^1/49` can use exact `1/49`, whereas `^{1/49}` and rotation by a helper whose value is `1/49` use the floating result. The direct structural fraction must still pass the common `value_dtype` checks for `nan` and infinity before its exact form is used.

A fraction used as an ordinary value performs nontrapping `value_dtype` division. `0/0` is `nan`, while a nonzero numerator over `0` is infinite. `1/0` is the canonical spelling of positive infinity and `0/0` is the canonical spelling of `nan`; no additional infinity or `nan` literal exists. A zero-denominator fraction is never a direct structural fraction.

A trailing `'` attaches after the complete fraction is recognized: `1/2'` is always `(1/2)'`. The active domain's postfix-negation binding applies before the resulting value is consumed by any argument contract, including structural arguments.

Convention: When writing a decimal whose absolute value lies in `(0, 1)`, dropping the leading `0` is encouraged for visual neatness — `.5` reads more cleanly than `0.5`. This is style, not enforcement.

Convention: A fraction with a nonzero denominator in a structural argument slot is a direct structural fraction and is converted exactly, while a decimal is converted from its evaluated `value_dtype` value, so `7/10` and `.7` need not be accepted at the same counts. Prefer the fraction where a position must be exact. This is style, not enforcement.

The three contextual roles of number literals — argument, scaling literal, and value literal — are covered in the _Number literals as values and scaling_ section.

### Postfix negation marker `'`

`'` is the only negation syntax in Iris. It is a **postfix negation marker** that applies to the complete primary immediately to its left, in the sense _Expression syntax_ defines.

Every primary may carry at most one trailing `'`. Its presence invokes the active domain's postfix-negation binding exactly once; a second adjacent marker is invalid. The domain supplies scalar semantics; core lifts them componentwise over vectors in the active base coord system and preserves division and resolution. In permuter value-change analysis, the marker uses the domain operation's declared value-changing flag.

A grouping containing a marked primary is a new primary and may itself carry one marker. Thus `a''` is invalid, while `{a'}'` is valid and invokes the binding once during the inner evaluation and once on the grouped result.

For every source-form distinction made by an argument contract, a number literal followed by a postfix-negation marker remains a **literal primary**. The marker changes its evaluated value but not its literal classification. Thus `4'` remains an integer-literal primary and `1/2'` remains a fraction-literal primary, whereas `{4}'` is a nonliteral grouped primary whose body happens to be a literal.

Postfix negation has no syntax-carried structural meaning. A structural argument first evaluates as an ordinary domain value and its argument contract then consumes that value together with the exact form of a direct structural fraction when applicable. Thus `4'` evaluates to `-4` in Color but to `6` in Digits before either result is interpreted as a rotation amount, index, piecewise marker, block size, or division level.

There is no unary `-` operator. `-` is strictly binary.

The postfix negation marker is glued to the token it follows; nothing about it depends on whitespace (recall that whitespace is stripped before parsing).

`'` may not appear on the left-hand side of an assignment (e.g. `a' = expr` or `a_' = expr` are not legal). It only modifies value-producing expressions.

## Program structure

A complete piece of Iris source has the shape:

```
[ :environment: ] open-root-wrap
```

The `[` and `]` are not part of Iris — they mean the contained component is optional. The plain words along with the `-` separators are placeholders for valid Iris code. Everything else except whitespace appears literally.

The environment prefix is optional. Without it, compilation uses the implementation's configured default environment. Because that default may change, source intended for durable reproduction should name an environment explicitly.

Because the root wrap's closing `>` is omitted, a source consisting of a closed wrap is not a program: `s<K>` is invalid, and `s<K` is its valid spelling. The minimal permuter is therefore `<`, not `<>`.

The **root wrap** is a vector-space wrap whose closing `>` is omitted and whose body consumes the remainder of the source. Every generator, transformer, and permuter therefore begins in an explicitly established vector-space context. Which root-wrap names are permitted depends on the compilation API; see _Compilation APIs_ and _Vector-space wrap_.

### Environment

After whitespace removal, the environment is any nonempty sequence of printable ASCII characters not containing `:`. An implementation resolves it to a registered core-and-domain binding, including the binding's version, and rejects an unknown environment at compile time. The registry may impose a narrower naming convention, and its version-resolution API is outside this spec.

## Vector spaces and coord systems

A **vector space** has a fixed **dimension count** (typically 3) and one or more **coord systems**, each a named representation with a coord-name tuple of that length. A coord system's name is exactly the concatenation of its coord letters in canonical tuple order: for example, `(r, g, b)` is named `rgb`. One coord system per space is the **base**: scalar broadcast, vector-level componentwise operations, and vector-native functions consume or produce vectors in that representation. Other coord systems are called **alternate**.

Each coord system registers an ordered tuple of distinct single-letter coord names. Coord-system registration order is normative environment data, and the base system should normally be registered first.

Whenever a coord letter is present in more than one assignable coord tuple, the earliest registered system containing it supplies that coord's extraction mapping. Within one vector space, a derived readable coord letter must not duplicate a letter in an assignable tuple or another derived readable coord. Both rules are per vector space; the same letter may mean unrelated things in different spaces.

All target letters in a coord assignment block must occur together in at least one registered coord tuple. To select the target system, the compiler collects the registered coord systems whose tuples contain every target letter and chooses the earliest registered candidate. The block is invalid only when there is no candidate.

A production domain should give a shared coord letter the same read and update meaning in every coord system that registers it: reading it, or updating it while retaining the other coords, should produce the same value or base-space vector regardless of which matching system is selected, apart from floating-point error and explicitly documented singular values. Registration order still makes reads and assignments deterministic for a domain that intentionally does not provide this guarantee.

A domain may also register **derived readable coords** that do not belong to an assignable coord tuple. Such a coord can be extracted and used as a sort key but cannot be an assignment target.

An updater coord assignment retains unassigned input coords. A constructor coord assignment instead initializes every coord to `nan`; see _Coord assignment_.

`o` (chroma) in the standard color space illustrates a special case: it is readable at vector level (e.g. as a sort key `!o`) because the runtime computes it on the fly, but it is not registered in any assignable coord tuple in that space.

### Vector-space wrap

A vector-space wrap evaluates its body in one active vector space. Registered spaces use their names:

- `s<expr>` — a closed wrap in transfer-encoded sRGB.
- `ss<expr>` — a closed wrap in subtractive sRGB.
- `lin<expr>` — a closed wrap in linear-light RGB.
- `ok<expr>` — a closed wrap in OKLAB.
- `name<expr>` — a closed wrap in any registered vector space.

An empty name is a special **input-space name**:

- `<expr>` — a closed wrap in the original runtime input vector space.
- `<>` — the corresponding closed empty-body wrap.

The input-space name is available only to transformers and permuters. It always denotes the vector-space tag of the program's original runtime input, even when the wrap is nested inside another named space. It never means merely the immediately surrounding space or the current subject's tag. Generators reject every empty-name wrap because they have no runtime input space.

Vector-space wraps may nest. Because whitespace is stripped, a boundary is needed before any wrap whose name would otherwise join preceding letters. For example, `A\<>` applies `A` and then an empty input-space wrap, and `A\s<…>` applies `A` and then an `s` wrap, whereas `A<>` and `As<…>` claim the complete, invalid candidate names `A` and `As`. The `\` remains a chain operator and applies its registered segmentation effect; a segmentation-transparent grouping such as `{A}s<…>` or `A{s<…>}` supplies a neutral syntactic boundary.

### Closed and open wraps

A wrap body is a compound expression or a coord-assignment block, and may be empty.

A **closed wrap** has a matching `>` and is a primary. It may appear wherever a primary is accepted, including as a function subject or postfix argument when that argument contract accepts a primary. It may carry a trailing postfix negation marker.

An **open wrap** omits its closing `>`:

```
name<expr
<expr
```

An open wrap is an expression-tail form, not a primary. Its body extends through the end of the source. Open wraps are permitted only in an **output-tail position**: their result must flow directly to the final program output without being consumed by an enclosing construct, recombined with another branch, or returned through a closed lexical boundary. Consequently:

- the complete top-level main expression is in output-tail position;
- the body of an open wrap is in output-tail position;
- in sequential application or chaining, only the final component can begin another open wrap;
- no operand of a binary operator is in output-tail position;
- no body of a delimited primary is in output-tail position;
- no piecewise slot, sort key, postfix argument, option expression, marker, coord-assignment right-hand side, resequence component, or helper definition body is in output-tail position.

All open wraps therefore form one nested chain beginning with the required root wrap and leading directly to end of source. The innermost open wrap on that chain determines the output vector space. For example, `s<K\ok<N` enters in `s`, then evaluates the final output tail in `ok`, so its vector output is tagged `ok`. An open wrap in `s<r+ok<b` is invalid because the `ok` result would be recombined by `+`; one in `s<[r;1/2;ok<b]` is invalid because it would return through the closing grouping. A coord-assignment block body ends the chain, because no coord-assignment right-hand side is in output-tail position.

Existing source-form restrictions imply closure where necessary. In particular, a slot accepting a primary cannot accept an open wrap.

### Tokenization

After whitespace is stripped, each `<` claims the maximal contiguous run of ASCII letters immediately to its left as its candidate vector-space name. That run is one indivisible, case-sensitive token, and recognizing it takes precedence over tokenizing any of its letters as one-letter identifiers. The parser never shortens the run or retries a registered suffix. Registered names contain only lowercase letters, but uppercase letters still participate in this greedy capture. Therefore `Dok<expr>` claims the invalid name `Dok`; it never parses as function `D` followed by `ok<expr>`.

When no ASCII letter immediately precedes `<`, the name is empty and denotes the original runtime input space. Source is invalid if a nonempty captured name is unregistered, if an empty name is used in a generator, or if the wrap form is not legal at that syntactic position.

A helper prefix does not shield its letter from this capture. For example, `.X<expr>` claims `X` as the vector-space name and is invalid because the preceding `.` remains unmatched.

### Evaluation and conversion

Every expression is evaluated in one **active vector space**. Within a wrap, vector values not further nested in another wrap are represented in that space's base coord system.

When a wrap is the first application component of a unit term, its body receives that term's implicit input. When it follows another component, its body receives the running value to its left. In a postfix-argument position, the ordinary argument rule supplies the completed subject as implicit input.

A wrap is a semantic conversion boundary:

- On entry, a vector input tagged with another space is mapped into the wrap's named space. A scalar input is not mapped.
- On exit from a closed wrap, a vector result is mapped back into the immediately surrounding active space. A scalar result is unchanged.
- An open wrap has no exit mapping. Its final vector result remains tagged with the open wrap's space. A final scalar is broadcast in that active space when required by the compilation API.

Thus an empty closed `name<>` performs a round trip through `name`, while an empty closed `<>` performs a round trip through the original runtime input space. These conversions are semantic even if the body ignores or replaces the converted input. An implementation may omit a conversion only when it proves that doing so cannot change values, diagnostics, lineage-visible coord reads, or any other observable result.

More generally, whenever a vector tagged with another space reaches a construct that consumes vectors in the active space, it is mapped into the active space before that construct runs. This applies to helper references, function subjects, coord assignments, binary joins, and piecewise recombination.

Transformer and permuter compilation is runtime-polymorphic over input vector-space tags. The source is validated separately for each registered input space, and an unsupported mapping or unavailable coord rejects that specialization rather than necessarily rejecting all specializations. Executing a compilation result with a tag outside its accepted specialization set fails before evaluation.

### Coord assignment boundaries

Vectors can be changed coordinate-wise under any coord system in the surrounding vector-space context (see _Coord assignment_). Assignment targets select one coord system by the ordered candidate rule above. An updater's original snapshot is mapped into that system once before right-hand sides are evaluated, and its completed result is mapped back to the surrounding representation once on exit. A constructor begins directly in its selected coord system because it discards its entering value, then maps its completed result to the surrounding representation on exit. A base-system block therefore uses identity mappings at both boundaries.

### Coord system mapping determination

Mapping/inverse-mapping pairs should recover the original data as closely as their numeric representation permits, but floating-point round trips need not be exact. Mapping boundaries are therefore semantic rather than implementation-selected.

- A domain supplies one deterministic **direct mapping** for each supported ordered pair of coord systems or vector spaces. The implementation of that direct mapping may internally follow a fixed path through other representations, but the path and numeric result are properties of the bound environment. Source requiring an unsupported mapping is rejected for the affected compile-time specialization.
- Entering and leaving a vector-space wrap applies the mappings specified under _Vector-space wrap_. Entering and leaving a coord assignment applies the mappings specified under _Coord assignment boundaries_. These rules do not depend on whether an optimizer considers the converted value "needed."
- A coord extractor for an alternate coord system maps its vector subject to that system to read the coord. If a scalar subject follows its lineage to a vector layer in a different vector space, that vector is first mapped into the active vector space and then into the coord's system. Because the extractor returns a scalar, it does not map that scalar back. The vector subject itself remains unchanged in its input lineage.

### Numerical dtypes

Two distinct numeric kinds coexist in Iris and are not implicitly coerced into each other:

- Vector coordinate values are IEEE floating-point (default `float64`; the `value_dtype` parameter). Anything appearing as the value of a coord — RGB channels, OKLAB axes, the `[0, 9]` Ten coords as they appear inside vector arrays, the result of every coord-level expression — is float.
- Indices, lengths, and other bookkeeping are integers (default `int64`; the `count_dtype` parameter). This includes array lengths, segment boundaries, resequence index arrays, slice endpoints, and the `int_array` returned when a permuter compilation result is executed. Division data is bounded by the same type through the count-representable division rule under _Array division_.

A scalar expression used in an argument slot produces `value_dtype` values. When an operation requires a bookkeeping integer from such an argument, that operation validates and converts the selected runtime float to `count_dtype` according to the slot's contract. Numeric-kind conversion occurs only at argument slots whose contracts declare it.

Counts cross in the other direction at three points defined by core, where a `count_dtype` quantity enters `value_dtype` arithmetic: the unit count converted by _Ratio-to-count conversion_, the sampling-unit count that sets a linear ramp's length, and a ramp's per-unit position where a domain derives a coordinate value from it. A domain function may introduce further crossings of its own; neither provided domain does, and the Color and Digits `C` are defined to accumulate in `value_dtype` rather than convert a `count_dtype` total. A count that `value_dtype` cannot represent exactly is rounded at these points, so a position or ramp value computed from it may differ from the one the exact count would give. The two dtype parameters are chosen independently and nothing prevents this; under the defaults the affected counts start above `float64`'s `2^53` and are unreachable, while a narrow `value_dtype` such as `float32` reaches them near `2^24`. A direct structural fraction avoids the conversion entirely, because its count-relative arithmetic is carried out in exact integers.

### Floating-point operation semantics

Value-producing arithmetic uses non-trapping real `value_dtype` semantics. Indeterminate or invalid real operations produce `nan`; finite nonzero division by zero and overflow produce signed infinity where the dtype operation defines it; and operations do not promote values into a complex dtype. Domain functions and operators follow these rules unless their contract defines a more specific real-valued result.

Structural failures and argument-contract violations remain Iris errors rather than floating results. Examples include invalid resequence indices, incompatible atom layouts, nonintegral block sizes, unsupported mappings, and a `nan` sort key.

### NaN values and output policy

`nan` is an ordinary possible coordinate value while an expression is evaluated. It may come from an input, from the implicit input used by generator compilation, from a coord-system mapping (for example, an undefined achromatic hue), or from an indeterminate numerical form such as `0 / 0` or `inf - inf`.

Value-producing functions and operators propagate `nan` rather than raising. Sorting is the exception: because `nan` has no ordering or equality relation, attempting to use it as a sort key is always an error (see _Sort keys_). Positive and negative infinity are ordered values and are valid sort keys.

Generator and transformer compilation have a **NaN-output policy** with values `allow`, `warn`, and `error`; the default is `error`.

- `allow` returns outputs containing `nan` without a diagnostic.
- `warn` emits a runtime warning when the output contains `nan`, then returns it.
- `error` raises a runtime error when the output contains `nan`.

The check is applied only to the final vector values after they have been represented in the base coord system of the output vector space. Intermediate `nan` values, including `nan` coords in alternate coord systems, are therefore harmless when the final base coords are not `nan`. Infinite base-coordinate values are not rejected by this policy.

If the compiler can prove that every possible nonempty final base-coordinate output contains `nan`, it applies the policy at compile time as well: `warn` emits a compile-time warning and `error` rejects compilation. This concerns proven results, not operations that might produce `nan` for only some runtime inputs. Runtime validation remains present in compilation results under `warn` and `error`.

## Array division

Every Iris **array value** carries a **division**. A division describes how the array's entries are organized into this ordered hierarchy of **division levels**:

|  Level | Division unit       |
| -----: | ------------------- |
| `+inf` | array               |
|    `2` | partition           |
|    `1` | segment             |
|    `0` | current atom        |
|   `-1` | first latent atom   |
|   `-2` | second latent atom  |
|    `…` | deeper latent atoms |
| `-inf` | entry               |

The Iris spellings of `+inf` and `-inf` are canonically `1/0` and `1/0'` in a domain whose negation is arithmetic. The negative integer rows are mathematical labels, not domain-independent interpretations of source using `'`. A supplied division-level argument is evaluated under the active domain like every other structural numeric argument. Digits cannot explicitly supply a negative finite level or `-inf`; generalized parenthesis grouping can descend a fixed latent depth but is not a spelling of entry-level sampling over a ragged hierarchy.

An array is **partitioned** into **partitions**; each partition is **segmented** into **segments**; and each segment is **atomized** into current **atoms**. The array, partitions, segments, atoms at every depth, and entries are collectively **division units**. Except for the array itself, each division unit occupies a contiguous part of its parent in current entry order.

Entries are numbered from `0` in current array order, ignoring division structure; an entry's number is its **entry index**. An **entry span** is the half-open interval `[start, stop)` of entry indices occupied by a division unit, and the unit's **length** is `stop - start`, the number of entries it contains. Because the array is itself a division unit, this also defines an array's length. A division unit is **entry-empty** when its entry span is `[i, i)`. Children subdivide their parent's entry span in order. Distinct entry-empty siblings may have the same span without being the same structural unit. "Span" elsewhere in this specification means entry span unless explicitly qualified.

Entry-emptiness says nothing about explicit child structure: an entry-empty partition may contain segments and current atoms, and an entry-empty atom may contain explicit latent atoms. A partition or segment is **atomless** when it contains zero current atoms. Atomlessness implies entry-emptiness, because children subdivide their parent's entry span in order, so a unit holding entries holds at least one atom. The converse fails: an entry-empty unit may still contain explicit entry-empty atoms.

Every current atom has a recursive **restoration shape**. Its immediately contained previous atomization is its first **latent atomization**, the atomization inside those latent atoms is the second latent atomization, and so on. A current or latent atom may explicitly contain any finite, ragged depth of latent atomization supplied by the program input or produced during evaluation.

Missing latent structure denotes an implicit infinite singleton tail. Beneath a non-entry-empty atom whose next atomization is not explicit, there is one latent atom per entry. Beneath each resulting one-entry atom is one same-entry atom at every deeper level. Beneath an entry-empty atom are zero atoms at every missing level. This tail is virtual and need not be materialized. An explicit suffix identical to the canonical singleton tail is structurally equivalent to the implicit form and may normalize away; an explicit unary multi-entry level or explicit entry-empty child atom remains significant.

The default division for a nonempty array is one partition spanning the array, one segment spanning that partition, and one atom per entry. For an empty array, its sole entry-empty partition contains one entry-empty segment and zero atoms. Every partition has at least one segment.

A transformer or permuter input may supply arbitrary finite explicit latent atomization as part of its division. It must satisfy this section's invariants and is adopted unchanged; omission attaches the default at the API boundary. Generator virtual input always uses the default. Every array participating in evaluation therefore carries a concrete finite representation whose omitted tails have the implicit meaning above.

A division is **count-representable** when every count, entry-span endpoint, and child position it materializes is representable by `count_dtype`. Only materialized structure is constrained, because the implicit singleton tail is infinite in depth and is never stored. Because entry-empty units consume no entries, an array whose length is representable can still carry a division that fails this condition. Every division participating in evaluation must be count-representable: an API boundary rejects a supplied division that is not, and an operation that would create division data exceeding the bound fails.

Every expression occurrence has one **partition scope**: the possibly disconnected union of the partitions over which it is evaluated. Its constituent partitions are nonoverlapping and remain ordered in current array order, and each partition is contiguous even when their union is not. Entry-empty partitions remain distinct constituents of the scope despite contributing no entries. Partition scope is semantic and is distinct from lexical scope.

Every expression preserves the entry count of each partition in its partition scope. Within a partition, it may reorder entries, duplicate some while omitting others, or replace their values, but it produces exactly as many entries as that partition received. Operations run independently over the partitions in the current partition scope and do not move entries between them.

### How grouping operators affect array division

The **grouping operators** are `{…}`, `[…]`, `[(…)]`, and the generalized parenthesis family `(…)`, `((…))`, `(((…)))`, and so on. They are postfix operations that differ in how they affect division on entry and exit. Each except `{…}` may contain piecewise markers inside its body.

- `{…}` evaluates an expression on the input and lets array division pass through both entry and exit.
- `[…]` forgets segmentation. On entry, input segmentation is ignored and each partition has one segment spanning it. Piecewise markers further partition. On exit, all segmentation produced inside the body slots is discarded, the temporary partition refinement is undone, and the piecewise child slices become the result segments. With no piecewise markers, each partition exits with one spanning segment.
- A depth-`d` parenthesis grouping, written with `d` pairs of parentheses, promotes the units at level `2-d` to body partitions and exposes level `1-d` as the body's current atomization. Thus `(…)` promotes segments while retaining current atoms, `((…))` promotes current atoms while exposing their first latent atomization, and each further pair descends both roles by one latent level. On exit, the temporary projection is reversed as specified under _Generalized parenthesis grouping_; body value and structural changes are not rolled back.
- `[(…)]` structurally atomizes segments. On entry, each current segment becomes one possibly multi-entry atom carrying that segment's entry values and restoration shape unchanged. All newly created atoms in each partition are placed in one segment spanning that partition. Piecewise markers count those atoms and further partition the body. On exit, each current output atom becomes one segment at its current position by restoring its latent atomization. The grouping performs no automatic representative collapse or value broadcast.

When a generalized parenthesis grouping contains a piecewise body, that piecewise body is applied independently within every promoted partition. The promoted units together form the partition scope of the body. At depth two, for example, markers count the first latent atoms separately inside every current-atom-turned-partition.

A body with no piecewise markers is the one-slot case of a piecewise body: its sole slot covers the complete relevant partition. Grouping semantics do not define a separate non-piecewise case.

Every partition retains at least one segment, including when it is entry-empty. A segmentation reset preserves the partition's current atoms and places all of them in one spanning segment. Consequently, resetting an atomless partition produces one entry-empty segment containing zero atoms, while resetting an entry-empty partition with explicit entry-empty atoms preserves those atoms in the spanning segment. Explicit structure may otherwise preserve more than one entry-empty segment: for example, piecewise boundaries may create multiple distinct entry-empty child units.

When operations do not care about segmentation or atomization, prefer `{…}` by default.

### Division effect of operations

Partition and atom behavior are fixed by core Iris. Segmentation behavior is fixed for core structural operations and declared by the active domain for registered functions, registered binary operators, and the two chain operators.

This table concentrates the division effects; _Operations_ and _Grouping operators_ specify each construct in full, including the details the table's cells compress.

| Construct                                                                                   | Effect on division                                                                                                                                                      |
| ------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Default nonempty division                                                                   | one segment spanning the partition; one atom per entry                                                                                                                  |
| Default entry-empty division                                                                | one entry-empty segment spanning the partition; zero atoms                                                                                                              |
| `!k`                                                                                        | requires non-entry-empty atoms, stably sorts them within each segment, and refines each segment into key-tie segments                                                   |
| `#!k`                                                                                       | requires non-entry-empty atoms, resets segmentation, then segments each partition into equal-key runs without reordering                                                |
| `@`                                                                                         | preserves segment boundaries and reverses atom order within each segment                                                                                                |
| `~`                                                                                         | preserves segment boundaries and uniformly permutes atoms independently within each segment                                                                             |
| `#n`, `#/n`, `$n`, `$/n`                                                                    | redefines segmentation to the resulting atom blocks; an atomless partition yields one entry-empty segment containing zero atoms                                         |
| `#~n`, `#@n`, `$~n`, `$@n`                                                                  | forms the blocks, atomizes and reorders them, then restores the reordered blocks as segments                                                                            |
| `^…`                                                                                        | rotates atoms, then resets to one segment spanning each partition                                                                                                       |
| `{…}`                                                                                       | lets division pass through                                                                                                                                              |
| `[…]` piecewise body                                                                        | resets segmentation; markers divide each partition's atoms into child partitions; exit discards slot-internal segments and makes each child partition a result segment  |
| `(…)` piecewise body                                                                        | promotes each segment to a body partition; markers divide its atoms into child partitions; exit restores child partitions and slot-internal segments as result segments |
| Depth-`d` parenthesis piecewise body, `d≥2`                                                 | promotes units at level `2-d`; markers divide their exposed level-`1-d` atoms; each body segment re-encapsulates at level `2-d`                                         |
| `[(…)]` piecewise body                                                                      | turns segments into atoms; markers divide them into child partitions; exit restores each output atom as a segment                                                       |
| `[reseq]`                                                                                   | selects atoms within each partition; output has one segment per partition                                                                                               |
| `(reseq)`                                                                                   | selects independently within each segment; one result segment per input segment                                                                                         |
| Depth-`d` parenthesis resequence, `d≥2`                                                     | selects exposed level-`1-d` atoms within each promoted level-`2-d` unit and re-encapsulates one replacement unit                                                        |
| `[(reseq)]`                                                                                 | turns current segments into atoms, selects those atoms, then restores selected latent structures on exit                                                                |
| Value literal; scaling literal; coord extractor; postfix negation; implicit-input reference | division preserved                                                                                                                                                      |
| Vector-space-wrap entry/exit or coord-system mapping                                        | each conversion boundary preserves the division it receives; wrap-body operations retain their own effects                                                              |
| Registered chain `\` or `\\`                                                                | domain declares `preserve_running` or `reset`                                                                                                                           |
| Registered binary operator                                                                  | domain declares `preserve_input` or `reset`, subject to layout compatibility below                                                                                      |
| Registered built-in function                                                                | domain declares `preserve_subject` or `reset`                                                                                                                           |
| Helper-value reference                                                                      | adopts the division of the ambient input                                                                                                                                |
| In-source helper callable                                                                   | effect of its expanded body                                                                                                                                             |
| Coord assignment                                                                            | combines coords, then resets segmentation                                                                                                                               |

For a registered function, `preserve_subject` retains the subject's segmentation and `reset` creates one segment spanning each partition. For a registered chain operator, `preserve_running` passes the left side's output segmentation to the right side and `reset` first replaces it with one segment per partition.

Structural postfix operations move, select, or reorder complete current atoms. They do not representative-read and reconstruct their subjects. Their complete entry spans and recursive restoration shapes move with them.

Division is a property of the current value, not of the next operation that will consume it. It does not change merely because a later operation will ignore some part of it.

### Atom layouts and value joins

Every value has a positional **atom layout** in each partition. The layout records the number of current atoms, each atom's entry span, and its complete recursive restoration shape. Two layouts are **congruent** when they contain the same number of atoms and corresponding atoms have the same entry counts and restoration shapes after canonical implicit-tail normalization. Congruence does not require corresponding atoms to derive from the same input positions. Segmentation is not part of atom-layout congruence.

A partition-resolved or array-resolved value is **layout-neutral** within that partition because it can be broadcast onto any layout there.

The operands of a binary operator branch from the same incoming input. Their values may be combined when every partition satisfies one of these conditions:

- both non-layout-neutral operands have congruent result layouts;
- exactly one operand is layout-neutral, in which case it is broadcast onto the other's layout;
- both operands are layout-neutral, in which case the incoming layout is used.

If compatibility is statically disproved, compilation fails; otherwise a runtime layout check is emitted where necessary. When two congruent layouts are combined, the result inherits their common restoration shape, not either branch's source identity.

Temporary operand segmentation is discarded before the registered binary segmentation effect is applied. `reset` creates one segment spanning the joined result in each partition. `preserve_input` is valid only when the joined layout is also congruent with the binary expression's incoming layout, so that the incoming segment boundaries can be retained positionally; otherwise the join fails.

Coord assignment is a multiway join under the same rules. Every completed assigned coord and every retained updater coord must be layout-neutral or congruent with the others. The assembled vector inherits the common restoration shape and then applies the assignment's segmentation reset.

With the default division, atoms contain one entry and have implicit singleton tails, so these rules reduce to ordinary positional combination entry by entry. Caller-supplied multi-entry, entry-empty, or explicitly nested atoms use the same layout rules everywhere. Generalized parenthesis grouping may change an atom layout; all later joins apply these rules to the resulting layout without special cases for grouping depth.

### Tagged array and array structure notation

The specification defines a parseable, non-Iris **tagged array notation** for examples, diagnostics, tests, API interchange, and human-readable printing of structured vector arrays. Its complete form is:

```
[:environment:]space(coords): structure
```

The leading `:environment:` is optional. When omitted, the surrounding API, fixture, or diagnostic context supplies the environment. When present, it selects the bound environment used to resolve the vector space, coord system, and environment-specific entry forms. For example, `:color:` selects an environment using the Color domain, so both of these may denote the same array when the surrounding context is already Color:

```
s(rgb): <0.0 0.5 1.0>
:color:s(rgb): <0.0 0.5 1.0>
```

Environment identifiers are nonempty strings of printable ASCII containing neither whitespace nor `:`. Their registry and version interpretation are outside this notation; the presently specified examples use `color` for Color and `digits` for Digits. `space` is a registered lowercase vector-space name. `coords` is the coord-system name formed by concatenating that system's coord letters in canonical order. Whitespace in this notation is not significant, except that adjacent tokens which are not self-delimiting must be whitespace-separated so that they remain distinct. This covers the coordinate tokens within one angle-bracketed entry and the compact Digits entry form described below.

The text after the final colon is the **array structure notation**. It contains vector-entry tokens in entry order, nested within division markers where structure is explicit:

```
[ partition ]
( segment )
{ atom }
```

The general vector-entry form is one angle-bracketed, whitespace-separated coordinate vector. Thus `<0.0 0.5 1.0>` is one three-coordinate vector entry, not three entries. Its coordinate count must match the named coord system.

Coordinate tokens accept both Python float notation and Iris number notation. Python forms include signed decimal and scientific spellings such as `-2.25`, `3e-09`, and `1.7976931348623157e+308`, together with `inf`, `-inf`, and `nan`. Iris forms include integers, decimals, fractions, and postfix arithmetic negation; `1/3`, `1/0`, `1/0'`, and `0/0` denote one third, positive infinity, negative infinity, and `nan`. In this domain-independent notation, `'` always means arithmetic negation; it does not use the selected Iris domain's postfix-negation binding.

Within the general angle-bracketed entry form, standard structured-array output prints every float coordinate with Python's ordinary `str(float_value)`. This gives shortest round-trippable decimal or scientific notation for finite values and writes special values as `inf`, `-inf`, and `nan`. It does not search for a fractional spelling. Iris fractions and special-value spellings remain accepted input notation, but printing the resulting float does not recover that source spelling.

The Digits environment additionally supplies a compact three-character entry form containing exactly three decimal digits or `?` symbols. The characters correspond in order to the coord system named by the tagged-array header. Thus under `ten(abc)`, `123` is one vector whose ordered `abc` coords are `(1, 2, 3)`, so `123 456` is two vector entries, not six scalar entries; under `ten(pqr)`, the same token supplies `(p, q, r)`. `?` denotes an exact `nan` coordinate rather than a wildcard, making `1?3` and `???` valid compact entries. A Digits vector is compactly representable when each coord is either `nan` or one of the canonical nonnegative digit floats `0.0` through `9.0`; negative zero is not compactly representable because printing it as `0` would lose its sign. The canonical printer uses the compact form for every representable Digits vector and the general angle-bracketed form otherwise.

Here is a full division stack containing two partitions, three segments, five current atoms, and explicit latent atomization at different depths:

```
:digits:ten(abc):
  [({{123 456}} {{789 012}}) ({{345 678}})]
  [({901} {{{234 567}}})]
```

The first partition has two segments. Its first segment has two current atoms and its second has one. The second partition has one segment and two current atoms. `{{123 456}}` is a current atom containing one explicit two-entry latent atom; `{{{234 567}}}` carries two explicit unary latent levels above its two entries.

For division units containing entries, omitted marker levels have these defaults:

- no partition markers means one partition spanning the array;
- no segment markers within a partition means one segment spanning it;
- no current-atom markers within a segment means one single-entry atom per entry.

When markers at one level appear within a parent, they must cover all siblings at that level. Entries always retain their written order. These forms therefore denote equivalent divisions:

```
ten(abc): 123 456 789
ten(abc): [({123} {456} {789})]
```

Braces nest recursively to represent latent atomization. At every atom level, a body contains either entries or child atoms, never both:

```
ten(abc): [({123 456})]                  one two-entry current atom; latent tail implicit
ten(abc): [({{123 456}})]                one explicit unary, two-entry latent atom
ten(abc): [({{{123 456}} {789}})]        ragged explicit latent atomization
ten(abc): [({{} {}})]                    two distinct entry-empty latent atoms
```

A parent atom's entries are its written descendants flattened into entry order. Missing latent structure has the implicit infinite singleton-tail meaning defined above. An explicit suffix equal to that canonical tail may normalize away; explicit unary multi-entry layers and explicit entry-empty children remain significant.

An entry-empty division unit exists when its marker is written. Omission supplies the ordinary top-level partition and segment defaults but does not invent atoms or latent children beneath an entry-empty unit. Multiple entry-empty siblings remain distinct:

```
ten(abc):                  default entry-empty division
ten(abc): []               one explicit entry-empty partition; equivalent after default completion
ten(abc): [] []            two entry-empty partitions
ten(abc): [() ()]          one partition with two entry-empty segments
ten(abc): [({})]           one entry-empty current atom
ten(abc): [({} {})]        two entry-empty current atoms
ten(abc): [({{}})]         one entry-empty current atom containing one explicit entry-empty latent atom
ten(abc): [({{{}}})]       one explicit entry-empty atom at each of the first two latent levels
```

`[({})]`, `[({{}})]`, `[({{{}}})]`, and further explicit depths are pairwise structurally distinct. There is no implicit entry-empty atom below an entry-empty atom: an omitted latent level beneath it contains zero atoms. Every additional pair of braces in these examples therefore writes a real entry-empty latent atom.

The notation parser may accept noncanonical spellings. A canonical printer writes explicit partition, segment, and current-atom markers, while shortening canonical implicit latent tails. Canonical output is not normative: which coord system a printer names in the header, and whether it emits the environment prefix, are left to the implementation. Syntactic parsing is followed by the ordinary semantic validation of vector-space tags, coordinate counts, dtypes, and division invariants.

## Values, resolution, uniformity, and reads

The term **value** means an ordered array of **vectors** or of **scalars**. Every Iris expression produces a value, together with the value's array division.

### Argument contracts

Each Iris source construct argument position has an **argument contract**, which states:

- the accepted source form, such as a literal, primary, expression, or option value;
- the context, if any, against which the argument is evaluated;
- whether its value must be present in source, statically known, or may be determined at runtime;
- its value kind and operation-specific numeric interpretation;
- its representative-read level and representative-read behavior, when it is read from an array value;
- its valid range and compile-time or runtime validation.

These properties are independent. For example, an explicit RNG call-site ID is governed by the call-site ID contract and must be written as a literal, while a rotation amount may be any nonliteral primary evaluated at runtime.

A **structural numeric argument** is any evaluated scalar used to choose structure, order, positions, counts, division levels, or an explicit RNG call-site ID rather than to produce a coordinate value. Structural numeric arguments use ordinary domain evaluation, including postfix negation, before their individual contracts interpret the result. A direct structural fraction additionally supplies its exact rational form to the contract as defined under _Number literals_; when available, that form controls sign, range, integrality, and count-relative arithmetic. `nan` never satisfies a structural numeric argument contract unless that contract explicitly says otherwise. A statically known `nan` is a compile-time error; a `nan` obtained at runtime is a runtime error. Infinity is likewise rejected wherever the individual contract requires a finite value. These common rules apply before operation-specific range, integrality, and representability checks.

### Ratio-to-count conversion

Several structural argument contracts interpret a finite scalar `q` as a ratio of a nonnegative division-unit count `N`. Their shared **count-relative offset** `offset(q, N)` is the signed integer obtained as follows:

1. Form the product `q × N`. Only when the argument contract received a direct structural fraction with exact value `a/b` is this the exact rational product `a × N / b`, where `b > 0` by the normalization under _Number literals_. It is evaluated dividing before multiplying: writing `N = mb + r` with `m = N // b` and `0 <= r < b`, the product is `am + ar/b`. The integers `am` and `ar` are the only intermediates formed, both in `count_dtype`; the bound on the product of `|a|` and `b` from _Number literals_ covers `ar`, and `am` is bounded by the exact result. Because that bound is on the exact result rather than on a value already checked, `am` must be representable by `count_dtype` in its own right and the conversion fails when it is not; otherwise a result too large for `count_dtype` would overflow here before step 3 could reject it. Because `a/b` is in lowest terms, `b` divides `ar` only when `r` is zero, so the product is exactly integral exactly when `b` divides `N`, and the result is then `am` with nothing left to round. The _Design rationale_ appendix explains why the evaluation is specified rather than left open. In every other case, `q` is already an evaluated `value_dtype` value: convert `N` to `value_dtype`, multiply in `value_dtype`, and use that `value_dtype` product for the remaining steps. That conversion of `N` rounds when `value_dtype` cannot represent it exactly, as described under _Numerical dtypes_.
2. A nonfinite `value_dtype` product fails conversion. Otherwise, if the product is not exactly integral, apply the global inexact-index policy. Its `allow` and `warn` cases use Python ties-to-even rounding, while `error` rejects the conversion.
3. Require the resulting integer to be representable by `count_dtype`.

The structural-numeric-argument rules reject `nan` or an infinite `q` before this conversion. Operation-specific modulo, clamping, ordering, and bounds rules apply afterward.

A **signed-ratio position** is `offset(q, N)` when `q >= 0`, and `N + offset(q, N)` when `q < 0`. The addition is performed after rounding the signed product and must also be representable by `count_dtype`. Thus end-relative conversion is not defined as rounding `(1 + q) × N`; the two formulas can differ at a rounding tie.

A **clamped-ratio position** for a finite scalar `q` is `0` when `q <= 0`, `N` when `q >= 1`, and `offset(q, N)` otherwise. The two boundary results are taken directly rather than passing `0` or `1` through `value_dtype` multiplication.

A **signed-literal position** applies to a domain-evaluated numeric-literal primary and a count `N`. An integer-literal primary must produce a finite exact integer `n`; it gives `n` when `n >= 0` and `N+n` when `n < 0`, and is invalid if domain evaluation produces a nonintegral value. A fraction- or decimal-literal primary producing `q` uses the signed-ratio position for `(q, N)`, and `q` must lie in `[-1, 1]`. A direct structural fraction supplies its exact rational form to `offset`; other fractions and every decimal use their evaluated `value_dtype` values. Operation-specific clamping, modular reduction, ordering, and bounds checks apply afterward.

### Argument-result recontextualization

Unless an argument contract explicitly says otherwise, an argument expression is evaluated against the context named by its contract and then its per-entry result is positionally recontextualized onto the consuming subject's division within each corresponding partition. Its output entry order and values are retained, while its temporary segmentation, atomization, and restoration shape are discarded. Its resolution is rebased onto the consuming division before the declared representative read occurs.

This deliberate layout erasure is specific to argument-only values whose structure does not survive into the main output. Consequently, an atom-read argument reads one value per subject atom, a segment-read argument reads against the subject's segments, and a partition-read argument reads against the subject's partitions even if the argument expression temporarily regrouped or resequenced its own values. The representative-read policy applies after recontextualization.

The rule covers sort keys, semantic options, nonliteral postfix arguments, piecewise markers, and nonliteral resequence indices and endpoints. It is distinct from a binary or coord-assignment value join, where nonneutral result layouts must be congruent because the joined layout survives.

### Value kind, resolution, and uniformity

Every expression has two compile-time axes:

- **Value kind** — either vector or scalar.
- **Value resolution** — the value's guaranteed compile-time granularity: the coarsest division level at which the compiler guarantees uniform runtime values.

Value resolutions are:

- **Array-resolved** — guaranteed uniform throughout the partition scope.
- **Partition-resolved** — guaranteed uniform within every partition in the partition scope.
- **Segment-resolved** — guaranteed uniform within every segment in the partition scope.
- **Atom-resolved** — guaranteed uniform within every atom in the partition scope.
- **Level-`L`-resolved**, for an integer `L<0` — guaranteed uniform within every latent atom at level `L`.
- **Entry-resolved** — no nontrivial cross-entry uniformity is guaranteed in the partition scope.

A concrete runtime value is **L-uniform** when all entries within every division unit at level L in the partition scope have equal values. Its **uniformity level** is its actual runtime granularity: the coarsest level at which it is uniform. Uniformity may vary between executions of the same expression. For uniformity only, scalar equality is exact `value_dtype` equality with all `nan` values treated as equal to one another; signed zeros compare equal. Vectors are compared coordinate by coordinate. This special `nan` equivalence does not make `nan` an ordered value or a valid sort key. Entry-empty and one-entry units are vacuously uniform, but an entry-empty unit still has no representative.

Every runtime result of an L-resolved expression is L-uniform, but it may happen to be uniform at a coarser level. Resolution records the coarsest level whose uniformity is established by static analysis; it does not reflect equalities that happen only for particular runtime values. For example, an entry-resolved transformer input may be array-uniform on one invocation because that particular input contains the same value in every entry. This does not change the expression's compile-time resolution.

A **static value** is a value whose numeric content is known at compile time. Static knowledge and resolution are independent: an atom-resolved random sample is not static, while a source literal is static.

Unless a rule requires a particular analysis, implementations may differ in which facts they prove statically. This may move a diagnostic between compilation and runtime but must not change runtime semantics.

Division-unit counts at nested evaluation levels may not be known until runtime, but the value kind and resolution of each expression after all in-source helper-callable expansions are known at compile time. A scalar broadcasts to a vector only when a consuming construct requires one, filling every coord of the active vector space's base coord system. The broadcast is an ordinary vector value. There is no implicit vector-to-scalar conversion. An input-ignoring construct does not trigger broadcasting of its subject. Values also broadcast across contained division units (for example, an atom-resolved scalar can be used at any latent or entry level within that atom).

### Resolution inference

From coarsest to finest, the resolution order follows the numeric level order: array, partition `2`, segment `1`, atom `0`, latent levels `-1,-2,…`, and entry `-inf`. The **finest of** several resolutions is their numerical minimum. Unless a rule establishes equality between independently computed values, combining those values takes the finest of their resolutions.

A representative read changes the read value's effective resolution to the coarser of its source resolution and the read level. Thus an array-resolved value remains array-resolved when partition-read, while an atom-resolved value becomes partition-resolved when partition-read. The representative-read policy decides whether an implicit collapse is permitted; it does not change the inferred effective resolution.

When a construct changes division, its incoming resolution is **rebased** onto the output division. Rebasing chooses the coarsest output level for which every output unit is guaranteed to draw all its values from at most one uniform input unit. Array- and partition-resolution survive operations that do not combine partitions. This containment rule applies to reordered, duplicated, dropped, and restored atoms.

The normative inference rules are:

| Construct                                                       | Result resolution                                                                                         |
| --------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| Transformer or permuter input                                   | entry-resolved                                                                                            |
| Generator virtual all-`nan` input; value literal                | array-resolved                                                                                            |
| Coord extractor; negation; vector-space or coord-system mapping | subject resolution                                                                                        |
| Scaling; binary operator                                        | finest of determining operand and effective option resolutions after any representative sampling          |
| Pointwise 1-ary function                                        | finest of the sampled subject resolution and every effective option resolution that determines the result |
| Ordinary 0-ary producer                                         | its sampling level                                                                                        |
| Linear ramp                                                     | its sampling level                                                                                        |
| Aggregator                                                      | its extent level                                                                                          |
| Reordering or selection                                         | subject resolution, then rebased onto the output division                                                 |
| Piecewise body                                                  | finest of partition-resolution and all slot resolutions in the temporary child-partition division         |
| Constructor coord assignment                                    | finest of completed coord resolutions; unassigned `nan` coords are array-resolved                         |
| Updater coord assignment                                        | finest of completed coord resolutions and retained original coord resolutions                             |
| Helper-value reference                                          | resolution of the referenced value, rebased onto the division adopted at the reference site               |
| In-source helper callable                                       | resolution of its expanded body at that call site                                                         |
| Chain expression                                                | resolution of its final component                                                                         |
| Implicit-input reference                                        | resolution of the input to the enclosing expression                                                       |
| `{…}`                                                           | body resolution, with division unchanged                                                                  |
| `[…]`, `[(…)]`, and generalized parenthesis grouping            | body resolution, rebased on entry and on exit under the general rebasing rule above                       |

A function subject sampled at level `L` has effective resolution equal to the coarser of the subject's resolution and `L`. The same rule applies to semantic options at their effective read levels. A pointwise function then takes the finest of all determining sampled values. A 0-ary producer produces one value per non-entry-empty sampling unit and broadcasts through that unit; a ramp also varies between sampling units and resets at its extent. An aggregator broadcasts one result through each extent unit.

Every level named in the piecewise-body row of the table is a level of the temporary child-partition division that the markers create, not of the division surrounding the grouping. The grouping's own table row then rebases that result on exit, which is why `[0;1/2;1]` leaves its enclosing partition segment-resolved rather than partition-resolved.

A scalar-to-vector broadcast preserves resolution. Registered segmentation effects and grouping exits then rebase the result when their division changes.

Entry into either `[(…)]` or generalized parentheses performs no representative collapse. It projects structure and rebases incoming resolution onto the body division. Exit re-encapsulates restoration shapes at their resulting positions and rebases body resolution onto the restored hierarchy. No automatic uniformity guarantee is introduced merely by an exit boundary.

### Representative reads

Some operations require one specific value from a partition, segment, current or latent atom, or entry. They use the unit's **representative value**, defined as its first entry in current array order. An entry represents itself. An entry-empty unit has no representative.

An argument slot's **representative-read level**, usually shortened to **read level**, is the division level from entry through partition at which it consumes representatives. Array level `+inf` is a resolution level, not a representative-read level. Reading a value whose resolution is coarser than the read level reuses or broadcasts the value; reading one at the same resolution consumes its naturally corresponding value. Reading a finer-resolved value performs a **representative collapse**.

One compiler-configured **representative-read policy** controls implicit representative collapse:

- `allow` — select representatives without diagnostics or validation.
- `warn` — warn at compile time when uniformity is not guaranteed, test at runtime, warn on a nonuniform unit, and continue.
- `error` — warn at compile time when uniformity is not guaranteed, test at runtime, and fail on a nonuniform unit.

The default is `error`. Runtime values may happen to be more uniform than their resolution guarantees. All three policies compile such cases; `warn` and `error` validate their actual uniformity at runtime.

A sampling level explicitly passed to a function or a registered binary operator bypasses this policy for the reads it induces on that construct's subject or operands. A level written at the call site counts as explicit; registry defaults do not. Semantic-option expressions remain governed by the policy at their effective read levels.

Consequently, spelling a registry default explicitly can change representative-read validation without changing the numerical level. For example, `P` uses the policy for its default atom-level subject reads, while `P:;;0,2:` explicitly requests those reads and bypasses the policy.

Argument evaluation may be lazy, but under `warn` or `error` every value needed to test uniformity in a non-entry-empty read unit must be evaluated. Laziness must not change representative values, diagnostics, RNG keys, or any other observable result.

### Entry-empty division units

Piecewise boundaries, nested grouping, and explicit input structure can produce entry-empty division units. They remain present in division and partition-scope structures and may contain significant explicit child units, but they contain no representative value.

The segmentation-reset rule preserves explicit entry-empty atoms rather than treating every entry-empty partition as atomless. Blocking and striding likewise preserve and block explicit entry-empty atoms. They skip a nonliteral argument read only for an atomless partition, where the argument cannot affect the result, and produce one entry-empty segment containing zero atoms there. Reverse and shuffle preserve segment boundaries, including entry-empty segments. Sort does likewise when valid, but still rejects every entry-empty subject atom.

`(…)` promotes every entry-empty segment to a distinct entry-empty partition. At greater parenthesis depth, an entry-empty atom has no promoted descendants below a missing latent level; other non-entry-empty branches in the same partition scope still evaluate normally. `[(…)]` turns every current entry-empty segment into an entry-empty atom carrying that segment's previous atomization, then places all newly created atoms in one segment spanning the body partition. If its body later produces no atoms, exit produces one entry-empty segment containing zero atoms. Explicit piecewise structure may preserve multiple entry-empty child partitions, segments, or atoms.

A representative read over an entry-empty unit is skipped when its result cannot affect values or surviving structure outside that unit and cannot affect the unit's own surviving structure. No runtime option validation, uniformity diagnostic, or RNG draw is performed for the skipped read; source that is invalid independently of runtime entry-emptiness remains invalid. When the result is required to determine surviving structure, the read is not skipped and absence of a representative is an error.

Under sampling and extent semantics:

- an entry-empty sampling unit supplies no representative, so nothing is read from it and nothing is broadcast into it;
- entry-empty sampling units count toward ramp length and position;
- a count-like aggregator counts an entry-empty sampling unit as a structural unit;
- an entry-empty sampling unit contributes `0` to a sum-like aggregator;
- a random 0-ary producer makes no draw for an entry-empty sampling unit;
- an entry-empty extent has no entries through which to broadcast its aggregate.

Positional atom selection is based on atom count. A point resequence index is invalid in an atomless partition but may select an explicit entry-empty atom. Sorting instead requires every subject atom to be non-entry-empty because an entry-empty atom has no representative key.

## Functions

A **function** is a built-in capital letter (from the function registry of the active domain) or a helper function (a `.`-prefixed capital). Coord extractors (lowercase coord letters) are not considered functions — they are described separately in _Coord extractors_.

A capital the active domain's function registry does not define is a compile-time error, as is a reference to a helper callable that no enclosing helper scope binds.

### Surface syntax

A function appears postfix. Its general form is

```
function:semantic-options;call-site-id;sampling-level,extent-level:
```

where:

- `function` is one built-in capital or a `.`-prefixed helper function;
- `semantic-options` is the function-declared comma-separated row of scalar option values;
- `call-site-id` optionally overrides the automatically derived call-site ID for this function application. Under the **call-site ID contract**, its source form is an integer literal, which may carry a trailing `'`, and its value after ordinary domain evaluation must be finite, an exact integer, nonnegative, representable by `count_dtype`, and exactly representable by `value_dtype`, so that no two distinctly-written IDs collide through rounding. Every construct accepting an ID row uses this contract;
- `sampling-level` is an optional division-level number literal from entry level `-inf` through partition level `2`;
- `extent-level` is an optional division-level number literal in that same range, accepted only by functions whose registry contract supports it;
- one trailing `'` may optionally follow the complete function form and is applied after the function result.

Rows are separated by `;`. The semantic row is first, the call-site ID row second, and the sampling/extent row third. Trailing blank rows may be omitted. To provide the third row while leaving earlier rows blank, retain their separators: `I:;;1:` samples identity at segment level, and `P:;;0,2:` aggregates atom samples within each partition.

Each level literal is evaluated under the active domain, including postfix negation, and must produce `-inf` or an exact integer no greater than `2`. There is no lower finite bound because latent atomization is arbitrarily deep. A function registry entry declares support for neither parameter, sampling only, or sampling and extent, and supplies defaults for its supported parameters. An omitted third row or a blank slot within it uses the corresponding registry default, so `P:;;,1:` uses `P`'s default sampling level while explicitly selecting segment extent. A blank slot without a declared default is invalid. The effective levels must satisfy `sampling ≤ extent ≤ 2` when extent is supported. Extent cannot be supplied to a function that supports only sampling. Array level `+inf` is intentionally unavailable for sampling and extent; array-resolved inputs may still broadcast into every supported unit.

A semantic option may be a literal or, where declared, a delimiter-free scalar expression: one containing no `:`, `,`, or `;` outside a nested delimited primary, whose matching delimiters shield the option-row delimiters within it. A complete option-row group therefore opens at its `:` and closes at the first later `:` that no nested delimited primary shields, and every `;` and `,` between them is a row or slot separator. All ordinary option contracts still apply. Blank slots use declared defaults or are invalid. Each semantic-option contract declares a default read level from entry through partition. Its **effective read level** is the coarser, numerically greater, of that declared level and the call's actual sampling level. Extent does not change semantic-option read levels.

Semantic options are supplied positionally: the `n`th slot of the semantic row supplies the function's `n`th declared option, and there is no name-based supply form. A row of `n` commas has `n+1` slots, so a trailing comma adds a blank one; a row of zero characters is the sole exception and supplies no slots at all. Slots beyond the declared count are invalid. A declared option with no corresponding slot, and one whose slot is blank, take the declared default, and are invalid without one.

A wholly blank row is therefore legal exactly when every declared option has a default. It keeps working as the positional placeholder in forms such as `I:;;0:`, where `I` declares no options, and it is invalid for `T:;;0:`, where `T`'s required `y` has no default.

Where this specification names a built-in's options by writing the name in its slot, as in `X:octaves,:` for `X`'s first option, that name identifies the option for reference and is not source syntax. An in-source helper's option names are instead declared identifiers bound in its body, but helper calls supply them positionally in the same way.

Nonliteral semantic options are evaluated against the pre-call subject, including for 0-ary functions. They are positionally recontextualized onto that subject's division, then representative-read at their effective levels. The global representative-read policy applies.

An in-source helper callable may declare ordinary semantic-option parameters, as described under _Helper syntax_, but no further rows. Its call may supply a call-site ID in the second row; the third row is unavailable to it, since it neither declares level parameters nor accepts them at a call. Its semantic options are read at entry level, and are expanded and analyzed at the call site.

Row positions are the same for every option-bearing construct. A non-function construct defines only the rows its contract names; the earlier separators are still written, and rows it does not define are unavailable. Thus `~:;1:` and `[0,+,+]:;2:` carry a call-site ID in the second row and do not acquire function sampling semantics, while a registered binary operator carries whatever rows its registry entry declares.

The function is applied to the value immediately to its left, called its **subject**:

```
value F                         — defaults for all rows
value F:o0,o1:                  — semantic options
value F:o0,,o2:                 — a blank semantic slot uses its declared default
value F:o0;id:                  — semantic option and call-site ID
value I:;;0:                    — atom-representative identity collapse
value P:;;1/0',1:               — aggregate entry samples per segment
value F'                        — negate F's output
```

Here `F` stands for a hypothetical function declaring the options shown, rather than the Color function of that letter.

Application is by juxtaposition; there are no parentheses around the subject.

### Reading direction

In a postfix juxtaposition like `value A D H`, the leftmost element comes first and each subsequent application component is applied to whatever the running result is at that point. So `value A D H` is `H(D(A(value)))` in conventional notation. Application components have the same tight precedence and associate left to right.

### Arity and input replacement

Each built-in function registry entry declares fixed arity, accepted and output kinds, its ordered semantic-option contracts, segmentation effect, supported third-row parameters and their defaults, and coordinate behavior where applicable.

Every expression has an input flowing through it. A built-in 0-ary function ignores the current values and kind while retaining length, partition scope, division, and input predecessor. Every 0-ary producer outputs scalar values at its sampling level; its declared segmentation effect then preserves or resets segmentation.

An in-source helper defined without a named subject is an implicit-subject helper. Its expanded body is evaluated against the call site's ambient input and may depend on it.

An entry-empty sampling unit has no representative and no entries, so nothing can be read from it and nothing can be broadcast into it. Whether such a unit is nevertheless counted — whether it occupies a position, contributes to a length, or increments a structural total — is part of each function's contract and is stated with that function.

A **pointwise 1-ary function** has default sampling level `-inf` (entry). At sampling level `L`, it reads the subject representative of every non-entry-empty level-`L` unit, applies its core logic to that sample, and broadcasts the result through the unit. A componentwise function maps scalar to scalar; core lifts it over a vector's base coords to map vector to vector. Vector-native functions declare kinds explicitly. At default entry sampling, pointwise functions preserve maximal value detail. An explicit coarser sampling level intentionally forgets finer distinctions.

An **ordinary 0-ary producer** has default sampling level `0` (current atom). It produces one scalar per non-entry-empty sampling unit and broadcasts through that unit; a random producer therefore makes no draw for an entry-empty unit.

A **linear-ramp producer** accepts sampling and extent, defaulting to atom sampling and partition extent. Within each extent unit it enumerates sampling units in current order, produces one scalar ramp value per sampling unit, broadcasts it through that unit, and restarts for the next extent. Entry-empty units are counted: each occupies a position and contributes to its extent's length, though the value generated for it has no entries to broadcast into. A domain's ramp formula derives its values from the sampling-unit count and position, both of which enter `value_dtype` arithmetic as described under _Numerical dtypes_.

An **aggregator** accepts sampling and extent, also defaulting to atom sampling and partition extent. Within each extent it consumes one representative from each non-entry-empty sampling unit, or counts the units structurally for a count-like function, then broadcasts one aggregate result through the extent. An entry-empty sampling unit contributes no representative, so it contributes `0` to a sum-like aggregator; a count-like aggregator counts it, because it is a unit. An entry-empty extent has no entries through which to broadcast its aggregate, so that aggregate is unobservable.

Sampling and extent affect value evaluation, not structure. They never change partitioning, segmentation, current atomization, or latent atomization by themselves. Their selected units may be anywhere from entries through partitions, including arbitrarily deep latent levels. A function's separately registered segmentation effect still applies after its value computation.

### Function organization

For organizational purposes, this specification groups functions into the following descriptive categories:

- **Pointwise 1-ary** — subject-consuming logic applied at a configurable sampling level; supports sampling only.
- **Aggregator 1-ary** — combines samples within independently evaluated extents; supports sampling and extent.
- **Ordinary 0-ary producer** — produces one scalar per sampling unit; supports sampling only.
- **Linear-ramp 0-ary producer** — produces an ordered scalar sequence over sampling units and resets per extent; supports sampling and extent.

A 1-ary function additionally declares its **coordinate behavior**:

- **Componentwise** — supplies scalar-to-scalar logic. Core lifts it componentwise over vectors in the active space's base coord system, producing a vector.
- **Vector-native** — consumes or produces the vector as a whole and declares input and output kinds explicitly.

These categories are not defined by Iris core and need not be represented in a domain's function registry. They summarize the sampling, extent, and resolution semantics specified for the individual functions; they do not determine those semantics. Coordinate behavior independently determines how scalar logic acts on vectors.

## Number literals as values and scaling

Number literals (possibly negated) have three contextually determined roles:

- A literal occupying an argument position is interpreted by that position's argument contract instead of either value/scaling role.
- Otherwise, a literal with an application predecessor in the same term is a **scaling literal**: it applies the active domain's scaling binding to the running value and the literal's numeric value. A preceding `\` remains within the same term and therefore supplies an application predecessor.
- Otherwise, it is a **value literal**: it stands for its numeric value and replaces the input values.

A value literal produces an array with the same length and division as its input, replacing every entry with the literal's value. The resulting value is static and array-resolved.

Every domain supplies scaling semantics for scalar and vector subjects. Scaling preserves value kind and array division. A vector subject is scaled componentwise in the active vector space's base coord system. The scaling binding supplies only the numeric result: it is separate from the registered binary `*` operator and does not inherit that operator's segmentation effect or require `*` to be bound. Core `nan` propagation applies before the domain scaling logic.

For example, in `something[5P]`, the value literal `5` first fills an array with the same division as `something` after entry into `[…]`. `P` then sums one representative `5` from every atom in each partition, rather than summing a single `5`. With ordinary one-entry atoms, the result in each partition is `5 × partition_atom_count`, broadcast throughout that partition.

For example:

- `5` standalone — the scalar value literal 5.
- `(5)` — a grouping whose body is the scalar value literal 5.
- `K 2` — apply the linspace ramp `K`, then scale the result by 2. Equivalent in value terms to `2 * K`.
- `value S 3 G` — apply `S` to `value`, scale by 3, apply `G`.
- `value\5` — scale `value` by 5 because `\` joins unit terms within one term.
- `value\\5` — replace every entry of `value` with 5 because `\\` begins a new unit expression and therefore a new term.
- `value + 5\2` — the binary right operand is a new term: it starts with value literal 5 and then scales that value by 2, so the expression is `value + 10`.
- `value^5` — the `5` is the rotation's postfix argument, not a scaling literal.
- `.a5` and `a'5` — scale the preceding helper value or negated coord value by 5.
- `value\(5)` and `value\{5}` — the literal begins the nested grouping's own term as a value literal, so either grouping replaces every input entry with 5.

Two adjacent number literals cannot juxtapose freely as separate primaries: `x^34` parses the `34` as a single integer literal (so "rotate `x` by 34"). To express "rotate by 3, then scale by 4," use a `\` between them: `x^3\4`.

A value literal may itself be followed by application components: `5 K` parses as "value literal 5, then `K` applied." Because `K` is a 0-ary linspace producer and ignores the current values, the result is `K`'s linspace ramp.

## Coord extractors

A **coord extractor** is a lowercase coord letter used postfix on a value. It extracts the named coord from each vector in the subject value's vector array, producing a scalar array with the same division.

- `v a` — extract coord `a` from each vector in `v`.
- `v a'` — extract coord `a`, then negate.

A coord extractor is not a function (it is not registered in the function registry). It is kept syntactically distinct so that the spec's notion of "function" stays tightly scoped to entries in the function registry.

Any coord from any coord system in the currently active vector space, and any derived readable coord registered for that space, can be extracted from a vector. For a coord letter present in multiple assignable systems, the earliest registered system containing that letter supplies the extraction mapping. The runtime applies that coord-system mapping or the uniquely registered derived-coord computation as needed.

A coord extractor's subject may be scalar. It then follows the subject's input lineage to the nearest vector layer and extracts there.

The bare or `_`-suffixed lowercase name on the left-hand side of an assignment (e.g. `{a = expr}` or `{a_ = expr}`) is not a coord extractor — it is the assignment target. The parser distinguishes the two by the presence of `=`.

### Input lineage

Except for lineage roots, every evaluated value has one **input predecessor**, forming a linear **input lineage**. Unless stated otherwise, a result's predecessor is the input against which it was evaluated. Coord extraction on a scalar follows predecessors to the nearest vector layer. Extraction stops there even if the requested coord or assignment version is unavailable; it never skips that layer for an older one.

- A postfix result's predecessor is its subject. A built-in 0-ary function uses its pre-call subject despite ignoring that subject's values and kind.
- Both operands of a binary operator receive the same incoming input, and the result's predecessor is that common input rather than either operand result.
- A scalar helper reference uses the lineage at its reference site. A vector helper reference introduces a vector layer containing the helper's value.
- The transformer input and the generator's virtual all-`nan` input are vector lineage roots. Scalar-to-vector broadcasting also introduces an ordinary vector layer.

An ordinary vector layer permits bare coord extraction, including mapping to another coord system in its vector space, but has no `_`-suffixed assignment versions. Coord-assignment layers impose the additional lookup rules in _Coord assignment_.

## Operations

This section describes the postfix operations that act on a value flowing through an expression. Grouping operators are covered separately under _Grouping operators_; they too are postfix operations but warrant separate treatment.

As a value flows through postfix operations, it tracks division state continuously. Segmentation determines whether a fixed-level operation acts on a partition or independently within each segment. Atomization determines the units indexed, sorted, shuffled, rotated, blocked, or selected by a resequence. These operations have the fixed division behavior defined below.

For a postfix operation, the value on the left is its subject, in the sense defined under _Surface syntax_, and an explicit value on the right is its **postfix argument**. A postfix argument is a primary unless the operation explicitly permits a full expression, as piecewise markers do. The subject is evaluated first; a nonliteral postfix argument is then evaluated with the completed subject as its implicit input. The operation consumes the subject and the selected argument representatives. This is different from a binary operator: its left and right operands are both evaluated against the binary expression's incoming input, and the completed left operand does not become the right operand's implicit input.

A postfix operation is not a binary operator, even when it has both a left-hand subject and an explicit right-hand argument.

Function application and all postfix operations have the same tight precedence and associate left to right. For example, with scalar coord extractor `r`, `r#I5` parses as `(r#I)5`: `I` is the blocking argument and `5` subsequently scales the operation result. To use `I5` as one compound argument, group it with the segmentation-transparent `{…}` operator, as in `r#{I5}`.

Unless stated otherwise, scalar expressions used as postfix arguments may have any value resolution. The operation reads them at its declared read level, and the global representative-read policy governs any representative collapse. Each argument contract defines its own numeric validity rules.

### Sort keys

`!k` sorts ascending by key `k`. Syntactically, `k` may be any primary; semantically, it must evaluate to a scalar, and every current subject atom must be non-entry-empty. A trailing `'` belongs greedily to the primary, so, in active `ok<>` space, `!{a}'` sorts by `{a}'`. `!k'` sorts by the domain-transformed key; in Color this is descending because Color binds `'` to numeric negation. Multi-letter sort-key distribution (e.g. `!ab` meaning `!a!b`) is not supported — each sort is a separate `!k`.

The key is evaluated against the completed subject. When it is a delimited primary, an implicit-input reference inside its body resolves to that subject.

The key expression's temporary division is discarded under _Argument-result recontextualization_. After its per-entry values adopt the subject's division, the sort reads one representative key from each subject atom.

Vector values cannot be used as keys; vectors have no canonical coord ordering, so lexicographic vector sorts are not a concept in Iris.

Keys use IEEE numeric comparisons and tie exactly when `x == y`, so signed zeros tie. Every representative key must be non-`nan`; infinities are allowed. If any key is `nan`, sorting fails before any atoms are reordered or tie segments are formed. This error is unconditional and is not affected by the NaN-output policy. If the compiler can prove that a sort key will be `nan`, compilation fails; otherwise the compilation result checks the keys at runtime.

Sorting has fixed division behavior: it stably sorts atoms independently within each segment of the subject. Ties preserve pre-existing atom order. After sorting by `k`, each pre-existing segment is further subdivided into `k`-tie segments. An atomless partition has no atoms to reorder and no keys to read, so it sorts vacuously and keeps its existing segments.

`!` binds tightly: `x ! a .B` parses as `(x ! a) .B`. To sort by `a .B`, write `x !{a.B}`. For readability's sake it is recommended to use `x ! a \ .B` over the equivalent `x ! a .B`.

### Key-run segmentation

`#!k` resets each partition to one spanning segment, then evaluates `k` under the sort-key contract. Without reordering atoms, it segments each partition into maximal contiguous runs of equal representative keys. All key behavior, including errors and equality, is inherited from sort. An atomless partition yields one entry-empty segment containing zero atoms.

### Per-segment ops

Two nonidentity operations do not use a `!` prefix and apply per-segment by default:

- `@` — reverse current order.
- `~` — a uniform random permutation of the current atoms, sampled independently for each segment using the core RNG service. Accepts an explicit call-site ID override in its second row under the call-site ID contract, as in `~:;1:`.

The empty implicit-input reference is the corresponding identity: it preserves current order and division without performing an operation.

Stable sorts and `~` both respect segment boundaries when applied per-segment.

### Blocking and striding

**Blocking** and **striding** operations redefine segmentation, ignoring prior segmentation:

- `#n` — consecutive blocks of `n` atoms.
- `#/n` — equivalent to `#k`, where `k = partition_atom_count / n`.
- `$n` — reorders atoms in strided blocks: in Python notation, `atoms[0::n]`, `atoms[1::n]`, …, `atoms[n-1::n]`, concatenated.
- `$/n` — equivalent to `$k`, where `k = partition_atom_count / n`.

In these forms, `n` may be any scalar primary. A nonliteral primary is evaluated against the completed subject and is partition-read. Whether literal or read at runtime, its value must be finite, positive, exactly integral, and representable by `count_dtype`; otherwise the operation fails. In all forms, the partition's atom count must be divisible by `n`. An atomless partition skips a nonliteral read and yields one entry-empty segment containing zero atoms. An entry-empty partition containing explicit entry-empty atoms follows the ordinary argument and divisibility rules because its structure depends on `n`.

**Interblock** variants combine blocking with an atomizing operation over the block list: `#~n` ≡ `#n[(~)]` (**block shuffle**); `#@n` ≡ `#n[(@)]` (**block reverse**); same for `$`.

`#n` and `$/n` produce blocks of `n` atoms; `#/n` and `$n` produce `n` blocks. For `$`, `n` is the stride, so `$n` draws its blocks from consecutive runs of `n` atoms and produces blocks of `N/n`. For the slash forms, requiring the atom count to be divisible by `n` is the same as requiring the derived `k` to be an integer.

Interblock variants accept the same `n`. Block shuffles also accept a call-site ID row before it under the call-site ID contract, as in `#~:;1:n` and `$~:;1:n`.

### Rotation

`^n` **rotates** by an integer literal `n`; positive values rotate left and negative values rotate right. After domain evaluation, an integer-literal amount must be finite and exactly integral. A fraction or decimal literal, including either `.f` or `0.f` spelling, is interpreted as a ratio of the partition's atom count through `offset`. The postfix argument may instead be any scalar primary. Every argument, including a literal with postfix negation, is first evaluated under the active domain. A nonliteral primary is evaluated against the completed subject, is partition-read, and is likewise interpreted through `offset`, regardless of whether its runtime value happens to be integral.

Rotation deliberately differs from signed-literal positions. For a partition containing `N>0` atoms, an integer-literal amount is reduced modulo `N` without using the inexact-index policy. A ratio `q` rotates by `offset(q, N)` atoms, reduced modulo `N`. Finite values outside `[−1, 1]` wrap repeatedly. An atomless partition is never rotated: no amount is read, no modulo is taken, and its atom order is unchanged.

Because the interpretation follows the argument's source form, extracting a rotation amount into a helper changes what it means, while extracting the rotation itself does not:

- `x^4` rotates by four atoms. `{.R=^4,x.R}` also rotates by four, because the helper function's body expands at the call site with `4` still written as an integer literal.
- `{.x=4,x^.x}` rotates by zero. A helper-value reference is a nonliteral primary, so the amount becomes `offset(4, N) = 4N`, which reduces modulo `N` to nothing. `x^{4}` behaves the same way, for the same reason.

To rotate by a runtime-computed number of atoms rather than a ratio, divide by the atom count so that `offset` recovers it: `x^{.k./C}` rotates by `.k` atoms, since `C` counts the partition's atoms. This idiom needs a bound division operator and is therefore unavailable in a domain that does not provide one. It also takes the ordinary `value_dtype` path rather than the exact one, so the product `offset` forms from the divided value and the atom count need not be exactly integral; under `inexact_index_policy = error` the rotation fails instead of rounding back to `.k`.

Rotation resets segmentation to one segment spanning the partition. (Per-segment rotation is achieved with `(^…)`.)

### Piecewise

A **piecewise body**, which may be used as the body of `[…]`, any generalized parenthesis grouping, or `[(…)]`, has the form

```
expr_0 ; n_1 ; expr_1 ; n_2 ; … ; n_k ; expr_k
```

Each of the `k + 1` expressions occupies a **piecewise slot**, and the slots are separated by `k` markers. A piecewise body therefore has an odd number of components, alternating slot and marker and beginning and ending with a slot; a body such as `[a;b;c;d]`, which ends with a marker, is invalid. Within every partition of the current partition scope, the markers divide that parent partition into contiguous child partitions. For a given slot, the child partitions from all parent partitions together form the partition scope of the slot expression; this scope may therefore be disconnected. Each slot expression must preserve the entry count of each of its child partitions. After all slots have been evaluated, the child partitions are recombined in order within each parent partition.

After in-source helper-callable expansion, if every slot is scalar-valued, the piecewise result is scalar-valued. If any slot is vector-valued, the result is vector-valued in the vector space enclosing the piecewise body grouping. Before recombination, vector-valued slots are represented in that enclosing vector space and scalar-valued slots are broadcast to its base coord system. Slots therefore need not originate in the same vector space. For example, `[r=1,g=0,b=0;1/2;K]` broadcasts the second slot's scalar `K` into the enclosing vector space.

Each `n_i` is a cumulative prefix endpoint in atom coordinates: `expr_i` operates on the slice beginning at atom index `n_i` (inclusive) and ending at atom index `n_(i+1)` (exclusive) in each parent partition. The first slot begins at atom index 0, and the trailing slot ends at the end of that partition. Inside `[(…)]`, these coordinates count the atoms newly created from the input segments on entry.

Each marker may be a numeric-literal primary or a scalar expression. Within each parent partition, every nonliteral marker expression is evaluated independently against the same subject for that partition — the completed subject as projected on entry to the enclosing grouping — before any slot body is evaluated. Marker expressions are partition-read; the global representative-read policy governs representative collapse.

A literal marker is domain-evaluated and then uses its signed-literal position for the parent partition's atom count `N`.

A nonliteral marker always uses the signed-ratio position for its value and `N`, regardless of whether that value happens to be integral. A literal marker `3` is therefore the absolute atom index 3, while a nonliteral marker evaluating to `3` is `offset(3, N)`, which clamps to the end of the partition.

Each literal marker's signed-literal position is eventually linear in the parent partition's atom count. Writing that position as `c × N + d` with `0 <= c <= 1` gives four **position forms**, each with its own pair:

| Literal marker               | `(c, d)`     |
| ---------------------------- | ------------ |
| integer `n >= 0`             | `(0, n)`     |
| integer `n < 0`              | `(1, n)`     |
| fraction or decimal `q >= 0` | `(q, 0)`     |
| fraction or decimal `q < 0`  | `(1 + q, 0)` |

Taken in source order, the literal markers of one piecewise body must be nondecreasing under the lexicographic order on these pairs, and a body whose literal markers decrease under it is rejected at compile time. A nonliteral marker has no source form and is exempt, and it does not relax the requirement on a pair of literal markers it separates. The _Design rationale_ appendix explains why this check compares source forms rather than computed positions.

All marker forms are computed separately per parent partition, clamped to `[0, partition_atom_count]`, and then checked for nondecreasing order. A decrease is unconditionally invalid: compilation fails when statically provable and otherwise evaluation fails at runtime. Equal adjacent boundaries are valid and make the intervening slot empty. The resulting possibly empty slices add segmentation as specified by the enclosing grouping.

An empty slot is an implicit-input reference and returns its child partition unchanged.

Under generalized parentheses, the piecewise body is evaluated independently inside every unit promoted at that depth.

Examples:

- In active `ok<>` space, `[!a;3;@]` on an input with six one-entry atoms applies `!a` to the first three atoms and reverses the last three.
- `[K1;1/3;K2;2/3;K3]` is three thirds: a ramp scaled by 1, a ramp scaled by 2, and a ramp scaled by 3.

### Resequencing

A **resequence** body produces a new array by selecting current atoms by index. Its comma-separated components are **resequence elements**, each a primary, a slice whose endpoints are primaries or omitted, or one of the two random forms below; a resequence body never contains a compound expression, and helper definitions may not precede one (see _What can go inside each grouping or wrap_). Its grouping determines the partitions and atom set over which selection runs:

- `[reseq]` — select atoms within each partition;
- `(reseq)` — select atoms independently within each segment;
- a depth-`d` parenthesis grouping for `d≥2` — select exposed level-`1-d` atoms independently within every promoted level-`2-d` unit;
- `[(reseq)]` — first turn current segments into carried atoms, then select those atoms within each partition.

The element forms are:

- Integer point index: `0`, `3`, `1'` after ordinary domain evaluation.
- Fractional point index: `1/2`, `.5`.
- Nonliteral point index: any scalar primary; it is partition-read and must produce a finite ratio `q` in `[0,1)`. Its position is `offset(q, N)` for the current input atom count `N`.
- Slice: `start:stop`, with either endpoint optional. Endpoints are drawn from the same three forms as point indices, so a nonliteral endpoint is any scalar primary. A nonliteral endpoint is partition-read and may produce any finite scalar `q`; it uses the clamped-ratio position for the current input atom count `N`. After Iris endpoint computation, the slice selects `atoms[start:stop]` with Python semantics: `start` is inclusive, `stop` is exclusive, the stride is `+1`, omitted endpoints default to `0` and `N`, and `start >= stop` selects no atoms.
- `*` — a uniformly random index with replacement. Each `*` is an independent uniform draw.
- `+` — a uniformly random complementary index without replacement.

Before random selection, every nonrandom element is computed. The `+` pool is `[0, input_atom_count)` minus the union of indices selected by every nonrandom point or slice element elsewhere in the body; `*` elements do not constrain it. Plus positions are filled left to right by uniform draws from the remaining pool and fail if the pool is exhausted. Collectively, `k` occurrences of `+` form a uniform random sample without replacement of size `k` from the complementary pool.

`*` and `+` may be used only as point-index elements and are invalid in an atomless partition. Neither carries option rows of its own; an ID row written after the closing delimiter, as in `[0,+,+]:;2:`, belongs to the resequence as a whole.

Within a resequence body, every `:` that no nested delimited primary encloses is a slice separator, and each element contains at most one. An option row therefore cannot be written at body level, and an element needing one is wrapped: `[{A:3:},]` selects the atom that `A` with option `3` indexes, and `[{A:2:}:{B:3:}]` slices between two option-bearing endpoints. Here `A` and `B` stand for hypothetical functions declaring the options shown, rather than the Color functions of those letters. This keeps `:` locally readable inside a resequence and needs no lookahead to decide whether a row opened.

### Position argument interpretation

Every literal index or endpoint is evaluated under the active domain and then uses its signed-literal position for the current input atom count `N`.

In Color, whose postfix negation is arithmetic, `1'` therefore computes `-1` and selects the final point. In Digits, `1'` computes `9` and selects point 9 if it exists; `4'` computes `6`. Structural slots do not inspect whether a negative or positive result came from postfix syntax. Point indices are never clamped; slice endpoints are clamped to `[0,N]` after computation.

A nonliteral point index is always ratio-based and must lie in `[0,1)` before conversion. The resulting `offset(q, N)` must still be a valid point index, so rounding a permitted ratio to `N` is an error rather than an implicit clamp. A nonliteral value of `1` is rejected by the ratio contract; it is not a special spelling for the final atom.

A nonliteral slice endpoint instead accepts any finite scalar and uses the clamped-ratio position. Nonliteral slice endpoints are therefore start-relative rather than end-relative. `nan` and either infinity are invalid before clamping.

Every nonliteral index or endpoint is evaluated against the completed resequence subject before selection begins, recontextualized to its current partitions, and representative-read under the global policy.

Every point index must lie in `[0, N-1]`; an atomless partition admits no point index. Entry-empty partitions containing explicit entry-empty atoms remain indexable by atom position. Repetition is permitted and unreferenced atoms are dropped, but every resequence must preserve entry count independently in each partition of its input partition scope. Because atoms may carry unequal entry counts, output atom count may differ from input atom count. Static mismatches reject compilation; otherwise runtime validation applies.

For example, `(.4:.6,:.4,.6:)` selects, independently within each segment, the middle fifth, then the first two fifths, then the last two fifths. Whenever index computation succeeds, the three slices cover every input atom exactly once, so the resequence is a permutation. Because the surrounding `(…)` has already promoted each segment to a partition, a nonliteral argument in such a body is partition-read against that segment rather than against the enclosing partition.

In a permuter context, every output-contributing resequence must additionally produce a provenance bijection of input entry occurrences independently within each relevant partition. Resequences used only to compute control values need not satisfy that condition.

A resequence cannot be the direct body of a piecewise slot: `[2,1,3;1/2;]` is invalid, while `[[2,1,3];1/2;]` is valid.

A resequence may carry a call-site ID override under the call-site ID contract, such as `[0,+,+]:;2:`.

Disambiguation: `[X]` and `(X)` are expression groupings. A resequence whose sole element is a point index requires a trailing comma: `[1,]`, `[*,]`, or `[+,]`. A sole slice element needs none, because `:` is not an expression operator and `[0:3]`, `[:2]`, and `[:]` therefore have no competing parse; the trailing comma remains permitted, so `[0:3,]` is also valid. Multi-element resequences are unambiguous, and a trailing comma is permitted there too without adding an element, so `[0,1,]` selects the same two atoms as `[0,1]`.

### Chain operators

- `\` joins **unit terms** into **terms** (higher precedence; sequential apply).
- `\\` joins **unit expressions** into **expressions** (lower precedence; sequential apply across full unit expressions).

See _Operator precedence_ for the full precedence ladder relative to binary operators. Their segmentation effects are supplied by the active domain's chain segmentation profile; precedence and sequential value flow remain core semantics.

## Grouping operators

The grouping operators differ in array-division behavior as defined under _Array division_. This section covers their other roles.

### `{…}`

`{…}` is a segmentation-transparent grouping. Its body can be a compound expression or a coord-assignment block. `value{expr}` evaluates the body against `value`; when no value appears immediately to the left, the grouping consumes the implicit input of the enclosing expression.

Empty `{}` is identity. It returns its input values and division unchanged, including when that input is the implicit all-`nan` input supplied during generator compilation.

### `[…]`

Grouping that forgets segmentation on entry. Its body may contain a piecewise body consisting of compound-expression or coord-assignment slots, or it may contain a resequence. It consumes the value immediately to its left when one is present and otherwise consumes the implicit input. On exit, segmentation created inside body slots is discarded. Piecewise child slices become the only result segments; without piecewise markers, each partition has one spanning segment.

Empty `[]` preserves values and resets every partition to one spanning segment.

### `(…)`

The first member of the generalized parenthesis family. It promotes each input segment to a body partition while retaining the current atoms. Its body may contain a piecewise body consisting of compound-expression or coord-assignment slots, or it may contain a resequence. It consumes the value immediately to its left when one is present and otherwise consumes the implicit input.

Empty `()` is value and division identity.

### Generalized parenthesis grouping

For every positive depth `d`, `P_d(E)` denotes one grouping of depth `d`. `P_1(E)` is the ordinary `(E)`, `P_2(E)` is `((E))`, and so on. The concrete syntax uses parentheses directly; `P_d` is specification notation only.

At a source position beginning a run of `(`, the grouping depth is the greatest `d` for which `d` consecutive opening parentheses and their `d` consecutive closing parentheses delimit one syntactically complete body accepted at that position. The body is then parsed recursively. Thus `(((E)))` is one `P_3` grouping; `((E)+F)` has an outer `P_1`; and `((((E))+F))` has an outer `P_2` whose body contains `P_2(E)`. This rule resolves the alternative decompositions of a contiguous parenthesis run.

On entry, `P_d` promotes every unit at level `2-d` to its own body partition and exposes the atomization at level `1-d` as that partition's current atoms. Each promoted partition begins with one spanning segment. For `d=1`, the promoted units are input segments and the exposed atoms are current atoms. For `d=2`, every current atom becomes a partition and its first latent atomization becomes current. For `d=3`, every first latent atom becomes a partition and its second latent atomization becomes current. The rule continues through the implicit singleton tail, so no finite depth is invalid merely because the input omitted that much explicit restoration shape. An entry-empty atom contributes no promoted descendants below its missing tail.

Body evaluation is ordinary evaluation at the projected division. Structural operations move complete exposed atoms with their deeper restoration shapes. Piecewise markers divide each promoted partition independently and count the exposed atoms. A resequence body selects the exposed atoms independently within every promoted partition and produces one body segment there. Sampling and extent may address any supported level in that body, including still-deeper latent levels.

Promoting zero units yields an empty body partition scope. Body value evaluation and RNG draws do not occur there, and operations over an empty scope complete vacuously rather than failing: a sort succeeds trivially, because there are no atoms to reorder and no keys to evaluate. Source that is invalid independently of runtime structure remains invalid, and exit restores the original unit unchanged.

Exit **re-encapsulates**; it does not roll values or structure back. For `d=1`, the temporary partitioning is removed and all body partition and segment refinements become result segmentation, as before. For `d≥2`, every resulting body segment becomes one replacement atom at promoted level `2-d`; the segment's current body atoms, in their resulting order and with their resulting deeper shapes, become that replacement atom's level-`1-d` latent atomization. The ordered replacement atoms replace the original promoted unit, and unchanged ancestors are rebuilt around them. Child partitions created by piecewise contribute their segments in child order. Entry-empty body segments therefore become explicit entry-empty replacement atoms. Each original promoted unit's total entry count remains fixed, but its atom count, entry-span subdivision, and restoration shape may change.

For example, this input has one current atom containing two first-latent atoms, each of which contains two entries:

```
input:
ten(abc): [({{123 456} {789 012}})]

on entry to ((…)):
ten(abc): [({123 456} {789 012})]
```

The promoted current atom is now a body partition and its two first-latent atoms are the body's current atoms. Inside `((@))`, `@` reverses those atoms. Exit makes one replacement current atom because the body still has one segment:

```
after @ in the body:
ten(abc): [({789 012} {123 456})]

after exit:
ten(abc): [({{789 012} {123 456}})]
```

Inside `((#1))`, `#1` instead makes one body segment around each exposed atom. Exit therefore makes two replacement current atoms:

```
body after #1:
ten(abc): [({123 456}) ({789 012})]

after exit:
ten(abc): [({{123 456}} {{789 012}})]
```

The `((#1))` result is not congruent with the one-current-atom input. That is intentional: "undo on exit" means undo the temporary level projection, not restore the incoming layout.

Piecewise behaves the same way. On input `ten(abc): [({{123 234} {345 456} {567 678}})]`, `((;1;@))` makes the first latent atom one child slice and reverses the other two in a second child slice. It exits as `ten(abc): [({{123 234}} {{567 678} {345 456}})]`: two current atoms whose latent atomizations correspond to the two child slices.

A resequence uses the same projection. On that input, `((2,1,0))` reverses the three exposed first-latent atoms within the promoted current atom and exits as `ten(abc): [({{567 678} {345 456} {123 234}})]`.

Nested generalized parenthesis depths compose at the level they expose: a depth-`b` grouping evaluated directly on the division that entered a depth-`a` body exposes the same level as depth `a+b-1` relative to the outer input. This is not an unconditional equivalence after intervening structural changes. In particular, an inner depth-one grouping promotes the body's current segments, so a preceding segmentation change determines its promoted units; `((#1(@)))` does not make the inner `@` behave like direct `((@))`.

In `((((E))+F))`, no such change intervenes before `E`, so `E` experiences the same net projection as direct `(((E)))`, although its textual parentheses are visually deeper, while `F` experiences only the outer `((…))` projection. Textually adjacent parentheses that form one grouping under the parsing rule above do not by themselves establish distinct nesting.

The syntax does not provide a corresponding `[[…]]` family for climbing to enclosing partition levels. Latent atomization is value-carried local structure, whereas a partition is an evaluation-isolation and branch-ownership boundary. Inside arbitrarily nested piecewise slots, climbing would require access to sibling partitions that are being evaluated independently and would make recombination ownership ambiguous. Partitions therefore remain hard upward boundaries.

### Square/parenthesis ambiguity

At depth one, recognition of the atomizing `[(…)]` operator takes precedence over parsing an ordinary square grouping whose sole body is one parenthesis grouping. Thus `[(E)]` is atomizing around `E`, not ordinary `[…]` around `(E)`. To request the latter, write `[{(E)}]`; the braces create an explicit ordinary-square body boundary. This depth-one tie-break also resolves forms such as `[((E)F)]` as atomizing around `(E)F`.

The token sequence consisting of an ordinary square grouping whose sole complete body is a depth-two-or-greater parenthesis grouping has two complete parses: ordinary `[…]` around `P_d(E)`, or atomizing `[(…)]` around `P_(d-1)(E)`. Iris rejects exactly this dual-complete-parse form as a syntax error; the _Design rationale_ appendix records why rejection is preferred to a tie-break here. Thus `[((E))]`, `[(((E)))]`, and deeper exact equivalents are invalid.

The depth-two-or-greater restriction is syntactic and does not reject a mere `[((` prefix. `[((E))F]`, `[((E))+F]`, `[((A))+((B))]`, and the depth-one-tie-broken `[((E)F)]` are valid. Braces select otherwise conflicting layers: `[{((E))}]` is ordinary square grouping containing `((E))`, while `[({(E)})]` is atomizing grouping containing `(E)`. An unterminated sequence such as `[((((E))))` is rejected for incomplete grouping independently of this ambiguity rule.

### `[(…)]` atomizing grouping

`[(…)]` is a distinct grouping operator, not a literal `[…]` surrounding `(…)`. It structurally atomizes the segments present at its own entry point.

On entry, each current segment becomes one current atom carrying:

- every entry value of that segment unchanged;
- its restoration shape: the segment's previous atoms and their recursively latent atomizations.

All newly created atoms in each partition are placed into one segment spanning that partition. No representative is automatically selected and no value is broadcast. An entry-empty segment becomes an entry-empty atom.

Inside the body, atom-based operations such as blocking, striding, sorting, rotation, shuffle, and resequencing act on those carried atoms. Moving an atom moves its complete entry span and restoration shape as one structural unit. Default ramps and random 0-ary producers produce one value per current atom and broadcast it through the carried entries; pointwise 1-ary functions remain entrywise unless a coarser sampling level is explicitly selected.

The body may be an ordinary or piecewise compound expression, a coord-assignment body, or a resequence as otherwise permitted. Piecewise markers count the newly created atoms. Atomizing groupings may nest; every layer adds a latent atomization to the restoration shape.

Branches that produce values with surviving ragged layouts are joined according to _Atom layouts and value joins_. Equal-sized atoms make many independent permutations congruent, but equal size is not required when the full restoration shapes still agree. Incompatible layouts fail rather than choosing one branch's structure arbitrarily.

On exit, every current output atom becomes one segment at its current position by restoring its latent atomization around its current entry values. Reordered structures therefore follow the reordered values; duplicated atoms restore duplicated structures; dropped atoms restore nothing. If an entry-empty partition has no output atoms, exit creates one entry-empty segment containing zero atoms. Entry-count preservation still applies independently within each partition.

An empty `[(…)]` performs only this structural atomize-and-restore round trip. It is value identity and division identity, apart from faithfully carrying any explicit structural distinctions through the body. Representative collapse is requested explicitly with a sampled function such as `I:;;0:` inside the body.

### What can go inside each grouping or wrap

A single grouping body, wrap body, or piecewise slot cannot mix a coord-assignment list with an ordinary expression. To do both, chain groupings: `x{a_=a+1}{S G}`. Any of them may start with helper definitions before either kind of body, within each slot if piecewise is allowed; helper definitions are not allowed before a resequence body.

A delimited primary cannot straddle a piecewise body's semicolon operators.

## Implicit-input reference

Every expression is evaluated against an input. An empty expression slot denotes the input value to the enclosing expression; this is the **implicit-input reference**.

A binary operator may omit exactly one operand only when its result is immediately enclosed by a grouping operator, a vector-space wrap (closed or open, including the root wrap), a piecewise slot, or a piecewise marker; helper definitions preceding the expression do not break this immediacy. A definition or assignment right-hand side, a delimiter-free semantic-option expression, and a delimiter-free helper option default each supply such an enclosure as well, so `{.x=+4}`, `T:+4:`, `[a;+1;b]`, and `.x.F:.o=+1:=expr` are valid. A required postfix argument may not be omitted. A chain operator needs no corresponding rule: the productions in _Expression syntax_ make an empty chain component underivable.

Constructor coord-assignment bodies and their right-hand sides are the exception: their entering value has been discarded and is unavailable through the implicit-input reference. Input-independent forms, including literals, built-in 0-ary producers, helper-value references, and previously assigned coordinates, remain usable.

Constructor validity is determined by static input-dependency analysis after in-source helper-callable expansion, not by textual evaluation order. A value-producing path is valid only if it begins from an input-independent form or a previously completed coord. A postfix component inherits the dependency of its subject unless it ignores and replaces that subject. The two operands of a binary operator are checked independently because they branch from the same unavailable input; an input-independent left operand does not establish an input for an empty right operand. Helper-value definitions preceding a constructor in the same compound expression are checked at their definition sites under the constructor's unavailable-input rule. Thus `{.x=,h=.x}` is invalid because `.x` requires the discarded entering value. In-source helper-callable bodies, explicit option expressions, and defaults are checked under the same rules as directly written source at that call site.

Examples:

- `something{.x=,.xH}` — inside the `{}`, the helper `.x` is defined as the implicit input, i.e. the value flowing into the block. Subsequent uses of `.x` reference that frozen snapshot.
- `{+4}` — inside the `{}`, the expression starts with `+`. The left operand of `+` is empty (= input); the right operand is `4`. So `{+4}` adds 4 to the input.
- Empty slot inside a piecewise body — returns the input flowing through that slot's scope.

At the outermost level, the compilation mode supplies the input. A transformer or permuter uses the caller's vector array. A generator uses a virtual vector array whose every base coord is `nan` and whose length is the caller's requested output length.

Only the input to the enclosing expression is accessible through the implicit-input reference. To use an ancestor's input deeper inside, first capture it with a helper value.

## Coord assignment

A **coord assignment** block is either a constructor, containing only bare (no `_`-postfixes) targets, or an updater, containing only `_`-suffixed targets. The two forms cannot mix, even across different coords. Each right-hand side must be scalar-valued and evaluates to a 1-D coord array; vector-valued right-hand sides are invalid. There must be at least one registered coord-name tuple in the active vector space that contains every target letter; the earliest matching tuple selects the target system. Assignments and preceding helper definitions evaluate left-to-right, and helpers may not be redefined.

### Constructor coord assignment

A constructor coord assignment acts as a vector-valued 0-ary function. It ignores the entering values and kind while retaining length, partition scope, active vector-space context, incoming division, and structural layout during right-hand-side evaluation. Combining the completed coords resets segmentation.

All coords in the selected target system begin as `nan`; assignments replace them and unassigned coords remain `nan`. Every constructor target may appear only once. For example, `{r=K,r=J}` is invalid.

Although the entering value is unavailable, the partially constructed vector is the ambient lineage layer for every RHS. An input-independent form such as a literal, built-in 0-ary producer, or helper reference begins from that layer. A bare coord extractor may read a previously completed target-system assignment.

Completed bare assignments are available to later right-hand sides. A bare coord not yet assigned is unavailable, including within its own assignment. The partial vector cannot be mapped for cross-coord-system extraction; an explicit ordinary vector helper can still be mapped.

Every completed coord must be layout-neutral or congruent with the other completed coords. Their common restoration shape becomes the constructor result layout before the assignment segmentation reset.

Examples:

- `{r=K,g=r,b=g}` is valid.
- `{r=g,g=K}` is invalid because `g` is not yet assigned.
- `{r=K,g=h}` is invalid because `h` would require mapping the partial vector.
- `{r=.v h,g=.v s,b=.v v}` is valid when `.v` is a vector helper.
- `{r=}` is invalid because constructor input is unavailable.

### Updater coord assignment

An updater coord assignment acts as a vector-to-vector 1-ary function. It requires vector input, broadcasting a scalar subject in the active vector space when necessary. It preserves an original input-vector snapshot, incoming division, and structural layout while its right-hand sides are evaluated; combining completed and retained coords then resets segmentation.

When bare coord extraction reaches the updater assignment layer, it reads the original snapshot, including coords obtained by mapping that snapshot to another coord system. An intervening ordinary vector lineage layer still takes precedence. Completed suffixed versions are added incrementally and may be read by later right-hand sides in the same block, including nested expressions. They are not carried by the block result.

For each coord, say coord `c`, targets begin at `c_`, continue without gaps, and occur in textual order. Each exact target appears once; self-reference and forward reference are invalid. The longest completed version supplies an assigned output coord, while every unassigned coord retains its original input value.

All completed assigned coords and all retained original coords participate in one multiway layout join. Every non-layout-neutral value must have a congruent restoration shape. The vector result inherits that common layout and then applies the assignment segmentation reset.

For example, in `{r_=r2,g_=r_+g}`, bare `r` and `g` come from the original updater snapshot and `r_` comes from the assignment frame. In `{r_=K,g_=.v r S r_}`, lookup of `r_` reaches the ordinary vector layer introduced by `.v` and fails there rather than falling back to the updater frame.

The updater operates in the coord system selected by its target letters and registration order. Its original input is mapped into that system once on entry, and the result is mapped back to the surrounding representation once on exit.

## Helpers

**Helpers** are like what other programming languages call variables. An **in-source helper** is defined by Iris source; a **domain-supplied helper** comes from the active domain instead. Both are `.`-prefixed, lexically scoped, and shadowable. The important distinction is between a helper fixed where it is defined and one re-evaluated wherever it is used:

- A **helper value** has its value evaluated at the definition site, and subsequent references reference that locked value.
- A **helper function** is named by a dot-prefixed capital and takes a subject, either implicitly or through a declared parameter.
- A **helper operator** is named by a dotted reserved operator token such as `.+` and takes a left and a right operand.

A **helper callable** is a helper function or a helper operator. An in-source one has a body, evaluated at each call site using that site's ambient context rather than once at its definition site.

### Helper syntax

In-source helper definitions appear at the beginning of a compound expression, before its main expression content. A **helper scope** is a grouping body, a vector-space wrap body (closed or open, including the root wrap), or a piecewise slot; the domain scope is the outermost helper scope and encloses every other. A definition binds its name in its own helper scope, cannot be redefined there, and must precede every use.

Forms:

- `.v=expr` — helper value.
- `.F=expr` — implicit-subject helper with no semantic options.
- `.F:.x,.y=default:=expr` — implicit-subject helper with semantic-option parameters.
- `.x.F=expr` — explicit-subject helper with subject parameter `.x`.
- `.x.F:.o=default:=expr` — explicit-subject helper with a semantic option.
- `.l.op.r=expr` — helper operator, where `.op` is a dotted reserved operator token such as `.+` or `.*`.
- `.l.op:.o=default:.r=expr` — helper operator declaring an option row. The row follows the operator token and precedes the right-operand parameter, so a call places it in the same position: `A.+:5:B`. The body's implicit-input reference resolves to the incoming input both operands receive.

The built-in binary-division token `./` cannot be declared or shadowed as a helper operator.

An in-source helper callable declares first-row semantic-option parameters and nothing else. The call-site ID row is never declared, because it has one fixed meaning; a call may still supply an ID through the ordinary override mechanism, written where the option row goes, so `A.+:5;7:B` passes an ID to a helper operator. The third row is unavailable in both directions: it declares no level parameters, and a third row written at its call is invalid. A helper body's own calls carry their own levels, written in the body. The _Design rationale_ appendix records the alternatives that were considered here and why none was adopted.

Ordinary option declarations are comma-separated dot-lowercase names. A name alone is required; `name=default` supplies a delimiter-free scalar default. Every parameter name one helper definition declares — its subject or operand parameters together with its option parameters — must be distinct. Defaults use definition-site lexical names and call-site ambient context. A default may reference the subject parameter of an explicit-subject helper, which is the call-site subject it is evaluated against anyway. It may not reference any option parameter of the same helper, the operand parameters of a binary-operator helper, or the helper itself, because none of those is bound when defaults are evaluated.

Every such option parameter is read at entry level `-inf`. At a call, option expressions and defaults are evaluated against the same completed pre-call subject — for a binary-operator helper, against the incoming input both operands receive — then recontextualized onto that value's division and representative-read entrywise. The resulting values are bound as locked helper values. The global representative-read policy applies to these option reads. Calls use ordinary syntax, for example `value.F:.25:` or `value.F:.25;7:`.

A reference resolves in the innermost enclosing helper scope that binds its name, and definitions may reference earlier definitions in the same scope. A definition's own name is not in scope in its right-hand side, so it can neither self-reference nor read the binding it shadows. Shadowing another in-source or domain-supplied helper definition is allowed, but discouraged for the in-source case.

### Helper values

Helper values appear as lowercase letters prefixed by `.`. A helper-value definition freezes its per-entry values over every partition in its definition partition scope.

At each reference, every partition in the current partition scope corresponds to exactly one partition in the definition partition scope from which it was formed. Grouping and piecewise evaluation preserve this correspondence, including for entry-empty partitions. A current partition's entry span is contained within its corresponding definition partition's entry span. The reference positionally selects the frozen entries corresponding to each current partition's entry span, then adopts the division of the ambient input. The helper expression is not reevaluated, and any random values sampled by its definition remain frozen. Helper values are fixed to positions in their definition partitions, not attached to entries that later move through those positions; reordering the running value does not apply the same reordering to a previously defined helper value. Its resolution is the coarsest uniformity guarantee established for the adopted division.

Inside `[(…)]`, this recontextualization adopts the current ragged body division without an automatic representative collapse. A helper value can therefore be referenced inside a piecewise slot or differently divided child without creating a length mismatch; if its layout survives into a value join, the ordinary congruence or layout-neutrality rules apply.

Examples:

- In the coord-assignment block `{.x=R, h=.x, s=R, v=1}`, `.x` is defined as a helper value sampled randomly, then referenced for `h`.
- Compound expression: `{.x=R, .x 2}` defines `.x`, then returns `.x` scaled by 2.
- `{.x=K,.x~\.x}` returns the original unshuffled ramp from the second `.x` reference; the shuffle applies only to the running value.

Compound expressions can occupy piecewise slots; for example, `[.x=R,.xD;1/2;K]` defines and uses `.x` in the first slot. Coord-assignment bodies can also occupy slots: `[.x=R,h=.x,s=1,v=1;1/2;r=K,g=K,b=K]` constructs complete vectors separately in two sections.

### Helper callables

In-source helper-callable definitions combine two kinds of scope.

Helper names are lexically scoped and resolve against the definition-site environment. A helper value `.x` declared at the call site is therefore invisible to the helper callable unless passed as an argument. This is conventional lexical scope and matches how identifiers behave in any function-defining language.

The **ambient context** is dynamically scoped. Iris source carries a body of implicit context that is not named by any identifier — it is read from the surrounding evaluation state. This includes:

- The current partition scope and array division (an implicit-subject helper function whose body uses `K` without any nesting produces ramps over the atoms of each call-site partition).
  - That includes the current segmentation (a helper-callable body that uses `@` on a helper argument reverses according to the call-site segmentation of the value for that helper parameter).
- The implicit-input reference: an empty slot inside a helper-callable body resolves against the call site's input at the position the body is inlined.
- The active vector space and coord system (a helper-callable body that reads coord letter `a` reads it from the call site's active vector space).
- The ordered call-site ID path used to form RNG keys (see _Call-site keys and core RNG service_).

When a helper callable is invoked, its body sees the ambient context of the call site, not the definition site. Equivalently, you can think of every in-source helper callable as having a hidden additional parameter — the ambient context — that is automatically supplied by the caller. The helper-callable body reads from that hidden parameter, and any reference to context-dependent constructs resolves against it. The resulting analysis is identical regardless of whether the implementation actually inlines the body or emits a function call in the generated code; that choice affects only emitted-code size and JIT compilation time, not language semantics.

Helper-callable subject, operand, and option parameters are bound in the call site's ambient partition scope and division. Their value kind and resolution are analyzed after expansion, so one helper callable may be valid for calls with different value kinds or resolutions.

### Domain-supplied helpers

A domain may supply helpers of either kind in the **domain scope**, ordered as the domain registers them. A definition the program never references has no effect on that program.

A domain-supplied helper value is an ordinary helper value whose definition site is program entry, outside the root wrap. Each execution evaluates it against the compilation mode's supplied input, under the division that input carries at the API boundary and in a vector space the domain names for that definition, then freezes the result; that input's partitions are its definition partition scope, and _Helper values_ governs it from there. It need not be constant, so a domain can supply a ramp over the input's partitions as readily as a fixed color.

A domain-supplied helper callable is a domain registry entry. For every purpose in this specification a domain-supplied helper function is a registered function and a domain-supplied helper operator is a registered binary operator, and the domain declares each exactly as it declares one named by a capital letter or by a reserved operator symbol. Being a helper is purely lexical: the entry is named with a `.` identifier, lives in the domain scope, and can be shadowed. The in-source restrictions, in particular the unavailability of the third row, do not apply.

## Expression syntax

Iris source is built from **primaries**, **unit terms**, **terms**, **unit expressions**, **expressions**, and the output-tail open-wrap form. Every expression receives an implicit input and produces an array value.

- A **primary** is a self-delimiting value form usable in postfix-argument slots: a number literal, helper value, coord extractor, complete built-in or helper-function token group, or delimited primary. A primary may carry a single trailing postfix negation marker.
- A **delimited primary** is a primary written between matching opening and closing delimiters: a grouping operator or a closed vector-space wrap. The category is syntactic only; its two members differ in division and conversion behavior as _Array division_ and _Vector-space wrap_ define.
- An **application component** is one form in postfix juxtaposition: a value literal, helper-value reference, function, coord extractor, scaling literal, delimited primary, or postfix operation. A postfix negation marker belongs to the completed primary it follows rather than forming a separate application component.
- A **unit term** is a juxtaposed sequence of application components evaluated left to right. A component that needs a subject consumes the running value; when no earlier component supplies one, it consumes the term's implicit input.
- A **term** is one or more `\`-joined unit terms.
- A **unit expression** is one or more terms joined by binary operators.
- An **expression** is zero or more `\\`-joined unit expressions. An empty expression is the implicit-input reference.
- A **compound expression** is an expression optionally preceded by helper definitions. When at least one helper definition precedes it, that main expression cannot be empty.
- An **open vector-space wrap** is an expression-tail form legal only on the unique output-tail chain described under _Vector-space wrap_. It is not a primary and cannot be embedded in a branch that later recombines or returns through a closed construct.

Emptiness is admitted at the expression level only. Every production below an expression is nonempty, so an empty chain component is underivable rather than merely prohibited. The omitted binary operand described under _Implicit-input reference_ is a stated exception to these productions rather than a derivation from them, and that section's restrictions on chain components and on required postfix arguments continue to apply.

To complete these productions, an expression in output-tail position may end in an open vector-space wrap: a unit term in that position may take one as its final juxtaposed component, and a term or expression may take one as its final `\`- or `\\`-joined component. Such an expression may instead consist solely of an open wrap, which is not empty, so a preceding helper definition remains legal: `s<ok<N` and `s<.x=K,ok<.x` are both well-formed. The open wrap consumes the running value when it follows an application or chain component, otherwise it consumes the enclosing expression's implicit input; its body is the remainder of the source. Thus `s<K\ok<N` and `s<{K}ok<N` both have derivations, while an open wrap remains unavailable to a binary operand or closed construct.

A **binary operator** is infix and evaluates both operands against the same incoming input. The **reserved binary-operator symbols** are `+`, `-`, `*`, `./`, `//`, `%`, `**`, `&`, and `|`; a domain may bind any subset. A registry entry may declare ordered semantic-option contracts and third-row support exactly as a function registry entry does, so a bound operator can carry option rows; the rows follow the operator token and precede the right operand, as in `A+:5:B`, matching the helper-operator position. A domain is expected, but not required, to give an operator's third-row options meanings analogous to sampling and extent; this document calls them the sampling and extent options either way. A helper operator is invoked with its dotted token, for example `A.+B`, while `A+B` always invokes the domain binding. The dotted operator inherits the precedence and associativity of its undotted symbol. A dotted token is formed by prefixing the reserved symbol with `.`, giving exactly `.+`, `.-`, `.*`, `.//`, `.%`, `.**`, `.&`, and `.|`. `./` is the exception: its dotted form would have to be `../`, which is not a token, so it has no dotted form and cannot be declared or shadowed as a helper operator.

Before combination, vector operands are mapped into the active vector space and a scalar is broadcast when the other operand is vector. Values and surviving atom layouts are combined according to _Atom layouts and value joins_. A vector result is tagged with the active vector space; a scalar result has no vector-space tag.

A nonliteral postfix argument differs from a binary operand: it is evaluated after its subject and receives that completed subject as implicit input, then undergoes argument-result recontextualization.

A delimited primary consumes the value immediately to its left when present and otherwise consumes the enclosing expression's implicit input. The required root wrap receives the compilation mode's supplied input.

### Operator precedence

The full precedence ladder under regular expression contexts (e.g. function-option-specification context is excluded), high → low:

```
function juxtaposition / postfix-ops    (within a unit term; equal precedence, left-associative)
\                                       (term-level chain)
**                                      (right-associative)
* ./ // %
+ -
&
|
\\                                      (expression-level chain)
=                                       (definition and assignment, not an operator)
,                                       (within a compound expression)
;                                       (piecewise separator)
```

Within the binary operator block, all are left-associative except `**`, which is right-associative; `&` binds tighter than `|`.

`=` appears on the ladder to place a definition or assignment right-hand side, which may contain `\\` and ends at the next `,` or `;` at the same nesting depth, or at the closing delimiter of the enclosing construct. It is definition and assignment syntax rather than an operator, so it has no associativity and `a=b=c` is not a form.

To reiterate in another way: the chain operators `\` and `\\` bracket the binary operators on both sides:

- `\` is tighter than every binary operator. Unit terms are first joined by `\` into terms; the binary operators then combine terms into unit expressions. So in `A \ B + C \ D`, the term `A \ B` and the term `C \ D` are formed first, and `+` then combines them into a unit expression.
- `\\` is looser than every binary operator. Binary operators first combine terms into unit expressions; `\\` then chains those unit expressions.

Grouping overrides this precedence as usual.

## Compilation APIs

Three top-level compile entry points return compilation-result objects. The execution shapes below describe each result's semantic inputs and output; they do not require the result itself to be callable or prescribe the concrete Python method used to execute it.

Every compilation result reports the same two things about length, described here because all three modes share them. A **static length constraint** is a length requirement that follows from the source and the compile settings alone, with no runtime value. The inexact-index policy participates, because it is fixed at code generation: a ratio position that must be exactly integral under `error` constrains length, and the same position under `allow` does not. A requirement that turns on a value not known until execution is not a static length constraint. Both derive from exactly these. For a transformer or permuter, each is stated against an input carrying the default division, which is the common case of passing an array without attached division data.

The first is a metadata structure, `length_guarantee`, with fields `minimum` and `step`. The lengths `minimum`, `minimum + step`, `minimum + 2 × step`, and so on each satisfy every static length constraint. `step` is the least positive integer for which some such `minimum` exists, and `minimum` is then the least one for that `step`. It is a sufficient condition and not a necessary one: a length outside the progression may still be valid, since marker clamping can admit shorter lengths and lengths off the step. The structure is `None` when no progression qualifies, and an implementation may also leave it `None` whenever it cannot establish one, so a value is a guarantee and `None` is not a claim that no progression exists.

The second is the query `assess_length(n: int) → invalid | indeterminate | valid`, which answers for one length rather than a class. An unrepresentable or negative `n` is `invalid`. Otherwise, `invalid` means length validity is statically disproved, `valid` means every length-dependent constraint is statically guaranteed, and `indeterminate` means neither, which is the answer whenever a constraint turns on values not known until execution. For a result with multiple accepted input-space specializations, the same claims must hold for all of them; a mixed result is `indeterminate`. Runtime errors unrelated to length or division cardinality remain possible after `valid`. _Length summary_ collects how the two differ per mode and why neither replaces the other.

### `compile_generator` — 0-ary

Execution shape: `(length: int, rng_key: int) → vector_array`.

The source must begin with a named root wrap, such as `s<…`. Empty-name wraps are invalid anywhere in a generator. Compilation supplies its body with a virtual vector array whose base coords are all `nan` in the named space and whose length is the caller's requested `length`.

The root wrap and any later named open wrap form the output-tail chain. The innermost open wrap selects the final output space. A vector result is returned tagged with that space; a scalar result is broadcast there.

`length` must be nonnegative and representable by `count_dtype`; zero is allowed. Every expression preserves partition entry count, so output length equals requested length. Neither answer carries a division caveat for a generator: the virtual input always has the default division and a caller cannot supply another.

Compilation-result metadata: `length_guarantee : {minimum: int, step: int} | None`; `output_vector_space`, a registered vector-space name.

### `compile_transformer` — 1-ary

Execution shape: `(input_array: vector_array, rng_key: int) → vector_array`.

The input is a vector array (which carries a vector space tag) with optionally attached division data; omission attaches the default at the API boundary. Its length must be representable by `count_dtype`, and its attached division must be count-representable. Source must begin with a root wrap:

- `<…` uses the original runtime input space without entry conversion;
- `name<…` maps each accepted input specialization into `name` on entry.

Compilation validates the source independently for every registered input vector space. Specializations for which coords, mappings, function contracts, or other space-dependent requirements fail are omitted. Compilation fails if no specialization remains. Executing the transformer compilation result with an unsupported tag fails before evaluation.

The innermost open wrap on the output-tail chain determines output tagging. An empty-name innermost wrap means `same_as_input`; a named one means that fixed space. Closed wraps remain temporary conversion boundaries.

Every expression preserves partition entry count, so output length equals input length. Under the default division that `length_guarantee` and `assess_length` both assume, one atom holds one entry, so a constraint on atom count is a constraint on length.

For example, `<#2` gives a `length_guarantee` of `{minimum: 0, step: 2}`, and `assess_length(3)` is `invalid`, because a default-division input of length `3` has three current atoms. The same source still accepts a length-`3` array whose attached division gives one partition two atoms with entry counts `1` and `2`, which is why neither answer is a promise about a division the caller supplies.

Compilation-result metadata:

- `length_guarantee : {minimum: int, step: int} | None`;
- `output_vector_space` — a registered vector-space name, or `same_as_input`;
- `accepted_input_vector_spaces` — the registered tag set for which specialization succeeded.

`length_guarantee` gives one answer across all accepted specializations. Static length constraints do not depend on the input vector space, and every specialization of one compilation shares a domain and one set of compile settings, so the specializations cannot disagree.

### `compile_permuter` — permutation-only

Execution shape: `(input_array: vector_array, rng_key: int) → (int_array, division)`.

Source must begin with the empty-name root wrap `<…`. A named root wrap or named open output-tail wrap is invalid because a permuter must return occurrences from the original runtime input space.

The semantic pass enforces **unchanged-entry provenance**. The **candidate output** is the value the source produces under ordinary transformer evaluation, before permuter validation. Every candidate output entry carries the identity of exactly one input entry occurrence, and the output provenance mapping must be a bijection.

The `int_array` returned by execution is one-dimensional, has `count_dtype`, has the same length as the input, and contains global original entry indices in `[0, N)`. The returned division is the candidate output's final division. Input division and input-length validity follow transformer rules, including count-representability.

An expression is **output-contributing** when its values flow into candidate output entries. An argument expression is **control-only** when its numeric results are consumed by the argument contract rather than entering those entries; structural effects caused by those results do not make the expression output-contributing.

The provenance criterion distinguishes occurrences even when values repeat, are `nan`, or are signed zeros. Because output-contributing closed-wrap round-trip error is explicitly ignored, value equality is not required. Without such a round trip, a positional comparison of equivalent-transformer values against `input_array.values[idx]`, pairing `nan` with `nan`, is a useful weaker test. The equivalent transformer's division must equal the returned division.

Output-contributing value changes are invalid. Core structural constructs are non-value-changing exactly while they preserve each carried entry value; other core constructs are value-changing. In-source helper status follows its expanded body. For domain-supplied value operations:

- a bound binary operator is always value-changing;
- a vector-space mapping whose result survives to output is always value-changing;
- the mapping pair of a closed vector-space wrap is always non-value-changing as long as the inside expression is non-value-changing; thus this ignores round-trip floating-point error;
- every other operation declares a value-changing flag, independent of its options.

A postfix-negation marker uses the postfix-negation binding's declared value-changing flag.

Value-changing operations remain legal in control-only paths. Every output-contributing resequence must produce a provenance permutation independently within its partition scope. Inside `[(…)]` or generalized parentheses, multi-entry atoms move with their complete restoration shapes, but final validation is over input entry occurrences.

A compile-time proof may omit runtime validation. Otherwise the compilation result validates the final provenance bijection during execution. Division follows ordinary output evaluation and is returned alongside that index array. The transformer specialization model also applies: `accepted_input_vector_spaces` contains the input tags for which all control reads and mappings are valid.

Compilation-result metadata:

- `length_guarantee : {minimum: int, step: int} | None`;
- `accepted_input_vector_spaces`.

### `classify_source`

Takes Iris source and returns the valid classifications drawn from `{Generator, Transformer, Permuter}` under the supplied compile settings.

Generator validity requires a named root wrap and rejects empty-name wraps. Transformer validity requires a root wrap and succeeds when at least one registered input-space specialization is valid. Permuter validity requires an empty-name root wrap, unchanged-entry provenance, and permutation validation; therefore Permuter implies Transformer. The implication survives the transformer-only NaN-output policy because a permuter's output values are input entry values, which cannot be statically proven to be all-`nan`.

The classification result may include accepted input-space specialization metadata for Transformer and Permuter.

### Length summary

`length_guarantee` and `assess_length` are both described under _Compilation APIs_. They differ per mode only in what they answer against:

| API         | Input and output length | Static-constraint scope                         |
| ----------- | ----------------------- | ----------------------------------------------- |
| Generator   | caller's `length`       | exact; virtual input is always default-division |
| Transformer | input-array length      | holds only for default-division inputs          |
| Permuter    | input-array length      | holds only for default-division inputs          |

The guarantee and `assess_length` are complementary rather than redundant, because the guarantee expresses one arithmetic progression and the valid lengths need not form one. They depart from it in two ways that a progression cannot absorb:

- Clamping can leave short lengths valid below the `minimum` or off the `step`. `[;3;#2]` needs `N - 3` to be even once a partition holds more than three atoms, giving a `minimum` of `1` and a `step` of `2`, but `0` and `2` are valid as well, because there the marker clamps to the atom count and the second slot receives nothing.
- The valid lengths can be too few to form a progression at all, leaving `length_guarantee` as `None` while `assess_length` still answers exactly for each length. `[5,:5]` selects atom `5` and then atoms `[0,5)`, so it holds at exactly six atoms and nowhere else.

A piecewise body adds no length constraint through the ordering check when all its literal markers use the same position form, because each form is monotone in its own value at every `N`, and the source-form requirement under _Piecewise_ has already required those markers to be nondecreasing. Boundaries drawn from different forms can cross at some lengths and not others: `[a;3;b;1/2;c]` fixes its first boundary at atom `3` while the second tracks `N`, so under `inexact_index_policy = allow` the two are nondecreasing only for `N = 0` and `N >= 6`, while under `error` the odd lengths fail the conversion before the ordering check runs; and `[a;3;b;1';c]` compiles but is valid only at `N = 0` and `N >= 4`.

Setting `inexact_index_policy = error` narrows the gap sharply. When every ratio position in a source is a direct structural fraction, no surviving conversion rounds, so the constraints reduce to linear congruences and thresholds: past some length the valid lengths are exactly one progression, and `length_guarantee` is complete as well as sufficient from its `minimum` onward, or only finitely many lengths are valid and it is `None`. Rounding under `allow` or `warn` can leave a union of progressions instead, and a decimal literal reaches the conversion through `value_dtype`, where integrality is a floating-point test rather than a divisibility one. The _Design rationale_ appendix derives both.

### Dtype parameters

Each compilation result has two dtypes set at code-generation time:

- `count_dtype` — integer type for counters, lengths, indices. Default `int64`.
- `value_dtype` — floating type for vector coordinates. Default `float64`.

The two are chosen independently, and a pairing whose `count_dtype` range exceeds its `value_dtype` exact-integer range is permitted. Where counts cross into `value_dtype` arithmetic, as listed under _Numerical dtypes_, counts beyond that exact range round.

These are not runtime arguments; choosing `float32`/`int32` produces a different compilation result.

### Inexact-index policy

Each compile entry point accepts one global **inexact-index policy**, `inexact_index_policy`, controlling every nonintegral product handled by _Ratio-to-count conversion_. The setting is one of:

- `allow` — apply Python ties-to-even rounding without a diagnostic.
- `warn` — emit a warning, then apply Python ties-to-even rounding.
- `error` — fail instead of using a rounded index.

The default is `allow`. If non-integrality is provable at compile time, `warn` warns during compilation and `error` rejects compilation. Otherwise the compilation result performs the corresponding runtime check. Where _Ratio-to-count conversion_ forms a `value_dtype` product, the test is applied to that product, so `error` rejects a product that is inexactly integral in that type rather than guaranteeing that the position is the one exact arithmetic would give; see the rounding described under _Numerical dtypes_. Where it instead forms the exact rational product of a direct structural fraction, integrality is decided exactly. Operation-specific modulo, clamping, and bounds rules are applied in the order stated by the operation. This policy does not govern block or stride arguments, which always require exact positive integers, or unconditional failures such as `nan`, infinity, `count_dtype` overflow, and absence of a required representative.

### Representative-read policy

Each compile entry point accepts one global compile-time `representative_read_policy` setting. It is one of `allow`, `warn`, or `error`, with the behavior defined in _Representative reads_; the default is `error`. It applies to all representative reads at every division level, controls emitted validation, and is not a runtime execution argument.

### NaN-output policy

The compile-time configuration for `compile_generator` and `compile_transformer` includes the NaN-output policy defined in _NaN values and output policy_. The policy controls compile-time diagnostics and emitted output validation; it is not a runtime execution argument. Executing a permuter compilation result returns indices and division rather than vector values and therefore has no NaN-output check, but its sort keys remain subject to the unconditional `nan` prohibition in _Sort keys_.

### Diagnostic surface

Three policies distinguish compile-time and runtime errors from warnings. The observable form of those diagnostics is outside this specification: exception types, warning categories, whether a warning is emitted once per compilation, per construct, per execution, or per offending division unit, the relative order of multiple diagnostics, and whether a diagnostic carries a source position are all implementation-defined, in the same way as the RNG algorithm and the environment registry's version-resolution API. What each policy accepts, warns about, and rejects is normative; how an implementation reports it is not.

## RNG

### Call-site keys and core RNG service

For each execution, Iris core derives one **RNG key** for every expanded random-using call site. The key is formed from the execution's `rng_key` and the ordered stream of call-site IDs along the expanded in-source-helper-call stack, ending with the random-using call site's own ID. A call-site ID is an implementation-defined stable syntactic hash unless source supplies an explicit ID satisfying the call-site ID contract in the call-site ID row, such as `R:;7:`. Each expanded call site uses its derived key across the complete array.

Core provides a deterministic RNG service for core random constructs and makes that service available to domain-defined random functions. Random results must not depend on evaluation order, caching, or parallel execution. The RNG algorithm, seeding and hashing details, distribution conversion, and shuffle algorithm are implementation-defined, subject to each construct's declared distribution and independence semantics. A counter-based generator such as SplitMix64 is one suitable implementation candidate but is not required.

### Reproducibility across executions

Exact random outputs are guaranteed only for the same implementation and bound environment versions, source, compile settings, inputs, and execution RNG key.

Iris defines no coherence or proportional-position correspondence between executions with different input or requested output lengths; changing the length may change every random result.

### Core and domain random behavior

Core defines the random behavior of its own constructs. In particular, `~` samples a uniform permutation independently within each segment, `*` elements make the independent uniform draws with replacement specified under _Resequencing_, and the `+` elements collectively form the uniform sample without replacement specified there. Interblock shuffles inherit the behavior of `~`.

A domain defines which registered functions use randomness and their function-specific behavior, such as distributions or randomly parameterized mappings. Those functions receive their call-site RNG key and use the core RNG service; the domain does not redefine the behavior of core random constructs.

Where a construct draws independently per division unit, distinct units must receive distinct keys, so that their draws are independent and reproducible for a given program and `rng_key`. Entry-empty sibling units are distinct units for this purpose whenever their draws can affect surviving structure. How a unit's key is derived is implementation-defined, so implementations agreeing on that requirement may still produce different values, as they already may under the implementation-defined hashing and distribution conversion.

## Domain binding

The Iris core language is **domain-agnostic**: it defines the grammar, expression syntax, array-division model, compilation APIs, and RNG service, all without committing to any specific vector spaces or function letters. A **domain** supplies the missing concrete pieces and is **bound** to the core to instantiate an **environment** in which actual Iris source compiles.

### What a domain supplies

A domain supplies:

- registered vector spaces and their names;
- ordered coord systems, coord tuples, and derived readable coords for each space;
- deterministic direct mappings between supported coord systems and vector spaces;
- a scaling binding defining the numeric effect of scaling literals on scalar and vector subjects;
- a postfix-negation binding defining scalar semantics and, when available, its exact-rational lift for direct structural fractions;
- a function registry assigning capital letters to functions, including arity, accepted and output kinds, coordinate behavior where applicable, segmentation effect, supported sampling/extent parameters, default sampling and extent levels, and semantic-option contracts;
- for every semantic option, its default/value domain, accepted source form, and default representative-read level;
- a binary-operator registry for any subset of the reserved binary-operator symbols, including elementwise semantics, `preserve_input` or `reset` segmentation effect, any ordered semantic-option contracts, and supported sampling and extent parameters with their defaults;
- a chain segmentation profile for `\` and `\\`;
- the value-changing flag used by permuter analysis for each domain-supplied value operation not fixed by core;
- the random behavior of domain functions, implemented using the core RNG service when randomness is required;
- the contents of the domain scope, as described under _Domain-supplied helpers_.

Sampling and extent behavior are core. Core also supplies call-site RNG keys and the RNG service used by core random constructs and made available to domain functions; the domain defines the random behavior of its functions.

### Core / domain boundary

What is core:

- Grammar (lexical structure, identifiers, number literals, the postfix negation marker, scaling-literal recognition, and the implicit-input reference).
- Array division (the unbounded level hierarchy, division units, entry spans, partitioning, segmentation, current and latent atomization, restoration shapes, implicit singleton tails, and atom-layout value joins).
- Grouping-operator semantics, including the square/parenthesis ambiguity rule.
- Sort keys, per-segment ops, blocking and striding, rotation, piecewise, resequencing, and chain syntax and precedence.
- NaN propagation, final-output validation, and the prohibition on `nan` sort keys.
- Function-call syntax (postfix application, semantic-option/call-site-ID/sampling-and-extent rows, postfix negation), representative reads, and sampling/extent mechanics.
- Coord extractor syntax and input lineage.
- Helpers (values, functions, operators), including helper scopes, the domain scope, and shadowing.
- Expression syntax and operator precedence.
- Tagged vector-array semantics, root/output-tail wraps, runtime input-space specialization, and compilation APIs.
- RNG-key construction, explicit call-site ID overrides, the RNG service, and the random behavior of core constructs.

What is domain:

- Which letters are functions, what they compute, their coordinate behavior, their segmentation effects, supported sampling/extent parameters and defaults, and semantic-option contracts.
- Which vector spaces exist and what their coord systems are.
- Coord-system and vector-space mappings.
- The numeric effects of scaling literals and postfix negation, any exact-rational lift of postfix negation, and configurable value-changing flags; core fixes their structural behavior and permuter exceptions.
- Which reserved binary-operator symbols are bound, what they compute, their segmentation effects, and any option and sampling/extent rows they carry.
- The segmentation effects of `\` and `\\`.
- Random behavior for domain functions.
- Which helper values and helper callables the domain scope holds.

### Binding and versioning

A bound environment pairs a specific core-language version with a specific domain version. The optional `:environment:` prefix identifies that binding. Core and domain versions may evolve independently; the environment registry resolves the string to both.

The concrete API by which a domain is described and registered to the implementation is outside the scope of this spec.

## Appendix: Color domain

### Standard color space `s<>`

Transfer-encoded sRGB, with nominal range `[0, 1]` per coord. Values are not clamped during processing or on output. The base coord system is `rgb`; alternate coord systems are `cmy`, `hsv`, and `htl`. The RGB, CMY, HSV, HSL, and derived-chroma formulas in this section operate on encoded sRGB values.

Coord letters:

| Letter | Meaning          | Coord systems               |
| ------ | ---------------- | --------------------------- |
| `r`    | red              | `rgb`                       |
| `g`    | green            | `rgb`                       |
| `b`    | blue             | `rgb`                       |
| `c`    | cyan             | `cmy`                       |
| `m`    | magenta          | `cmy`                       |
| `y`    | yellow           | `cmy`                       |
| `h`    | hue              | `hsv`, `htl`                |
| `s`    | saturation (HSV) | `hsv`                       |
| `v`    | value (HSV)      | `hsv`                       |
| `t`    | saturation (HSL) | `htl`                       |
| `l`    | lightness (HSL)  | `htl`                       |
| `o`    | chroma           | (read-only; not assignable) |

The HSL coord system is named `htl` (rather than the common `hsl`) and uses `t` for its saturation rather than `s`, because HSV's saturation and HSL's saturation are different quantities — both letters live in the standard color space simultaneously, so `s` and `t` had to be distinct letters. Chroma is `o` for the same kind of reason: `c` is cyan here.

The coord tuples are `rgb = (r, g, b)`, `cmy = (c, m, y)`, `hsv = (h, s, v)`, and `htl = (h, t, l)`. Chroma `o` is the read-only derived coord `max(r, g, b) - min(r, g, b)`; it is not an assignment target. The `max` and `min` operations in these formulas are NaN-propagating: if any input RGB coord is `nan`, both extrema, derived chroma, and every coord produced by either forward mapping are `nan`.

The `cmy` system is the componentwise complement of `rgb`, by the same formula in both directions:

```
c = 1 - r        r = 1 - c
m = 1 - g        g = 1 - m
y = 1 - b        b = 1 - y
```

For both `hsv` and `htl`, let `hi = max(r, g, b)`, `lo = min(r, g, b)`, and `o = hi - lo`. Hue is measured in turns and normalized to `[0, 1)`. When `o != 0`, define

```
h = (((g - b) / o) mod 6) / 6       if hi = r
    (((b - r) / o) + 2) / 6         otherwise, if hi = g
    (((r - g) / o) + 4) / 6         otherwise
```

The ordered cases above resolve ties deterministically. Equivalent tied cases have the same numeric result. When `o = 0`, `h = nan`.

The forward `rgb → hsv` mapping uses `v = hi` and `s = 0 if hi = 0 else o / hi`. The forward `rgb → htl` mapping uses `l = (hi + lo) / 2` and `t = 0 if o = 0 else o / (1 - abs(2l - 1))`.

For either inverse mapping, first compute the requested chroma `o`, `x = o * (1 - abs((6h mod 2) - 1))`, and the usual six hue sectors `(o,x,0)`, `(x,o,0)`, `(0,o,x)`, `(0,x,o)`, `(x,0,o)`, `(o,0,x)` selected by `floor(6h mod 6)`. For `hsv`, `o = v*s` and the offset added to all three sector coords is `v-o`. For `htl`, `o = (1 - abs(2l - 1))*t` and the offset is `l-o/2`. If `s = 0` or `t = 0`, the inverse returns `(v,v,v)` or `(l,l,l)` respectively without reading `h`; an achromatic `nan` hue therefore round-trips to defined base coords. If that achromatic bypass is not taken, a `nan` determining value or sector selector propagates to every dependent base coord.

These formulas use `value_dtype` IEEE operations outside the nominal coord ranges as well. They do not clamp or substitute alternate out-of-range conventions, so singular inputs may produce `nan` or infinity under the ordinary numeric rules.

The shared `h` coord is update-compatible between `hsv` and `htl` wherever both mappings are defined and round-trippable. Retaining either `(s,v)` or `(t,l)` retains the same chroma and RGB offset, so assigning only `h` produces the same base RGB vector apart from floating-point error. With registration order `rgb`, `cmy`, `hsv`, `htl`, an `h`-only assignment selects `hsv`.

### Subtractive standard color space `ss<>`

`ss<>` holds exactly the colors `s<>` holds, and every coord letter denotes the same quantity of the same color in both spaces. The two differ only in which coord system is the base — the triple that componentwise operations act on. `s<>` is based on `rgb`, so scaling, postfix negation, the bound binary operators, scalar broadcast, and the componentwise functions act on red, green, and blue. `ss<>` is based on `cmy`, so those same operations act on cyan, magenta, and yellow, which is what makes it subtractive. For example, `s<.y.5>` halves yellow's red and green coords and darkens it toward olive, while `ss<.y.5>` halves its yellow coord and lightens it toward white.

Both spaces register the same four coord systems, with the same coord tuples, the same formulas, the same nominal range, and the same derived chroma `o`. They differ only in which of `rgb` and `cmy` is registered first, and therefore in which of the two is the base:

- `s<>` registers `rgb` (base), then `cmy`, `hsv`, `htl`.
- `ss<>` registers `cmy` (base), then `rgb`, `hsv`, `htl`.

So `ss<>`'s `hsv` and `htl` are the HSV and HSL of the color's red, green, and blue coords, not of its cyan, magenta, and yellow coords read as though they were an RGB triple. `s<h>` and `ss<h>` read the same hue from the same color, and an `h`-only assignment selects `hsv` in either space.

The direct `s<> ↔ ss<>` mapping is exactly the `rgb ↔ cmy` coord-system mapping above, whose formula is its own inverse. Crossing that boundary therefore changes no coord reading, apart from floating-point error; it changes only which coords the operations named above act on. Inside `ss<>`, the fixed path between `cmy` and each of `hsv` and `htl`, and the derivation of `o`, run through `rgb`; the fixed paths from `ss<>` to `lin<>` and `ok<>` run through `s<>`.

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

The following registry is shared by `s<>`, `ss<>`, `lin<>`, and `ok<>`. Componentwise functions accept scalar or vector input and preserve kind unless stated otherwise.

The Color segmentation profile declares `preserve_subject` for every built-in function, `reset` for every bound binary operator, `preserve_running` for `\`, and `reset` for `\\`. No Color binary operator declares semantic options or third-row parameters, so each is written bare. The Color scaling binding uses non-trapping IEEE `value_dtype` multiplication for scalar subjects and componentwise for vector subjects.

Color binds postfix negation to IEEE `-x`; its exact-rational lift maps `a/b` to `-a/b`. It marks every configurable domain-supplied value operation as value-changing for permuter analysis.

Every semantic option accepts a number literal or delimiter-free scalar expression unless stated otherwise. Its effective read level is the coarser of the table's default read level and the call's sampling level. Option validation occurs at compile time when static and otherwise at runtime.

Semantic-option contracts:

| Option            | Required/default | Value domain                                                 | Default read level |
| ----------------- | ---------------- | ------------------------------------------------------------ | -----------------: |
| `B:p:`            | default `0.5`    | finite `[0,1]`                                               |       `-inf` entry |
| `Q:duty:`         | default `0.5`    | finite `[0,1]`                                               |       `-inf` entry |
| `W:rise:`         | default `0.5`    | finite `[0,1]`                                               |       `-inf` entry |
| `X:octaves,:`     | default `1`      | finite positive exact integer representable by `count_dtype` |      `2` partition |
| `X:,persistence:` | default `0.5`    | finite `[0,1]`                                               |      `2` partition |
| `F:alpha:`        | required         | finite value                                                 |      `2` partition |
| `T:y:`            | required         | any `value_dtype`; `nan` propagates                          |       `-inf` entry |
| `N:p:`            | default `2`      | `(0,+inf]`                                                   |       `-inf` entry |
| `M:p:`            | default `2`      | `(0,+inf]`                                                   |       `-inf` entry |

### Linear-ramp 0-ary functions

`K`, `J`, and `O` have function category linear-ramp 0-ary producer and output kind scalar. They support sampling and extent, defaulting to `0,2` (atoms within partitions). Within every extent, let `N` be the number of sampling units, including entry-empty ones. Each generated value is broadcast through its sampling unit.

| Symbol                 | Sequence over the `N` sampling units                                                                             |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `K:;;sampling,extent:` | closed `numpy.linspace(0,1,N)`; `N=0` gives no values and `N=1` gives `0`                                        |
| `J:;;sampling,extent:` | right-open `numpy.linspace(0,1,N,endpoint=False)`; `N=0` gives no values and `N=1` gives `0`                     |
| `O:;;sampling,extent:` | both-open spacing obtained from `N+2` points with endpoints removed; `N=0` gives no values and `N=1` gives `0.5` |

For example, `K:;;1/0',1:` ramps over entries and restarts per segment, while `K:;;0,1:` ramps over atoms and restarts per segment.

### Ordinary random 0-ary functions

`R`, `U`, `Z`, and `B` have function category ordinary 0-ary producer and output kind scalar. They support sampling only and default to atom level `0`. They make one draw per non-entry-empty sampling unit and broadcast it through that unit, keying each unit as required under _Core and domain random behavior_.

| Symbol             | Semantics                      |
| ------------------ | ------------------------------ |
| `R:;id;sampling:`  | uniform `[0,1)`                |
| `U:;id;sampling:`  | uniform `(-1,1)`               |
| `Z:;id;sampling:`  | standard normal                |
| `B:p;id;sampling:` | Bernoulli with probability `p` |

### Pointwise 1-ary functions

Every function in this subsection has function category pointwise 1-ary and coordinate behavior componentwise, mapping scalar to scalar and vector to vector. They support sampling only and default to entry level `-inf`. At a coarser level they apply to each unit representative and broadcast.

| Symbol              | Semantics                                                                                                                     |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `I:;;sampling:`     | identity; `I:;;0:` explicitly collapses each atom to its representative; it is also a hook for scaling literals, as in `[I5]` |
| `S:;;sampling:`     | `sin(2πx)`                                                                                                                    |
| `Q:duty;;sampling:` | with `z=x mod 1`, `nan` when `z` is `nan`, otherwise `+1` when `z<duty`, else `-1`                                            |
| `W:rise;;sampling:` | centered-rise piecewise-linear sawtooth defined below                                                                         |
| `A:;;sampling:`     | absolute value                                                                                                                |
| `E:;;sampling:`     | `exp(x)`                                                                                                                      |
| `L:;;sampling:`     | real `log(x)` under non-trapping semantics                                                                                    |
| `G:;;sampling:`     | `1` when `x≥0`, else `0`; `nan` maps to `nan`                                                                                 |
| `T:y;;sampling:`    | `x+y`                                                                                                                         |
| `Y:;;sampling:`     | `-x`                                                                                                                          |
| `V:;;sampling:`     | `1-x`                                                                                                                         |
| `H:;;sampling:`     | `0.5x+0.5`, mapping `[−1,1]` to `[0,1]`                                                                                       |
| `D:;;sampling:`     | `2x-1`, mapping `[0,1]` to `[−1,1]`                                                                                           |

For `0<duty<1`, `Q` transitions from `−1` to `+1` at each integer, stays `+1` through the fraction `duty` of the period, and takes the right-hand value at either discontinuity. `duty=0` gives a constant `−1` and `duty=1` gives a constant `+1`, so neither has those transitions. At the default `duty=0.5`, it is odd apart from those discontinuity values.

For `W`, let `r=rise` and `t=((x+1/2) mod 1)-1/2`, so `t∈[-1/2,1/2)`. It is an odd, period-1, amplitude-1 sawtooth with `W(0)=0`; its rising portion occupies fraction `r` of each period and its falling portion occupies the remainder. For `0<r<1`:

```
W(x) = 2*t/r                            if abs(t) <= r/2
       sign(t)*(1-2*abs(t))/(1-r)       otherwise
```

At the endpoints:

```
W(x) = sign(t)*(1-2*abs(t))            if r=0
       0                               if r=1 and t=-1/2
       2*t                             if r=1 and t!=-1/2
```

Here `sign` is `+1` for positive values, `-1` for negative values, and the value itself for `±0`.

### Randomly parameterized pointwise functions

`X` and `F` have function category pointwise 1-ary and coordinate behavior componentwise. They support sampling only and default to entry level. During one complete program invocation, every evaluation of an expanded call site uses the RNG key supplied to that call site. The domain-defined result is deterministic for a given RNG key, sampled subject value, and effective semantic-option values.

| Symbol                               | Semantics                                                                                                                    |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------- |
| `X:octaves,persistence;id;sampling:` | simplex/fBm-like noise over the subject value; precise construction implementation-defined within reproducibility guarantees |
| `F:alpha;id;sampling:`               | spectral/FFT-like random function with exponent `alpha`; precise construction implementation-defined                         |

### Aggregators

`C` and `P` have function category aggregator 1-ary and coordinate behavior componentwise. They support sampling and extent and default to `0,2`.

`C` counts directly in `value_dtype`: it accumulates `value_dtype` one per sampling unit, including entry-empty ones, starting from `value_dtype` zero. It does not first form a `count_dtype` total and convert that integer. For `P`, summation order, reduction algorithm, and intermediate precision are implementation-defined properties of the bound environment; the final result is represented in `value_dtype`. These choices are versioned environment behavior, like the precise constructions of `X` and `F`.

| Symbol                 | Kinds                            | Semantics                                                                                                                       |
| ---------------------- | -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `C:;;sampling,extent:` | scalar → scalar; vector → vector | count sampling units, including entry-empty ones, within each extent; for vector input, repeat the count in every coord         |
| `P:;;sampling,extent:` | scalar → scalar; vector → vector | sum representatives of non-entry-empty units within each extent, with entry-empty units contributing `0`; sum vectors per coord |

### Vector-native pointwise functions

`N` and `M` have function category pointwise 1-ary and coordinate behavior vector-native, with the kinds below. They support sampling only and default to entry level. For finite `p`, the magnitude is `(Σ|x_i|^p)^(1/p)`; for `p=+inf`, it is `max_i |x_i|`.

| Symbol           | Kinds           | Semantics                                                       |
| ---------------- | --------------- | --------------------------------------------------------------- |
| `N:p;;sampling:` | vector → vector | divide every coord by the magnitude; zero produces `nan` coords |
| `M:p;;sampling:` | vector → scalar | return the magnitude                                            |

### Binary operators

All operate entrywise after layout-compatible operand joining. When either operand is vector, scalar operands broadcast and vector operands are represented in the active space. Value arithmetic follows the non-trapping real rules.

| Symbol | Semantics                                       |
| ------ | ----------------------------------------------- |
| `**`   | real floating exponentiation; right-associative |
| `*`    | multiplication                                  |
| `./`   | floating division                               |
| `//`   | Python-style floored division                   |
| `%`    | Python-style remainder with divisor's sign      |
| `+`    | addition                                        |
| `-`    | subtraction                                     |
| `&`    | elementwise minimum; `nan` propagates           |
| `\|`   | elementwise maximum; `nan` propagates           |

### OK color space `ok<>`

OKLAB with base coord system `lab = (l, a, b)` and alternate coord system `lch = (l, c, h)`. Hue is measured in turns. The `lab → lch` mapping is

```
c = hypot(a, b)
h = nan                              if c = 0
    (atan2(b, a) / (2*pi)) mod 1     otherwise
```

The inverse is `a = c*cos(2*pi*h)`, `b = c*sin(2*pi*h)`. When `c = 0`, the inverse returns `a = b = 0` without reading `h`.

The direct cross-vector-space mapping from `lin<>` coords `(r_lin, g_lin, b_lin)` to `ok<>` coords `(l, a, b)` is the standard OKLAB transform:

```
u = 0.4122214708*r_lin + 0.5363325363*g_lin + 0.0514459929*b_lin
v = 0.2119034982*r_lin + 0.6806995451*g_lin + 0.1073969566*b_lin
w = 0.0883024619*r_lin + 0.2817188376*g_lin + 0.6299787005*b_lin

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

r_lin =  4.0767416621*u - 3.3077115913*v + 0.2309699292*w
g_lin = -1.2684380046*u + 2.6097574011*v - 0.3413193965*w
b_lin = -0.0041960863*u - 0.7034186147*v + 1.7076147010*w
```

No transfer curve or gamut clipping is applied between `lin<>` and `ok<>`. The fixed `s<> ↔ ok<>` mapping path is `s<> ↔ lin<> ↔ ok<>`. The shared Color function, operator, and segmentation registries are defined above.

The shared `l` coord is update-compatible between `lab` and `lch`: conversion between `(a,b)` and `(c,h)` is independent of `l`, so assigning only `l` produces the same base LAB vector apart from floating-point error. With registration order `lab`, `lch`, an `l`-only assignment selects `lab`.

### Color helper values

The Color domain scope holds nine helper values and no helper callables. Each is a static vector constant given in `s<>`'s `rgb` coords, so a reference from another Color space is mapped there like any other tagged vector. The eight named colors are the corners of the sRGB cube; `.n` is its center.

| Helper | Meaning      | `s(rgb)`     |
| ------ | ------------ | ------------ |
| `.k`   | black        | `<0 0 0>`    |
| `.r`   | red          | `<1 0 0>`    |
| `.g`   | green        | `<0 1 0>`    |
| `.b`   | blue         | `<0 0 1>`    |
| `.c`   | cyan         | `<0 1 1>`    |
| `.m`   | magenta      | `<1 0 1>`    |
| `.y`   | yellow       | `<1 1 0>`    |
| `.w`   | white        | `<1 1 1>`    |
| `.n`   | neutral gray | `<.5 .5 .5>` |

Six of these letters are also Color coord letters, and the two namespaces stay distinct: `r` extracts the red coord from a vector, while `.r` is the red vector.

## Appendix: Digits domain

### Ten vector space `ten<>`

A deterministic space designed for hand-traceable testing.

Digits cannot exercise every Iris feature. Its non-`nan` values are exact integers in `[0,9]` and its fixture source carries only single-digit literals, so behavior that is not integer-valued falls outside it: ratio-to-count conversion and both ratio positions degenerate, because a whole-number `q` makes `offset(q, N)` a multiple of `N`; the inexact-index policy has no reachable nonintegral product; and the exact-rational lift of postfix negation cannot be written. Explicitly spelled out negative finite division-level and entry-level sampling are likewise outside it. Color covers these.

The Digits domain is specified for exact integer coord values in `[0,9]` and for `nan`. Every non-`nan` Digits-domain input and intermediate coordinate in conformance tests stays in the integer set. Behavior for any other finite or infinite coordinate value is outside the Digits-domain contract and may be implementation-defined; core Iris performs no Digits-specific validation.

The **single-digit source convention** assigns numeric-syntax tests between the conformance environments. Under this convention, every number literal in a Digits fixture's Iris source is exactly one integer digit (`0` through `9`), while tests of every other valid or malformed numeric spelling belong to Color. The convention applies only to a case's Iris source line, not to the surrounding fixture syntax, which is specified outside this document in `docs/systems/iris/testing/iristest.md`.

All Digits conformance fixtures follow the single-digit source convention. This makes their source visually unambiguous and keeps every non-`nan` entry that reaches an ordinary Digits runtime value path an exact integer in `[0,10)`.

Digits cannot explicitly spell a negative finite division level or entry level because every supplied level literal is domain-evaluated. Entry-level behavior remains available through registry defaults, and generalized parenthesis grouping can project latent atomizations to the current level, but explicit negative-level sampling and extent calls are intentionally outside Digits conformance coverage. Color fixtures cover those source forms.

Digits operations apply ordinary core `nan` propagation before their modular or integer logic. A componentwise operation whose determining coordinate input is `nan` produces `nan` for that coordinate. `P` produces `nan` for an output coordinate if any sampled representative determining that coordinate is `nan`; `M` produces `nan` if any input coord is `nan`. `C` counts structural sampling units and therefore does not read or propagate their coordinate values. Its accumulator begins at `value_dtype` zero and updates to `(count + 1) mod 10` in `value_dtype` once per sampling unit; it does not form a `count_dtype` total. A function with a non-`nan` numeric precondition, such as `L`, propagates `nan` before validating its remaining non-`nan` inputs. Coord-system mappings propagate according to formula dependency. Because the packed three-digit integer used by `ten<> ↔ sten<>` is undefined when any digit is `nan`, either conversion maps any vector containing `nan` to an all-`nan` vector. Compact Digits entries in array structure notation write each `nan` coordinate as `?`.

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

- Vectors are stored internally as 3-tuples of floats. In all specified tests, every non-`nan` coordinate is an integer in `[0, 9]`, so a vector whose coords are digits or `nan` is unambiguously displayed by the three-character compact form using a digit or `?` for each coord.
- The Digits domain binds only `+`, `-`, `*`, `&`, and `|`. They apply coordinate-wise after the core `nan`-propagation rules:

  | Symbol | Semantics        |
  | ------ | ---------------- |
  | `+`    | `(x + y) mod 10` |
  | `-`    | `(x - y) mod 10` |
  | `*`    | `(x * y) mod 10` |
  | `&`    | `min(x, y)`      |
  | `\|`   | `max(x, y)`      |

  The other reserved binary-operator symbols are unbound and produce a compile-time error if used. None of the bound operators declares semantic options or third-row parameters, so each is written bare.

- The Digits scaling binding applies `(x * factor) mod 10` to scalar subjects and componentwise to vector subjects. Like every scaling literal, it preserves division independently of the registered binary `*` segmentation effect.
- The Digits postfix-negation binding is `(10-x) mod 10`, like `Y`, after `nan` propagation. Its exact-rational lift evaluates that same formula over rationals, so direct structural fraction `1/2'` supplies exact value `19/2` to its argument contract. That form illustrates the binding rather than a fixture: the single-digit source convention excludes `1/2` from Digits fixtures, so no Digits fixture exercises the lift. It applies in structural argument slots too: `4'` evaluates to `6`, while `I:;;4':` attempts to use division level `6` and therefore fails its level contract. Every configurable domain-supplied value operation is marked value-changing for permuter analysis.
- The Digits segmentation profile is the same as the Color profile: functions use `preserve_subject`, bound binary operators use `reset`, `\` uses `preserve_running`, and `\\` uses `reset`.
- The Digits domain scope is empty: Digits supplies no helper values and no helper callables. Color covers that feature.
- For the organizational grouping above, `K` is a linear-ramp 0-ary producer; `C` and `P` are aggregators; `M` is pointwise and vector-native; and every other function below is pointwise and componentwise. Independently, the registry declares scalar output for `K`; componentwise behavior for every 1-ary function except `M`; vector-to-scalar kinds for `M`; sampling and extent with defaults `0,2` for `K`, `C`, and `P`; and sampling only with an entry-level default for every other function.

`T:y:` requires its semantic option and has no default. The option accepts a number literal or a delimiter-free scalar expression, with ordinary `{…}` grouping available to shield delimiters. Its supported non-`nan` value domain is the exact integers in `[0,9]`; `nan` propagates, and other values are outside the Digits-domain contract. Its default read level is entry.

| Function               | Semantics                                                                                                                                                                                                                                    |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `A:;;sampling:`        | mirror: `x if x ≤ 5 else 10 − x`                                                                                                                                                                                                             |
| `C:;;sampling,extent:` | count sampling units within each extent, including entry-empty ones, mod 10; defaults to atoms within partitions                                                                                                                             |
| `D:;;sampling:`        | double: `(2x) mod 10`                                                                                                                                                                                                                        |
| `E:;;sampling:`        | `(2**x) mod 10`                                                                                                                                                                                                                              |
| `H:;;sampling:`        | half: `x // 2`                                                                                                                                                                                                                               |
| `K:;;sampling,extent:` | the sampling unit at zero-based position `i` within each extent receives `i mod 10`, broadcast through that unit; entry-empty units occupy a position; the sequence restarts at `0` for every extent and defaults to atoms within partitions |
| `I:;;sampling:`        | identity                                                                                                                                                                                                                                     |
| `L:;;sampling:`        | bit length of `x`; `x` must be a finite, nonnegative, exact integer                                                                                                                                                                          |
| `M:;;sampling:`        | `(a+b+c) mod 10` (vector-native)                                                                                                                                                                                                             |
| `P:;;sampling,extent:` | per-coord sum of sampling-unit representatives within each extent, mod 10                                                                                                                                                                    |
| `T:y;;sampling:`       | pointwise translation `(x+y) mod 10`; option `y` is required and has default read level entry                                                                                                                                                |
| `Y:;;sampling:`        | negate: `(10−x) mod 10`                                                                                                                                                                                                                      |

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

Sten registers the same two coord-system names as Ten (`abc` base, `pqr` alternate) with the same forward/inverse formulas linking them. As a distinct vector space, its coord letters do not collide with Ten's. Mod-10 arithmetic and the function table of Ten apply identically inside Sten.

---

## Appendix: Design rationale

This appendix explains why certain rules are as they are. It is not normative and defines nothing; every rule it discusses is stated in the body.

### Rejecting the ambiguous square/parenthesis forms

Rejecting rather than tie-breaking at depth two and above follows from none of the candidate parses being useful, whereas at depth one one of them is.

`[(complete-expr)]` parsed as two groupings has no usage need, because the two groupings' behaviors do not synergize. That is why `[(…)]` was taken as a distinct grouping operator, and why the depth-one tie is broken toward it.

`[((complete-expr))]` then admits three candidate readings, and none is useful. `[ ((complete-expr)) ]` is useless for the same reason `[ (complete-expr) ]` is. `[( (complete-expr) )]` is useless because `[(…)]` resets segmentation to the default. `[ ( (complete-expr) ) ]` breaks apart an otherwise unified `((…))`, defeating the purpose of the parenthesis family. Since no reading earns the syntax, all are disallowed rather than one being chosen arbitrarily.

### Specifying the exact fraction evaluation

_Ratio-to-count conversion_ fixes how the exact rational product is evaluated rather than leaving it to the implementation, because the bound _Number literals_ places on a direct structural fraction is only sufficient for one of the two obvious orders.

Dividing before multiplying keeps every intermediate within `count_dtype`: `am` is bounded by the result, which is already required to be representable, and `|ar|` is below the product of `|a|` and `b` that the compile-time check bounds. Forming `aN` first is not covered by that check, since `N` is bounded only by `count_dtype` itself. With the default `int64` the intermediate would need a count near `10^18` to overflow, which no materialized division reaches, but under `int32` a count in the hundreds of millions with a small numerator already exceeds the type.

The alternative is to evaluate the exact path in unbounded-precision integers, which admits fractions the bound rejects. That was not taken: it places arbitrary-precision arithmetic inside every ratio conversion in order to accept numerators and denominators far larger than source short enough to serve as a filename would contain.

### Checking marker order on source form

_Piecewise_ orders literal markers by the position each denotes at large `N` rather than by the positions they compute, because the computed positions cannot carry a compile-time check. Every marker clamps to `[0, N]`, so a body's boundaries collapse to equal values at any `N` below the smallest of them, and `N = 0` flattens every body. A decrease therefore holds at some lengths and not others wherever it holds at all, which leaves the statically provable case empty except where an earlier construct fixes the atom count.

Comparing source forms instead rejects the bodies that are wrong at every length worth writing them for. `[a;5;b;3;c]` and `[a;1';b;3;c]` put their boundaries in the wrong order once a partition is large enough, and the only lengths at which they still compute are short ones where that order has not yet taken hold. A body whose crossing is a real consequence of clamping, such as `[a;3;b;1/2;c]`, keeps compiling and is decided per partition at runtime.

### When the valid lengths form one progression

Under `inexact_index_policy = error` no surviving ratio conversion rounds, because a nonintegral product is rejected rather than rounded, and past the largest constant in its markers no position is clamped either. Every position is then exactly linear in the length: `k`, `N + k`, `aN/b`, or `N + aN/b`. Each ratio literal `a/b` contributes the congruence `b | N`. Each slot count is a difference of two positions and so has the form `αN + β`, and a block or stride argument inside that slot requires `m | (αN + β)`; writing `N = Bt` for `B` the lowest common multiple of the denominators turns that into `m | (pt + β)`, whose solutions are one residue class or none. Intersecting single congruences leaves one class or none, and a comparison between two linear positions is true for every large length or false for every large length. What survives is therefore exactly one congruence class, unless an entry-count equality pins the length to finitely many values, which is the `None` case.

Rounding is what breaks the property. Under `allow` or `warn`, `offset` rounds ties to even, and a rounded ratio of the length is not linear in the length. Both markers of `[a;1/2;b;1/2';c]` key to `(0.5, 0)`, so the body compiles; their positions coincide on even lengths and separate on odd ones, admitting every length except those congruent to `3` modulo `4`, which is three residue classes rather than one.

A decimal literal breaks it even under `error`, because it is not a direct structural fraction and so reaches the conversion through `value_dtype`, where the test is whether the floating product is integral rather than whether the exact one is. Storing the decimal gives `f = q(1 + δ)` for the nearest representable value. At a count whose exact product is the integer `k`, the computed product lies within `k|δ|` of `k`, and it rounds back to `k` exactly when that gap is at most half the spacing between representable values there. Writing `k` as `2^e × μ` with `μ` in `[1, 2)`, and `2^-p` for the largest relative error the type can incur, the conversion is rejected exactly when `μ|δ| > 2^-p`. Because `μ` is below `2`, a decimal whose own error is at most half that maximum can never be rejected; above it, the threshold `μ > 2^-p / |δ|` falls inside `[1, 2)` and some multiple reaches it. That safe side is wider than the exactly representable decimals: `.1` is not one, and under `float64` its error lands exactly at half the maximum, so its threshold of `μ > 2` is beyond every `μ` and the integrality test accepts it at exactly the counts where the exact product is an integer.

Under `float64` that puts `.7` at a threshold of `μ > 1.752`. The counts `10`, `20`, `40`, and `80` give the products `7`, `14`, `28`, and `56`, each with `μ = 1.75` and each accepted, while `90` gives `63 = 2^5 × 1.969` and is rejected even though exact arithmetic makes that product `63`. The accepted counts are therefore the multiples of ten with irregular gaps. Twenty-two of the ninety-nine two-digit decimals behave like `.7`, and nothing about how one is written predicts which. Writing `7/10` instead puts the position on the exact path and restores the progression. Neither case threatens `length_guarantee`, which claims only that its progression is valid and never that it is complete.

### Why in-source helpers have no third row

A registry entry declares what its sampling and extent levels do, because the registry knows what the entry computes; this is why a domain-supplied helper callable carries the row and an in-source one does not. An in-source helper body is an arbitrary expression with no single computation for a level to describe, so every candidate meaning had to be invented rather than read off. Four were considered and none earned the syntax.

Declared level parameters with sampling and extent roles. The caller passes levels, the author writes the parameter names into sampling or extent slots inside the body, and expansion substitutes. The substitution itself is sound, but naming the first parameter the helper's sampling level promised an inheritance the mechanism never delivered: nothing reached a body call the author had not already written the name into. The one thing the roles did do automatically — coarsening the helper's own semantic-option reads — attached that coarsening to a literal that need not be used as a sampling level anywhere in the body. The paired `sampling ≤ extent` constraint at the declaration had the matching defect, coupling two parameters the body may never use together while duplicating a check that already runs on the substituted literals at any call that does pair them.

Declared level parameters without roles. The same substitution with arbitrary arity and no automatic behavior, which repairs the naming. It was rejected for duplication: a body with several level-taking calls makes the author write the parameter into each one and keep them in sync forever after, which is the copying this specification's own conventions avoid.

Sampling only, as coarsening of the helper's inputs. Well defined over any body, and it agrees with the built-in reading where the two can be compared, since a pointwise function at sampling `L` reading each representative and broadcasting is exactly that logic applied entrywise to an L-coarsened input. It was rejected for offering no matching reading of extent, leaving one half of the row permanently unavailable.

Extent as promotion to partition. Extent level `E` would project the input as a depth-`2-E` parenthesis grouping does, for the scope of the call. This is coherent, it needs no threading, and it agrees with the built-in reading on bodies whose accumulation uses its default extent. It was rejected because the projection renumbers the level hierarchy: inside the body, current atoms would be the units that were latent outside, so the same numeral would name different units on either side of a call boundary. The parenthesis family performs the same renumbering, but there the reader can see the parentheses and the projection is spelled out; behind a level row it would be invisible. It is also redundant, since wrapping the call in that grouping already writes it.

What remains is available without any of this. `v I:;;0: .F` coarsens the subject, a collapse inside an option expression coarsens that option, and a parenthesis grouping around the call evaluates the body per segment or per latent level. Each is written where it happens, and none of them shifts what a level number means.

---

_End of Iris Specification._
