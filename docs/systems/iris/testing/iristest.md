# `.iristest` fixture format

Status: fixture format, version 1.

An `.iristest` file is a plain-text collection of Iris conformance cases. It is intentionally compact enough for
large, hand-written suites while retaining explicit compilation settings, runtime inputs, output division, and stable
pytest case identifiers.

Normative Iris behavior belongs in the versioned language specification. This document defines only the repository's
test-fixture syntax and its mapping to the public Python API.

## File layout

A file contains:

1. one preamble;
2. one or more test-case blocks.

One or more physical empty lines separate blocks. Empty lines are not allowed inside a preamble or test case.
Comment-only blocks are treated as prose and ignored.

Comments begin with `--` and continue to the end of the line. They may occupy a full line or follow fixture content.

The file extension is `.iristest`.

Pytest discovers `.iristest` files recursively under `tests/systems/iris/fixtures/`. Collected case IDs contain the
fixture's relative path and Iris source line.

Repository fixtures are organized by environment:

```text
fixtures/
  digits/
    smoke.iristest
    conformance/
      <topic>.iristest
  color/
    smoke.iristest
    conformance/
```

`smoke.iristest` holds a small set of complete, end-to-end cases for an environment. `conformance/` holds broader
topic-oriented coverage of specification behavior. Use descriptive topic names without numeric prefixes: filenames
categorize cases but do not impose an execution or reading order. Add subdirectories beneath `conformance/` only when
one environment's topic list becomes difficult to scan.

## Preamble

The first non-comment block is the preamble:

```text
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64
```

`iristest` is the fixture-format version. The current and only supported version is `1`. Because Iris and this fixture
format are not yet in production, additions to the format continue to evolve version 1 in place rather than retaining
superseded implementations.

The required `environment` directive selects the registered Iris environment used as the compiler context and to
interpret input and expected-output arrays. Version 1 supports `digits` and `color`. These lowercase values are
environment registry identifiers; the corresponding proper domain names remain Digits and Color. A fixture file
uses one environment for all its cases.

The `settings` directive is optional. When present, it supplies a file-wide settings clause containing at most one
preset and zero or more whitespace-separated `name=value` assignments. File-wide settings are intended for stable
blanket choices such as policies and dtypes. An empty `settings:` directive is invalid; omit the line when there are
no file-wide settings.

Omitting the directive does not enable compiler defaults. After file and per-case settings are merged, each case must
still resolve every applicable compilation setting explicitly.

Version 1 has no stateful mid-file setting sections. A case always names its compilation mode immediately
beside its source. Comments may still be used as visual section headings.

## Test cases

A test case has this order:

1. exactly one line of Iris source;
2. one compilation-mode line;
3. an optional `call:` line;
4. one input-array line for transformers and permuters;
5. a line containing only `=`;
6. zero or more alternative expected-result lines.

For example:

```text
<I
transformer
ten(abc): 123 456 789
=
ten(abc): 123 456 789
```

There is no case-name record. Comments may describe or visually title a case, but are ignored by the harness. Pytest
identifies each case using the fixture path and Iris source line. A structured naming directive may be added inside
comments in a future format version if source locations prove insufficient.

Iris source must occupy exactly one physical line. Whitespace within that line retains the ordinary Iris meaning of
being semantically insignificant. The harness passes this line to the compiler verbatim and supplies the file's
`environment` separately. It never synthesizes or prepends an Iris environment prefix. A source line may contain an
explicit environment prefix when that syntax is itself under test.

## Compilation modes and settings

The compilation-mode line has this syntax:

```text
mode
mode: [preset] [name=value ...]
```

`mode` is `generator`, `transformer`, or `permuter`. The colon introduces a per-case settings clause. It is required
when a preset or assignments follow and invalid when the mode has no local settings.

The settings presets are:

```text
allow_all
warn_all
error_all
```

Each preset sets every policy-valued setting applicable to the case's compilation mode. It does not set dtypes.
Generator and transformer cases receive `inexact_index_policy`, `representative_read_policy`, and
`nan_output_policy`; permuter cases receive the first two.

A settings clause accepts at most one preset. Explicit assignments in the same clause override the preset, regardless
of token order. For example:

```text
transformer: error_all inexact_index_policy=allow
```

Settings resolve in this order, with later values overriding earlier ones:

1. the file-wide preset;
2. file-wide assignments;
3. the per-case preset;
4. per-case assignments.

After merging, every applicable setting must be present. Version 1 recognizes:

```text
count_dtype=int32|int64
value_dtype=float32|float64
inexact_index_policy=allow|warn|error
representative_read_policy=allow|warn|error
nan_output_policy=allow|warn|error
```

`nan_output_policy` is required for generators and transformers and does not apply to permuters. A recognized
file-wide setting that does not apply to a case's mode is ignored, allowing one blanket settings clause to serve a
mixed-mode file. An inapplicable setting written on the case's own mode line is rejected as likely unintended.
Unknown setting names are always rejected.

## Runtime call parameters

Call parameters are also whitespace-separated:

```text
call: length=4 rng_key=123
```

For a transformer or permuter, the optional `call:` line comes before the input-array line:

```text
<I
transformer
call: rng_key=123
ten(abc): 123 456 789
=
ten(abc): 123 456 789
```

`rng_key` may be omitted and defaults to `0`, matching the public execution methods. A transformer or permuter with
no other call parameters may omit `call:` entirely. A generator must supply `length`; therefore this is sufficient:

```text
call: length=4
```

## Arrays and division

An array line begins with a vector-space name and an explicit coord-system name:

```text
space(coords): entries
```

The file environment determines the recognized vector spaces, coord systems, and entry syntax. Version 1 array lines
use base coord systems: `ten(abc)` and `sten(abc)` in `digits`; `s(rgb)`, `lin(rgb)`, and `ok(lab)` in `color`.

### Digits entries

Digits arrays retain their compact three-digit entry syntax:

```text
ten(abc): 123 456 789
sten(abc): 458 229 123
```

The coord-system name is required and must be `abc`. Each vector is exactly three characters. A decimal digit denotes
that floating-point base coord, including leading zeros when necessary. `?` denotes an exact `nan` coordinate rather
than a wildcard, so `1?3` and `???` are valid entries.

The harness enforces the active specification's single-digit source convention for Digits fixtures. The restriction
is checked only on the Iris source line; use the Color environment for every other valid or malformed numeric spelling.

### Float vector entries

Color arrays use an angle-bracketed group of whitespace-separated floating-point coordinates for each entry:

```text
s(rgb): <0.5 1.0 -2.25> <inf nan 3e-09>
```

Everything between one matching `<` and `>` belongs to one vector entry. The coordinate count must equal the vector
space's dimension count. All built-in Color spaces currently have three coordinates.

Numeric tokens accept Iris number notation, including integers, decimals, fractions, and postfix arithmetic negation.
Thus `1/3`, `1/0`, `1/0'`, and `0/0` denote one third, positive infinity, negative infinity, and `nan`. The canonical
special-value spellings are `1/0`, `1/0'`, and `0/0`. Legacy Python floating-point spellings such as `-2.25`, `inf`,
`nan`, and `3e-09` remain accepted so existing array text remains a subset of version 1.

The division grammar composes around complete angle-bracketed entries in exactly the same way as around Digits
entries. For example:

```text
s(rgb): [{<0.5 1.0 -2.25> <2.0 3.0 4.0>}{<4.0 5.0 6.0>}]
```

Division markers form a strict hierarchy:

```text
[ partition ]
( segment )
{ atom }
```

Braces may nest recursively inside an atom to describe explicit **latent atomization**. At any atom level, its body
contains either entry tokens or child atoms, never both:

```text
ten(abc): [({123 456})]                  -- One two-entry atom; deeper atomization is implicit.
ten(abc): [({{123 456}})]                -- One explicit two-entry latent atom.
ten(abc): [({{{123 456}} {789}})]        -- Ragged explicit latent structure.
ten(abc): [({{} {}})]                    -- Two distinct empty latent atoms.
```

The parent atom's entries are the dense flattening of its written descendants. Missing latent structure denotes the
implicit infinite singleton tail: a nonempty atom has one latent child per entry, each one-entry atom has one
same-entry child indefinitely, and an empty atom has no implicit children. An explicit suffix equal to that canonical
tail may normalize away; explicit unary multi-entry layers and explicit empty children remain significant.

For division units containing at least one entry, omitted levels receive these defaults:

- on a nonempty array, no `[…]` markers means one partition spanning the entire array;
- within a nonempty partition, no `(…)` markers means one segment spanning that partition;
- within a nonempty segment, no `{…}` markers means one single-entry atom per entry.

If a level's markers appear within a parent, those markers must cover all contents at that level. Marked and unmarked
siblings cannot be mixed.

These are equivalent:

```text
ten(abc): 123 456 789
ten(abc): [({123} {456} {789})]
```

Multi-entry and empty atoms are permitted:

```text
ten(abc): [{123 456}] [({})]
```

### Empty structure and semantic validity

A zero-entry division unit exists only when its own markers are written. Omitting the next level inside a zero-entry
parent means that the parent has zero children at that level; it does not create an implicit empty child. Each empty
unit is independent, so multiple empty units at any level remain distinguishable:

```text
ten(abc):             -- Canonical empty division.
ten(abc): []          -- Also normalized to the canonical empty division.
ten(abc): [] []       -- Two empty partitions, each normalized to one empty segment.
ten(abc): [()]        -- One partition containing one empty segment and zero atoms.
ten(abc): [() ()]     -- One partition containing two empty segments.
ten(abc): [({})]      -- One partition containing one segment containing one empty atom.
ten(abc): [({} {})]   -- One partition containing one segment containing two empty atoms.
```

This is a property of the `.iristest` marker grammar, not a relaxation of the Iris specification. The grammar can
describe a structurally well-formed hierarchy that the active Iris specification or public API rejects semantically.
Under Iris v0.8, for example, a division must have at least one partition and every partition must have at least one
segment. Consequently, `ten(abc):` and `ten(abc): []` are expressible by the test syntax but are not valid v0.8 Iris
divisions. The canonical v0.8 empty division is written fully explicitly as `ten(abc): [()]`.

Levels must remain properly nested even when units are empty. `[{}]` is syntactically invalid because it places an atom
directly inside an empty partition, skipping the segment level; write `[({})]` instead. Semantic validation happens
after this syntactic hierarchy validation.

Within any array literal, markers describe structure only. Entries remain in their written dense order.

## Expected results

A case may temporarily end immediately after `=` while its expected results are still being authored. The harness
parses and collects such a case, and pytest reports it as skipped with a missing-results reason. This keeps incomplete
cases visible without silently passing them or preventing the rest of the fixture suite from collecting. A case that
omits the `=` line entirely remains a syntax error.

Generator and transformer results repeat the tagged vector-array syntax:

```text
=
ten(abc): [({000} {111})] [({222})]
```

Expected coordinates in both environments require the same vector-space tag, division, shape, and `value_dtype`, then
use behavior equivalent to `numpy.testing.assert_allclose(..., rtol=0, atol=0, equal_nan=True)`. Coordinates are
therefore exact in version 1 except that corresponding `nan` values compare equal. The harness keeps tolerances as an
environment-level choice so Color may adopt nonzero tolerances later without weakening Digits comparisons.

Infinities must have the same sign and location. Permutation indices and all division offsets are also exact.

Permuter results use `indices:` followed by the same division grammar:

```text
=
indices: 2 1 0
```

Each result line after `=` is an acceptable alternative. Because an explicit or defaulted `rng_key` makes Iris
randomness deterministic, alternatives should be rare and used only when the specification deliberately permits
more than one result.

Bare error directives accept any error raised at the named stage:

```text
=
compile_error
runtime_error
```

These are independent alternatives: the case accepts any compile-time error or any runtime error. To require a
particular stable diagnostic code, add a colon and the code:

```text
=
compile_error: UNKNOWN_VECTOR_SPACE
```

or:

```text
=
runtime_error: NONUNIFORM_REPRESENTATIVE_READ
```

Every line after `=` independently describes one acceptable terminal result. Valid results, compile errors, and
runtime errors may appear together. Different acceptable errors occupy separate lines:

```text
=
compile_error: STATIC_LENGTH_MISMATCH
runtime_error: DYNAMIC_LENGTH_MISMATCH
runtime_error: COUNT_OVERFLOW
ten(abc): 123 456 789
```

Each coded error line contains exactly one code. Writing several codes on one line does not express alternatives;
write another result line instead. Full exception messages are not part of the fixture contract.

Expected warnings are not representable in version 1. Unlike terminal results, warnings accompany a successful value
or an error, so adding them requires syntax that associates a set of warnings with a particular allowed outcome.

## Complete example

```text
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64

-- Identity transformer.
<I
transformer
ten(abc): 123 456 789
=
ten(abc): 123 456 789

-- Reverse the default atoms.
<@
permuter
ten(abc): 123 456 789
=
indices: 2 1 0

-- Generate a Digits-domain ramp.
ten<K
generator
call: length=3
=
ten(abc): 000 111 222
```
