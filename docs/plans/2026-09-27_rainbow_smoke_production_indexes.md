# Rainbow Smoke production indexes

Status: Completed

Created: 2026-09-27

Author: Codex (GPT-6; reasoning effort not exposed)

## Outcome

Integrate the selected [resource-usage research](../../research/2026-09-06_rainbow_smoke/resource_usage_summary.md) into production Rainbow Smoke while preserving its growth rules, exact distance and label ordering, and existing random behavior. Keep implementation 0 available through integer `legacy_algorithm` / `la`; omitted or `None` selects the current implementation independently for each algorithm.

The maintained API and architecture are documented in [Rainbow Smoke implementations](../systems/rainbow_smoke.md).

## Decisions

- Keep growth definitions in `src/vir/systems/rainbow_smoke`, reusable indexes in `src/vir/core/structures`, and selection and bindings in the sibling `rainbow_smoke_runtime` package.
- Promote selected mechanisms into ordinary maintained source. Production must not import research or generate implementations by rewriting research source.
- Use coarse guarded grids for classic allrgb growth, an eligible expanding RGB lattice or guarded grid for sand circles, and integer tile/quadtree/scan canvas search where supported. Retain metric-specific and portable fallbacks.
- Select arbitrary-palette paths from prepared coordinates and validated eligibility rather than parsing the order DSL. Compute sampled feature statistics in float64 even when stored coordinates use float32.
- Preserve the current RNG and seed mapping. Keep RNG operations separate from index bindings for the future [RNG migration](2026-08-02_custom_random_number_generation.md); defer `legacy_rng` / `lx` until that migration.
- Extend useful existing tree and lattice modules. Preserve frozen research and Git state.

## Milestones

- [x] Port and validate grid, hierarchy, fixed-palette, and lattice machinery.
- [x] Port and validate square-grid canvas search and portable fallback eligibility.
- [x] Implement selection, prepared-coordinate statistics, and production bindings.
- [x] Connect existing growth definitions, expose `legacy_algorithm` / `la`, and record resolved implementation metadata.
- [x] Validate exact growth and RNG results, representative performance, typing, formatting, and documentation.

## Completion criteria

- The default uses the researched selection and version 0 remains selectable for each `a`.
- Supported precision, metric, palette, graph, representative, jitter, and start combinations remain correct, with explicit fallback for unsupported index specializations.
- Mutable updates, ties, removals, forced migrations, and complete growth agree with independent references at matching precision.
- Production has no research dependency or runtime source-rewriting mechanism.
- Fast/JIT tests, type checking, and relevant formatting checks pass without growing the typing baseline.

## Integration verification

Environment: macOS 26.6.2 arm64, Python 3.12.13, NumPy 2.2.6, Numba 0.61.2, llvmlite 0.44.0, and basedpyright 1.40.1, using the current project environment.

Both the fast and JIT suites completed with 953 passed, 718 skipped, and 14 large tests deselected. The final index cleanup was followed by another full fast pass and 205 focused JIT checks. New coverage checks exact queries, removals, moving representatives, tie handling, forced migrations, both coordinate precisions, parameter selection, and complete growth/RNG parity. Strict type checking reports no new diagnostics; 1,046 existing baseline occurrences were removed. Ruff, Markdown, Prettier, and diff-whitespace checks pass. An additional comparison against the frozen policy matched 432 arbitrary-palette dispatch cases across uniform, sorted, linear, planar, narrow, repeated, clustered, constant, shell, and skewed-volume inputs.

The following serial 4096×4096 allrgb comparisons ran on 2026-09-27 with float64, int64 paint, `cj=1e-9`, 24 random starts, `pd=2`, and default frontier weighting. Each pair used identical prepared inputs and growth-generator state. Every paint SHA-256 and final growth RNG state matched the frozen research. These are single-run integration checks, not new estimates of each strategy's worst case. Research ran first except in the first row. Peak process RSS across each pair was 2.1–3.9 GiB.

| Case                                                       | Production hot growth | Frozen research hot growth | Production factory + first small growth |
| ---------------------------------------------------------- | --------------------- | -------------------------- | --------------------------------------- |
| `a=0`, RGB, L2, shuffled, four neighbors                   | 13.43 s               | 12.46 s                    | 7.57 s                                  |
| `a=0`, Oklab, L2, hue order, eight neighbors               | 9.57 s                | 9.46 s                     | 5.93 s                                  |
| `a=1`, RGB, L2, mean, shuffled, four neighbors             | 13.05 s               | 13.28 s                    | 5.65 s                                  |
| `a=1`, Oklab, infinity, minimum, hue order, four neighbors | 38.04 s               | 36.76 s                    | 4.02 s                                  |
| `a=2`, RGB, L2, shuffled, four neighbors                   | 35.46 s               | 36.46 s                    | 1.64 s                                  |
| `a=2`, Oklab, L2, hue order, eight neighbors               | 13.20 s               | 14.63 s                    | 6.36 s                                  |

Hot growth includes index construction. The last column measures factory creation and a 64-color warmup using the full-size selection, and therefore approximates cold compilation overhead rather than a compiler-only measurement. The infinity/minimum comparison exercises migration; the frozen index transferred 1,555,045 live representatives at query 14,919,704. Coordinate preparation used NumPy generator seed 7281 for the initial permutation and jitter, seed 312 for starts, and seed 731 for growth; hue order stably sorts that permutation by Oklch hue. Production uses its ordinary growth factories; the reference uses `allrgb_audit_selected.compiled_grow(..., 'audit_selected', ...)` from the frozen research.
