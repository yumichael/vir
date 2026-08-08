---
title: Iris v0.6a Design Review and Agreed Revisions
reviewer: GPT 5.6 Sol High
status: stable
---

# Iris v0.6a Design Review and Agreed Revisions

## Executive summary

The most significant problem in Iris v0.6a was the semantics of `[(…)]`. The specification attempted to make `[(…)]` do two different things simultaneously:

1. treat each existing segment as one movable atom carrying its entries and latent atom structure; and
2. automatically replace all values inside that atom with its representative value.

Those meanings are incompatible with block reordering, resequencing, permutation provenance, and binary branching over variable-sized atoms. The revised design makes `[(…)]` a purely structural atomization mechanism. Representative sampling becomes explicit and configurable through a new function-option row.

The discussion also produced a major redesign of vector-space wrapping. Transformers and permuters become runtime-polymorphic over tagged input vector spaces. An empty-name wrap refers to the original runtime input space, and unclosed wraps form a restricted output-tail chain that determines the program’s final output space.

Additional revisions clarify binary recombination of ragged atoms, function sampling and aggregation granularity, random-function seeding, empty divisions, resequence complement notation, floating-point behavior, permuter validity, custom operator syntax, and several smaller assignment rules.

The source reviewed was Iris Language Specification v0.6a.

---

# 1. Redesign of `[(…)]` atomization

## 1.1 Problem in the original specification

The original specification said that, on entry to `[(…)]`:

- every current segment becomes one atom;
- the atom carries the segment’s previous atom structure and entries;
- one representative value is selected from each new atom;
- that representative is broadcast through every entry carried by the atom.

It then said that structural operations such as sorting, striding, rotation, shuffle, and resequencing act on those new atoms, and that exit restores the carried atom structure while broadcasting the resulting atom value through it.

This contradicts the intended behavior of intergroup operations such as:

```iris
#~n
#@n
$~n
$@n
```

For example, if a segment contains entry values `[a, b]`, the original semantics cause even an empty `[(…)]` to replace it with `[a, a]`. Reversing two blocks `[a, b]` and `[c, d]` would produce `[c, c, a, a]`, rather than moving the original spans to obtain `[c, d, a, b]`.

That also contradicts the permuter requirement that multi-entry atoms be moved as indivisible units without changing their entries.

## 1.2 The deeper branching problem

The contradiction becomes unavoidable when the atomized segments have unequal sizes.

Suppose `[(…)]` receives atoms with restoration sizes:

```text
[2, 3, 1]
```

One binary operand might reverse them:

```text
[1, 3, 2]
```

while another might shuffle them:

```text
[3, 2, 1]
```

An entrywise binary result would still have six entries, but there is no canonical answer to which ragged atom structure its result should inherit.

Choosing one operand’s structure would make binary operators structurally left- or right-biased. Restoring the original structure would mean the structural operations moved values but not their carried segment structures. Taking a union of boundaries would fragment atoms. Matching by source provenance would fail under duplication and independently rearranged branches.

The original rule that binary operand divisions are discarded and positionally recontextualized onto their incoming division works while all atoms contain one entry, but it is insufficient once atoms can carry variable-length spans.

## 1.3 Agreed structural meaning of `[(…)]`

`[(…)]` will perform **structural atomization only**.

On entry:

- every current segment becomes one new atom;
- that atom carries all of the segment’s entry values unchanged;
- it also carries the segment’s latent atom structure needed for restoration;
- no representative is automatically selected;
- no values are automatically broadcast;
- all newly created atoms within each partition are placed in **one segment spanning that partition**.

The last rule ensures that bare operations such as `@` and `~` can reorder the newly created atoms across the partition.

For example:

```text
Before entry:

segment A: [a₀, a₁]
segment B: [b₀, b₁, b₂]
segment C: [c₀]

Inside [(…)]:

one segment containing atoms:
A carrying [a₀, a₁]
B carrying [b₀, b₁, b₂]
C carrying [c₀]
```

A reversal produces:

```text
C, B, A
```

with every carried entry span preserved.

## 1.4 Exit behavior

On exit, every current output atom becomes one segment at its **current output position**.

Its latent atom structure is restored there, around its current entry values.

Thus:

```text
C, B, A
```

restores as:

```text
[c₀ | b₀, b₁, b₂ | a₀, a₁]
```

Restoration follows the output atoms and values, not their original absolute positions.

A duplicated atom restores a duplicated copy of its carried structure. A dropped atom restores nothing. Existing entry-count preservation rules still constrain which duplications and omissions are valid.

There is no automatic exit broadcast and no guarantee that the result is segment-resolved.

## 1.5 Why explicit representative sampling is necessary

Some operations can factor representative computation outside atomization. For example, representative-derived sorting may sometimes be rewritten from a form resembling:

```iris
[(!{expr})]
```

into:

```iris
![(expr)]
```

because sorting has a separately evaluated key.

Structural operations cannot generally be factored this way. For example:

```iris
[($5)]
```

strides the atoms created by `[(…)]`. Moving `$5` outside would instead stride the original atoms, which is a different operation.

Therefore `[(…)]` must remain a genuine structural context. Representative collapse cannot be emulated solely by rearranging existing operations; it needs an explicit value-level feature.

---

# 2. Recombining independently transformed atom layouts

## 2.1 Structural identity is not required

The result of combining two branches does not need to “belong” to the source atoms of either branch.

Suppose all current atoms contain two entries:

```text
A = [a₀, a₁]
B = [b₀, b₁]
C = [c₀, c₁]
```

Two branches may produce:

```text
left:  [C, B, A]
right: [B, A, C]
```

An entrywise binary result is meaningful:

```text
result atom 0:
op(c₀, b₀), op(c₁, b₁)

result atom 1:
op(b₀, a₀), op(b₁, a₁)

result atom 2:
op(a₀, c₀), op(a₁, c₁)
```

The result consists of three newly synthesized two-entry atoms.

Therefore branches need not have the same source identity or provenance. They need compatible **positional restoration shapes**.

## 2.2 Atom-layout congruence

Every value evaluated inside `[(…)]` has an atom layout within each partition.

At minimum, the layout records:

```text
[
  restoration shape of atom 0,
  restoration shape of atom 1,
  ...
]
```

Two layouts are **congruent** when:

1. they contain the same number of atoms;
2. corresponding atoms contain the same number of entries;
3. corresponding atoms have the same latent restoration shape.

The third condition matters under nested atomization. Two atoms may both contain three entries but carry different internal atom boundaries, such as:

```text
left:  [[entry, entry], [entry]]
right: [[entry], [entry, entry]]
```

Those shapes are not automatically mergeable.

## 2.3 Binary-operator rule

A binary operator inside a ragged atom context is valid when either:

- both non-partition-resolved operands have congruent positional layouts; or
- one operand is partition-resolved or array-resolved and can therefore broadcast onto the other operand’s layout.

When both operands are partition-resolved, the result uses the binary expression’s incoming layout.

Examples:

```iris
@ + 1
```

is valid. The left operand supplies the reversed layout, while `1` is array-resolved and broadcasts onto it.

```iris
@ + ~
```

is valid only when the resulting layouts are congruent. Equal-shaped atoms guarantee congruence under arbitrary permutations. Unequal atoms may or may not remain congruent, depending on the actual reorders.

```iris
@P + ~P
```

is valid when both `P` results are partition-resolved. Neither transformed carrier needs to survive; the result uses the incoming layout.

If incompatible layouts can be proved statically, compilation fails. Otherwise the emitted program checks congruence at runtime before combining entries.

Outside `[(…)]`, atoms ordinarily contain one entry, so this rule reduces to the existing behavior.

## 2.4 Coord assignments as multiway structural joins

A coord assignment combines multiple scalar arrays into one vector array and therefore uses the same layout-compatibility rule.

For example:

```iris
{r_=r@,g_=g~,b_=b}
```

may be valid inside `[(…)]` when the red, green, and blue results have congruent positional layouts.

The assembled vectors inherit the common positional restoration shape, not the provenance of one selected coordinate.

A partition-resolved coordinate broadcasts onto the other coordinates’ layout.

For an updater, retained unassigned coordinates also participate in the join using the updater input’s layout. Thus a rearranged assigned coordinate must be congruent with the retained-coordinate layout unless all retained values are sufficiently coarse to be carrier-neutral.

This preserves useful equal-sized-atom generative behavior while rejecting genuinely ambiguous ragged merges.

---

# 3. Explicit sampling and aggregation granularity

## 3.1 Keep `I` as identity

We considered repurposing `I` to mean “collapse to atom representatives.”

That would have been a relatively small compatibility break because, outside `[(…)]`, each atom normally contains one entry, making representative collapse identical to identity.

However, the more general sampling-level feature makes repurposing unnecessary.

`I` remains the ordinary identity function at its default settings. Representative collapse is expressed by applying `I` at a coarser sampling level.

## 3.2 Third function-option row

Function syntax gains a third option row:

```iris
F:semantic-options;call-site-identity;sampling-level,extent-level:
```

The final colon is part of the canonical spelling.

The two parameters are integer literals representing division levels:

| Level | Unit      |
| ----: | --------- |
|   `0` | entry     |
|   `1` | atom      |
|   `2` | segment   |
|   `3` | partition |

The name **sampling level** replaces the earlier proposed “item level.”

The name **extent level** replaces the overloaded earlier name “scope.” It describes the containing units within which independent aggregation or sequence instances are performed.

Where both parameters apply, require:

```text
0 ≤ sampling level ≤ extent level ≤ 3
```

## 3.3 Pointwise one-ary functions

Ordinary local one-ary functions apply entrywise by default:

```text
default sampling level = 0
```

At sampling level `L`:

1. read the representative subject value of every nonempty level-`L` unit;
2. apply the function to that representative;
3. broadcast the result through the unit.

Extent does not apply and must be blank.

Examples:

```iris
I
```

is ordinary entrywise identity.

```iris
I:;;1:
```

replaces every atom’s values with its representative value.

```iris
I:;;2:
```

replaces every segment’s values with its representative value.

Inside atomization:

```iris
[(I)]
```

is equivalent to:

```iris
[(I:;;0:)]
```

and does nothing to the carried entry values.

By contrast:

```iris
[(I:;;1:)]
```

collapses each newly formed atom, which corresponds to one outer segment. With no structural rearrangement in the body, its value effect is equivalent to:

```iris
I:;;2:
```

outside the grouping.

## 3.4 Explicit sampling and representative-read policy

The representative-read policy protects against accidental information loss caused by implicit argument reads.

A sampling-level override explicitly requests representative selection. Therefore representative reads induced by the third-row sampling level bypass the global representative-read policy for the function’s principal subject.

For example, this remains valid even under `strict`:

```iris
I:;;2:
```

Semantic-option reads remain subject to the ordinary policy at their effective read levels.

## 3.5 Zero-ary generators

A zero-ary function does not consume representatives from its subject. Instead, its sampling level specifies its generation granularity.

The default is:

```text
sampling level = 1
```

Thus existing ramps and random generators continue to produce one value per current atom and broadcast it through that atom.

Examples:

```iris
R:;;0:
```

generates one random value per entry.

```iris
R
R:;;1:
```

generate one random value per atom.

```iris
R:;;2:
```

generates one random value per segment.

```iris
R:;;3:
```

generates one random value per partition.

Inside `[(…)]`, the current atoms are the former segments, so a default `K` or random source naturally produces one value per former segment.

## 3.6 Aggregating functions

Aggregators accept both sampling and extent.

For a sum-like function:

1. independently within each extent unit, enumerate the contained sampling-level units;
2. select one representative from each nonempty sampling unit;
3. aggregate those representative values;
4. broadcast the aggregate through the extent unit.

For a count-like function, the sampling units are counted structurally and no representative value needs to be read.

The default remains:

```text
sampling level = atom
extent level   = partition
```

Examples:

```iris
P:;;1,3:
```

sums atom representatives separately within each partition.

```iris
P:;;0,2:
```

sums entries separately within each segment.

```iris
C:;;2,3:
```

counts segments within each partition.

Aggregator output is extent-resolved.

## 3.7 Linear ramps

Linear ramps also accept sampling and extent.

Within each extent unit:

1. enumerate sampling-level units in current order;
2. generate one ramp value per sampling unit;
3. broadcast that value through the sampling unit;
4. reset the ramp at the next extent unit.

Examples:

```iris
K:;;1,2:
```

ramps over atoms and restarts in every segment.

```iris
K:;;0,3:
```

ramps over entries and restarts in every partition.

Ramp output is sampling-resolved, since it normally varies between sampling units.

## 3.8 Semantic-option read levels

Each semantic option must declare a default representative-read level.

A call’s sampling-level override also coarsens the semantic options. The effective option read level is:

```text
effective option level =
    coarser(declared default level, sampling level)
```

With numeric levels:

```text
effective level = max(declared level, sampling level)
```

Extent does not affect semantic-option reads.

Recommended Color-domain defaults:

| Option          | Default level |
| --------------- | ------------: |
| `B.p`           |    `0`, entry |
| `Q.duty`        |    `0`, entry |
| `W.rise`        |    `0`, entry |
| `T.a`           |    `0`, entry |
| `N.p`           |    `0`, entry |
| `M.p`           |    `0`, entry |
| `X.octaves`     |    `4`, array |
| `X.persistence` |    `4`, array |
| `F.alpha`       |    `4`, array |

The Test-domain `T.y` option should default to entry level.

Level `4` is available for declared option-read levels even though explicit sampling and extent parameters accept only `0` through `3`.

For example:

```iris
B:K;;2:
```

reads `B.p` once per segment because sampling level `2` coarsens its default entry-level option read.

By contrast, the array-level construction options of `X` and `F` remain array-read under every sampling override.

## 3.9 Registry and helper-function support

Every built-in registry entry declares whether it supports:

- neither third-row parameter;
- sampling only;
- sampling and extent.

Pointwise one-ary functions support sampling only.

Ordinary zero-ary generators support sampling only.

Aggregators and linear ramps support both.

Helper functions do not automatically inherit meaningful sampling or extent semantics. A helper definition must explicitly declare support for these parameters and define how they affect its expanded body. Unsupported third-row parameters are rejected.

---

# 4. Empty units under sampling and extent

Every partition has at least one segment.

The canonical segmentation of an otherwise unsegmented empty partition is one empty segment containing zero atoms.

Segmentation-resetting operations produce one spanning empty segment.

Blocking and striding skip their argument reads on an empty partition and produce the canonical empty segment.

Reverse, shuffle, and sort preserve existing empty segments.

`(…)` promotes each empty segment to a distinct empty partition.

`[(…)]` turns each empty segment into one empty atom, then places all newly created atoms in one segment spanning the body partition.

Explicit piecewise boundaries may create multiple empty units. These remain structurally distinct.

For sampling and extent:

- Empty sampling units count as positions for `C`.
- Empty sampling units count toward ramp length and positioning.
- A sum-like aggregator assigns an empty sampling unit additive contribution `0`.
- Random zero-ary generators make no draw for an empty sampling unit.
- An empty extent produces the aggregator’s identity result conceptually, but has no entries through which to broadcast it.

This preserves empty structural information without attempting nonexistent representative reads.

---

# 5. Vector-space and compilation redesign

## 5.1 Tagged vector-array values

A vector array is a self-contained runtime object containing at least:

```python
VectorArray(
    values: np.ndarray,
    vector_space: VectorSpaceTag,
    division: Division,
)
```

The coordinate array is stored in the vector space’s base coordinate system, and the vector-space tag travels with the value.

Intermediate vector values are similarly tagged.

## 5.2 Runtime-polymorphic transformers and permuters

Transformers and permuters are runtime-polymorphic over the input vector space.

Compilation creates a checked specialization for every registered input space in which the program is valid.

The compiled function dispatches on the input value’s vector-space tag.

It exposes or internally records its accepted input-vector-space set. Calling it with a tag for which no valid specialization exists fails before program evaluation.

Unsupported mappings, unavailable coords, invalid assignments, and other space-dependent errors reject only the affected specialization rather than necessarily rejecting the entire source.

This preserves static analysis within each specialization while avoiding the requirement that one source be valid in every registered vector space.

`determine_function` evaluates transformer and permuter validity across those specializations.

## 5.3 Empty-name input-space wraps

An empty vector-space name refers to the program’s **original runtime input vector space**.

Closed forms include:

```iris
<expr>
<>
```

The first evaluates `expr` in the original input space and returns through the surrounding vector-space context.

The second has an empty body and performs the corresponding conversion round trip when used temporarily.

An empty-name wrap always refers to the original program input tag, not the immediate surrounding active space, current subject tag, or nearest vector lineage layer.

Because maximal adjacent letters before `<` are captured as a vector-space name, `\` may be needed before an empty-name wrap:

```iris
F\<>
```

Without the separator, `F<>` would name vector space `F`.

Empty-name wraps are illegal in generators because generators have no runtime input-space tag.

## 5.4 Open vector-space wraps

A vector-space wrap may omit its closing `>`:

```iris
s<expr
<expr
```

This is an **open vector-space wrap**.

A closed wrap remains a self-delimiting primary:

```iris
s<expr>
<expr>
```

An open wrap is an expression-tail form rather than a primary.

## 5.5 Required open entry wrap

Every program must begin with an open vector-space wrap, called the **entry wrap**.

Compilation requirements are:

| Program kind | Required entry wrap                          |
| ------------ | -------------------------------------------- |
| Generator    | named open wrap, such as `s<…`               |
| Transformer  | named or empty-name open wrap: `s<…` or `<…` |
| Permuter     | empty-name open wrap only: `<…`              |

For a named transformer entry wrap, every accepted input specialization is converted into that named space on entry.

For an empty-name transformer or permuter entry wrap, there is no entry conversion.

The previous distinction between temporary wraps and a specially behaving closed root wrap is removed. The entry wrap is open and therefore has no exit conversion.

## 5.6 Output-tail restriction

Open wraps are permitted only in **output-tail positions**.

An open wrap’s result must flow directly to the final program output. It may not:

- be recombined by a binary operator;
- participate as one piecewise branch;
- return through a closed grouping;
- return to a parent lexical scope;
- serve as a sort key, postfix argument, marker, option, assignment RHS, or other subordinate result;
- occur in any other position whose value is later consumed by an enclosing construct.

Thus all open wraps in one source form a single nested output chain leading to the end of source.

The innermost open wrap on that chain determines the final output vector space.

Examples of valid output-tail transitions:

```iris
s<K\ok<N
```

The program enters `s`, then switches to `ok` for the remaining output tail. The final output is tagged `ok`.

```iris
s<ok<a>\lin<b
```

The closed `ok<a>` returns to `s`. The later open `lin<b` occupies the output tail, so the final output is tagged `lin`.

Examples that are invalid:

```iris
s<a + ok<b
```

The open `ok<` appears inside a binary operand that is later recombined.

```iris
s<[a;1/2;ok<b]
```

The open wrap appears in a piecewise slot and would return through the enclosing `]`.

```iris
s<{ok<b}
```

The open wrap would return through the enclosing closed grouping.

Existing source-form contracts imply many closure requirements automatically. A position accepting only a primary necessarily requires a closed wrap, because open wraps are expression-tail forms rather than primaries.

## 5.7 Output-space determination

The final vector object carries the tag of the innermost open output-tail wrap.

For an empty-name innermost wrap, the output space is the original runtime input space.

A final scalar is broadcast in the active vector space established by the innermost open wrap.

Open wraps suppress only their own exit conversion. Closed temporary wraps retain ordinary conversion-on-entry and conversion-back-on-exit semantics.

## 5.8 Permuter wrap restrictions

A permuter must begin with an empty-name open entry wrap:

```iris
<…
```

Its candidate output must remain a theoretical permutation of the original input entry occurrences in the original input space.

Named closed wraps remain legal in control-only expressions, such as sort keys or index computations, where their converted values determine ordering but do not supply output entries.

Any named vector-space conversion that contributes vector values to the candidate output breaks unchanged-entry provenance and makes the source invalid as a permuter.

No named open wrap may occur on a permuter’s output tail, since that would produce output in a different vector space.

The original specification’s optional-wrap rule for structural permuters is therefore replaced by a mandatory empty-name open entry wrap. The original permuter section already treated multi-entry atoms as indivisible permutation units, which helped expose the contradiction in the old `[(…)]` semantics.

---

# 6. Randomly parameterized `X` and `F`

## 6.1 Original ambiguity

The original function classification did not cleanly explain how `X` and `F` used randomness.

They behaved like one-ary functions but accepted an RNG identity. It was unclear whether they constructed:

- one random function per entry;
- one per atom;
- one per partition;
- or one per entire program invocation.

Their resolution behavior was likewise unclear.

## 6.2 Agreed semantics

Each `X` or `F` call site constructs **one randomly parameterized pure function per whole program invocation**.

The call-site RNG identity and program RNG key derive one parameter seed.

That seed constructs the random function once.

The same function instance is then evaluated on every sampled subject value:

```text
output = random_function(subject_sample)
```

At default sampling level `0`, it runs entry by entry.

With a coarser sampling override, it runs once for each corresponding sampling unit and broadcasts through that unit.

The random function does not implicitly incorporate:

- entry position;
- partition identity;
- segmentation;
- atom identity;
- extent identity.

Consequently, equal sampled subject values at the same call site produce equal outputs.

## 6.3 Why one instance per array is appropriate

Constructing a different random function for every partition could be expensive when the function requires generating coefficient tables, spectral parameters, or other setup state.

More importantly, partition structure should not silently choose a different mathematical function. Merely changing segmentation or partitioning should not alter the random function applied to otherwise equal values.

The one-instance-per-array rule is therefore both more efficient and semantically cleaner.

## 6.4 Separate RNG mechanism

The parameter seed for `X` and `F` should use a distinct call-site parameter namespace or fixed parameter counter.

Ordinary random generators such as `R`, `U`, `Z`, and `B` continue to derive one draw per nonempty sampling unit, using the unit’s representative position or equivalent stable counter identity.

`X` and `F` instead derive one seed for construction and do not perform independent per-entry random draws after construction.

---

# 7. Floating-point semantics

The specification should centralize value arithmetic semantics.

Value-producing arithmetic uses non-trapping, real `value_dtype` behavior consistent with NumPy-style floating operations:

- indeterminate real operations produce `nan`;
- finite nonzero division by zero produces signed infinity;
- overflow produces infinity where defined by the dtype;
- invalid real-domain operations produce `nan`;
- there is no implicit complex-number promotion.

Structural errors and argument-contract failures remain Iris errors. Examples include:

- invalid resequence indices;
- nonintegral block sizes;
- incompatible atom layouts;
- unavailable mappings;
- invalid sort keys;
- unsupported option values.

This avoids depending on Python scalar operations that may raise exceptions or create complex values where Iris intends floating propagation.

---

# 8. Resequence complement notation

Within resequence point-index and slice-endpoint slots, an odd trailing `'` means end-relative complement.

For an input containing `N` atoms:

```text
n' = N − n
```

Therefore:

```text
1' = N − 1
```

is the last point index.

```text
0' = N
```

means the position immediately after the final atom.

As a point index, `0'` is out of bounds and invalid.

As a slice endpoint, `0'` is valid and denotes the end position before ordinary endpoint clamping.

For a fractional or decimal complement `q'`, compute:

```text
N − resolve(q × N)
```

The proportional offset is resolved first, including exact fraction arithmetic and the inexact-index policy, and is then subtracted from `N`.

Do not instead calculate:

```text
resolve((1 − q) × N)
```

because ties-to-even rounding may differ.

Even-length prime chains cancel and restore from-start interpretation. Odd-length chains use complement interpretation.

Point indices are never clamped. Slice endpoints are clamped after resolution.

The magnitude supplied to complement notation must be nonnegative. Merely producing a negative runtime number does not implicitly request end-relative indexing.

---

# 9. Permuter correctness and `nan`

Permuter validity is defined by provenance, not value equality.

Every candidate output entry carries the identity of one input entry occurrence.

Within every relevant partition, a valid permuter requires the candidate output provenance mapping to be a bijection:

- every output entry refers to one input entry occurrence;
- every input entry occurrence appears exactly once;
- no input occurrence is duplicated;
- none is omitted;
- entries do not cross forbidden partition boundaries.

This handles:

- repeated equal values;
- multiple `nan` values;
- positive and negative zero;
- any values that are indistinguishable by ordinary equality.

The earlier condition comparing an equivalent transformer result with `input_array[idx]` may remain as a consequence or test aid, but it is weaker than provenance bijection and should not be the normative definition.

---

# 10. Custom binary operators

A user-defined helper binary operator is invoked with its dotted token:

```iris
A.+B
```

The ordinary registered operator remains:

```iris
A+B
```

The dotted custom operator inherits the precedence and associativity of its corresponding undotted operator.

The dot therefore distinguishes helper-operator invocation without shadowing the domain operator.

---

# 11. Coord-assignment corrections

## 11.1 Duplicate constructor targets

A constructor coord assignment must reject repeated targets.

For example:

```iris
{r=K,r=J}
```

is invalid.

This matches the updater’s existing prohibition against defining the same exact assignment version more than once.

## 11.2 Updater bare-coord lookup

The statement that bare coords always read from the updater’s original snapshot must be qualified.

The correct rule is:

> When coord lookup reaches the updater assignment layer, a bare coord reads from the updater’s original input snapshot.

An intervening ordinary vector lineage layer still takes precedence.

For example, if `.v` introduces a separate vector layer, `.v r` reads `r` from `.v`, not from the surrounding updater snapshot.

---

# 12. Resolution and operation defaults

Binary operators and ordinary pointwise one-ary functions operate entrywise by default.

Their result resolution is the finest resolution of all subject, operand, and effective option values that determine the result, followed by any rebasing required by division changes.

It is clearer not to describe these as “entry-level representative reads,” since an entry representative is simply the entry itself.

Structural postfix operations do not representative-read and reconstruct their subjects. They move, reorder, or select complete current atoms with their carried entry values.

Their result begins with the subject’s resolution and is then rebased onto the output division.

Postfix argument expressions retain their operation-specific read levels—for example, sort keys are atom-read and dynamic rotation amounts are partition-read.

Zero-ary functions do not read subject representatives. Their default sampling level specifies that they generate one value per atom.

---

# 13. Parts of v0.6a that were retained

Several areas of v0.6a were judged to be substantially improved and did not require redesign.

## Helper values

Helper values are locked to their definition positions, not attached to entries that later move.

At a reference site they adopt the ambient partition scope and division by positional recontextualization.

Thus:

```iris
{.x=K,.x~\.x}
```

returns the original unshuffled ramp from the second `.x`; the shuffle affects only the running value.

This resolved the earlier ambiguity around helper values after reorderings.

## Mixed piecewise value kinds and spaces

Piecewise slots may produce scalar or vector values and need not originate in the same vector space.

If every slot is scalar, the result is scalar.

If any slot is vector-valued, scalar slots are broadcast and vector slots are represented in the enclosing grouping’s active vector space before recombination.

This provides a coherent common context without requiring identical slot origins.

## Constructor dependency analysis

Constructor validity is determined by expanded input-dependency paths rather than a textual exception list.

A constructor RHS must begin from:

- an input-independent source;
- a helper value that is itself input-independent;
- a built-in zero-ary function;
- a literal;
- an explicit vector helper;
- or a previously completed constructor coordinate.

Empty input cannot recover the discarded constructor input.

This model remains sound.

---

# 14. Specification-editing checklist

The next specification revision should update at least the following sections.

### Vector-space sections

Replace the current nonempty-name-only wrap grammar with:

- registered nonempty names;
- the special empty name representing the original runtime input space;
- closed primary wraps;
- open output-tail wraps.

Replace the closed root-wrap model with the mandatory open entry-wrap model.

Add accepted input-space specialization and runtime dispatch rules.

Define output-tail legality and final output-space determination.

### Array-division and `[(…)]` sections

Remove automatic representative collapse on entry.

Remove automatic exit broadcast and the claim that every result is at least segment-resolved.

State that one segment spans all atoms newly created within each partition.

Define carried entry values and recursive restoration shapes.

Define positional layout congruence and runtime layout checks.

Update intergroup-operation explanations accordingly.

### Resolution sections

Remove inference rules that depend on automatic `[(…)]` collapse.

Add layout compatibility as a separate property from value resolution.

Add sampling-level and extent-level result rules.

Clarify structural postfix rebasing.

### Function sections

Add the third option row:

```iris
F:semantic-options;call-site-identity;sampling-level,extent-level:
```

Define registry support categories.

Add semantic-option default read levels and effective-level coarsening.

Define explicit sampling as bypassing the representative-read policy for the principal subject.

Define `X` and `F` as one randomly parameterized pure function per call site per array invocation.

### Coord-assignment sections

Add multiway layout-congruence rules.

Include retained updater coords in the compatibility check.

Reject duplicate constructor targets.

Qualify bare-coord updater lookup.

### Empty-unit sections

Add the canonical one-empty-segment rule.

Define the effects of grouping, blocking, ramps, aggregation, and random generation on empty units.

### Resequence sections

Define complement notation uniformly, including `0'`, fractions, rounding order, point bounds, and slice clamping.

### Permuter sections

Require an empty-name open entry wrap.

Define correctness by input-entry-occurrence provenance bijection.

Restrict named wraps to control-only value paths.

### Operator and numeric sections

Add dotted custom-operator invocation such as `A.+B`.

Centralize non-trapping real floating-point semantics.

---

# Final design picture

The revised language cleanly separates four independent questions:

1. **What structural units move together?** Controlled by grouping and especially structural `[(…)]`.

2. **At what level are values sampled or generated?** Controlled by the sampling-level function option.

3. **Within what units are aggregates or sequences independently performed?** Controlled by the extent-level function option.

4. **In what vector space is an expression evaluated and ultimately returned?** Controlled by closed wraps and the restricted chain of open output-tail wraps.

This separation removes the destructive and ambiguous behavior previously hidden inside `[(…)]`, preserves useful equal-sized-atom branching, supports explicit representative collapse, and gives runtime-polymorphic vector-space behavior a clear surface syntax and compilation model.
