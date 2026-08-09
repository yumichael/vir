# Iris public API design

Status: accepted direction, with the remaining open decisions listed below.

This document records the detailed Python API decisions that are intentionally kept outside the versioned language specification. The language specification defines the semantic execution shapes; this note defines the richer object surface used by the implementation.

## Environment selection

Every compilation and source-classification entry point accepts a keyword-only `environment` argument. A string names a registered environment; `None` uses the implementation's configured default. This is compiler context, not an Iris compile setting. Supplying it does not rewrite the source string, and an explicit environment prefix already present in Iris source retains its language-defined meaning.

## Compilation results

Compilation returns an ordinary Python runtime object, called a **compilation result**, rather than a bare Numba function. The compilation result represents an Iris program, owns compiled execution kernels, exposes compilation metadata, and provides multiple public execution methods.

The public compilation-result classes and public array classes should initially be ordinary Python classes or dataclasses, not Numba `jitclass`es. Numba kernels remain an internal implementation detail. This keeps the public API independent of Numba's experimental object model and allows validation, dispatch, metadata, and convenience behavior to evolve without becoming part of a compilation-result object layout.

Compilation-result metadata should be exposed through read-only attributes or properties. Depending on result kind, this includes such values as:

- the resolved environment identifier;
- `length_divisor` or `input_length_divisor`;
- `accepted_input_vector_spaces`;
- the resolved compile settings;
- `assess_length(n)`.

## Public arrays

`VectorArray` contains:

- dense numerical vector data;
- a vector-space tag.

`StructuredVectorArray` contains:

- a `VectorArray`;
- Iris division metadata.

Composition is preferred over making `StructuredVectorArray` a subclass of `VectorArray`. Convenience properties may delegate `values` and `vector_space` to the contained `VectorArray`.

A default division is determined solely by array length: one partition, one segment spanning the array, and one single-entry atom per entry.

The numerical storage in a public `VectorArray` has exactly two dimensions and shape `(entry_count, vector_space.dimension_count)`. Storage with any NumPy contiguity or stride layout is accepted. The API does not normalize or reject an otherwise valid array merely because it is C-contiguous, Fortran-contiguous, strided, sliced, or transposed.

Execution treats every input as read-only and never mutates it. A `VectorArray` may therefore retain caller-owned, noncontiguous storage. Every returned numerical array uses fresh storage and must not alias input storage. This applies both to returned vector values and to returned permutation indices. Division metadata should likewise be exposed as immutable public data.

Execution rejects an input numerical dtype that does not exactly match the compilation result's `value_dtype`; it does not cast implicitly. Array-backed division data and other public bookkeeping buffers must likewise match the compilation result's `count_dtype`.

A `count_array` is a one-dimensional NumPy array whose dtype is exactly `count_dtype`. It is not wrapped in a separate public array class.

### Color-array boundary

The bound `ColorDomain` owns conversion between core `ColorArray` and Iris `VectorArray`; neither generic Iris arrays nor core color objects depend on the other subsystem. `ColorDomain.to_vector_array` accepts a two-dimensional color array, converts alternate coordinates to the corresponding Iris vector space's base coordinates, and attaches the Iris vector-space tag. `ColorDomain.to_color_array` maps an Iris Color-domain vector array back to the matching core base representation. Base-coordinate wrappers may retain the same numerical storage; an actual representation conversion remains out-of-place.

The boundary mapping is `s` to core `SRGB`, `ss` to `SRGB_CMY`, `lin` to `LINEAR_SRGB`, and `ok` to `OKLAB`. The binding also maps Iris `cmy`, `hsv`, `htl`, and `lch` to core `SRGB_CMY`, `SRGB_HSV`, `SRGB_HSL`, and `OKLCH`, respectively. Its derived `o` coordinate delegates to core `ColorProperty.SRGB_CHROMA`. Images and higher-rank color arrays are rejected at this boundary because a two-dimensional `VectorArray` cannot retain their original leading shape implicitly.

`ColorDomain` also exposes its domain scope. `helper_value_names` lists the `.`-prefixed source names, `helper_value` returns the declaring vector space, coord system, and coordinates, and `helper_value_vectors` materializes one as a one-entry `VectorArray` in its declaring space's base coords at a requested `value_dtype`. Color's domain scope holds only constants and no helper callables, so no registry surface for domain-supplied callables exists yet.

## Division

`Division` is an immutable dataclass with three nested offset arrays and one recursive atom-shape tuple:

```python
@dataclass(frozen=True, slots=True)
class Division:
    partition_segment_offsets: count_array
    segment_atom_offsets: count_array
    atom_entry_offsets: count_array
    atom_shapes: tuple[AtomShape, ...] | None = None
```

Each offset array indexes units at the next finer division level:

```text
partitions -> segments -> atoms -> entries
```

`AtomShape(entry_count, latent_atoms=None)` recursively describes one current or latent atom's restoration shape. `latent_atoms=None` denotes the implicit infinite singleton tail from Iris v0.8. An explicit tuple must partition the parent's entries exactly. Canonical explicit singleton suffixes normalize to `None`; explicit unary multi-entry layers and explicit empty child atoms remain represented. `Division` materializes one default `AtomShape` per current atom when `atom_shapes` is omitted.

If the arrays are abbreviated as `ps`, `sa`, and `ae`, they satisfy:

- all three are one-dimensional NumPy arrays with the same `count_dtype`;
- each begins with `0`, contains nonnegative nondecreasing values, and is copied into read-only owned storage;
- `len(ps) >= 2`, so there is at least one partition;
- every partition contains at least one segment, so every adjacent difference in `ps` is positive;
- `ps[-1] == len(sa) - 1`, the total segment count;
- `sa[-1] == len(ae) - 1`, the total atom count;
- `ae[-1]` is the dense entry count and must match the associated `VectorArray` length;
- segments and atoms may be empty, so adjacent differences in `sa` and `ae` may be zero;
- atoms may contain any number of contiguous entries, not only one.
- `atom_shapes` contains exactly one matching shape per current atom.

The default division of `N` entries is:

```python
Division(
    partition_segment_offsets=[0, 1],
    segment_atom_offsets=[0, N],
    atom_entry_offsets=[0, 1, ..., N],
)
```

For `N == 0`, the last two arrays are `[0, 0]` and `[0]`, respectively, giving the sole partition its required one empty segment and no atoms.

The initial convenience API should include:

```python
Division.default(entry_count, *, count_dtype=np.int64)

Division.from_counts(
    segments_per_partition,
    atoms_per_segment,
    entries_per_atom,
    *,
    atom_shapes=None,
    count_dtype=np.int64,
)
```

`from_counts` cumulatively sums the three count sequences into the corresponding offsets. It requires at least one partition count, every partition's segment count to be positive, the sum of `segments_per_partition` to equal `len(atoms_per_segment)`, and the sum of `atoms_per_segment` to equal `len(entries_per_atom)`. Atom and entry counts may be zero.

The convenience API also exposes the read-only properties `partition_count`, `segment_count`, `atom_count`, `entry_count`, and `count_dtype`; entry-span views for partitions, segments, current atoms, and requested latent depths; and `atom_layout_congruent(other)`. `EntrySpan(start, stop)` is the public immutable half-open dense-position interval used by these views. Full division equality compares offsets and normalized atom shapes; atom-layout congruence ignores segmentation while comparing complete restoration shapes per partition.

`ParenthesisGroupingFrame.enter(division, depth)` exposes the body division for a generalized parenthesis grouping. Its `exit(...)` method re-encapsulates a resulting body division, optionally accepting the number of piecewise child partitions belonging to each promoted unit. A projection with no promoted units has `body_division is None` and exits to its unchanged source division. This structure-only API is usable independently of the future compiler evaluator.

## Tagged array and array structure text

`parse_array_structure` and `format_array_structure` implement the structure portion of the array structure notation defined under _Tagged array and array structure notation_ in the specification. They support recursive latent braces and return or consume a `Division`. `parse_tagged_array` and `format_tagged_array` add the vector-space and coord-system tag plus the optional leading `:environment:` prefix.

`parse_iris_float` accepts Python float notation plus Iris fractions and postfix negation. `format_iris_float` uses Python's ordinary float string value, including `inf`, `-inf`, and `nan`. `parse_float_vector_entry` and `format_float_vector_entry` handle general angle-bracketed coordinate vectors, while the Digits entry helpers implement its compact three-character form with `?` as an exact `nan` coordinate. The `.iristest` harness delegates to these production parsers instead of maintaining a test-only array language.

## Vector-space tags

Vector-space tags are public values owned by a domain. A domain may initially expose its fixed set of tags as an enum, for example through a property or nested type on the domain class.

The tag design should not accidentally require one global enum containing every vector space from every domain. Before finalizing the type, decide whether user-defined or runtime-registered domains must be supported. If they must, the public contract should be an immutable, hashable tag or protocol, while built-in domains may still expose enums that satisfy that contract.

## Transformer-style execution

The preferred convenience method is:

```python
apply(input_array: VectorArray, *, rng_key: int = 0) -> VectorArray
```

It attaches the default input division, executes the represented Iris program, and drops the resulting output division.

The structured method is:

```python
apply_structured(
    input_array: VectorArray | StructuredVectorArray,
    *,
    rng_key: int = 0,
) -> StructuredVectorArray
```

When passed a `VectorArray`, it attaches the default input division. When passed a `StructuredVectorArray`, it uses the caller-supplied division as the input division. In both cases, the returned division is the division produced by the represented Iris program. "Preserve caller-supplied division" therefore means preserving it at the input boundary rather than requiring the output division to be identical; Iris operations may legitimately transform division.

`apply` accepts only an unstructured `VectorArray`, so it cannot silently discard caller-supplied input division. Callers with structured input use `apply_structured`.

## Generator execution

A generator exposes:

```python
generate(length: int, *, rng_key: int = 0) -> VectorArray
```

and:

```python
generate_structured(length: int, *, rng_key: int = 0) -> StructuredVectorArray
```

The unstructured method drops the generated division. The structured method returns it.

## Permuter execution

A permuter exposes the same `apply` and `apply_structured` methods as a transformer. These methods apply the computed permutation to the input vector values and return fresh, non-aliasing vector storage.

It also exposes index-only methods:

```python
get_permutation(
    input_array: VectorArray,
    *,
    rng_key: int = 0,
) -> count_array
```

and:

```python
get_permutation_structured(
    input_array: VectorArray | StructuredVectorArray,
    *,
    rng_key: int = 0,
) -> tuple[count_array, Division]
```

`get_permutation` attaches the default input division and drops the output division. `get_permutation_structured` attaches the default input division when necessary, otherwise uses the supplied input division, and returns the output division produced by execution with the index array. Returned index arrays have `count_dtype` and do not alias input storage.

## RNG default and `.iristest`

Every execution method defaults `rng_key` to `0`.

The `rng_key` call parameter may therefore be omitted from an `.iristest` case and resolves to `0`. Transformer and permuter cases with no other call parameters may omit the `call:` line entirely. Generator cases must still supply their required length, but may write only:

```text
call: length=4
```
