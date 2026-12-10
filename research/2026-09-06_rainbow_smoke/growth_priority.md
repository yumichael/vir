# Rainbow Smoke growth priority benchmarks

Measured December 9, 2026 on macOS arm64 with Python 3.15.2, NumPy 2.5.4, and Numba 0.68.1. The baseline is Vir at `0611f61` before the growth priority implementation. The [completed implementation plan](../../docs/plans/2026-12-09_rainbow_smoke_growth_priority.md) records the change and its correctness checks.

## Benchmark setup

One warmed growth per cell on macOS arm64. Each workload used the complete allRGB palette at its size, shuffled RGB float64 colors, int32 index storage, four-neighbor connectivity, 24 random starts, Euclidean distance, and no jitter. Palette shuffle, starts, growth, and priority seeds were 7281, 312, 731, and 111, respectively. Each cell gives hot growth seconds / peak process RSS in MiB, with compilation and preparation excluded from the time. RSS is the process high-water mark and can include preparation, compilation, and differences in memory residency. Before is the original implementation at the same version. Changes in tie choices can alter the course and cost of the artwork.

## Results

### 512×512

| Version | Algorithm | Before     | Node       | Earliest   | Latest     | Random     |
| ------- | --------- | ---------- | ---------- | ---------- | ---------- | ---------- |
| 0       | 0         | 0.34 / 351 | 0.32 / 348 | 0.32 / 337 | 0.33 / 336 | 0.35 / 368 |
| 0       | 1         | 0.48 / 327 | 0.45 / 325 | 0.46 / 338 | 0.55 / 338 | 0.57 / 352 |
| 0       | 2         | 1.00 / 371 | 1.02 / 371 | 1.22 / 312 | 1.60 / 314 | 1.47 / 337 |
| 1       | 0         | 0.30 / 551 | 0.33 / 441 | 0.39 / 408 | 0.28 / 520 | 0.35 / 545 |
| 1       | 1         | 0.27 / 501 | 0.30 / 499 | 0.38 / 519 | 0.55 / 525 | 0.31 / 542 |
| 1       | 2         | 0.22 / 305 | 0.22 / 305 | 0.24 / 327 | 0.24 / 320 | 0.38 / 348 |

### 4096×4096

| Version | Algorithm | Before        | Node         | Earliest      | Latest       | Random       |
| ------- | --------- | ------------- | ------------ | ------------- | ------------ | ------------ |
| 0       | 0         | 33.72 / 3557  | 31.71 / 3815 | 31.41 / 3866  | 29.52 / 3868 | —            |
| 0       | 1         | 57.95 / 3348  | —            | 74.72 / 2022  | —            | —            |
| 0       | 2         | 289.62 / 2749 | —            | 230.32 / 2525 | —            | —            |
| 1       | 0         | 11.79 / 2592  | 13.51 / 2624 | 14.47 / 1937  | 22.15 / 1489 | 35.40 / 1887 |
| 1       | 1         | 15.56 / 2047  | 14.19 / 3074 | 11.45 / 3233  | 11.53 / 3234 | 19.31 / 3241 |
| 1       | 2         | 43.51 / 2429  | 38.84 / 2978 | 47.96 / 3172  | 41.18 / 3172 | 45.31 / 3137 |

At 512×512, both versions agreed on paint hashes and RNG state for every priority, and node priority matched the original code. At 4096×4096, agreement held for every measured version pair and each measured node-to-original comparison. The full-size legacy runs sampled the default priority on each growth rule. Dashes indicate unmeasured combinations. Some full-size cases were repeated after the test suite finished to reduce contention.

On a separate full-size version 1 `a=0` run with `1e-7` color jitter, node, earliest, and random produced identical paint and growth RNG state. Their CPU times were 23.20 s, 21.37 s, and 36.55 s, respectively. Creating and inverting the permutation took 1.10 s in a separate measurement. The remaining cost was concentrated in the growth loop, where random labels scatter color-grid point and link storage across the label arrays.

For full-size version 1 `a=2`, earliest took 24% longer than node in the repeat measurements. Non-node modes must consider tied regions whose spatial node order cannot bound their best rank. The occupancy route keeps its distance pruning, packed fallback, and full-tile shortcuts. A trial that skipped rank loads for pixels already farther than the best result measured 46.46 CPU seconds against 47.82 in the control, so the scan keeps one candidate comparison.

## Priority storage

At 4096×4096 with int32 storage, the temporal modes add 64 MiB of maps in `a=0` and 128 MiB in `a=1`. In `a=2`, the maps add 192 MiB and take over the 16 MiB discovery bitmap's role. Random mode uses two 64 MiB maps in each algorithm, shared across the two indexes in `a=2`.
