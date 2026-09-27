# Import-boundary cache benchmark — 2026-09-26

The initial prototype comparison measured a saving of about **0.24 seconds per warm staged check** on this checkout: **0.631 seconds → 0.393 seconds**, a **38% reduction** in the type-checking portion of the hook. The subsequent shared-cache implementation measured **0.394 seconds**; see the implementation follow-up below.

## Measurements

| Warm staged check | Median | 10th–90th percentile |
| --- | ---: | ---: |
| Current gate, boundary validation on every invocation | 0.631 s | 0.611–0.671 s |
| Prototype with a boundary-cache hit | 0.393 s | 0.377–0.416 s |
| Savings within each paired trial | 0.239 s | 0.220–0.277 s |

The current boundary validation takes a median **0.241 seconds**, including **0.130 seconds** discovering installed package-to-module mappings and **0.042 seconds** parsing 117 Python source/stub files. The rest covers configuration parsing, module lookup, AST traversal, and validation. These component timings are nested, not additive with the boundary total.

The prototype's boundary-key construction and lookup take **0.004 seconds**. It reuses the dependency fingerprint already needed by the type-check cache. This reuse matters: fingerprinting installed files takes **0.230 seconds**, so computing it separately for both caches would consume nearly all the savings. The baseline guard still runs every time and takes **0.054 seconds**.

These savings apply when maintained inputs, dependency state, and repository module paths are unchanged. Research content edits qualify; adding/removing modules can invalidate the boundary cache. Changed maintained code requires fresh validation. CI and working-file checks currently bypass successful-result caching. Ruff, Markdown, Prettier, and Git commit execution are outside this measurement, so the percentage reduction for an entire commit will be smaller.

## Method

Measured on macOS 26.6.2 arm64, Python 3.12.13, at Git revision `4f947997d47aef08490a5c32d894ac93ac92063a`. The checkout was clean before creating this archive. The [results](results.json) record the timestamp, source/configuration hashes, warmups, every sample, and summaries; the Git revision identifies the maintained source without copying the repository.

The [runner](benchmark.py) launches a fresh `uv run --no-sync python` process for every trial and invokes the existing gate through `main()`. There are 21 paired trials, alternating which variant runs first. All measured trials hit the real type-check cache; all measured prototype trials also hit the boundary cache. Warmups and initial full analysis are excluded. Installed-file fingerprints and recorded project-file hashes stayed unchanged during measurement.

The prototype wraps the boundary function in memory, checks a fingerprint covering the existing staged-cache inputs plus repository Python module paths and the prototype code, and reuses one dependency fingerprint per invocation. Its successful boundary entry is initially populated by real validation. Both caches are isolated in a temporary directory and removed after the experiment; the normal user cache is untouched. Timing instrumentation records nested phase durations. This is a performance experiment, not a production cache implementation or a substitute for invalidation regression tests.

Reproduce the original comparison from the repository root at the recorded revision. The prototype harness expects that revision's uncached import-boundary implementation:

```sh
UV_NO_CACHE=1 uv run --no-sync python archives/benchmarks/2026-09-26_import_boundary_cache/benchmark.py
```

This replaces `results.json` with new measurements. It does not modify Git state or production files.

## Implementation follow-up

After implementing the shared cache on 2026-09-26, seven fresh-process invocations of `uv run --no-sync python scripts/typecheck.py --staged` measured a warm median of **0.394 seconds** (range **0.384–0.416 seconds**). One initial cache-populating invocation was excluded. Every measured invocation used a different `GIT_AUTHOR_DATE` and reported both cached results. These direct measurements did not wrap or replace production functions.

The implementation stores the existing input fingerprint and indexed Python-path fingerprint together, reuses the original index listing, and computes the dependency fingerprint once on a complete cache hit. Path-only changes validate the boundary again while retaining the successful type result. The baseline comparison still runs on every invocation. The [implementation measurements](implemented_results.json) record all samples and the runner's SHA-256; implementation edits were unstaged during this follow-up. The focused suite passed 65 tests, and strict type checking and lint checks passed.
