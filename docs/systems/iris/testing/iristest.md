# `.iristest` fixture format

Status: initial harness format, version 1.

An `.iristest` file is a plain-text collection of Iris conformance cases. It is intentionally compact enough for
large, hand-written suites while retaining explicit compilation settings, runtime inputs, output division, and stable
pytest case names.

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

## Preamble

The first non-comment block is the preamble:

```text
iristest: 1
settings: count_dtype=int64 value_dtype=float64
```

`iristest` is the fixture-format version. Version 1 requires it to be `1`.

`settings` supplies file-wide compilation settings as whitespace-separated `name=value` tokens. File-wide settings
are intended for stable blanket choices such as the two dtypes. They apply to every case in the file.

Version 1 deliberately has no stateful mid-file setting sections. A case always names its compilation profile
immediately beside its source, so a distant section heading cannot silently change its policy settings after
scrolling out of view. Comments may still be used as visual section headings.

## Test cases

A test case has this order:

1. an optional `case:` name;
2. exactly one line of Iris source;
3. one compilation-profile line;
4. an optional `call:` line;
5. one input-array line for transformers and permuters;
6. a line containing only `=`;
7. one or more alternative expected-result lines, or one expected-error line.

For example:

```text
case: transformer identity
:test:<I
transformer_error_all:
ten(abc): 123 456 789
=
ten(abc): 123 456 789
```

Case names should be unique within a file and are used in pytest IDs. When omitted, the harness constructs an ID from
the fixture path and source line.

Iris source must occupy exactly one physical line. Whitespace within that line retains the ordinary Iris meaning of
being semantically insignificant.

## Compilation profiles and settings

The compilation-profile line has this syntax:

```text
profile_name: [name=value ...]
```

The initial built-in profiles are:

```text
generator_allow_all
generator_warn_all
generator_error_all
transformer_allow_all
transformer_warn_all
transformer_error_all
permuter_allow_all
permuter_warn_all
permuter_error_all
```

`allow_all`, `warn_all`, and `error_all` set every policy-valued setting accepted by that compilation mode. They do
not set dtypes. Generator and transformer profiles set `inexact_index_policy`, `representative_read_policy`, and
`nan_output_policy`; permuter profiles set the first two.

The unprofiled names `generator`, `transformer`, and `permuter` are also accepted. They contribute no policy settings,
so the file and case must explicitly provide all applicable settings.

Settings resolve in this order, with later values overriding earlier ones:

1. file-wide `settings`;
2. the named compilation profile;
3. settings written after the profile's colon.

After merging, every applicable setting must be present. Version 1 recognizes:

```text
count_dtype=int32|int64
value_dtype=float32|float64
inexact_index_policy=allow|warn|error
representative_read_policy=allow|warn|error
nan_output_policy=allow|warn|error
```

`nan_output_policy` is required for generators and transformers and rejected for permuters.

## Runtime call parameters

Call parameters are also whitespace-separated:

```text
call: length=4 rng_key=123
```

`rng_key` may be omitted and defaults to `0`, matching the public execution methods. A transformer or permuter with
no other call parameters may omit `call:` entirely. A generator must supply `length`; therefore this is sufficient:

```text
call: length=4
```

## Test-domain arrays and division

Version 1 array literals use the Test domain's base coord system:

```text
ten(abc): 123 456 789
sten(abc): 458 229 123
```

The coord-system name is required and must be `abc`. Each vector is exactly three decimal digits, including leading
zeros when necessary. The digits become the three floating-point base coords.

Division markers form a strict hierarchy:

```text
[ partition ]
( segment )
{ atom }
```

Omitted levels receive these defaults:

- no `[…]` markers means one partition spanning the entire array;
- within a partition, no `(…)` markers means one segment spanning that partition;
- within a segment, no `{…}` markers means one single-entry atom per entry.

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

Empty structure remains distinguishable:

```text
ten(abc): [] []      -- Two empty partitions, each with its implicit empty segment.
ten(abc): [() ()]    -- One partition containing two empty segments.
```

Within any array literal, markers describe structure only. Entries remain in their written dense order.

## Expected results

Generator and transformer results repeat the tagged vector-array syntax:

```text
=
ten(abc): [({000} {111})] [({222})]
```

Permuter results use `indices:` followed by the same division grammar:

```text
=
indices: 2 1 0
```

Each result line after `=` is an acceptable alternative. Because an explicit or defaulted `rng_key` makes Iris
randomness deterministic, alternatives should be rare and used only when the specification deliberately permits
more than one result.

Expected errors use stable diagnostic codes:

```text
=
compile-error: UNKNOWN_VECTOR_SPACE
```

or:

```text
=
runtime-error: NONUNIFORM_REPRESENTATIVE_READ
```

An error expectation is mutually exclusive with value or permutation alternatives. Full exception messages are not
part of the fixture contract.

## Complete example

```text
iristest: 1
settings: count_dtype=int64 value_dtype=float64

case: transformer identity
:test:<I
transformer_error_all:
ten(abc): 123 456 789
=
ten(abc): 123 456 789

case: reverse atoms
:test:<@
permuter_error_all:
ten(abc): 123 456 789
=
indices: 2 1 0

case: test ramp
:test:ten<K
generator_error_all:
call: length=3
=
ten(abc): 000 111 222
```
