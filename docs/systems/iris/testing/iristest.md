# `.iristest` fixture format

Status: fixture format, version 1.

An `.iristest` file is a plain-text collection of Iris conformance cases. It is intentionally compact enough for large, hand-written suites while retaining explicit compilation settings, runtime inputs, output division, and stable pytest case identifiers.

Normative Iris behavior belongs in the versioned language specification. This document defines only the repository's test-fixture syntax and its mapping to the public Python API.

## File layout

A file contains:

1. one preamble;
2. one or more test-case blocks.

One or more physical empty lines separate blocks. Empty lines are not allowed inside a preamble or test case. Comment-only blocks are treated as prose and ignored.

Comments begin with `--` and continue to the end of the line. They may occupy a full line or follow fixture content.

The file extension is `.iristest`.

Pytest discovers `.iristest` files recursively under `tests/systems/iris/fixtures/`. Collected case IDs contain the fixture's relative path and Iris source line.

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

`smoke.iristest` holds a small set of complete, end-to-end cases for an environment. `conformance/` holds broader topic-oriented coverage of specification behavior. Use descriptive topic names without numeric prefixes: filenames categorize cases but do not impose an execution or reading order. Add subdirectories beneath `conformance/` only when one environment's topic list becomes difficult to scan.

## Preamble

The first non-comment block is the preamble:

```text
iristest: 1
environment: digits
settings: error_all count_dtype=int64 value_dtype=float64
```

`iristest` is the fixture-format version. The current and only supported version is `1`. Because Iris and this fixture format are not yet in production, additions to the format continue to evolve version 1 in place rather than retaining superseded implementations.

The required `environment` directive selects the registered Iris environment used as the compiler context and to interpret input and expected-output arrays. Version 1 supports `digits` and `color`. These lowercase values are environment registry identifiers; the corresponding proper domain names remain Digits and Color. A fixture file uses one environment for all its cases.

The `settings` directive is optional. When present, it supplies a file-wide settings clause containing at most one preset and zero or more whitespace-separated `name=value` assignments. File-wide settings are intended for stable blanket choices such as policies and dtypes. An empty `settings:` directive is invalid; omit the line when there are no file-wide settings.

Omitting the directive does not enable compiler defaults. After file and per-case settings are merged, each case must still resolve every applicable compilation setting explicitly.

Version 1 has no stateful mid-file setting sections. A case always names its compilation mode immediately beside its source. Comments may still be used as visual section headings.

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

There is no case-name record. Comments may describe or visually title a case, but are ignored by the harness. Pytest identifies each case using the fixture path and Iris source line. A structured naming directive may be added inside comments in a future format version if source locations prove insufficient.

Iris source must occupy exactly one physical line. Whitespace within that line retains the ordinary Iris meaning of being semantically insignificant. The harness passes this line to the compiler verbatim and supplies the file's `environment` separately. It never synthesizes or prepends an Iris environment prefix. A source line may contain an explicit environment prefix when that syntax is itself under test.

## Compilation modes and settings

The compilation-mode line has this syntax:

```text
mode
mode: [preset] [name=value ...]
```

`mode` is `generator`, `transformer`, or `permuter`. The colon introduces a per-case settings clause. It is required when a preset or assignments follow and invalid when the mode has no local settings.

The settings presets are:

```text
allow_all
warn_all
error_all
```

Each preset sets every policy-valued setting applicable to the case's compilation mode. It does not set dtypes. Generator and transformer cases receive `inexact_index_policy`, `representative_read_policy`, and `nan_output_policy`; permuter cases receive the first two.

A settings clause accepts at most one preset. Explicit assignments in the same clause override the preset, regardless of token order. For example:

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

`nan_output_policy` is required for generators and transformers and does not apply to permuters. A recognized file-wide setting that does not apply to a case's mode is ignored, allowing one blanket settings clause to serve a mixed-mode file. An inapplicable setting written on the case's own mode line is rejected as likely unintended. Unknown setting names are always rejected.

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

`rng_key` may be omitted and defaults to `0`, matching the public execution methods. A transformer or permuter with no other call parameters may omit `call:` entirely. A generator must supply `length`; therefore this is sufficient:

```text
call: length=4
```

## Tagged arrays and division

Transformer and permuter inputs and vector-valued expected results use the tagged array notation defined by the active Iris specification. The fixture's `environment` directive supplies the notation's environment when its optional leading `:environment:` is omitted. When the prefix is written, it must name that same environment:

```text
ten(abc): 123 456 789
:digits:ten(abc): 123 456 789
```

The file environment determines the registered vector spaces and coord systems. Version 1 fixtures use the base forms `ten(abc)` and `sten(abc)` in `digits`, and `s(rgb)`, `ss(cmy)`, `lin(rgb)`, and `ok(lab)` in `color`. The general angle-bracketed float-vector entry form is accepted in either environment; Digits additionally accepts its compact three-character form.

The harness enforces the active specification's single-digit source convention for Digits fixtures. That restriction applies only to the case's Iris source line, not to tagged input or expected-result arrays.

## Expected results

A case may temporarily end immediately after `=` while its expected results are still being authored. The harness parses and collects such a case, and pytest reports it as skipped with a missing-results reason. This keeps incomplete cases visible without silently passing them or preventing the rest of the fixture suite from collecting. A case that omits the `=` line entirely remains a syntax error.

Generator and transformer results repeat the specification's tagged array notation:

```text
=
ten(abc): [({000} {111})] [({222})]
```

Expected coordinates in both environments require the same vector-space tag, division, shape, and `value_dtype`, then use behavior equivalent to `numpy.testing.assert_allclose(..., rtol=0, atol=0, equal_nan=True)`. Coordinates are therefore exact in version 1 except that corresponding `nan` values compare equal. The harness keeps tolerances as an environment-level choice so Color may adopt nonzero tolerances later without weakening Digits comparisons.

Infinities must have the same sign and location. Permutation indices and all division offsets are also exact.

Permuter results use `indices:` followed by the array structure notation's division markers around nonnegative integer entries:

```text
=
indices: 2 1 0
```

Each result line after `=` is an acceptable alternative. Because an explicit or defaulted `rng_key` makes Iris randomness deterministic, alternatives should be rare and used only when the specification deliberately permits more than one result.

Bare error directives accept any error raised at the named stage:

```text
=
compile_error
runtime_error
```

These are independent alternatives: the case accepts any compile-time error or any runtime error. To require a particular stable diagnostic code, add a colon and the code:

```text
=
compile_error: UNKNOWN_VECTOR_SPACE
```

or:

```text
=
runtime_error: NONUNIFORM_REPRESENTATIVE_READ
```

Every line after `=` independently describes one acceptable terminal result. Valid results, compile errors, and runtime errors may appear together. Different acceptable errors occupy separate lines:

```text
=
compile_error: STATIC_LENGTH_MISMATCH
runtime_error: DYNAMIC_LENGTH_MISMATCH
runtime_error: COUNT_OVERFLOW
ten(abc): 123 456 789
```

Each coded error line contains exactly one code. Writing several codes on one line does not express alternatives; write another result line instead. Full exception messages are not part of the fixture contract.

Expected warnings are not representable in version 1. Unlike terminal results, warnings accompany a successful value or an error, so adding them requires syntax that associates a set of warnings with a particular allowed outcome.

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
