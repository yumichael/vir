# Full-resolution Rainbow Smoke comparisons

Completed September 8, 2026. The overnight study measured 4096×4096 images containing all 16,777,216 distinct 8-bit RGB colors. It extends the [hue-band and octree study](hue_bands_and_octrees.md), with additional time devoted to difficult orders, repetitions of outliers, and six 30-minute follow-ups.

The full-size results favor grids for classic algorithm 0, occupancy octrees for classic algorithm 1 with an opaque color order, and the RGB lattice or a finer Oklab grid for sand circles. Algorithm 1's shuffled RGB cases and shuffled Oklab means justify a literal `~` shortcut. These choices balance typical speed against the worst observed slowdowns; they do not require recognizing hue, chroma, or reference-point expressions in the future permuter DSL.

There were **666 completed measurements across 81 configurations**, **40 growth-phase timeouts**, and **one attempt stopped during setup by the study deadline**. The audit found matching input, paint, and supplied-RNG hashes within every completed configuration; 80 configurations have completed comparisons between different indexes. Peak worker RSS was **6.35 GiB**. Benchmark work stopped at 4:22:45 p.m. Pacific on September 8, with no worker left running. The remaining portion of the authorized 24-hour window was used for analysis.

The [complete timing tables](full_resolution_timing_tables.md), [worst-case tables](full_resolution_robustness.md), and [audited JSON summary](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/full_resolution_summary.json") retain observation counts, ranges, unresolved comparisons, coverage, and links to compressed raw logs. A timeout is never substituted for a completed runtime.

![Completed construction-and-growth timings and unresolved difficult cases](results/full_resolution_tradeoffs.png)

## Recommended full-size dispatch

These recommendations apply to the measured regime: `c='allrgb'`, `cd=2`, `cj=1e-9`, float64 color coordinates, 4096×4096 pixels, 25 distinct uniformly sampled starting pixels, and four neighbors (`g='f'`). Algorithm 0 uses `fcp=inf`; algorithm 2 uses `pd=2`. RGB means `q=0`; Oklab means `q=1`. Algorithm 1 was measured with arithmetic means (`nra='a'`) and coordinate minima (`nra='mn'`).

| Configuration     | General color-order choice | Literal `~` choice     | Measured `~` time, seconds |
| ----------------- | -------------------------- | ---------------------- | -------------------------: |
| a=0, RGB          | Grid128                    | Grid64                 |                      14.64 |
| a=0, Oklab        | Grid256                    | Grid128                |                      15.54 |
| a=1, RGB means    | Octree128                  | Grid64                 |                      15.74 |
| a=1, Oklab means  | Octree256                  | Grid128                |                      17.27 |
| a=1, RGB minima   | Octree128                  | Grid64                 |                      18.62 |
| a=1, Oklab minima | Octree256                  | Octree256              |                      41.17 |
| a=2, RGB          | Production RGB lattice     | Production RGB lattice |                      45.95 |
| a=2, Oklab        | Grid512                    | Grid512                |                      95.15 |

Every `~` time in this table is the median of three independent process runs. GridN has N buckets per coordinate axis; OctreeN has that resolution at its leaves. OctreeN is the near-first depth-first traversal; HeapN uses a global minimum-distance heap over the same regions.

For algorithm 0, Grid64 in RGB and Grid128 in Oklab remain reasonable alternatives when typical time matters more than the largest relative penalty. The finer general defaults above reduce the worst measured slowdown relative to the fastest competitive candidate on each input. Recognizing literal `~` recovers its cheaper grid choice without analyzing the DSL. Algorithm 1's octree default deliberately accepts approximately twofold penalties on some shuffled-band orders to avoid the grids' unresolved tails on coherent hue and corner orders.

The following table evaluates that exact dispatch policy on shared attempted inputs. Each input contributes its completed-run median. The maximum slowdown compares with the fastest completed competitive candidate on that same input; it is an observed ratio, not a guarantee for an arbitrary DSL program. Identical input aliases count once. The [worst-case report](full_resolution_robustness.md) gives the corresponding per-index medians, interpolated P95 values, maxima, and unresolved counts.

| Configuration     | Shared inputs | Policy median, seconds | Largest case median, seconds | Largest slowdown |
| ----------------- | ------------: | ---------------------: | ---------------------------: | ---------------: |
| a=0, RGB          |            12 |                  15.04 |                        25.97 |            1.77× |
| a=0, Oklab        |            12 |                  15.85 |                        22.16 |            1.47× |
| a=1, RGB means    |             9 |                  33.87 |                        42.50 |            2.20× |
| a=1, Oklab means  |             9 |                  28.12 |                        36.77 |            2.00× |
| a=1, RGB minima   |             9 |                  41.67 |                       235.55 |            1.90× |
| a=1, Oklab minima |             9 |                  45.16 |                       116.61 |            1.00× |
| a=2, RGB          |             9 |                  44.88 |                        48.75 |            1.00× |
| a=2, Oklab        |             9 |                  91.18 |                        96.77 |            1.00× |

These are full-size resolution choices. The earlier 512×512 and 1024×2048 results often preferred coarser grids or octrees. They do not establish a single constant bucket count for every image size. Preserve the existing tree alternatives for configurations outside the measured regime, including other palettes, distance metrics, larger jitter, and unusual growth settings. The [earlier palette controls](hue_bands_and_octrees.md#other-palettes-and-random-seeds) and [growth controls](classic/order_comparison.md#seeds-starts-connectivity-and-hyperplane-trees) already contain cases favoring trees.

## Algorithm 0: compare with the best tree, and include the lattice's weak orders

Across the 12 shared RGB inputs, Grid64 has a 14.75-second median and a 25.60-second largest case median; Grid128 has 19.06 and 25.97 seconds. Grid128 reduces the largest relative slowdown from 2.07× to 1.77×. Their largest absolute times are effectively similar at this measurement precision, so the general Grid128 recommendation is based on reducing regret across orders, not on claiming a smaller absolute worst time.

For Oklab, Grid128 has a 15.24-second median and a 27.41-second largest case median; Grid256 has 18.12 and 22.16 seconds. The largest relative slowdown falls from 1.70× to 1.47×. These medians include `~`; the dispatch table applies the separate shuffled shortcut.

The RGB lattice remains very fast on coherent corner orders: 11.91 seconds for interleaved full corner rankings. It takes 77.79 seconds on shuffle and 78.24 seconds on the difficult shuffled Oklab-band order, both confirmed with three observations. Its largest slowdown across shared inputs is 5.35×. Lattice eligibility therefore does not make it the best general boundary index.

Tree comparisons cover all six core orders at both q values. The table below selects the fastest of baseline AABB, tight AABB, and the balanced palette tree separately for each input. The grid policy beats that fastest tree by 1.40–2.64× in RGB and 1.73–2.51× in Oklab. Comparing only with the balanced tree would overstate the general advantage: on RGB shuffle, baseline AABB takes 33.37 seconds while the balanced tree takes 131.40 seconds.

| Core order                                     | RGB grid policy, seconds | Fastest RGB tree, seconds | Oklab grid policy, seconds | Fastest Oklab tree, seconds |
| ---------------------------------------------- | -----------------------: | ------------------------- | -------------------------: | --------------------------- |
| Shuffle                                        |                    14.64 | Baseline: 33.37           |                      15.54 | Baseline: 34.02             |
| Pure Oklab hue                                 |                    22.68 | Balanced: 35.25           |                      12.65 | Balanced: 31.78             |
| Eight sorted HSV population bands, interleaved |                    11.37 | Baseline: 29.32           |                      13.14 | Baseline: 29.86             |
| Eight shuffled Oklab angle bands, interleaved  |                    23.58 | Baseline: 33.08           |                      20.06 | Baseline: 34.68             |
| Nearest-corner regions, interleaved away       |                    15.43 | Baseline: 40.74           |                      16.17 | Baseline: 32.07             |
| Full corner rankings, interleaved toward       |                    14.34 | Baseline: 32.70           |                      15.25 | Baseline: 32.33             |

Baseline here means the dynamic AABB implementation with `maintain_tight_bounds=False`; tight means the same implementation with live bounds enabled. All color indexes use int32 labels and links in this comparison. The balanced tree is the fixed-palette active-point tree. Tree outliers received additional repetitions, but some entries remain single observations; the complete tables identify each count. Algorithm 0's broader hue-order cohort compares the competitive grids, lattice, and octree, so it does not establish tree rankings on every additional order.

### Grid256 is still different from the RGB lattice

The three final Grid256 controls for RGB algorithm 0 took 114.98 seconds on shuffle, 34.15 seconds on pure Oklab hue, and 18.17 seconds on interleaved full corner rankings. The corresponding lattice medians are 77.79, 28.86, and 11.91 seconds. Grid64 or Grid128 is preferable for the general dispatch even though both finer structures can be exact.

At the complete unjittered RGB palette, Grid256's addresses can coincide with the 256³ lattice addresses. Its physical cell bounds and stopping rule still differ. The generic grid allows arbitrary coordinates inside each cell; the lattice can use the known sites and its proven jitter bound to stop after the first occupied exact shell. Neither structure avoids the cost of searching many empty cells when the active boundary is sparse. This is why sharing an address count does not imply sharing performance.

Heap64 took 38.94 seconds on RGB shuffle, versus Octree64's 30.12-second median and Grid64's 14.64 seconds. Global best-first traversal did not improve this control.

## Algorithm 1: the important tail is in moving representatives

Arithmetic means and coordinate minima have materially different difficult cases. The following four flat-grid follow-ups all remained unresolved after a 1,800-second growth-phase limit:

| Workload                     | Grid with no completed follow-up | Selected octree median, seconds | Tight-tree median, seconds |
| ---------------------------- | -------------------------------- | ------------------------------: | -------------------------: |
| RGB means, pure Oklab hue    | Grid64                           |                Octree128: 31.68 |                     148.56 |
| Oklab means, pure Oklab hue  | Grid128                          |                Octree256: 24.27 |                     151.60 |
| RGB minima, toward white     | Grid64                           |               Octree128: 235.55 |                     599.45 |
| Oklab minima, away from blue | Grid128                          |               Octree256: 116.61 |                     324.45 |

All four octree entries have three completed observations. The mean-case tight trees have three; the two corner tight trees have two. The phase limits include delivery and verification overhead, so these are censored attempts rather than measured 1,800-second runtimes or exact numerical growth-time lower bounds.

The corner cases are also difficult after choosing the fastest tested index. RGB minima ordered toward white took 233.22–235.64 seconds with Octree128 and 598.14–600.76 seconds with the tight tree. Oklab minima ordered away from blue took 116.17–116.77 seconds with Octree256 and 319.91–328.99 seconds with the tight tree. The repeated observations confirm substantial absolute costs that the favorable core cases did not reveal.

Reference-point orders use squared distance in RGB, including when nearest-neighbor distances use Oklab. “Away” starts near the reference and progresses outward; “toward” starts far away and finishes near it. White is `(1,1,1)`, corner 7; blue is `(0,0,1)`, corner 1. The [input helper](experiments/color_order_inputs.py) specifies ties and interleaving exactly.

For the shared inputs, the selected grids have no completed runtime on 4/9 RGB-mean, 5/9 Oklab-mean, 5/9 RGB-minimum, and 6/9 Oklab-minimum workloads. The corresponding octrees and tight trees completed all nine in each group. Looking only at completed grid medians would discard precisely the cases that matter to a general DSL fallback.

Literal `~` is a useful exception for RGB means/minima and Oklab means. It is not a useful grid exception for full-size Oklab minima: Grid128 takes 108.47 seconds, versus 41.17 seconds with Octree256 and 90.59 seconds with the tight tree. The earlier 1024×2048 Grid128 probe took 3.301 seconds and appeared promising; the full-size comparison changes that recommendation.

The final controls did not remove the corner tail. Finer Octree256 leaves took 239.32 seconds on RGB minima toward white, compared with Octree128's 233–236-second range. Heap256 took 270.15 seconds on the Oklab blue case, versus Octree256's 116–117 seconds. The eligible RGB minimum lattice took 89.62 seconds on shuffle, compared with Grid64's 18.62 seconds, and failed to finish the white-corner case within its 300-second phase limit. Each successful new control has one observation; the large differences are informative, while the small Octree128/256 difference does not establish a precise ranking.

A balanced fixed-palette tree cannot directly represent these moving means/minima. Tight AABB remains the general dynamic-tree comparison. A new balanced dynamic structure would be a separate implementation requiring measurement.

## Sand circles: full palette density changes the useful grid resolution

For RGB, the production lattice wins all nine shared orders. Its case medians range from 37.90 to 48.75 seconds. The balanced tree's largest case median is 138.09 seconds, and Grid256's is 64.28 seconds. The color index retains all painted colors, which makes this workload different from algorithm 0's removable boundary.

For Oklab, Grid512 wins all nine shared orders, with case medians from 55.54 to 96.77 seconds. Grid256 reaches 417.43 seconds and the balanced tree 151.18 seconds. The extended shuffled controls provide completed runtimes for two previously censored candidates:

| Oklab sand circles, shuffle | Median seconds | Completed observations |
| --------------------------- | -------------: | ---------------------: |
| Grid128                     |       1,724.84 |                      1 |
| Grid256                     |         414.17 |                      1 |
| Grid512                     |          95.15 |                      3 |
| Octree64                    |       1,435.14 |                      1 |
| Octree256                   |         142.04 |                      3 |
| Balanced palette tree       |         146.39 |                      3 |

Grid128 takes 28.75 minutes here, 18.13× Grid512's time; Octree64 takes 23.92 minutes. Their earlier 900-second timeouts remain in the evidence alongside the later completed observations. Grid256 was the leading 1024×2048 candidate, where this shuffled case took 8.190 seconds; at full size it takes 414.17 seconds. That comparison changes both palette density and image shape, so it does not isolate a scaling exponent. It does show why multiplying a smaller-image timing by eight would have been misleading.

The algorithm-2 spatial frontier uses the same tight AABB tree in every color-index comparison. These measurements isolate the choice of color index within an otherwise common growth path.

## What the implementations explain

The [flat grid](classic/experiments/lattice_boundary_indexes.py) stores actual float64 points in bucket-linked lists. Algorithm 1's computed float64 average is stored unchanged, and queries evaluate distances to its actual coordinates. Bucketing does not round or snap it to a lattice site. The query examines precomputed shells out to a bounded radius and stops only when a conservative distance bound certifies that unvisited cells cannot improve the result. If that search cannot certify the answer, it scans the active points.

The [earlier instrumented profiles](classic/order_comparison.md#why-the-grid-rankings-change) show both failure mechanisms: empty-space traversal/full-frontier fallback, and crowded buckets requiring many actual point comparisons. Fine cells can hurt algorithm 0's sparse boundary; coarse cells can hurt algorithm 2's accumulating palette. Moving algorithm-1 representatives can be far from incoming colors and can cluster together. The full-size timings are consistent with these mechanisms, but this overnight batch did not collect full-size operation profiles or hardware counters. Their contribution to each full-size runtime is an inference, not a measured decomposition.

The [bucket octree](experiments/bucket_octree.py) adds a hierarchy over fixed cubic buckets, with one occupancy byte per internal node. Updates propagate only while ancestor occupancy changes. Near-first depth-first search skips empty subtrees and prunes boxes using distance lower bounds; leaves retain actual coordinates and smallest-label ties. It avoids the flat grid's fixed-radius transition to a full active-set scan. Arithmetic means and coordinate minima remain inside the palette's bounding cube. Outside-root representative behavior is outside this experiment's scope.

The balanced palette tree has a topology containing the whole palette even while algorithm 0 has only a small live boundary. Earlier profiles measured extra query traversal and ancestor refitting. Construction alone was only about 10% of the smaller shuffled timing and less than one second of the roughly 10-second 1024×2048 timing, so construction is not an adequate explanation for its disadvantage. This batch includes construction in the reported time but does not time it separately.

Further algorithm-1 work should first profile the confirmed white/blue corner cases, especially representative clustering, duplicate values, and leaf scans. Finer leaves and heap traversal alone did not solve them. A query-work budget with an exact tree fallback is another possible experiment, but maintaining that fallback has a cost and no speedup is established here. Such runtime decisions could respect the opaque DSL without classifying order expressions.

## Coverage and limits

The immutable [case manifest](results/full_resolution_cases.json) has 319 named configurations. The [final execution plan](results/full_resolution_final_plan.json) has 1,362 jobs, plus 192 frozen selected repetitions: 1,554 scheduled jobs. The time budget allowed 707 attempts; **847 jobs and 238 configurations were not attempted**. This is a completed time-bounded study, not a completed full factorial sweep.

| Phase                               | Planned jobs | Recorded attempts | Completed | Other outcomes               |
| ----------------------------------- | -----------: | ----------------: | --------: | ---------------------------- |
| Calibration and core                |          330 |               330 |       303 | 27 growth timeouts           |
| Selected fast-candidate repetitions |          192 |               192 |       192 | —                            |
| Difficult-order comparisons         |           78 |                78 |        70 | 8 growth timeouts            |
| Core outlier repetitions            |           62 |                62 |        62 | —                            |
| New corner confirmations            |            6 |                 6 |         6 | —                            |
| Extended 30-minute follow-ups       |            6 |                 6 |         2 | 4 growth timeouts            |
| Targeted final controls             |            8 |                 8 |         7 | 1 growth timeout             |
| Additional diversity                |          656 |                21 |        20 | 1 deadline stop during setup |
| Remaining extreme probes            |           84 |                 0 |         0 | Unattempted                  |
| Additional seeds                    |           96 |                 0 |         0 | Unattempted                  |
| Eight-neighbor controls             |           36 |                 4 |         4 | 32 unattempted               |

The 48 core configurations cross all eight algorithm/representative/colorspace combinations with six anchor orders: shuffle, pure Oklab hue, sorted HSV-band interleaving, shuffled Oklab-band interleaving, nearest-corner regions away, and full corner rankings toward. The difficult-order phase adds 25 configurations selected from prior outliers and full-size core observations. It prioritizes both orders that make a particular index regress and orders that remain slow with their fastest measured candidate. The [stress selection](experiments/make_full_resolution_stress_plan.py) and [corner confirmation selection](experiments/make_full_resolution_confirmation_plan.py) record reasons and evidence cutoffs.

The completed sample covers 30 distinct order specifications, including both HSV and Oklab hue; sorted and shuffled band contents; shuffled band sequences; concatenation and interleaving; and RGB reference/corner orders. Algorithm 0 receives the broadest hue coverage, including measured band counts 3, 4, 6, 8, 16, and 32. It does not cover every variation at full size: the planned 2- and 12-band additions, chroma-only controls, many reference-point variations, and additional random seeds were not reached. Prior smaller-image results remain relevant evidence for those cases, not full-size confirmations.

All main cases use seed 0, with the same 25 starting pixels independent of color order. Repetitions are fresh process measurements of those same deterministic inputs; they do not sample new starting layouts. Four eight-neighbor controls completed: RGB algorithm-0 shuffle took 20.26 seconds with Grid64, 33.85 seconds with Grid128, and 76.73 seconds with the lattice; RGB algorithm-1 minimum shuffle took 52.04 seconds with Octree128 alone. That supports the algorithm-0 shuffled choice for this control but is insufficient to establish general eight-neighbor rankings.

This deliberately challenging sample is not a probability distribution over ordinary use, and its maximum is not a bound for all permutations. Other palettes, `cd=1` or infinity, larger jitter, float32, other `fcp` settings, different seed layouts, and algorithm-1 maxima were not measured at full size. The recommendations above are conditional on the measured settings.

## Timing, correctness, and provenance

Each job starts a fresh worker, prepares inputs through the production Rainbow Smoke path, warms the selected Numba function on a tiny image, and measures index construction plus full growth. Preparation, JIT warmup, output verification, hashing, and teardown are excluded from the reported growth time. Preparation had a 16.75-second median and a 30.77-second maximum across prepared attempts; it can therefore be comparable to the faster algorithm-0 growth times. These are not end-to-end notebook or output-filename timings. The ledger separately records worker wall time; valid attempts consumed 23.02 worker-hours in total.

Workers ran serially on the user's arm64 Mac, reported to have 48 GB RAM, with Python 3.12.13, NumPy 2.2.6, and Numba 0.61.2. The final host check reported macOS 26.6.2. Numba, OpenMP, BLAS, and Accelerate thread counts were limited to one. Graph/growth buffers use int64; color indexes and the common algorithm-2 spatial frontier use int32. Runtime metadata is uniform across all 707 recorded workers. The source audit verifies identical measured implementation hashes across the batch; three Git checkout hashes appear in the logs, so the claim is fixed measured sources, not an unchanged whole checkout.

The supervisor and its worker share an exclusive file lock. Worker RSS is sampled every half second, with a 16 GiB stopping guard; process high-water RSS includes preparation and transient allocations. No memory-limit event occurred in the full-size study. This guard is sampled protection, not an operating-system memory reservation. The supervisor kept the Mac awake while running.

Ordinary growth phases had 900-second limits; previously difficult ordered algorithm-1 grids had 180-second first-pass limits. Final controls had 300 seconds, and the six extended follow-ups had 1,800 seconds. Setup/compilation phases had 900 seconds. Kernel alarms enforced these limits during compiled calls, and the absolute study deadline applied to the entire worker. The final deadline-stopped lattice job was still in setup and supplies no evidence of slow lattice growth.

Every completed worker verifies that every palette label is painted exactly once. The audit compares ordered-color, starting-location, initial-RNG, paint, and final-RNG hashes across independent workers for each configuration. The source and input manifests are checked against their recorded SHA-256 hashes. All completed comparisons agree; this establishes equality for the tested inputs, not a proof for untested settings. Raw logs also retain CPU time, array sizes, environment metadata, and phase events.

The 192 selected repetitions bring two initially fast candidates per core configuration to three observations. Another 62 runs repeat absolute-time and relative-slowdown outliers, and six confirm the new corner cases. Some repeated timings vary noticeably: algorithm-0 Oklab full-corner Grid128 spans 23.61–30.89 seconds; its sorted HSV-band Grid256 case spans 12.96–16.29 seconds; algorithm-1 Oklab-mean hue with the tight tree spans 149.31–184.75 seconds. Small differences should not be treated as settled rankings. There was no CPU affinity, thermal-state control, or guarantee against unrelated background work.

The [atomic runner controls](results/full_resolution_atomic_verification_summary.json) and [phase-order controls](results/full_resolution_stress_verification_summary.json) cover tiny matching-output comparisons, raw-log publication, resumption without duplicate work, hard time limits, and the memory guard. One startup observation had an empty raw log; its ledger entry is retained, explicitly invalidated, and replaced by a valid rerun. It is excluded from the 707 attempts summarized here.

The [initial plan](results/full_resolution_plan.json), [atomic-logging resume plan](results/full_resolution_resume_plan.json), [adaptive candidate plan](results/full_resolution_adaptive_plan.json), [stress plan](results/full_resolution_stress_plan.json), and [corner confirmation plan](results/full_resolution_confirmation_plan.json) preserve the queue history. Queue changes occurred between workers. The only later supervisor code change allowed explicit phase ordering; its previous source is archived under `results/full_resolution_runner_sources/`. The measured growth and index implementations were unchanged.

## Reproduction and integration

Run from the repository root, serially. For an independent reproduction, use a fresh output directory under this project's `results/` and replace the deadline placeholder below with a future absolute timestamp. Keep the recorded plan and measured sources unchanged; the runner's source-hash guard will reject changed implementations. Resuming the existing directory skips all recorded completed and censored attempts; give a follow-up a distinct job ID if a censored measurement needs another attempt.

```sh
uv run python research/2026-09-06_rainbow_smoke/experiments/run_full_resolution.py \
  research/2026-09-06_rainbow_smoke/results/full_resolution_final_plan.json \
  research/2026-09-06_rainbow_smoke/results/full_resolution_4096_reproduction \
  --deadline 'YYYY-MM-DDTHH:MM:SS+00:00'
```

The [summarizer](experiments/summarize_full_resolution.py) audits the logs and regenerates the timing, robustness, and JSON reports. The [plot script](experiments/plot_full_resolution.py) reads that summary; timeout rows have no invented timing bar.

```sh
uv run python research/2026-09-06_rainbow_smoke/experiments/summarize_full_resolution.py
uv run python research/2026-09-06_rainbow_smoke/experiments/plot_full_resolution.py
```

The grids and bucket octrees remain research prototypes. A future integration should promote the selected reusable indexes into `src/vir/core/structures/nearest_neighbor/`, then select them through the per-algorithm factories in `src/vir/systems/rainbow_smoke/`. Preserve the existing algorithm meanings and the requested independent implementation histories, with `legacy_implementation=0` selecting the retained implementation for each `a`. An exact index substitution does not need a new public `a` value. The recorded equality checks support that direction; production eligibility and correctness checks still belong to that integration.

This change records research and its reproducible evidence. The hourly research follow-up is paused after finalization.
