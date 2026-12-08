# Allrgb selection audit

Started September 25, 2026. The original September 26, 07:50 Pacific deadline expired during a usage interruption. The user then authorized the time needed to finish validation, excluding float32 and large jitter. Original declarations retain their original cutoffs; subsequent declarations record the extension's scheduling checkpoint. This round audits the allrgb recommendation across the previously discussed parameter classes, following the [selection-tail study](selection_tail_followup.md) and the [canvas-index study](sand_circles/pixel_frontier.md).

## Scope and decision standard

Separate index eligibility and exact output from comparative speed. Audit `a=0/1/2`, RGB/Oklab, `cd=1/2/inf` and representative general Lp, four/eight neighbors, every algorithm-1 representative, algorithm-0 frontier choices, and algorithm-2 spatial metrics and canvas index. Prefer 4096×4096, 24 random starts, float64, and zero/tiny jitter. Other neighborhoods and starting layouts receive smaller carryover checks. All color sets remain allrgb; order recipes are input generators, never dispatch features.

The finite parameter audit checks branch coverage and supported combinations. It cannot enumerate every real-valued metric, starting layout, or possible allrgb permutation. Distinguish static checks, small exactness pilots, medium screens, and full-size comparisons in the final coverage map. Preserve both ordinary-case speed and difficult-case results. Repeat consequential gaps and reserve independent input parameters before choosing a final policy.

All measurements in this round use float64 and zero/tiny jitter. Float32 and large-jitter experiments were excluded by the user's extension request. Non-square canvases remain outside the measurements.

## Candidates and controls

The incumbent is the unchanged accumulated `selected` portfolio. A new [adapter](experiments/allrgb_audit.py) tests metric-specific query-position bounds and the existing work monitor for L1/L-infinity grids, followed by either the existing live hierarchy or tight AABB. The initial parameter-only candidate selects this guarded grid for classic non-Euclidean supported metrics and tight AABB for algorithm 0 under other Lp metrics. The development screens refined this initial proposal into the recommendation below; Euclidean classic paths retain their established implementation.

For algorithm 2, compare canvas choices while retaining identical color lookup: local/quadtree/scan fallback, a smaller traversal allowance, hierarchy-only, and selected scan/tree controls. Allrgb orders must produce these spatial workloads naturally; the earlier constant-color case is contextual evidence rather than an input in this round.

Use frozen research implementations and current shared core dependencies. Record the current environment; do not freeze dependencies. Preserve old experiments unchanged. Each new declaration records its numerical source closure and formatted input manifests before measurement. Run one worker or numerical check at a time under the existing lock, with one library thread and a 16 GiB RSS guard. Leave Drive and Backblaze untouched; retain host-load diagnostics and contemporary paired comparisons.

The harness resets Python and Numba randomness before every growth. Hot growth includes index construction, updates and migration. First-call measurements include compilation and a small growth. Growth-phase caps also include verification/hashing; retain them as censored attempts rather than isolated-growth lower bounds.

## Study design and reservations

Seven direct checks passed in both Python and Numba modes, including conservative metric bounds, exact mutable queries, ties, and forced migration to each fallback. Ruff and project type checking passed before freezing the sources. The [runner](experiments/run_allrgb_audit.py) declared 142 initial configurations: forty metric cases (136 comparisons), 36 Euclidean cases (108 comparisons), 26 canvas/color cases (100 comparisons), and forty carryover cases (80 comparisons). These use 1024×2048 timing screens and separate 16×32 bounds-checked pilots; they do not constitute full-resolution validation. The serial pipeline started at 19:21 Pacific on September 25. All 136 initial metric pilots completed with matching outputs before the metric timing screen began.

Additional declarations bring the medium screen to 200 configurations and 572 comparisons: sixteen jitter/metric/frontier-choice boundary cases, eighteen earlier-start/hue-offset controls, and 24 permutation-only attacks. The [preparation adapter](experiments/allrgb_audit_preparation.py) explicitly enables one center start and 25 random starts; the original gallery harness otherwise fixes 24 starts. Attacks include Gray/Morton order, reversed bits, checkerboard cells, hollow regions, reversed shell blocks, modular projections, and late changes after a shuffled prefix. They retain every allrgb row. Four separate full-size development cases repeat the previous L-infinity algorithm-0 misses and matched L1 controls, with two repetitions and both coarse-grid resolutions. These declarations precede their measurements.

The [48 reserved full-size inputs](results/allrgb_audit_reserved_inputs_cases.json) and their [checksum declaration](results/allrgb_audit_reserved_inputs_declaration.json) precede development measurements. They cover all three main color metrics, both spaces, all six algorithm-1 representatives, and both other algorithms, with changed seeds and order parameters. Candidate pools and the final policy were declared before using them. Targeted development confirmations remain separate from this cohort.

Eight [additional reserved full-size attacks](results/allrgb_audit_wild_reserved_inputs_cases.json) were declared before the medium attack screen ran. They emphasize the newly extended metrics: four algorithm-0 inputs across both spaces and L1/L-infinity, two extrema-representative inputs, and two Oklab algorithm-2 inputs. Fresh configurations vary hollow-region geometry, digital bit/Gray order, checkerboard resolution, projection periods, shell block size, and the timing of an order change. Their separate [checksum declaration](results/allrgb_audit_wild_reserved_inputs_declaration.json) fixes inputs before the final selection rule; they remain distinct from the original 48-input validation.

The initial eligibility review confirms that preparation forwards `cd` into the growth factory even though the palette-capture helper initially uses the Euclidean default. It also identifies a boundary requiring an explicit paired check: the inherited Oklab algorithm-2 path still distinguishes jitter exactly equal to `1e-9` from zero jitter. The newer allrgb override covers classic Euclidean paths and RGB algorithm 2, so it does not remove that inherited distinction. The paired Euclidean check found no zero-jitter regression; the final rule removes this eligibility distinction for the explicitly selected Oklab paths.

The [resource-usage progression](resource_usage_summary.md) places these results alongside earlier recommendations.

## Recommended selection

The [integrated selector](experiments/allrgb_audit_selected.py) was frozen on September 26 at 08:11 Pacific, after 193 selection/factory checks passed in each Poe mode. Those checks mostly exercise dispatch and factory boundaries; the separate bounds-checked growth pilots exercise compiled numerical paths. The rule uses public parameters, never order recipes or sampled knowledge of the validation inputs. Its color-index override applies to `c='allrgb'`, `q=0/1`, float64 and `0 <= cj <= 1e-9`.

| Case                                              | Color lookup                                                                                                                     |
| ------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Classic `a=0/1`, Euclidean                        | Boxed Grid64 in RGB / Grid128 in Oklab, four-position query templates, cumulative and point-work guards, Adaptive128/256 backup. |
| Classic `a=0/1`, L1 or L-infinity                 | Same coarse resolutions and adaptive backups, with the exception below.                                                          |
| Oklab `a=1`, L-infinity, `nra='mn'/'mx'/'md'/'x'` | Grid128 with tight AABB backup. Means (`a`) and midranges (`mr`) retain adaptive backup.                                         |
| `a=0`, other supported Lp                         | Tight AABB. Evidence specifically covers exponents 1.5, 3, 4 and 8, with full-size comparisons at 1.5 and 3.                     |
| `a=1`, other supported Lp                         | Retain the preceding selector.                                                                                                   |
| RGB `a=2`, L1/L2/L-infinity                       | Expanding exact RGB lattice.                                                                                                     |
| Oklab `a=2`, L2                                   | Guarded Grid512 with Adaptive256 backup (`guard512_to256_p512_f64`), retaining the existing Euclidean mechanism.                 |
| Oklab `a=2`, L1/L-infinity                        | Metric-aware guarded Grid512 with protected fixed-palette backup (`audit_spreadguard512`).                                       |
| `a=2`, other supported Lp                         | Retain the preceding selector.                                                                                                   |

The separate square-canvas lookup retains `hybrid_scan32` for pixel metrics 1, 2 and infinity. Pixel metric 3 now uses the int64 cubed-distance extension with the same scan divisor when both canvas dimensions are at most 4096. Other pixel metrics and larger L3 canvases retain portable tight AABB. This extra canvas specialization changes neither the color metric nor the color-index rule.

Fresh fallback development supports the representative-specific exception rather than a universal Oklab L-infinity switch. Tight backup wins all medium extrema/median/random-member pairs in the added cohort, while mean/hue takes 4.60 seconds versus 2.91 with adaptive and midrange has no compelling gain. The repeated full-size maxima/hue-band pool costs 13.25 versus 12.88 seconds, a 2.9% penalty, while the earlier difficult extrema gain 3.55–4.74×. This is an empirical choice over enumerable parameters, not a proof that these representatives always prefer a tree.

The corrected L3 cohort completed all twelve full-size comparisons and six pilots with matching output. Median growth is 34.40/50.51 seconds with portable AABB in the two RGB/Oklab color workloads, 6.22/14.70 with L3 scan32, and 5.89/13.92 without scanning. Retaining scanning accepts approximately 5.7% on these inputs, informed by the separate allrgb counterexample where removing it costs 23.8%. L3 has only these two full-size families so far.

The frozen [ordinary validation](results/allrgb_audit_validation_declaration.json) has 48 independently reserved full-size inputs and 144 comparisons. The [wild validation](results/allrgb_audit_validation_wild_declaration.json) has eight independently reserved inputs and 24 comparisons. Both ran after selected-path integration pilots and development-attack replay, with their scores reported separately. Their inputs were untouched during development.

All 24 integration comparisons and all 24 selected attack replays subsequently completed exactly, after their separate pilots. Cross-batch paint/RNG and prepared-input hashes agree with prior development controls. Compared with those controls, the attack replay has median/worst penalties of 1.001×/1.243×. The largest is RGB algorithm-2 L-infinity shell-zipper order: scan32 takes 2.09 seconds versus an earlier 1.68 seconds with scan128 at two million pixels. This does not overturn the earlier full-size threshold evidence, but records another cost of the general scan32 choice. A replay cohort containing only the selected candidate has a trivial within-pool ratio of one; use these matched-control scores instead.

## Independent ordinary validation and full-size times

All 144 comparisons on the 48 reserved inputs completed with matching paint and RNG hashes, after all 144 bounds-checked pilots. No candidate capped or exceeded the memory guard. The fixed selector has median/worst ratios of **1.040×/1.362×** against the fastest candidate in each declared pool. Algorithm-0 median/worst ratios are 1.005×/1.362×; algorithm 1, 1.032×/1.305×; algorithm 2, 1.053×/1.104×. These are independent validation scores for the frozen policy, not estimates of global optimality.

The separate eight-input wild validation also completed all 24 comparisons and 24 pilots exactly, with no caps or memory failures. Its median/worst selected/fastest ratios are **1.0002×/1.067×**, with selected hot growth from 6.59 to 52.33 seconds. It exercises fresh hollow-region, digital/Gray, shell-zipper, checkerboard, modular-projection and late-order-change inputs. The slowest is Oklab algorithm-2 L-infinity after an early change from a shuffled prefix to modular projection; selected takes 52.33 seconds. These reserved attacks remain separate from the development attack replay and ordinary score.

The table covers every `a × q × cd × applicable nra` class in that reserved matrix. Each cell is one measured 4096×4096 hot growth in seconds, using 24 random starts, float64, and zero/tiny jitter. Orders and four/eight-neighbor choices vary between cells, so this is a runtime map rather than a controlled comparison of distance metrics. Exact settings and every comparator remain in the manifests and timing tables. Index construction and migration are included; palette preparation, compilation, hashing and image writing are excluded.

| Algorithm / representative | Space |    L1 |    L2 | L-infinity | First call range |
| -------------------------- | ----- | ----: | ----: | ---------: | ---------------: |
| a=0                        | RGB   | 10.40 |  9.73 |      10.13 |        6.52–7.31 |
| a=0                        | Oklab |  9.14 |  6.86 |       9.10 |        6.37–6.76 |
| a=1, mean                  | RGB   | 34.08 | 24.27 |      16.00 |        5.90–6.48 |
| a=1, minimum               | RGB   | 17.17 | 27.50 |      11.63 |        5.86–6.21 |
| a=1, maximum               | RGB   | 18.67 | 11.89 |      27.01 |        5.92–7.11 |
| a=1, median                | RGB   | 13.59 | 14.76 |      15.96 |        6.05–6.39 |
| a=1, midrange              | RGB   | 31.37 | 31.87 |      29.33 |        6.03–6.62 |
| a=1, random member         | RGB   | 12.40 |  9.80 |      12.46 |        5.98–6.25 |
| a=1, mean                  | Oklab | 21.26 | 22.34 |      30.19 |        6.03–7.58 |
| a=1, minimum               | Oklab | 17.61 | 21.70 |      16.50 |        4.29–6.39 |
| a=1, maximum               | Oklab | 55.55 | 32.34 |      13.26 |        4.31–6.39 |
| a=1, median                | Oklab | 18.40 | 24.30 |      12.95 |        4.42–6.52 |
| a=1, midrange              | Oklab | 26.18 | 23.12 |      27.55 |        6.01–6.36 |
| a=1, random member         | Oklab | 10.48 | 11.71 |      16.95 |        4.45–6.24 |
| a=2                        | RGB   |  6.47 | 37.57 |      28.39 |        2.39–2.57 |
| a=2                        | Oklab | 15.43 | 11.25 |      14.30 |        4.45–7.03 |

First call includes JIT compilation and a small warm-up growth; it is not an isolated compiler-only measurement. Complete Python factory setup adds about 0.16–0.22 seconds for classic paths and 0.00–0.19 seconds for algorithm 2. The first-call range pools the three metrics in each row. Palette/order preparation is separately recorded. These short-call costs assume a fresh worker; selecting one implementation before compilation avoids compiling every candidate in an ordinary render.

Four ordinary inputs have penalties above 20%: RGB algorithm-0 L2 (9.73 versus 7.94 seconds with finer grid), RGB algorithm-0 L-infinity (10.13 versus 7.44 with finer grid), RGB algorithm-1 L1 maxima (18.67 versus 14.30 with tight backup), and Oklab algorithm-1 L2 minima (21.70 versus 17.15 with finer grid). A separately declared confirmation repeated each selected/fastest pair twice in reversed order. The fixed policy remains unchanged; these repeats do not replace its original validation score.

The ordinary matrix does not capture every difficult order. The targeted development input for Oklab algorithm-1 L1 minima still takes 216.95 seconds with the chosen coarse adaptive guard; the best tested finer guard takes 208.16. This minutes-scale case remains part of the recommendation's performance envelope. Other Lp exponents, unusual neighborhoods, starting layouts and pixel metrics have different levels of evidence, detailed below.

## Repeated confirmations and canvas choice

All 28 final confirmation timings and fourteen pilots completed exactly. These are targeted repeats of observed gaps, plus two development attacks promoted to full size; they are separate from the independent scores above. Each timing cell below is the median of two reversed-order observations.

| Full-size input              | Selected | Faster comparator         | Comparator time | Selected/comparator |
| ---------------------------- | -------: | ------------------------- | --------------: | ------------------: |
| RGB algorithm 0, L2          |     8.89 | Grid128                   |            8.17 |              1.089× |
| RGB algorithm 0, L-infinity  |     7.41 | Grid128                   |            7.22 |              1.026× |
| RGB algorithm 1, L1 maxima   |    12.96 | Same Grid64, tight backup |           12.99 |              0.998× |
| Oklab algorithm 1, L2 minima |    20.58 | Grid256                   |           16.42 |              1.254× |

The original 30.5% RGB L1-maxima gap is not evidence for changing its fallback: neither candidate migrated, and their grid-work counters are identical. Its repeated times are effectively equal. The original 36.2% RGB algorithm-0 gap also shrinks to 2.6%. Both original and repeated observations are retained. Full-run process CPU fractions are typically about 0.999, and work counters match across repeats; that rules out a changed amount of recorded grid work, but does not isolate CPU frequency, cache/memory behavior or other background effects. The study does not attribute these changes specifically to Drive or Backblaze.

The Oklab L2-minima difference is persistent. Grid128 performs about 833 million point comparisons versus 272 million for Grid256, which instead examines more offsets. Both migrate near 16 million queries; migration itself costs about 0.16 seconds. This is a resolution tradeoff during growth rather than expensive migration. Retain the coarse default because finer grids cost more in other ordinary pools, and a single input does not justify an order-specific classifier or a universal finer-grid minimum-representative branch.

The promoted canvas attacks reverse the smaller-image preference for earlier scanning:

| RGB algorithm-2 input                   | Scan32 | Scan128 | No scan |
| --------------------------------------- | -----: | ------: | ------: |
| Checkerboard, L2 color distance         | 12.002 |  12.146 |  11.912 |
| Shell zipper, L-infinity color distance | 29.162 |  30.120 |  29.051 |

Scan32 is within 0.8% of the best tested full-size canvas choice here. Together with the ten earlier repeated full-size pools, the reserved same-color-index canvas comparisons and the 23.8% no-scan counterexample, this gives good practical support for retaining scan32. It is not a proof of the optimal scan threshold for every frontier. Non-square canvases were not measured; the existing portable index remains the reference for that future work.

## Coverage and confidence

| Parameter class                                 | Evidence in this round                                                                                                                                         | Decision and remaining uncertainty                                                                                                              |
| ----------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| `a=0/1/2`, `q=0/1`, `cd=1/2/inf`, all six `nra` | Complete 48-cell full-size independent matrix, development controls, and eight separate wild inputs.                                                           | Ready to use the parameter-only rule as the default within this scope; confidence concerns comparative speed, not universal optimality.         |
| `g='f'/'e'`                                     | Both in medium screens, full development and independent validation; 12 of 48 ordinary inputs use `e`.                                                         | The eight-neighbor subset has median/worst ratios 1.063×/1.136×. Every metric/representative is not crossed with both graphs at full size.      |
| Other neighborhoods                             | `c`, `k`, `k32`, `k41`, `k43`, `k52`, `k54`, `t` at 1024×2048, with selected-path long-knight integration checks.                                              | Exactness and useful speed carry over in the tested combinations; full-size optimality is less established.                                     |
| Other color Lp                                  | Algorithm 0 has full RGB/Oklab comparisons at 1.5 and 3; 4/8 receive smaller checks. Algorithms 1/2 have smaller 1.5/3/4/8 coverage where applicable.          | Tight AABB is supported for algorithm 0. Algorithms 1/2 retain preceding choices; these are the least comprehensively optimized metric classes. |
| `fcp`                                           | `-inf`, `0`, `inf` in the Euclidean classic screen; finite `-2/2` boundary checks.                                                                             | No additional selection branch. Arbitrary real powers and graph/order interactions are not exhaustively timed.                                  |
| Pixel metrics                                   | Repeated full-size `pd=1/2/inf` canvas comparisons; two full-size `pd=3` families; medium `pd=1.5` and compiled integration.                                   | Keep scan32; use integer L3 through 4096. Other exponents use portable AABB, with lower confidence in optimality.                               |
| Starts and hue offset                           | 24 random starts throughout full-size work; medium one-center, 25-random, diagonal, ring, two-ring and four-island checks, plus nonzero hue offset.            | No start-layout branch. Hue offset affects order keys rather than RGB lattice coordinates.                                                      |
| Jitter, dtype and palette                       | Main and adversarial comparisons include zero and `1e-9` jitter, using float64 allrgb.                                                                         | No new claim for float32, large jitter or non-allrgb palettes; those were outside this round.                                                   |
| Arbitrary allrgb order                          | Hue/chroma/random, shuffled and strided hue bands, reference points/corners, spirals, shells, digital/Gray, checkerboard, modular projection and late changes. | No recipe recognizers. Finite tests cannot establish a useful elapsed-time ceiling over every permutation.                                      |

The strongest confidence is in usual Euclidean classic growth, supported RGB lattice cases, and the square-canvas choice. L1/L-infinity selection is now substantially better supported, with the representative-specific Oklab exception validated on independent inputs. Hard Oklab algorithm-1 tails remain the main absolute-time concern: the L1-minimum development case takes more than three minutes even with the best tested candidate. Representative/metric fallback choice matters more there than the sub-second one-time migration cost.

The cumulative allowance bounds the selected classic grid's initial offset work before retirement, not total render time. Point scanning, representative updates, backup-tree queries, compilation and system conditions still contribute. The result is a defensible default with measured tradeoffs, rather than a guaranteed runtime bound or a selector proven optimal for all allrgb orders.

## Environment, retained failures and reproduction

Numerical work completed September 26, 2026 at 11:01 Pacific. This round records **2,333 completed growth measurements**: 403 full-size, 761 medium, 24 small integration, and 1,145 pilots. Warm-up growths inside first-call measurements are not additional entries in those totals. Four growth-phase caps and two original setup failures remain in their ledgers. The final source/identity audit checks 108 numerical source versions and 149 cross-batch identity groups with no discrepancies. The input-configuration count in the JSON includes pilot sizes and must not be reported as that many independent full images.

The retained setup failures are the original long-knight 8×8 warm-up (32 completed, one error and 47 unstarted pilots; all eighty timing attempts unstarted) and the original L3 compiled constructor (one completed, one error and four unstarted pilots; all twelve timing attempts unstarted). Separate adapters fixed each boundary without changing those sources or records. The unmeasured preparation cohort also remains alongside its metadata-corrected replacement. Three medium caps concern dynamic tight-tree controls; the fourth is the full-size incumbent Oklab L1-minimum control. These caps include verification/hashing and are censored outcomes, not exact hot runtimes.

Measurements used Python 3.12.13, NumPy 2.2.6, Numba 0.61.2 and psutil 7.2.2 on macOS 26.6.2 arm64. The machine reports 48 GiB RAM. Workers ran serially under the research lock with one numerical-library thread and a 16 GiB RSS guard. Largest observed worker peak RSS is **9.924 GiB**, including palette preparation and compilation. Full-size growth-plus-verification CPU fractions range from 0.983 to 1.000, with median 0.999. Host load/memory/disk observations remain in [the load ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/allrgb_audit_host_load.jsonl"); unavailable swap telemetry is explicitly recorded. Background synchronization was left running.

The [machine-readable audit](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/allrgb_audit_summary.json") contains every candidate, individual sample, source check, cross-batch identity check, migration counters and coverage entry. The [timing tables](allrgb_audit_timing_tables.md) list hot growth, repetitions, caps/unstarted outcomes, full-size first-call/factory/preparation costs and peak memory. The [runner](experiments/run_allrgb_audit.py) declares its numerical source closure and case checksums before each stage; archives preserve original bytes. Dependencies use the current project environment, not a frozen dependency bundle.

Rebuild the reports from the recorded ledgers:

```sh
UV_NO_CACHE=1 UV_NO_SYNC=1 uv run --no-sync python \
  research/2026-09-06_rainbow_smoke/experiments/summarize_allrgb_audit.py \
  --output /private/tmp/allrgb_audit_summary.json \
  --tables /private/tmp/allrgb_audit_timing_tables.md
```

Run the lightweight integration checks through either `poe test` or `poe test-jit`, adding `--jit` for the research suite's compilation toggle:

```sh
UV_NO_CACHE=1 UV_NO_SYNC=1 uv run --no-sync poe test \
  research/2026-09-06_rainbow_smoke/checks/test_allrgb_audit_selected.py
UV_NO_CACHE=1 UV_NO_SYNC=1 uv run --no-sync poe test-jit \
  research/2026-09-06_rainbow_smoke/checks/test_allrgb_audit_selected.py --jit
```

The 193 selector/factory checks passed in each mode before freezing; direct index/migration and L3 checks also ran in both modes. Compiled growth pilots provide the integration evidence. Ruff, the project type check and document formatting are checked separately from the numerical audit.

## Development progression

All 36 Euclidean configurations completed their 108 comparisons with matching outputs, after 108 successful pilots. The current coarse-grid choice has median/worst penalties of 1.00×/1.066× against the tested finer grid and standalone adaptive backup. Coverage includes both color spaces, four/eight neighbors, all six algorithm-1 representatives, and algorithm-0 frontier powers `inf`, zero and `-inf`. These two-million-pixel results supported retaining the usual selection for full-size validation.

The forty metric-screen inputs completed all 136 comparisons with matching paint and RNG hashes. The 28 L1/L-infinity inputs show why both an improved grid and its fallback require attention. At two million pixels, the incumbent's median penalty against the fastest tested choice is 2.23× in RGB and 3.45× in Oklab. An unguarded Grid128 reaches a 22.41× penalty on RGB algorithm-1 means. The guarded hierarchy candidate narrows Oklab's median/worst penalties to 1.00×/1.04×, but RGB still reaches 3.27×, and two RGB inputs become slower than the incumbent. The tight-tree backup reduces the RGB median/worst penalties to 1.06×/1.58×. These are development results with one timing per candidate, not full-size validation or evidence for tuning individual order recipes.

Recorded migration counters attribute the RGB regressions primarily to exhausting the cumulative offset allowance, often while substantial growth remains. The next comparison varied coarse-grid resolution and extended the established adaptive-bucket backup to the other two metrics, keeping the same operation budgets. The [metric adapter](experiments/allrgb_metric_adaptive.py) and [mutation checks](checks/test_allrgb_metric_adaptive.py) passed seven checks in each of Python and Numba modes, then were frozen. Its 36-input cohort includes the 28 existing classic cases plus eight additive cases using the [fixed-palette tree backup](experiments/allrgb_additive_metric.py). Bounds-checked growth pilots still precede every timing screen. The subsequent evidence favored adaptive backups over this initial hierarchy proposal.

That adaptive screen completed all 144 timings exactly. For the classic cases, Grid64→Adaptive128 in RGB and Grid128→Adaptive256 in Oklab have median/worst penalties of 1.000×/1.079× and 1.000×/1.143× within the new comparison pools. Including candidates from the preceding matched-input screen gives 1.000×/1.216× and 1.011×/1.155×; repeated observations of the same candidate use their median. The selected coarse guards improve on the incumbent by median factors of 3.15× and 3.45× across those two development batches. Cross-batch color/start/RNG and paint hashes agree. These medium-size results motivated the same grid resolutions across all three principal metrics for full-size checking.

For all eight new Oklab algorithm-2 L1/L-infinity inputs, the guarded Grid512 with protected fixed-palette backup is fastest in its four-candidate pool, improving on the incumbent by 2.53–2.99×. Both zero and tiny jitter are represented across shuffle, Oklab hue, shuffled/interleaved hue bands, and alternating corners. These are single medium-size observations, not a guarantee for other permutations or full size.

The neighborhood audit also identified a setup problem before that cohort ran: the inherited 8×8 compilation warm-up has isolated central vertices with the longer `k52`/`k54` moves, even though the declared timing canvases are large enough. A [separate adapter](experiments/allrgb_audit_neighborhoods.py) and `carryover_warm512` declaration enlarge only the warm-up to 16×32. The timing inputs and 24-start rule stay the same. Preserve any original warm-up failures as setup failures and require corrected pilots before drawing conclusions about these neighborhoods. The unmeasured preparation cohort also has a `preparation_counts` replacement that aligns its generic `starts_count` metadata with the explicit 1/25-start capture override; timing inputs otherwise stay the same.

The anticipated `k52` warm-up failure occurred before timed growth, after 32 original carryover comparisons completed. The original controller stopped, its waiting continuation exited, and the corrected cohort resumed under a new controller. The failed attempt remains in its original ledger.

All eighty corrected neighborhood/start-layout pilots completed exactly. The forty timing inputs produced 78 completed comparisons and two dynamic tight-tree caps. The current selector completed every input and was fastest among the completed choices in every two-candidate pool. These include eight extra graph neighborhoods, general pixel metrics, and four alternate starting layouts. All 144 metric-adaptive pilots then completed exactly before their timing screen began.

The [full-size metric development declaration](results/allrgb_audit_metric_full_declaration.json) adds sixteen inputs and 64 comparisons before examining the adaptive screen. It covers coarse-grid resolution and fallback on RGB algorithm 0, the RGB representative cases where the first hierarchy guard regressed, Oklab classic cases including minimum representatives ordered toward red, and matched zero/tiny-jitter Oklab algorithm-2 inputs. These are targeted development controls, separate from the 48 reserved inputs. The four RGB algorithm-0 pools compare grid and fallback candidates; their seeds differ from the earlier `known_full` pools, so incumbent timings from those pools are contextual rather than paired measurements.

All 32 repeated 4096×4096 controls completed exactly. RGB algorithm 0 has these median hot-growth seconds; each cell has two repetitions:

| Metric/order                 | Incumbent | Guarded Grid64, hierarchy | Guarded Grid128, hierarchy | Unguarded Grid128 |
| ---------------------------- | --------: | ------------------------: | -------------------------: | ----------------: |
| L-infinity / shuffle         |    118.96 |                     10.10 |                      26.84 |             17.01 |
| L1 / shuffle                 |    120.50 |                     10.95 |                      41.78 |             22.21 |
| L-infinity / interleaved hue |    115.34 |                     10.15 |                      32.32 |             17.36 |
| L1 / interleaved hue         |    119.34 |                     10.38 |                      51.12 |             18.31 |

Grid64 never retires on these four inputs. Grid128 exhausts its cumulative offset allowance after roughly 8.7–11.1 million queries, then pays the hierarchy's higher remaining query cost. This explains the advantage of the coarser grid and why these controls do not validate its proposed adaptive fallback. First-call compilation and preparation are excluded from the growth times. The later metric and independent cohorts supplied fallback and harder-order evidence.

Four [general-Lp full-size controls](results/allrgb_audit_lp_full_declaration.json) additionally compare the incumbent, tight AABB and periodic rebuilding for algorithm 0, across both spaces and exponents 1.5/3. They address the remaining evidence gap between the earlier RGB L3 full-size gain and mixed smaller-image rankings before freezing the general-Lp branch.

The [integration adapter](experiments/allrgb_audit_selected.py) restores the portable canvas factory around every candidate, including the new additive metric guards, and records complete Python factory preparation separately from the subsequent compilation/first call. Dedicated selected-path pilots covered general pixel metrics before reserved validation.

The static preparation review also confirms that hue offset changes ordering keys, not the RGB search coordinates. The six offset controls use the actual legacy Oklab-hue order, so the offset reaches its intended code path. The RGB lattice therefore retains its geometric eligibility under this ordering parameter; measured performance still depends on the resulting permutation.

All forty boundary comparisons and all 36 preparation comparisons completed exactly, after their corresponding pilots. The zero/tiny-jitter Oklab algorithm-2 Euclidean pair takes about 4.10 seconds with the incumbent and 4.14 with the explicit guarded Grid512; this input shows no zero-jitter selection regression. L1/L-infinity retain the previously identified grid opportunity. The coarse classic grids win all four finite frontier-power controls (`fcp=-2/2`). Across one-center, 25-random-start, and hue-offset controls, selected is fastest in seventeen of eighteen pairs; one centered RGB algorithm-1 input favors the finer grid, 1.275 versus 1.487 seconds. These are smaller-image checks and do not justify a new start-count rule.

The pixel-metric review motivated the [L3 square-canvas extension](experiments/allrgb_pixel_l3.py). Cubed distances and region bounds are integers, and the largest packed distance/label key through 4096×4096 remains below `2**62`. The prototype widens cubed arithmetic to int64 and reduces the local-search sentinel so its cube cannot overflow. It reuses occupancy, updates, local probing, and optional packed scanning. Its six [checks](checks/test_allrgb_pixel_l3.py) passed in Python and bounds-checked Numba modes, covering mutations, maximum canvas coordinates, equal sums of two cubes, and a full tile. The source is now frozen with two repeated full-size comparisons against portable AABB. Other general pixel exponents retain the portable index.

All eighty repeated full-size canvas comparisons completed exactly. They expose a tradeoff even within allrgb: several pools favor removing packed scanning by 2.7–9.6%, but RGB `a=2`, `cd=2`, `pd=1`, zero jitter and interleaved shuffled hue bands take 51.76 seconds with `hybrid_scan32` versus 64.06 seconds without scanning. Both candidates' two reversed-order observations differ by only about 2%, with process CPU fractions near 0.999. Scan divisors 8 and 128 take 60.60 and 53.52 seconds. Across all ten pools, `hybrid_scan32` has median/worst penalties of 1.034×/1.096×. This supports retaining the existing scan threshold instead of removing protection for allrgb. The final validation pools also include `audit_canvas_tree`, which holds the final color-index choice fixed while using the hierarchy-only pixel index.

All eighteen medium canvas-only configurations completed their 72 comparisons with matching outputs. Keeping identical selected color lookup, `hybrid_scan32` has median/worst penalties of 1.016×/1.042× against hierarchy-only, an earlier scan threshold and integer AABB. The later full-size inputs compare no scan and scan divisors 8, 32 and 128; a larger divisor means an earlier scan. The separate color comparisons expose another gap: Oklab `a=2` takes 3.60/4.08 seconds with the selected tree under L1/L-infinity, versus 1.54/2.22 seconds with the best tested grid. The new additive guards test whether those gains can retain a fixed-tree fallback. Dynamic tight AABB is unsuitable as that fallback: a general-Lp RGB control takes 28.98 versus 3.83 seconds, and its Oklab counterpart reaches the 90-second phase cap. These are medium-screen observations, with the cap retained as censored.

The final selector replayed all 24 medium adversarial inputs, enabling exact hash comparisons against their existing controls. This is development coverage, explicitly separate from the 48 ordinary and eight wild reserved full-size inputs. It checks that new metric/fallback paths carry over across the broader attack recipes without treating familiar inputs as independent validation.

All 72 adversarial-screen timings completed exactly after 72 successful pilots. The incumbent Euclidean classic grids continue to win their attack pools; non-Euclidean cases retain opportunities for the new candidates. The full-size metric, general-Lp and L3-canvas development queue began at 00:43 Pacific on September 26, after the preceding controller and waiting helper exited.

The first difficult full-size fallback confirmation is Oklab algorithm-1 coordinate minima, L1 distance, and ordering toward red. Guarded Grid128→Adaptive256 completes in 216.95 seconds, Grid256→Adaptive256 in 208.16, and Grid128→tight AABB in 339.76; the incumbent reaches its 360-second phase cap. Completed outputs agree. Both adaptive candidates migrate after approximately 14.1 million queries, triggered by point work with roughly 2.6 million live representatives. Migration itself takes about 0.35 seconds. The coarse candidate is within 4.3% of the best tested completion, but this remains a minutes-scale case; faster initial grids do not remove the difficult remaining queries. These are single full-size development observations, with process CPU fractions near 0.999.

Further full-size Oklab controls confirm substantial metric-specific gains: L1 algorithm 0 takes 9.69 seconds with the coarse adaptive guard versus 116.60 for the incumbent; algorithm-1 coordinate medians take 26.18 versus 88.15. L-infinity algorithm 2 takes 46.24 seconds with guarded Grid512 and protected palette-tree fallback, versus 113.42 for the incumbent, 51.85 for unguarded Grid512 and 299.88 for the coarser guarded Grid128. Completed outputs agree.

Oklab algorithm-1 maxima under L-infinity expose a consequential fallback counterexample. The coarse adaptive guard takes 129.56 seconds and its finer version 132.19, versus 109.03 for the incumbent. Keeping the same Grid128 but migrating to tight AABB takes 36.51 seconds: the adaptive fallback is 3.55× slower than this completed alternative. Both coarse guards migrate at the same query with the same live representatives, so the comparison isolates the changed backup. Before adding an exception, a [fresh development declaration](results/allrgb_audit_linf_fallback_declaration.json) fixes twelve medium inputs spanning all six representatives, diverse orders and both primary neighborhoods, plus two repeated full-size inputs with a changed seed, interleaved hue bands and reference-point order. Its 32 comparisons use the two same-resolution fallbacks. This cohort precedes final selection and remains separate from reserved validation.

The full-size L-infinity minima control also favors the tight backup: 46.49 seconds versus 220.36 for coarse adaptive, 207.51 for finer adaptive, and 145.25 for the incumbent. This differs from the L1 minima result, where adaptive won. Together, the two L-infinity extrema controls motivated the parameter-based fallback rule; the fresh fallback cohort then narrowed its representative scope.

The reserved validation pools used three candidates per input: final selection plus two competitive controls. Euclidean classic cases retain the finer grid and direct adaptive control; L1/L-infinity classic cases compare the opposite fallback at the same coarse resolution and a finer adaptive grid. Algorithm 2 compares a coarse/fine color grid as appropriate and the same final color choice with hierarchy-only canvas search. This gives 144 ordinary and 24 wild full-size comparisons. Removing slow incumbent and redundant controls preserves time for every reserved input while retaining development measurements of those controls. The rule and pools were frozen before those measurements.

The sixteen-input full-size metric screen finished with 63 exact completions and the preserved incumbent L1-minima phase cap. The zero-jitter algorithm-2 controls confirm the fine-grid result: guarded Grid512 takes 51.26 seconds under L1 and 48.80 under L-infinity, versus incumbent times of 127.39 and 112.62 seconds. All twelve general-Lp algorithm-0 comparisons then completed exactly. Tight AABB takes 41.55 seconds for RGB L1.5, 42.47 for Oklab L1.5, 39.91 for RGB L3, and 43.60 for Oklab L3, versus incumbent times of 127.51, 125.67, 123.57 and 122.12. Periodic rebuilding provides no improvement in these controls. This supports tight AABB for general-Lp algorithm 0.

The original L3 canvas growth pilot exposed a Numba integration error before timed growth: the jitclass constructor's default `initially_full=False` worked through Python but was not supplied by its compiled caller. Preserve that declaration and ledger, with one completed control, one compilation error, and four unstarted pilots; its full-size timings never started. A [separate constructor adapter](experiments/allrgb_pixel_l3_growth.py) now supplies the flag explicitly through a compiled factory. Its two [compiled-caller checks](checks/test_allrgb_pixel_l3_growth.py) passed in both Python and Numba modes before freezing the replacement cohort. This changes construction only and leaves the previously frozen cubed-distance implementation untouched. The failed controller exited, its waiting helper was stopped, and a new serial controller completed corrected L3 growth followed by the fresh L-infinity fallback checks.
