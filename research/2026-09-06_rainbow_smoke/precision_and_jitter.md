# Precision and jitter carryover

Completed September 27, 2026, following the [allrgb audit](allrgb_audit.md). This round prioritizes float32, then larger jitter, with arbitrary palettes secondary. The complete record contains **2,308 successful growths, including 380 at 4096×4096**, and one optional palette-preparation failure. All declared allrgb cohorts finish. Performance measurements end before 07:00 PDT; small repaired palette checks finish at 07:20, before the authorized 07:30 deadline.

**Recommendation:** retain the established allrgb index choices across precisions, with dtype-aware pruning and RGB-lattice eligibility. Float32 offers about 4% median full-size speedup and about 26.5% less peak memory with native preparation, but changes images and sometimes slows growth substantially. Larger jitter preserves the classic grid advantage; Euclidean RGB algorithm 2 needs a coarser protected grid after the lattice becomes ineligible. Non-Euclidean fallback tuning and arbitrary-palette precision remain less settled.

The [timing tables](precision_jitter_timing_tables.md) list hot growth, first-call cost, setup, memory, and candidate outcomes. The [machine-readable audit](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/precision_jitter_summary.json") checks 113 measured source-file versions and 81 transformed source versions without identity or source errors. The ledgers retain the optional failure and unstarted cases.

## Questions and method

Does float32 materially reduce hot growth time, and does it change the best index among the established candidates? Then, how far do the allrgb choices carry over when jitter grows beyond the previous `0–1e-9` scope?

The precision comparison holds ordered colors, starts, and initial random state fixed before casting the final matching coordinates to the requested dtype. It tests growth and index precision, not a different color-permutation implementation. Different dtypes can produce different images; exactness comparisons are between candidates at the same dtype. Both precisions retain int64 paint and the existing integer canvas index, so memory savings apply primarily to color coordinates and their bounds.

A separately declared native-preparation cohort also sets the frozen public function's `float` argument, so normalization, color conversion, and color permutation use that dtype before jitter and growth. This checks whether the controlled comparison carries over to the actual preparation path. Shared color conversions allocate outputs with the input dtype. The controlled and native cohorts are reported separately.

The float32 adapter specializes frozen research sources in memory. Points, point bounds, representative buffers, and coordinate factory arguments use float32; grid origins, widths, offset templates, distance stacks, and accumulators retain float64. Native float32 subtraction and multiplication are preserved in point-distance evaluation. This follows the existing Numba kernels' widened accumulation behavior. Geometry guards and the RGB-lattice eligibility margins account for float32 rounding. No production code or previous numerical files are edited. The worker records the original and transformed source hashes and asserts the final index's coordinate dtype.

The optional local checks compare updates, removals, ties, and lattice activations against an exhaustive reference. Declared small complete-growth comparisons add the exhaustive candidate before medium and full-size comparisons. The medium matrix covers `a=0`, all six `a=1` representatives, and `a=2`, both color spaces, and all three principal color metrics. The full-size cohort prioritizes random, Oklab hue, Oklab chroma, and the known difficult L1/L-infinity branches. Dtype pairs are adjacent; repeated full-size candidate order reverses on the second repetition. The selection rule is the previous audit's rule, frozen before observing these measurements.

Use the current project environment, a single serial numerical worker, one numerical-library thread, and a 16 GiB RSS guard. Record host load rather than altering background synchronization. Report hot growth, first call including compilation and small growth, Python factory time, preparation, memory, and censored outcomes separately. The ledgers and declarations use the `precision_jitter_` prefix under `results/`.

## Numerical boundaries established before timing

All 384 declared float32 small-growth comparisons completed exactly: 48 parameter cells at both 16×32 and 64×64, each with the exhaustive reference and three candidates. The 288 medium integration pilots, 288 medium timing runs, 88 full-size integration pilots, and 176 full-size timing runs also completed exactly. This is 1,224 completed growths before the follow-up confirmations.

The completed 1024×2048 matrix has median selected float64/float32 time **1.019**, ranging from **0.697 to 1.546**. Six of 48 inputs gain more than 10%; three lose more than 10%. The selected/fastest median is 1.000 in both dtypes; the worst is 1.191 in float32 and 1.261 in float64. The fastest candidate's name agrees in 35 of 48 cells; a different name alone does not imply a material loss.

Targeted full-size confirmations retain the frozen policy and promote the two largest gains observed midway through the screen, then its final largest gain and loss. The earlier largest gain, RGB `a=1/cd=1/nra='a'/g='e'` ordered toward white, changes from 3.300 to 2.318 seconds. Migration occurs with 241,658 live entries in float64 versus 185,503 in float32, demonstrating that the timing difference includes a changed growth trajectory. The confirmations are follow-up development evidence, not independent validation inputs.

For full allrgb, adjacent channel levels are `1/255` apart. Solving the existing sufficient shell-order inequalities with this round's rounding margins gives the following strict upper bounds for the activation-only RGB lattice. They are conservative eligibility limits, not proofs that every larger jitter value fails. General grids retain each exact stored coordinate and do not require this shell-order property.

| Color metric | Float64 jitter limit | Float32 adapter jitter limit |
| ------------ | -------------------: | ---------------------------: |
| L1           |          0.000653595 |                  0.000653317 |
| L2           |        0.00000128156 |                0.00000108288 |
| L-infinity   |           0.00196078 |                   0.00196019 |

In the controlled RGB preparation, analytic integration over independent uniform positive jitter predicts that `cj=1e-9` changes the final float32 value of only about 0.746% of channels, or at least one channel of 2.222% of colors. Thus about 97.8% of colors round to exactly their unjittered float32 coordinates. This is an expectation for the declared preparation, not a measured count or a claim that float32 preserves float64's tie decisions. Native preparation rounds normalization earlier and has a different quantization pattern.

## Primary full-resolution comparison

Across 22 paired 4096×4096 inputs, each measured twice per candidate and dtype, float32's median selected-path speedup is **1.039**, with a range of **0.705–1.631**. Eight inputs gain more than 10%; one loses more than 10%. The fastest of the two tested candidates is the same in **all 22 pairs**. The frozen selection rule's median/worst ratios to the fastest tested choice are **1.000/1.113 in float32** and **1.000/1.256 in float64**. These comparisons support carrying over the rule, without proving that either tested candidate is globally optimal.

For the usual Euclidean cases, the results depend on algorithm and matching color space. These small groups contain different orders and representatives; they are descriptions of this cohort, not estimates for every possible order.

| Case        | Paired inputs | Median float32 speedup | Speedup range |
| ----------- | ------------: | ---------------------: | ------------: |
| RGB `a=0`   |             3 |                  1.143 |   1.026–1.365 |
| Oklab `a=0` |             3 |                  0.995 |   0.970–1.101 |
| RGB `a=1`   |             3 |                  1.164 |   1.042–1.192 |
| Oklab `a=1` |             4 |                  1.037 |   1.026–1.140 |
| RGB `a=2`   |             2 |                  0.885 |   0.705–1.064 |
| Oklab `a=2` |             2 |                  1.003 |   0.999–1.007 |

The largest full-size gain is an additional RGB L-infinity `a=0` corner-interleaving case: 10.271→6.298 seconds. The difficult Oklab L1 minimum-representative case changes only from 174.136→167.174 seconds. Its adaptive backup remains faster than tight AABB in both precisions. First calls including compilation and small growth remain similar between dtypes: roughly six seconds for the usual classic paths, 2.5 seconds for the RGB lattice, and seven seconds for the protected Euclidean Oklab `a=2` path.

The 17 Euclidean pairs have a median process peak-RSS reduction of about **4.1%**, substantially smaller than the halving of coordinate storage. Integer paint, graph and index arrays, geometry tables, and temporary preparation arrays remain substantial. RSS also includes preparation, compilation, and verification. Native float32 preparation has a larger memory benefit, below.

## Native preparation and targeted confirmations

Using the actual public float parameter throughout preparation confirms a modest usual-case gain: the eight-input native cohort has median speedup **1.042**, range **1.000–1.064**, and no gain above 10%. Two added Oklab algorithm-2 inputs have speedups 1.005 and 1.110. The three targeted RGB controls retain the larger differences: Euclidean hue `a=0` improves **10.797→8.437 seconds**; Euclidean hue `a=2` worsens **5.420→7.882 seconds**; L-infinity corner-interleaved `a=0` improves **10.280→6.231 seconds**. These native comparisons use one repetition; the controlled cohort above uses two.

The fastest tested candidate agrees across dtypes in **all 13 native pairs**. Worst selected/fastest ratios are 1.100 in float32 and 1.236 in float64. That supports retaining the selection criteria rather than introducing dtype-specific dispatch from these samples. The native eight-input cohort's median peak-RSS reduction is **26.5%**; the added cohorts are similar at 24.5% and 26.5%. Earlier preparation in float32 avoids much of the float64 temporary storage retained by the controlled final-cast experiment. It still does not halve whole-process memory.

Promoting medium-size extremes to full resolution shows why the smaller screen cannot settle the speed question. RGB L1 means ordered toward white retain a gain, **36.807→30.574 seconds**, while RGB L1 minima on a spiral change from **32.216→32.877 seconds**, losing their medium-size advantage. Oklab L-infinity chroma minima shrink from a medium 1.546× gain to **16.400→15.502 seconds**, only 1.058×. RGB L-infinity median representatives ordered toward red retain a substantial slowdown, **14.571→22.662 seconds**. Tight AABB improves the latter float32 result to 19.229 seconds, which is still slower than its 14.275-second float64 result. These are targeted follow-ups, not additional independent validation.

All 144 larger-jitter small-growth comparisons also agree exactly, including exhaustive-reference comparisons at `cj=.01` or `1` across RGB/Oklab, the three principal metrics, and `a=0`, `a=1` means/minima, and `a=2`.

The additional 1024×2048 carryover cohort completes 56 pilots and 56 timing runs. Its 14 paired inputs cover graph values `k`, `c`, `t`, `k32`, and `k54`, color or pixel distance 3, one or 96 starts, hue-offset orders, and digital/shell-zipper orders. Median float32 speedup is 1.014, ranging from 0.683 to 1.464, with two gains and two losses above 10%. The fastest candidate agrees in 11 of 14 pairs. Those smaller nonstandard cases reinforce the need to retain alternatives; they do not support a universal dtype-independent winner. RGB L-infinity algorithm 2 on `k54` changes winner and slows in float32 despite its eligible lattice.

## Larger jitter

The completed 1024×2048 jitter screen contains 74 dtype-specific inputs and 212 timed growths, plus 212 integration pilots. It spans `cj=1e-7`, `1.2e-6`, `1e-4`, `.01`, `.1`, and `1`, with all three algorithms, both matching spaces, and smaller L1/L-infinity controls. All comparisons complete exactly. The prospectively declared extension retains the latest classic rule, uses the analytic RGB lattice boundary, and otherwise tries protected Grid512 for algorithm 2.

For the **54 classic inputs**, retaining the latest rule is faster than reverting to the previous policy in every comparison: median **1.412×**, range **1.055–8.541×**. Its median/worst penalty against the fastest tested candidate is **1.000/1.165**. The largest gain is Oklab L-infinity algorithm 0 at `cj=.01`. For the **ten Oklab algorithm-2 inputs**, the extension's median gain is 1.003× and its worst candidate penalty is 4.8%; the non-Euclidean controls contribute gains as large as 2.974×.

**RGB algorithm 2 needs a separate fallback choice.** Where the lattice remains eligible, the extension recovers gains up to 3.007×. Beyond that boundary, trying Grid512 at two million pixels is as much as **4.254× slower** than the incumbent. The incumbent chooses Grid256 at this size but increases to Grid512 at 4096×4096, so simply retaining it would not preserve the coarse-grid result at full resolution.

Fresh full-size Euclidean comparisons use shuffled colors at `cj=1e-4/g='f'` and hue ordering at `cj=.1/g='e'`, both with seed 71503. Grid256 wins against Grid128 and Grid512 in both dtypes. A follow-up then measures protected Grid256, retaining migration safeguards:

| Order / jitter   | Float64 protected Grid512 → Grid256 | Float32 protected Grid512 → Grid256 |
| ---------------- | ----------------------------------: | ----------------------------------: |
| Shuffle / `1e-4` |                   58.911 → 48.196 s |                   58.544 → 46.519 s |
| Oklab hue / `.1` |                   40.077 → 32.282 s |                   38.903 → 33.134 s |

The improvement is **1.17–1.26×**, and the bucket-head table shrinks from 512 MiB to 64 MiB. These are successive matched-input batches with one repetition, not a fresh broad validation matrix. Untimed compilation pilots and full paint/RNG comparisons agree exactly. Plain Grid256 is faster still: the follow-up measures 46.220/45.489 seconds for shuffle and 25.629/23.893 for hue in float64/float32. The protected hue runs migrate at query 11,477,662, taking about 0.9 seconds to migrate; subsequent backup work explains part of the remaining cost. Keep protection for difficult orders; these samples do not establish that removing it is safe for performance. Protected Grid256 is the resulting **Euclidean RGB fallback proposal** when the lattice is ineligible. Other metrics do not yet have this coarse-fallback comparison.

The broader full-size jitter cohort completes all **96 growths**: 12 input configurations, both dtypes, two candidates, and two repetitions. The declared extension has median selected/fastest ratio **1.000** in both dtypes. Its largest penalty is **1.829 in float64 / 1.684 in float32**, on RGB `a=2/cd=1/cj=.01`: the protected path takes **31.559/29.772 seconds**, while plain Grid512 takes **17.259/17.685 seconds**. This non-Euclidean, larger-jitter guard cost remains a tuning gap. The full-size coarse-Grid256 follow-up covers Euclidean distance only.

One boundary case prevents a blanket claim that the dtype choices are interchangeable. At `cj=1.2e-6`, the sufficient full-size RGB lattice test accepts float64 and rejects float32. The declared policy consequently changes from the lattice at **6.380 seconds** to protected Grid512 at **20.283 seconds**, a 3.18× slowdown. The rounding-margin limits must be dtype-aware. This is the measured cost of that conservative policy; it is not a lower bound on every possible float32 implementation, and the coarser fallback was not timed on this particular boundary input.

The remaining full-size jitter choices range from about 8 to 45 seconds. Larger jitter does not uniformly increase runtime. Orders and seeds also vary across the cohort, so these observations do not estimate a monotonic timing curve as jitter increases. All timings, including the slower alternatives, remain in the ledgers.

## Interpreting precision speedups

Precision changes both the arithmetic and the search workload. In the controlled full-size RGB `a=0/cd=2/g='e'/o='ok_h~'` case, float32 reduces selected-path hot growth from 10.786 to 7.900 seconds. Grid point comparisons fall from 386.6 million to 206.6 million, offsets from 371.1 million to 227.4 million, and fallback point comparisons from 64.4 million to 7.67 million. Neither run migrates. Those work differences demonstrate that the gain cannot be attributed solely to cheaper float32 instructions or smaller arrays. CPU/wall ratios during growth and verification remain about 0.999 for both precisions.

The opposite occurs for RGB hue-ordered `a=2/cd=2/g='f'`: 5.373 seconds in float64 versus 7.622 in float32, with the same eligible lattice candidate still fastest in each precision. Smaller storage does not guarantee faster growth. All 48 medium and 22 primary full-size pairs produce different paint across dtypes; candidate comparisons remain exact within each dtype.

## Optional arbitrary palettes and remaining limits

The original arbitrary-palette batch completes 12 uniform-palette pilots, then stops with `ValueError: Unknown palette: shell`. The captured preparation function still resolves the older palette generator. Its failed ledger and declaration are preserved; all 72 planned medium timing runs remain unstarted. A separately frozen [palette adapter](experiments/precision_jitter_palettes.py) redirects that preparation boundary to the extended generator. Its 48 small growths complete exactly against exhaustive search: uniform, shell, line, clumps, quantized, and constant palettes, both precisions, at 16×32 and 64×64. These establish basic correctness, not arbitrary-palette speed or dispatch quality.

Those corrected checks also expose a float32 portability issue in the older sampled feature extractor: safeguards using `1e-300` underflow to zero, producing divide-by-zero or invalid-value warnings on repeated or narrow palettes. Existing allrgb selection uses enumerable parameters and is not affected by these sampled features. A future arbitrary-palette precision study should compute those feature statistics in float64, then validate the choices on the actual stored float32 colors. This round does not silently replace the frozen extractor or claim its palette selection is validated.

The evidence supports an optional float32 implementation, shared allrgb selection for the established usual cases, and explicit precision-aware lattice limits. It does not establish identical images, uniformly faster float32 growth, or a useful universal render-time bound. The protected Grid256 fallback has only two full-size Euclidean input confirmations; the larger-jitter L1 protection penalty remains open. Compilation remains per chosen implementation and dtype, so select the path before invoking JIT.

Research checks pass in a combined ordinary → float32 → ordinary sequence: 221 checks with JIT disabled and the same 221 with JIT enabled. The fixture isolates transformed imports so precision checks do not alter later float64 tests. The project's type check also completes without diagnostics. These checks supplement the recorded complete-growth comparisons.

Environment: Python 3.12.13, NumPy 2.2.6, Numba 0.61.2, psutil 7.2.2, macOS 26.6.2 on arm64. These are recorded versions, with the current shared project dependencies retained.
