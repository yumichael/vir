# Python type-checker benchmark — 2026-09-23

Follow-up: [baseline equivalence audit — 2026-09-24](baseline_audit_2026-09-24.md).

Measured 2026-09-23 on this checkout's macOS arm64 machine, Python 3.12.13, NumPy 2.2.6, Numba 0.61.2. Git HEAD: `680bdba5427e76a0a1f70d08b90a9f91e77b8d37`. Selected indexed Python files: **112**, from `src/`, `scripts/`, and `tests/`, excluding `_vendor` and `throwaway` directories. The benchmark did not change repository settings, dependencies, Git state, or stashes. This archive retains the report, reproduction scripts, small probe sources, timing samples, and probe diagnostics. The measured repository source is preserved by the recorded Git commit; its [file hashes](results/source_hashes.json) were verified against that commit when archived.

## Result

Rust-based alternatives materially reduce the fresh-check delay. Zuban is the stronger migration candidate for this repository's strict typing goals; ty is the fastest, but the tested release loses more useful information at Numba boundaries and does not reject arbitrary uses of `Any`. Pyrefly is also a serious candidate, with stronger checks in some areas and native baselines, but the tested baseline matching silently suppresses additional matching errors. None of the alternatives is equivalent to basedpyright's `all` preset. A migration should explicitly address the lost checks and baseline/editor integration before replacing the existing gate.

## Timing

| Checker | Checker median, 7 runs | Checker range | End-to-end median, 5 runs |
| --- | ---: | ---: | ---: |
| basedpyright_gate | 4.219 s | 4.132–4.230 s | 4.431 s |
| zuban_strict | 0.385 s | 0.379–0.398 s | 0.581 s |
| ty_all | 0.113 s | 0.111–0.124 s | 0.322 s |
| pyrefly_all | 0.712 s | 0.627–0.725 s | 0.925 s |

Versions: **basedpyright 1.40.1**, **Zuban 0.10.0**, **ty 0.0.83**, **Pyrefly 1.3.1**. End-to-end medians include `uv run --no-sync`, Python process startup, reading the index, the existing baseline-subset guard, snapshot creation, isolated dependency exposure, checker execution, and snapshot cleanup. Basedpyright's end-to-end measurement invokes the actual existing staged-check command. The alternatives use the benchmark wrapper, so those are prototype timings rather than timings for an implemented replacement hook. These measure only the type-checking portion of a commit, not Ruff, Markdown, or Prettier.

Zuban and ty are approximately **7.6×** and **13.7×** faster end to end, respectively. Pyrefly is approximately **4.8×** faster end to end. The checker engines alone are about **11×** and **37×** faster. Snapshot/setup overhead is about 0.13 s. The 11× and 37× engine speedups above refer to Zuban and ty, respectively.

Each trial used a new process and a newly materialized snapshot, with timed checks run sequentially. Execution order was rotated for the first three engines; Pyrefly was added and measured in a separate batch after the user requested it. No daemon or successful-result cache was used. The OS filesystem cache was warm; these are fresh analyses, not cold-boot disk benchmarks. Downloads and package installation were excluded. Output was captured, not rendered in a terminal. This is one machine and repository state, not a general performance ranking.

Basedpyright used its existing baseline and exited 0. Zuban and ty reported existing diagnostics and exited 1. A second basedpyright measurement without baseline suppression took **4.246 s**, showing suppression/output differences do not explain the gap. Zuban and ty timings do **not** include a future candidate-specific baseline matcher, because neither consumed basedpyright's baseline. Pyrefly was also measured with a freshly generated native baseline and `--error-stale-baseline`: its end-to-end median was **0.932 s**, with all five runs exiting 0. This is essentially the same as its raw-diagnostic run. The existing structural no-growth guard was included in every wrapper run.

## Configuration and scope

- Pyrefly: `preset = "all"`, Python 3.12, platform all, `strict-partial-subtyping = true`, `treat-all-caps-as-final = true`, and only Pyrefly-specific ignore comments enabled. Explicit config and the same 112 files/dependencies. All mode enables its strict callable-subtyping and all diagnostic kinds. Default return inference remains enabled. Pyrefly explicitly reported 112 project modules in every run.
- basedpyright: the repository's `typeCheckingMode = "all"`, Python 3.12, platform All, baseline lock mode, and isolated dependency environment; explicit 112-file include list for engine comparisons. The real staged command retains the repository's normal discovery.
- Zuban: default inference mode with `--strict`, `--disallow-any-expr`, `--disallow-any-explicit`, `--disallow-any-decorated`, `--disallow-any-unimported`, `--disallow-untyped-globals`, `--warn-unreachable`, `--warn-no-return`, and `--strict-bytes`; Python 3.12 and the same dependencies. An empty explicit mypy configuration prevents inherited user config. Some supported Any flags are hidden from its help text but were accepted and their behavior was confirmed by probes. Default platform was macOS; separate darwin, linux, and win32 target runs produced byte-identical diagnostic output in this snapshot.
- ty: `--error all`, `analysis.strict-equality-semantics=true`, `analysis.strict-generic-narrowing=true`, and `analysis.respect-type-ignore-comments=false`; Python 3.12, platform all, and the same dependencies. No user-level ty config was present. All-rules mode is intentionally aggressive and can report policy diagnostics on otherwise runnable code.

All tools receive an explicit identical file list and `src` search path. Dependency exposure excludes editable-install `.pth` files and live `vir` package links. The synthetic interpreter's `sys.path` was inspected to confirm it resolves the isolated environment. NumPy types were demonstrably resolved, and a deliberately missing module produced an import diagnostic in all four engines.

The existing code generated 9,742 basedpyright diagnostics, 8,475 Zuban diagnostics, 354 ty diagnostics, and 5,038 Pyrefly diagnostics before suppression. These are **not quality scores**: 6,954 Zuban diagnostics use the broad `misc` code, largely for Any-related checks, and 162 ty diagnostics flag dynamic decorator returns. Different policies, inference, and diagnostic granularity make the totals incomparable.

## Behavioral probes

There are **26 paired good/bad examples plus a missing-import check**. Both variants were analyzed to distinguish detection of the injected error from a generic complaint already present in valid code. They cover ordinary Python, inferred returns, typing discipline, NumPy, Numba, and two real repository APIs. These are targeted smoke tests, not a complete typing conformance suite or precision/recall measurement.

“Direct” means the checker identifies the introduced type-contract violation. “Any/Unknown on both variants” means both the good and bad program are rejected because their types are unknown, without identifying the actual incompatibility. That distinction matters when existing diagnostics are baselined. An annotation mismatch is a static contract violation; it need not make Numba compilation fail, because Numba does not enforce Python annotations as runtime signatures.

| Probe | basedpyright | Zuban | ty | Pyrefly |
| --- | --- | --- | --- | --- |
| [python_argument](probes/python_argument_bad.py) | Direct | Direct | Direct | Direct |
| [python_return](probes/python_return_bad.py) | Direct | Direct | Direct | Direct |
| [python_optional](probes/python_optional_bad.py) | Direct | Direct | Direct | Direct |
| [python_inferred_return](probes/python_inferred_return_bad.py) | Direct | Direct + annotation policy | Unknown on both variants | Direct + annotation policy |
| [python_untyped_body](probes/python_untyped_body_bad.py) | Direct | Direct + annotation policy | Direct | Direct + annotation policy |
| [python_missing_annotation](probes/python_missing_annotation_bad.py) | Missing parameter annotation | Missing parameter annotation | Unknown return; no annotation requirement | Missing parameter annotation |
| [python_explicit_any](probes/python_explicit_any_bad.py) | Rejected | Rejected | Missed | Rejected |
| [python_any_expression](probes/python_any_expression_bad.py) | Rejected | Rejected | Missed | Unknown variable policy |
| [python_any_return](probes/python_any_return_bad.py) | Rejected | Rejected | Rejected | Rejected |
| [python_bare_generic](probes/python_bare_generic_bad.py) | Rejected | Rejected | Rejected | Rejected |
| [numpy_dtype_argument](probes/numpy_dtype_argument_bad.py) | Direct | Direct | Direct | Direct |
| [numpy_dtype_return](probes/numpy_dtype_return_bad.py) | Direct | Direct | Direct | Direct |
| [numpy_attribute](probes/numpy_attribute_bad.py) | Direct | Direct | Direct | Direct |
| [numpy_scalar](probes/numpy_scalar_bad.py) | Direct | Direct | Direct | Direct |
| [numpy_shape](probes/numpy_shape_bad.py) | Missed | Missed | Missed | Missed |
| [numba_body](probes/numba_body_bad.py) | Direct | Direct | Direct | Direct |
| [numba_argument](probes/numba_argument_bad.py) | Direct | Direct + Any policy | Decorator warning only | Unknown result on both variants |
| [numba_factory_argument](probes/numba_factory_argument_bad.py) | Direct | Direct + Any policy | Decorator warning only | Direct |
| [numba_numpy_argument](probes/numba_numpy_argument_bad.py) | Direct | Direct + Any policy | Decorator warning only | Unknown result on both variants |
| [numba_jitclass_argument](probes/numba_jitclass_argument_bad.py) | Direct; good variant also has false positive | Direct; good variant also has export diagnostic | Direct | Direct; export diagnostic on good variant |
| [numba_return_assignment](probes/numba_return_assignment_bad.py) | Direct | Any on both variants | Unknown on both variants | No return incompatibility; import diagnostic only |
| [python_invalid_cast](probes/python_invalid_cast_bad.py) | Direct | Missed | Direct | Direct |
| [python_override](probes/python_override_bad.py) | Direct | Direct | Direct | Direct |
| [python_uninitialized_attribute](probes/python_uninitialized_attribute_bad.py) | Direct | Missed | Missed | Missed |
| [repo_entry_span](probes/repo_entry_span_bad.py) | Direct | Direct | Direct | Direct |
| [repo_numba_vector](probes/repo_numba_vector_bad.py) | Unknown on both variants | Any on both variants | Missed | Missed |
| [missing_import](probes/missing_import.py) | Direct | Direct | Direct | Direct |

### Findings that matter for vir

All four identify the tested NumPy dtype argument/return mismatches, nonexistent array attributes, and scalar return mismatches. All four miss the incompatible `(2, 3) + (4, 5)` broadcasting example; the inferred types do not establish those array dimensions. Shape validation still needs runtime checks/tests.

Basedpyright and Zuban catch bad arguments to annotated `@njit` and `@njit(cache=True)` functions, including an NDArray dtype mismatch. ty reports an unknown decorator result but does not report those bad calls. A preexisting, baselined decorator diagnostic would not distinguish a newly broken call.

For an annotated Numba function returning `int`, basedpyright identifies an assignment to `str` as wrong. Zuban infers the callable's return as Any, while retaining its parameter type. ty loses the callable type. Their strict modes reject even the good assignment due to Any/Unknown; that is useful enforcement at a new boundary but weaker information for already-baselined code.

Zuban also misses the tested disjoint `cast(int, "oops")` and an instance attribute declared but never initialized. ty catches the disjoint cast, but misses the uninitialized attribute. Basedpyright catches both.

Zuban and basedpyright reject explicit Any annotations and arbitrary member access on the Any value returned by `json.loads`; ty all-rules mode accepts these examples. ty's strict unsound-return rule does reject returning such a value as an annotated int. Ruff annotation rules can address some missing-annotation policies, but do not by themselves provide general Any-expression tracking.

For an unannotated function returning a string literal, basedpyright infers the return precisely and accepts the good assignment. Zuban detects the bad assignment, but also demands an explicit return annotation and rejects an untyped call in the good example. ty treats the return as Unknown and rejects both annotated assignments under its unsound-assignment rule. This illustrates the additional annotation burden and loss of useful inference under the tested modes.

None of the four checkers directly identifies the invalid `add_2d((1, 2), 42)` call to the repository's currently unannotated, Numba-decorated function. Basedpyright and Zuban flag missing type information in both variants; ty and Pyrefly accept the call. Switching engines does not make unannotated dynamic boundaries fully verified.

### Good-code controls

Not every diagnostic on a runnable example is a false positive: missing annotations, Any propagation, and missing override decorators are intentional policies here. However, basedpyright reports “Expected 0 positional arguments” on a valid `@jitclass([("count", int64)])` decorator, and Zuban reports that `numba.experimental` does not explicitly export `jitclass`. The good jitclass example and three good njit examples were executed with `NUMBA_DISABLE_JIT=0` and succeeded. This is concrete evidence that Numba integration needs attention under any checker; basedpyright is not a perfect reference implementation.

### Pyrefly findings

Pyrefly matches the tested ordinary Python and NumPy error detection, catches invalid casts, requires missing annotations, rejects explicit Any, and flags the tested Any expression through an unknown-variable diagnostic. It infers the unannotated string-returning function well enough to identify the incompatible assignment, while also requiring its return annotation. It misses the uninitialized instance attribute.

Numba behavior depends on decorator form: Pyrefly preserves enough information through `@njit(cache=True)` to reject the bad argument, but bare `@njit` loses the callable signature in these tests. Both valid and invalid bare-njit calls produce the same unknown-result diagnostic. Assigning an annotated njit int result to a str produces no return/assignment diagnostic. Good Numba examples also trigger Pyrefly's strict implicit-reexport policy on public imports.

Pyrefly documents a `python.pyrefly.disableLanguageServices` setting that keeps its diagnostics while disabling its editing services, so it has a documented route to the desired Pylance coexistence arrangement. This benchmark did not install or exercise that extension.

### Pyrefly baseline test: additional matching errors are suppressed

Pyrefly 1.3.1 offers native baseline generation, stale-entry failure, and removal-only pruning. Local tests verified an unchanged baseline passes, a fixed error makes `--error-stale-baseline` fail, and ordinary checks do not rewrite the baseline. However, **baseline matching did not consume one entry per diagnostic occurrence** in the tested cases.

Starting with a baseline for this single line:

```python
VALUE: int = "bad"
```

Then appending a second error:

```python
OTHER: int = "bad"
```

Pyrefly reported **0 errors and exit 0** with `--error-stale-baseline` in both `column` and `concise-description` matching modes. The baseline still had exactly one entry. Basedpyright, tested with a one-entry baseline and lock mode on the same example, reported the second error and exited 1.

The default column mode also suppressed `OTHER: int = "new"` because the file, error kind, and column matched. Concise-description mode caught that different-message variant, but still suppressed the duplicate-message variant. Moving the second error to a different column made column mode catch it.

This is distinct from a developer editing baseline.json to add entries: a structural no-growth check would pass because the file is unchanged. To preserve the intended occurrence-count guarantee, a Pyrefly migration would need a count-aware diagnostic matcher or upstream behavior change in addition to the baseline-file subset guard. Native baseline presence alone is therefore insufficient for this workflow. Evidence: [baseline multiplicity results](results/baseline-multiplicity-results.json) and [reproduction script](scripts/baseline_multiplicity.py).

## Workflow implications and recommendation

**Pilot Zuban if reducing commit latency is the priority, but do not treat it as a drop-in equivalent.** Its measured 0.58 s staged prototype provides most of the practical latency benefit while retaining more of the tested Numba argument checking than ty and Pyrefly. Pyrefly is competitive at 0.93 s and catches the invalid cast Zuban misses; the native-baseline multiplicity behavior is a concrete blocker to relying on that feature alone. It still needs a decision about basedpyright-only checks, stronger Numba typing, and a replacement baseline format/matcher. Keep the current gate until those are explicitly handled. If maximum existing diagnostic coverage is nonnegotiable, basedpyright remains the stronger choice from these tests.

A shared editor/hook/CI checker and the “baseline may only shrink” invariant remain requirements. Basedpyright baseline entries cannot simply be reused for a different engine. Any replacement baseline integration would need reviewed identity rules, multiplicity checks, stale-entry handling, and performance measurement. This benchmark did not implement that integration or install editor extensions. Zuban and Pyrefly document diagnostics-only language-server operation via `disableLanguageServices`, but Pylance coexistence was not exercised here.

I would not select ty as the sole gate for this repository's current strictness and Numba requirements on the strength of its speed alone.

## Reproduction and evidence

- [Benchmark harness](scripts/benchmark.py), [repeated timing driver](scripts/run_timings.py), [end-to-end driver](scripts/e2e.py), and [paired probe runner](scripts/probes.py).
- [Pyrefly benchmark driver](scripts/pyrefly_benchmark.py), [Pyrefly timing samples](results/pyrefly-timings.json), [Pyrefly end-to-end samples](results/pyrefly-e2e.json), [Pyrefly native-baseline timings](results/pyrefly-baseline-e2e.json), and [Pyrefly probe output](results/probes-pyrefly.stdout).
- [Source list](results/files.json), [metadata and input hashes](results/metadata.json), [timing samples](results/timings.json), [timing summary](results/timing_summary.json), and [end-to-end samples](results/end_to_end.json).
- [Probe manifest](results/probe_manifest.json) and [parsed diagnostics](results/probe_results.json). Probe sources are in `probes/`; raw probe output and parsed diagnostics are in `results/`. Timing records retain commands and exit codes. Repeated full-repository diagnostic dumps, generated full-repository baselines, installed tool environments, and the temporary repository snapshot are omitted.
- [basedpyright probe output](results/probes-basedpyright_raw.stdout), [Zuban probe output](results/probes-zuban_strict.stdout), and [ty probe output](results/probes-ty_all.stdout).

Run the scripts from the repository root with its Python environment. The harness imports `scripts/typecheck.py` from the checkout and reads the current Git index; exact historical reproduction requires the recorded revision and dependency versions. Source hashes identify the original inputs without storing another copy. Paths inside captured results are the original run's paths, not required archive locations. The archived scripts change only output/tool discovery and script locations; checker commands and probe bodies are preserved.

Create an external temporary directory for tools and generated snapshots, then run:

```sh
export VIR_BENCHMARK_OUTPUT="$(mktemp -d)"
export VIR_BENCHMARK_TOOLS="$VIR_BENCHMARK_OUTPUT/tools/bin"
export PYTHONDONTWRITEBYTECODE=1
uv venv "$VIR_BENCHMARK_OUTPUT/tools" --python 3.12
uv pip install --python "$VIR_BENCHMARK_TOOLS/python" ty==0.0.83 zuban==0.10.0 pyrefly==1.3.1
benchmark_scripts=archives/benchmarks/2026-09-23_python_type_checkers/scripts
uv run --no-sync python "$benchmark_scripts/benchmark.py"
uv run --no-sync python "$benchmark_scripts/run_timings.py"
uv run --no-sync python "$benchmark_scripts/probes.py"
uv run --no-sync python "$benchmark_scripts/e2e.py"
uv run --no-sync python "$benchmark_scripts/pyrefly_benchmark.py"
uv run --no-sync python "$benchmark_scripts/parse_pyrefly.py"
uv run --no-sync python "$benchmark_scripts/pyrefly_baseline_check.py"
uv run --no-sync python "$benchmark_scripts/baseline_multiplicity.py"
```

The repository environment must supply basedpyright 1.40.1, NumPy 2.2.6, and Numba 0.61.2 for a version-matched run. `VIR_BENCHMARK_REPO` optionally selects another checkout. A run creates disposable snapshots under `VIR_BENCHMARK_OUTPUT`; the archive itself contains only benchmark artifacts. The [baseline behavior samples](results/pyrefly-baseline-probes.json) and [cross-platform samples](results/platforms.json) retain the auxiliary checks.

Official references: [Pyrefly configuration](https://pyrefly.org/en/docs/configuration/), [Pyrefly experimental baselines](https://pyrefly.org/en/docs/error-suppressions/#baseline-files-experimental), [Pyrefly editor settings](https://pyrefly.org/en/docs/IDE/), [Zuban usage and strict settings](https://docs.zubanls.com/en/latest/usage.html), [ty stricter checking guidance](https://docs.astral.sh/ty/coming-from-mypy-or-pyright/), [ty analysis configuration](https://docs.astral.sh/ty/reference/configuration/), and [ty typing FAQ](https://docs.astral.sh/ty/reference/typing-faq/). Conclusions above come from the local measurements and probe outputs, not publisher benchmark claims.
