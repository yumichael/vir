# Iris language implementation

Status: Planned

Created: 2026-08-11

Author: Claude Opus 5 (Max effort)

## Outcome

Iris source compiles and runs. `compile_generator`, `compile_transformer`, `compile_permuter`, and `classify_source` return compilation results that implement the language defined by the [Iris specification](../systems/iris/spec/v0/spec.md) through the object surface defined by the [public API design](../systems/iris/api/public_api.md), rather than the placeholders that stand there now. The Digits and Color environments each supply the complete domain-binding contract, and the environment registry resolves `digits` and `color` to a core-language version and a domain version.

Every case in the `.iristest` conformance suite carries expected results and passes, with JIT enabled and disabled. Applications generate, transform, and permute color arrays end to end through the Color domain's `ColorArray` boundary.

This plan changes no language semantics. The specification stays normative; where this plan and the specification disagree, the specification is right and the plan is wrong. Outside its scope are the optional Unicode display mapping, further domains, and the art systems that will eventually drive Iris.

## Starting point

The repository already has the structural half of the public surface: the array and division data model (`VectorArray`, `StructuredVectorArray`, `Division`, `AtomShape`, `EntrySpan`), the tagged-array and array-structure notation parsers and printers, the structural `ParenthesisGroupingFrame`, grouping delimiter and square/parenthesis ambiguity validation, and the Color domain's boundary onto `vir.core.color`. The compile entry points validate their arguments, resolve the environment, and return identity or zero-filled placeholder results; `classify_source` raises.

Nothing that processes Iris source exists: no lexer, parser, analyzer, evaluator, or randomness. The conformance suite holds 727 hand-written cases across the two environments, of which 718 have no expected results and are collected as skips.

## Decisions

### Compilation pipeline

Compilation runs in four stages, each independently testable, with every diagnostic attributed to the stage that raised it so that the `compile_error` and `runtime_error` distinction the fixture format depends on is exact:

1. **Lexing** — tokens under the longest-token rule, greedy vector-space-name capture before `<`, the three number-literal forms, and the postfix negation marker.
2. **Parsing** — a syntax tree for the full grammar, including option rows, piecewise bodies, resequence bodies, open-wrap output-tail positions, and the square/parenthesis recognition and rejection rules.
3. **Analysis** — environment binding, in-source helper expansion, value kind and resolution inference, argument contracts, representative-read planning, permuter provenance, and static diagnostics, producing one analyzed program per accepted input vector-space specialization.
4. **Execution** — evaluation of an analyzed program against a runtime value.

The syntax tree is domain-independent, and every domain-dependent decision belongs to analysis. One parser therefore serves both environments, and space-dependent rejection — an unregistered coord letter, an unavailable mapping, an unbound operator — removes a specialization instead of failing the parse.

### Execution model

A runtime value is a value kind, a dense values array, a vector-space tag for vector values, a `Division`, and an input lineage. The public `Division` is the only structure representation; the evaluator gains the operations it needs there rather than growing a parallel internal model that can drift from the one callers see.

Evaluation is ordinary NumPy over dense arrays first. Numba kernels come later and stay behind the public API, following the rule the [native color work](2026-08-01_native_color_representations_and_conversions.md) established: public objects are ordinary Python and kernels are an internal detail. Semantics must not depend on JIT, because the default test pass sets `NUMBA_DISABLE_JIT=1`.

Static analysis proves at least what the conformance suite requires to be a compile error, and defers everything else to emitted runtime checks. The specification permits implementations to differ in what they prove, so later strengthening may move a diagnostic earlier but must not change which programs are accepted.

In-source helper expansion terminates without a recursion guard: a definition's own name is not in scope in its body, so no in-source helper can reach itself.

### Domains and environments

The specification deliberately leaves the domain-registration API and the environment registry outside its scope, so both are implementation-owned and defined by this work. A domain supplies exactly what _What a domain supplies_ enumerates: vector spaces, ordered coord systems and derived readable coords, direct mappings, the scaling and postfix-negation bindings including the exact-rational lift, the function registry, the binary-operator registry, the chain segmentation profile, value-changing flags, the domain scope, and the random behavior of its functions.

Digits is bound first. It is built for hand-traceable testing, its values are exact integers, and its single-digit source convention pushes numeric-syntax coverage into Color, so it exercises the structural core with the smallest numeric surface. Color follows with the mappings, fractions, ratio conversion, and domain-scope helpers that Digits cannot reach.

`domains.py` splits into per-domain modules as Digits acquires a registry. The Color `ColorArray` boundary keeps its current shape and location.

### Diagnostics

The specification leaves the observable diagnostic surface implementation-defined, but `.iristest` cases name stable codes, so the implementation owns a documented code registry. Compile-time and runtime exceptions carry a stable `code`, as `AmbiguousGroupingError` already does, and the `warn` policies emit documented warning categories. A code is added with the construct that raises it.

### Randomness

Iris derives one key per expanded random call site from the execution `rng_key` and the ordered call-site ID path, over the keyed service described in the [custom RNG plan](2026-08-02_custom_random_number_generation.md). Every Iris construct reaches randomness through a single internal source interface, so the provisional backend used before RNG-v1 is frozen can be replaced without touching construct implementations.

The conformance suite does not wait on that freeze. Its random cases are built to be backend-independent — forced outcomes, small sets of acceptable alternatives, and comparisons that turn on stream identity rather than on drawn values — so they are authored and passed with the constructs that implement them. What waits is any golden result that pins a particular stream, and the suite deliberately contains none.

### Conformance suite

Expected results are authored from the specification and never captured from the implementation. Capturing output would turn the suite into a record of whatever was built rather than a check on whether it is right. Digits cases are traced by hand, as the [Digits fixture conventions](../../tests/systems/iris/fixtures/digits/conformance/README.md) require. Color cases with floating results are computed from the specification's formulas along an independent path — core color conversions and plain NumPy — rather than through the Iris evaluator.

Each conformance topic is authored alongside the milestone that implements it, so a milestone lands with its fixtures unskipped instead of leaving a backlog of blank cases behind. A hand trace that disagrees with a case's stated intent is a signal about the specification, and is resolved there before the case is filled in.

Fixture format version 1 cannot express expected warnings, so cases covering the `warn` policies assert the accompanying value or error, and warning behavior itself is covered by ordinary pytest tests until the [fixture format](../systems/iris/testing/iristest.md) grows the syntax.

### Boundaries

- `vir.systems.iris` owns the language: lexing, parsing, analysis, evaluation, public arrays, environments and domains, diagnostics, and call-site key derivation.
- Dependencies flow one way. Iris depends on `vir.core.color` and `vir.core.random`; neither depends on Iris.
- Execution treats every input as read-only, returns fresh non-aliasing storage for values and index arrays alike, and requires input dtypes to match the compilation result's `value_dtype` and `count_dtype` exactly.
- The `.iristest` harness delegates to the production notation parsers, so the fixtures and the shipped printer cannot disagree about what an array means.

### Remaining decisions

- The [v0.11 review](../systems/iris/spec/v0/reviews/2026-08-12_03-55-51Z_v0.11_ClaudeOpus5Max.md) raises findings that decide what `length_guarantee` must compute — whether it answers about the intersection over accepted specializations, and whether a progression that is valid but not minimal conforms. Settle them in the specification before implementing the length reports.
- Whether the environment registry accepts domains registered at runtime. That answer fixes whether vector-space tags can remain per-domain enums or must become a public immutable, hashable protocol.
- How an analyzed program is represented for execution — a closure graph, an instruction list, or generated source. Decide once the analyzer's output shape has settled and before performance work begins.
- Which evaluation paths earn Numba kernels, and what performance targets they must meet. Both wait on profiling representative programs.
- Whether `.iristest` version 1 gains syntax for expected warnings, or warning coverage stays in ordinary tests permanently.

## Milestones

- [ ] Settle the implementation-facing contracts: the domain-registration API, the environment registry, the diagnostic-code registry, and the review findings that determine the length reports.
- [ ] Lex and parse the complete grammar, accepting every conformance-suite source line and rejecting malformed source with staged compile errors.
- [ ] Extend the division engine to what evaluation needs: atom layouts, congruence and value joins, resolution rebasing, grouping projections, and the structural postfix operations.
- [ ] Analyze parsed source into per-specialization programs, covering helper expansion, kind and resolution inference, argument contracts, representative-read plans, permuter provenance, and static diagnostics.
- [ ] Bind the Digits domain and execute all three compilation modes end to end; author and pass the Digits conformance fixtures.
- [ ] Bind the Color domain through core color, including its numeric contracts and domain-scope helpers; author and pass the Color conformance fixtures.
- [ ] Replace the provisional random source with the shared core RNG service once RNG-v1 exists, and validate call-site key derivation, explicit ID overrides, and per-unit key distinctness.
- [ ] Complete the reporting surface: `length_guarantee`, `assess_length`, `classify_source`, and the documented diagnostic and warning behavior.
- [ ] Record performance baselines, add Numba kernels where they pay, and document the public workflow with a studio example.

## Completion criteria

- Every public Iris entry point implements the specification for the `digits` and `color` environments, and no placeholder compilation result remains.
- Every `.iristest` case carries expected results authored from the specification, and the suite passes with no case skipped for missing results.
- Both domains supply the complete domain-binding contract, and the environment registry resolves each name to a core-language version and a domain version.
- Diagnostics carry stable codes, and each of the three policies produces the accepted, warned, and rejected behavior the specification defines, at compile time and at runtime.
- Execution never mutates caller storage, returns non-aliasing results, rejects mismatched dtypes, and produces the division the compiled program defines.
- Random results are reproducible for a given source, compile settings, input, and `rng_key`, do not depend on evaluation order, and come from the shared core RNG service.
- Results agree with JIT enabled and disabled.
- Representative Iris programs have recorded cold-compilation and warmed-execution baselines, with accepted targets and documented tradeoffs.
- The public API and fixture-format documents describe the shipped implementation, and Iris has user-facing documentation for compiling and executing programs.
- Formatting, lint, and the standard Poe test tasks pass.
