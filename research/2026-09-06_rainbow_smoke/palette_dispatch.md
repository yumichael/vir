# Color geometry, difficult orders, and runtime dispatch

This September 10–11 study extends Rainbow Smoke research across `a=0`, `a=1`, and `a=2`, including arbitrary palettes, difficult orders, exact ties, and numerical extremes. Its serial benchmark finished September 11, 2026 at 16:21 Pacific, within the 22-hour budget ending at 16:24. Production integration is outside this experiment.

The completed full-size comparisons support selective choices: preserve grids and the RGB lattice for their ordinary allrgb wins, distinguish narrow curves from concentrated three-dimensional clouds, and handle computed-distance ties explicitly. Height balance alone does not ensure fast nearest queries. A frozen selection policy was evaluated on 36 held-out configurations and additional targeted full-size checks. Its remaining misses include worthwhile grid speedups.

Across the initial and supplemental matrices, the proposed backend has completed all 74 distinct full-resolution configurations. Its measured growths range from 11.781 to 278.980 seconds, including index construction and excluding preparation and cold compilation, as recorded in the [training fit](results/palette_dispatch_policy_training.json) and [supplemental selections](results/palette_dispatch_supplemental_selection.json). This combines training and targeted follow-up inputs; it is an observed range rather than an independent generalization result or a bound for arbitrary future parameters. The unchanged selector still incurs a 7.03× full-size penalty on a mixed palette, so improving dispatch remains worthwhile even with the current collection of structures.

## Method and evidence

Workers run serially with one numerical-library thread, a shared absolute deadline, and a 16 GiB RSS limit. The primary configuration is four neighbors, 24 distinct random starts, float64 color coordinates, and int32 color-index labels/links; growth indices and counters are int64. Algorithm 0 normally uses `fcp=inf`; separate controls use 0 or `-inf`. Algorithm 2 uses the same exact `hybrid_scan32` spatial frontier from the [spatial study](sand_circles/pixel_frontier.md) throughout. A `baseline` control keeps the original AABB-bound maintenance policy with the same int32 index storage as the other candidates.

Times separate preparation, feature extraction, factory creation, the first small growth call, and warm complete growth. Warm growth includes construction of the actual color index. The first small growth call includes compilation and small index construction, rather than isolating compiler time. Timed-out growths are censored observations. Every completed comparison checks prepared colors, starts, initial RNG, final paint, and final RNG; source hashes and snapshots preserve the measured versions.

| Batch                                          | Image size      | Completed growths |                       Growth caps | Evidence                                                                                                                                  |
| ---------------------------------------------- | --------------- | ----------------: | --------------------------------: | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Initial screen, 126 configurations             | 512×512         |               808 |                        23 at 45 s | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_screen.jsonl")          |
| Adaptive thresholds, 52 configurations         | 512×512         |               177 |                         3 at 20 s | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_adaptive.jsonl")        |
| Scaling, 126 configurations                    | 1024×2048       |               531 |                       25 at 120 s | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_scaling.jsonl")         |
| Full-size, 53 configurations                   | 4096×4096       |               208 |                       36 at 600 s | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_full.jsonl")            |
| Mechanism screen, 40 configurations            | 512×512         |               203 |              1 at 30 s; 4 at 20 s | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_mechanism.jsonl")       |
| Instrumented profiles, 3 configurations        | 1024×2048       |                13 |                                 0 | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_mechanism.jsonl")       |
| Independent validation, 36 configurations      | 1024×2048       |               190 |                        13 at 60 s | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_held_out.jsonl")        |
| Supplemental, 90 configurations                | 64×64–4096×4096 |               336 | 3 at 30 s; 4 at 180 s; 2 at 600 s | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_supplemental.jsonl")    |
| Initial correctness pilot                      | 64×64           |                48 |                                 0 | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_pilot.jsonl")           |
| New inputs and seeded trees, correctness pilot | 64×64           |               208 |                                 0 | [Ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_mechanism_pilot.jsonl") |

The initial full-size queue completed September 11 at 11:31 Pacific. All completed input/output identities and recorded sources in that batch passed the audit; peak timed-worker RSS was 4.46 GiB. Initial scaling workers peaked at 1.06 GiB and held-out workers at 1.48 GiB. The initial pilot ledger retains its invalid allrgb canvas-size setup attempt.

Source snapshots cover the [initial screen](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_screen_sources.tar.gz"), [adaptive extension](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_extended_sources.tar.gz"), [post-full drafts](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_post_full_sources.tar.gz"), [pipeline](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_pipeline_sources.tar.gz"), and [profiling adapter fix](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_profile_fix_sources.tar.gz"). The new feature functions passed unchanged-field and input-immutability checks, and the 126-case feature harvest exactly matched its original prepared inputs. The [audit](results/palette_dispatch_audit.json) finds an archived or unchanged source for every recorded hash in the formal timing batches and no cross-ledger input/output disagreement. Four early driver hashes from the initial pilot and seeded-tree verifier have no retained snapshot; those preliminary harness editions are a reproduction limitation, separately listed in the audit. The measured index sources are retained.

## Candidate changes

The incumbents are the tight dynamic AABB tree, periodically rebuilt tree, fixed palette tree, flat grids, occupancy octrees, and eligible RGB lattice. The new research candidates retain actual coordinates and exact computed-distance ties:

- **Spread-axis fixed tree:** choose the widest coordinate range for each median split, retaining the existing randomized quickselect, fixed row identities, activation/deactivation, bounds, and nearest-query rules. Construction scans coordinate ranges at each partition. Algorithms 0 and 2 can use it because indexed colors are palette rows.
- **Balanced live AABB hierarchy:** store one point per leaf and two children per internal node. Insert by bounding-box extent enlargement; rotate to keep child heights within one. Internal nodes retain live bounds and smallest labels. Deletion splices out a leaf and its parent; replacements remove and reinsert points. It supports moving algorithm-1 representatives. Overlapping boxes can still make queries expensive.
- **Adaptive octree:** keep the original bucket traversal and promote crowded buckets into separate balanced AABB trees sharing a node pool. `adaptive128_32` means 128 cells per axis and promotion above 32 points. Promotion is retained when a bucket empties. Threshold 8 improved by over 20% in only one of 52 screened configurations, so 32 is the principal candidate.
- **Seeded minimum-row fixed tree:** add the row with smallest `(label, row)` to each subtree. Use the root's minimum row as a valid initial nearest candidate, order equal-bound children by their minimum rows, and prune equal-distance subtrees that cannot improve the tie. A matching constant palette can be answered at the root. `tie_pruned` uses cycling axes; `spread_tie` uses spread axes. This adds one int32 array, or 64 MiB at full allrgb size.

[adaptive_color_indexes.py](experiments/adaptive_color_indexes.py) contains the tree variants; [adaptive_bucket_index.py](experiments/adaptive_bucket_index.py) contains bucket promotion. The [experiment guide](experiment_guide.md) explains the underlying structures and input generators.

The [hierarchy verifier](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_hierarchy_verification.jsonl") checks 24,000 brute-force queries and structural invariants across L1, L2, and Linf, including deletion, replacement, allocation growth, and reuse. The [adaptive verifier](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_adaptive_verification.jsonl") checks 16,000 queries under promotion and cross-cell updates. The [original minimum-row draft](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_tie_verification.jsonl") passed 9,000 queries; after adding root seeding and spread axes, [18,000 further queries](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_seeded_tie_verification.jsonl") checked both variants, repeated labels, and all three metrics. The 208-run small image pilot agrees across candidates, including means, maxima, shell/core palettes, antipodal orders, and exact duplicates.

## Follow-up design and scheduling

The [pipeline](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_pipeline.jsonl") completed the 30-array full-size feature harvest, checking prepared-input hashes against the completed full batch. The extended features take a median 0.264 seconds, with a 0.258–0.287 second range. It also completed three operation profiles at two million pixels and the 40-configuration mechanism screen at 512×512: 43 cases and 221 candidate attempts in the [manifest](results/palette_dispatch_mechanism_cases.json). The 36-case held-out comparison at two million pixels completed at 13:25 Pacific with 190 completed growths and 13 growth caps; every selected backend finished. The supplemental queue completed at 16:21 Pacific with 336 completed growths and nine phase caps across all 90 configurations. Every planned candidate received an outcome; no work remained unstarted.

The [supplemental manifest](results/palette_dispatch_supplemental_cases.json) has 90 cases and 345 attempts. Three full-size follow-ups check the greater-than-twofold held-out misses on a broad HSV palette, a warm color ramp, and a five-turn color ribbon. They were selected after seeing their two-million-pixel results and are reported as targeted scaling checks. Five full-size prior-tail controls compare Octree, adaptive threshold 32, and tight bounds. Eleven further full-size cases scale the shell/core and antipodal mechanisms after their small-image screen, using 180-second growth caps. Other checks cover L1/Linf, large jitter, Oklab constants, maxima, six two-million-pixel `fcp=0/-inf` controls, twelve numerical-scale probes, original-bound-policy baselines, repeated shuffled algorithm-0 comparisons, full-size shuffled maxima, and two selected backends missing from the initial full-size matrix. All 345 planned candidate attempts received outcomes. The supplemental tables retain all times and caps.

At 15:38 Pacific, after the full-size mechanisms completed, the remaining queue resumed with a [priority manifest](results/palette_dispatch_priority_cases.json). It preserves every case parameter, candidate set, repeat count, and phase cap, moving shuffled maxima and ordinary baseline/repetition controls forward within the remaining time. The original manifest and all observations are retained. The supervisor was intentionally interrupted during a small jitter control; the ledger identifies that interruption separately, and the unfinished key was subsequently retried successfully. The measured implementations and selection policy stayed unchanged.

## Preparation and cold costs

At two million pixels, the original feature pass takes a median 0.039 s, with a 0.036–0.060 s range. Median first small growth calls are 2.10 s for `balanced`, 2.62 s for `tight`, 2.70 s for `hierarchy`, and 4.91 s for `adaptive128_32`; factory creation itself has millisecond-scale medians. Choosing a backend in Python before entering the compiled growth function avoids compiling every alternative for one render.

Across the first 217 full-size preparations, the original feature pass takes a median 0.263 s, with a 0.256–0.320 s range. Algorithm-0 RGB preparation medians are 13.210 s for shuffled allrgb and 17.174 s for Oklab-hue order. Harness preparation includes generation/conversion, ordering, any first-call costs there, permutation verification, and a saved display-color copy. It is not a production end-to-end rendering measurement: growth speedups do not directly imply the same reduction in total cold render time.

## Full-resolution observations

These are single completed 4096×4096 observations from the completed full-size queue. Times include color-index construction and growth, excluding preparation, feature extraction, and cold compilation. The first table uses algorithm 0 in RGB, four neighbors, and 24 random starts. A cap records an unfinished growth phase, not a completed runtime or an extrapolation.

The [complete tables](palette_dispatch_timing_tables.md) retain every candidate, case, cap, and selected memory comparisons. The examples below explain the main reversals rather than replacing that complete record.

| Palette and order                                  | Best measured grid     | Tight tree, seconds | Fixed balanced tree, seconds | Adaptive128/32, seconds |
| -------------------------------------------------- | ---------------------- | ------------------: | ---------------------------: | ----------------------: |
| allrgb, shuffle                                    | Grid64: 15.417 s       |              35.850 |                      133.134 |                       — |
| allrgb, Oklab hue                                  | Grid128: 18.472 s      |              47.953 |                       35.405 |                       — |
| allrgb, Oklab chroma                               | Grid128: 12.612 s      |              34.764 |                       60.124 |                       — |
| allrgb, 24 interleaved hue bands                   | Grid64: 13.834 s       |              34.527 |                      105.534 |                       — |
| Thin sheet, shuffle                                | Grid128: 15.134 s      |              61.168 |                      245.723 |                  20.477 |
| Tilted sheet, shuffle                              | Grid128: 14.145 s      |              30.837 |                      112.728 |                  25.034 |
| Axis line, sorted by red                           | Grid128: 600 s cap     |             107.784 |                       32.661 |                  12.702 |
| Dense cloud with rare outliers, shuffle            | Grid64/128: 600 s caps |              34.726 |                      132.842 |                  82.782 |
| Dense cloud with very rare outliers, sorted by red | Grid128: 600 s cap     |              51.391 |                       42.671 |                 175.385 |

Palette geometry and order both matter: the shuffled sheet favors a grid, while the ordered line favors adaptive buckets. On that line, the whole live hierarchy takes 13.524 s and the spread-axis fixed tree 16.838 s. The very-rare-outlier case is a useful adverse control for the new hierarchy: it takes 434.103 s, versus 42.671 s with the fixed balanced tree. A small population of distant points stretches the grid cube, and height balance alone does not establish good query pruning. The operation profiles below distinguish some of the traversal and maintenance costs. These results extend the smaller-image evidence; the shuffled repetitions below check ordinary-case timing stability.

The `allrgb_white` cases start near white and progress outward. The previous study's slow RGB minimum case progresses toward white. Five completed priority follow-ups cover minima toward white in RGB, minima away from blue in Oklab, arithmetic means in pure Oklab-hue order in both spaces, and RGB maxima toward black. They keep this study's 24 starts and compare current candidates on identical inputs. The first four order recipes were checked directly against the earlier full-resolution manifest.

Two additional shuffled-allrgb repetitions per space compare the preexisting dynamic AABB bound policy (`baseline`), tight live bounds, and the grid. These are medians of two fresh-process warm growths, with the candidate order reversed on the second repetition and int32 index storage throughout:

| Algorithm 0 | Grid    | Grid, seconds | Existing dynamic AABB policy, seconds | Tight dynamic AABB, seconds |
| ----------- | ------- | ------------: | ------------------------------------: | --------------------------: |
| RGB         | Grid64  |        14.972 |                                33.776 |                      35.148 |
| Oklab       | Grid128 |        15.125 |                                35.164 |                      36.829 |

The grid is 2.26× faster than the existing bound policy in RGB and 2.32× in Oklab. Maintaining tight bounds costs about 4–5% on these ordinary shuffled inputs. Its extra maintenance is therefore a tradeoff, while the grid improvement remains substantial against either dynamic-tree policy. The fixed palette tree called `balanced` in the earlier tables is a separate structure from this dynamic-tree baseline.

The six additional full-size algorithm-0 baseline controls quantify the same tradeoff beyond shuffle. These are single growths with matched inputs and outputs:

| Palette and order                                  | Space | Existing dynamic AABB, seconds | Tight dynamic AABB, seconds |
| -------------------------------------------------- | ----- | -----------------------------: | --------------------------: |
| allrgb, Oklab hue                                  | RGB   |                         62.838 |                      47.953 |
| Dense cloud with rare outliers, shuffle            | RGB   |                         33.553 |                      34.726 |
| Dense cloud with very rare outliers, ascending red | RGB   |                         55.056 |                      51.391 |
| allrgb, Oklab hue                                  | Oklab |                         41.298 |                      35.222 |
| Dense cloud with rare outliers, shuffle            | Oklab |                         34.865 |                      35.282 |
| Dense cloud with very rare outliers, ascending red | Oklab |                         32.203 |                      32.931 |

Tight bounds improve hue order in both spaces; the cloud comparisons are mixed, including small slowdowns on both shuffled clouds and the ordered Oklab cloud. Their maintenance cost is justified selectively; the palette-specific grid and tree choices remain the larger opportunity.

Full-size algorithm-1 mean comparisons show a small ordinary-case cost for adaptive leaves and a substantial line-case benefit:

| RGB palette and order    | Grid64, seconds | Octree128, seconds | Adaptive128/32, seconds | Tight tree, seconds | Hierarchy, seconds |
| ------------------------ | --------------: | -----------------: | ----------------------: | ------------------: | -----------------: |
| allrgb, shuffle          |          15.130 |             35.387 |                  37.190 |              46.416 |            100.701 |
| allrgb, away from white  |               — |             28.133 |                  29.135 |              87.525 |            126.833 |
| Axis line, sorted by red |               — |          600 s cap |                  21.231 |             282.819 |             27.178 |

The observed adaptive overhead relative to Octree128 is 5.1% on shuffle and 3.6% away from white. The literal shuffle shortcut still matters: Grid64 takes less than half the adaptive time. Threshold 8 takes 29.198 s away from white, essentially the same as threshold 32 in this single observation. Full-size minima and maxima also show both ordinary-case costs and line-case benefits.

Full-size Oklab minima demonstrate a resolution-dependent reversal even on literal shuffle: Grid128 takes 118.381 s, Octree256 42.474 s, and `adaptive256_32` 44.096 s. At two million pixels, Grid128 took 2.926 s and Octree256 4.092 s. Thus the algorithm-1 shuffle shortcut must retain its distinction between Oklab means and minima, consistent with the [earlier full-size policy](full_resolution.md#recommended-full-size-dispatch). The tight tree takes 87.379 s and the whole hierarchy 448.102 s in the new full-size shuffled-minimum observation. On the Oklab axis line, the adaptive index takes 25.416 s while both the tight tree and Octree256 reach the 600-second cap. These are individual observations; neither ordinary-case wins nor exceptional rescues justify selecting one structure universally.

The added original-bound-policy controls make the algorithm-1 comparison explicit. Each row uses shuffled allrgb at full size; the baseline observations come from the supplemental queue, while the other candidates come from the initial queue with matching input/output identities. These are single growths per candidate:

| Representative | Space | Existing dynamic AABB, seconds | Tight dynamic AABB, seconds | Fastest attempted bucket choice | Bucket, seconds |
| -------------- | ----- | -----------------------------: | --------------------------: | ------------------------------- | --------------: |
| Means          | RGB   |                         43.395 |                      46.416 | Grid64                          |          15.130 |
| Means          | Oklab |                         45.070 |                      47.801 | Grid128                         |          17.315 |
| Minima         | RGB   |                         48.977 |                      50.311 | Grid64                          |          18.268 |
| Minima         | Oklab |                        143.319 |                      87.379 | Octree256                       |          42.474 |

The bucket choices are 2.60–3.37× faster than the existing dynamic tree in these four controls. Tight bounds slightly slow the first three, but improve Oklab minima by 1.64×. This is another reason to treat bound maintenance and the choice of data structure as separate decisions.

The completed prior-tail controls reinforce the octree route on ordered allrgb. These use current candidates, four neighbors, and this study's 24 starts; they are separate observations from the earlier 25-start research.

| Algorithm-1 representative and order | Space | Octree, seconds | Adaptive/32, seconds | Tight tree, seconds |
| ------------------------------------ | ----- | --------------: | -------------------: | ------------------: |
| Minima, toward white                 | RGB   |         257.812 |              264.147 |             cap 600 |
| Minima, away from blue               | Oklab |         111.339 |              114.698 |             327.891 |
| Means, Oklab hue                     | RGB   |          28.363 |               28.890 |             139.084 |
| Means, Oklab hue                     | Oklab |          24.691 |               26.619 |             156.464 |
| Maxima, toward black                 | RGB   |         277.750 |              278.980 |             cap 600 |

Both bucket variants use side 128 in RGB and 256 in Oklab. Their largest observed difference in these five controls is 7.8%, while the tight tree takes 2.9–6.3 times the octree time on the completed tree comparisons. The toward-white minimum and toward-black maximum cases remain several minutes even with buckets. The [supplemental tables](palette_dispatch_timing_tables.md#supplemental-comparisons) retain all attempts.

The shuffled-maxima controls take 19.496 seconds with Grid64 versus 39.696 with Adaptive128/32 in RGB, and 36.473 seconds with Grid128 versus 40.590 with Adaptive256/32 in Oklab. The RGB grid shortcut therefore retains a 2.04× win. In Oklab, the selected adaptive route takes 1.11× the grid time, while the shuffled-minimum result favors adaptive by 2.68×. Minima and maxima are algebraic duals when the working coordinates are also negated; holding one palette fixed does not require matching performance.

For sand circles, the RGB thin sheet ordered by red takes 179.774 s with the fixed tree's cycling axes, 22.920 s with spread-axis partitioning, 25.116 s with `adaptive128_32`, and 94.965 s with Grid256. Choosing the widest partition axis therefore gives a 7.84× observed improvement for this input. The ordered RGB line takes 31.155 s with cycling axes, 15.407 s with spread axes, and 13.130 s with adaptive buckets. Spread-axis construction scans coordinate ranges at each partition, so its benefit and construction overhead still need assessment across general palettes. Shuffled allrgb retains the lattice win: 38.449 s, versus Grid128 at 95.401 s and the fixed cycling-axis tree at 123.225 s, with the same spatial frontier used by every candidate.

The rare-outlier palette in reverse red order is a substantial adverse case for adaptive buckets in sand circles: 495.500 s versus 45.865 s for the fixed cycling-axis tree and 54.967 s for spread axes. One promoted bucket contains 16,760,623 points at completion. The adaptive index retains 3,112,477,425 bytes in its measured arrays, and peak worker RSS is 4,012,490,752 bytes. Promotion avoids a linear bucket scan, but the replacement tree can still have expensive traversal and maintenance. Its 10.8× deficit here rules out treating adaptive buckets as a universal safety improvement.

One untested refinement concerns the hierarchy's rotations. When the two grandchildren have equal heights, either rotation assignment preserves height balance, but the current implementation chooses by child position. Choosing the assignment with the smaller resulting box extent could improve spatial grouping without extra storage or a different height bound. This needs paired complete-growth and operation-count measurements; the observed results do not establish that it would rescue the difficult cloud case.

## New mechanism checks

The 40-configuration mechanism screen completed 203 growths and reached five growth caps at 512×512. The caps comprise four fixed-tree duplicate cases at 20 seconds and one live-hierarchy shell/core case at 30 seconds. Prepared colors, starting positions, final paint, and final RNG agree across all completed candidates.

Minimum-row pruning directly addresses a sand-circles failure mode. On a constant RGB palette with zero jitter, `tie_pruned` takes 0.212 seconds and the live hierarchy 0.283 seconds, while the fixed tree without minimum-row pruning reaches the 20-second cap. With eight distinct RGB colors, the corresponding times are 0.334 and 0.374 seconds, again with a 20-second fixed-tree cap. `spread_tie` takes 0.219 and 0.359 seconds respectively. The additional minimum-row array therefore offers a smaller static-tree alternative to introducing a whole live hierarchy for these ties; its full-size eight-color result is described below.

Shell/core inputs demonstrate why duplicate handling cannot determine the entire dispatch decision. For algorithm 0 with an exact core, Grid128 takes 0.168 seconds in RGB and 0.133 in Oklab, versus 0.468 and 0.483 with the selected `spread_tie` tree. The frozen selector is 2.80× and 3.62× slower here. Its duplicate threshold catches a possible pathology but discards a useful grid win on this mixed palette. With a nearly constant core, the selected tight tree also loses to Grid128, by 1.97× in RGB and 2.63× in Oklab.

The completed full-size comparisons increase the exact-core gap to 7.03× in RGB and 6.17× in Oklab. Near-core losses shrink to 1.74× and 1.64×. These are warm complete-growth seconds for algorithm 0:

| Core  | Space | Selected tree | Tree, seconds | Grid    | Grid, seconds | Adaptive/32, seconds |
| ----- | ----- | ------------- | ------------: | ------- | ------------: | -------------------: |
| Exact | RGB   | `spread_tie`  |       112.851 | Grid128 |        16.059 |               27.668 |
| Exact | Oklab | `spread_tie`  |       111.142 | Grid256 |        18.003 |               28.260 |
| Near  | RGB   | `tight`       |        32.711 | Grid128 |        18.772 |               27.705 |
| Near  | Oklab | `tight`       |        32.546 | Grid256 |        19.804 |               28.739 |

The RGB exact-core sample reports a 10.02% largest cell, 10.02% duplicate fraction, and 3,828 occupied Grid32 cells. This differs sharply from the eight-color palette's eight occupied cells and 99.95% sample duplicates, or the rare-outlier cloud's 17 occupied cells with 99.90% in one cell. Those existing features expose a possible way to distinguish a broadly distributed palette with a repeated component from a palette dominated by a few coordinates. A revised joint rule still needs independent validation; these results remain scored against the unchanged selector.

Algorithm 2 reacts differently to the exact RGB shell/core input: the fixed cycling-axis tree takes 2.296 seconds, `tie_pruned` 0.621, `spread_tie` 0.669, and Adaptive128/32 0.475. The whole live hierarchy reaches the 30-second cap. Replacing exact core duplicates with nearby distinct colors reduces the fixed-tree time to 0.566 seconds, while the whole hierarchy still takes 13.103 seconds. A synthetic geometric concern therefore needs testing through actual growth; neither shell geometry nor duplicates imply the same cost for all three algorithms.

Antipodal orders preserve allrgb but alternate RGB-complementary endpoints. At this size, algorithm-1 RGB means in pair-hue order take 1.469 seconds with Grid128, 0.364 with Octree128, and 0.380 with Adaptive128/32. In Oklab with shuffled pairs, Grid128 instead wins at 0.159 seconds versus adaptive at 0.353. Pairwise complementary inputs do not force every moving neighborhood representative to their common midpoint, because graph neighborhoods need not contain consecutive input pairs. These orders broaden the evidence for order-sensitive dispatch without parsing a general permuter specification.

At full size, RGB means in pair-hue order take 35.059 seconds with Octree128 and 35.391 seconds with Adaptive128/32, while Grid64 reaches its 180-second cap. In Oklab, Octree256 takes 31.295 seconds and Adaptive256/32 33.985 seconds, while Grid128 also reaches the 180-second cap. This supports keeping a bucket hierarchy for unrecognized algorithm-1 orders rather than generalizing the literal-shuffle grid shortcut. Sand circles with shuffled antipodal pairs retains the RGB lattice benefit: 36.240 seconds, versus 121.163 seconds for spread axes and 88.235 seconds for adaptive buckets. Algorithm 0 favors its flat grid on those shuffled pairs, at 26.547 seconds in RGB and 21.813 in Oklab, versus tight-tree times of 34.600 and 35.732 seconds. The same input-order idea therefore has different implications for the three algorithms.

For sand circles in Oklab, shuffled antipodal pairs take 84.158 seconds with Grid512, 129.366 with spread axes, and 132.991 with Adaptive128/32. On the full RGB exact shell/core palette, `spread_tie` takes 111.629 seconds and adaptive buckets 105.518 seconds, while the fixed cycling-axis tree reaches the 180-second cap. The seeded tree remains useful protection against that fixed-tree failure, but its close result against adaptive buckets does not establish a general speed advantage.

## Operation profiles

Three instrumented comparisons at 1024×2048 retain the same complete-growth and output checks. Instrumentation changes execution cost, so their times are kept separate from the main uninstrumented comparisons. The [mechanism ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_mechanism.jsonl") contains the counters and thirteen completed profile growths. An initial profiling setup error in the cached spread-tree factory adapter was corrected before its successful retry; the ledger retains that failure and the [corrected source snapshot](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_profile_fix_sources.tar.gz") records the fix.

| Input, RGB coordinates                         | Index              | Popped tree nodes or boxes per query | Point comparisons per query |
| ---------------------------------------------- | ------------------ | -----------------------------------: | --------------------------: |
| Algorithm 0, very rare outliers, ascending red | Fixed cycling axes |                                38.23 |                        3.45 |
| Same                                           | Fixed spread axes  |                                39.03 |                        3.10 |
| Same                                           | Tight dynamic tree |                                45.49 |                       21.60 |
| Same                                           | Live hierarchy     |                               112.22 |                        3.64 |
| Algorithm 2, rare outliers, descending red     | Fixed cycling axes |                                39.88 |                       16.91 |
| Same                                           | Fixed spread axes  |                                40.30 |                       16.25 |
| Same                                           | Live hierarchy     |                               249.48 |                        4.46 |
| Algorithm 1, arithmetic means, shuffled allrgb | Tight dynamic tree |                                31.14 |                       19.71 |
| Same                                           | Live hierarchy     |                               153.39 |                        6.20 |

A fixed-tree node can contain an indexed point as well as children; the live hierarchy places points only in leaves. Their visit counts therefore describe work in different layouts. Nevertheless, the hierarchy's much larger traversal counts explain why reducing point-distance evaluations is insufficient: boxes, stack work, and updates also cost time. Its rotation counts are 0.845 per query for the ordered algorithm-0 cloud, 0.635 for the algorithm-2 cloud, and 1.734 for shuffled algorithm-1 means. This evidence identifies costly traversal and maintenance together; it does not assign a precise fraction of time to each.

On shuffled algorithm-1 means, Octree128 and Adaptive128/32 have identical search counts: 22.07 visited octree nodes, 2.49 leaf buckets, and 2.86 point comparisons per query. Their instrumented growths take 3.704 and 4.049 seconds. Promotion provides no search benefit on this ordinary input. In the ordered algorithm-2 cloud, adaptive traversal visits about eight outer octree nodes and one bucket per query, but its promoted-tree box visits are not exposed by these counters; the low outer count must not be mistaken for a cheap complete query.

The tight dynamic tree performs 136 rebuilds over approximately 2.04 million rebuilt points in the algorithm-0 profile, and 578 rebuilds over approximately 4.19 million points in the algorithm-1 profile. Rebuild cost belongs in the complete-growth measurements alongside search and updates.

## Evaluated selection proposal

The [selection function](experiments/palette_dispatch_policy.py) was frozen before the held-out timing batch; the [pipeline ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_pipeline.jsonl") records its hash and start time. It uses public parameters and prepared-coordinate features, recognizing only literal `~` in the order specification. Its thresholds are cost predictors. They do not prove a runtime bound.

This experimental proposal covers three-dimensional float64 RGB/Oklab coordinates and the measured metrics L1, L2, and Linf. The public API also permits other Lp exponents; those require the existing general tree path unless a replacement is separately verified. Algorithm-1 timings cover arithmetic means, minima, and maxima, rather than every representative method exposed by the API.

The proposal preserves the earlier allrgb grid/lattice choices and the algorithm-1 shuffle exceptions. For arbitrary palettes, algorithm 2 uses spread-axis partitioning, adding minimum-row bookkeeping for sampled duplicates or extreme coordinate ranges. Algorithm 1 generally uses adaptive buckets, choosing the tight tree for a concentrated, locally three-dimensional cloud. Algorithm 0 keeps grids for dispersed palettes and shuffled sheets, adaptive buckets for thin coherent geometry, and trees for concentrated clouds; strong coordinate order or alternating colors selects a fixed spread-axis tree. The code records the selected backend and rule before each measured growth.

Concentration means that one sampled Grid32 cell contains over 5% of the sample. Local dimensionality uses the smallest-to-largest covariance eigenvalue ratio within that cell, after rescaling it locally; a ratio above 0.01 is treated as three-dimensional. Strong coordinate order uses an absolute rank correlation of at least 0.9. Additional rules use global covariance and the variance of adjacent-color midpoints relative to palette variance. Full-color-coordinate ranges below `1e-12` or above `1e150` avoid the ordinary bucket paths. All thresholds and resolution choices are explicit in the function.

Validation uses nine prepared palette/order/colorspace combinations at 1024×2048, each evaluated with algorithm 0, algorithm-1 means, algorithm-1 maxima, and algorithm 2: 36 configurations in total. They use seed 7 and different palette widths, mixture weights, and ordering combinations. These timing results have not been used to choose the rules. The separate full-size input harvest recomputes features on the actual full arrays, avoiding an assumption that descriptors measured at 512×512 stay unchanged at 4096×4096. The [training fit](results/palette_dispatch_policy_training.json) now has a measured selected backend for all 53 full-size cases, after two supplemental measurements filled the original gaps. Their prepared-input and output hashes agree with the initial full-size cohort. The median ratio to the fastest completed candidate is 1.00 and maximum 1.30. These are the inputs used to develop the rules, so this fit is separate from independent validation; the new mechanism checks already show larger selection mistakes.

The completed [held-out ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_held_out.jsonl") also exposes an ordinary-case miss. For algorithm-1 means with a shuffled broad HSV palette in Oklab, Grid128 takes 1.390 seconds and the selected adaptive tree takes 3.404 seconds, a 2.45× difference. On the unequal-mixture palette in interleaved bands, the selected tight tree takes 4.973 seconds versus Octree128 at 2.906 seconds. Thus the generic algorithm-1 rules currently sacrifice some worthwhile grid or plain-octree wins. These outcomes remain recorded against the unchanged proposal.

## Independent validation and targeted scaling

All 36 held-out configurations have a completed selected backend. Across the independent matrix, the selected-to-fastest-completed ratio has a median of 1.048 and a maximum of 2.526. Five selections lose by more than 2×: one algorithm-1 mean case and four algorithm-2 cases. None of the selected backends reaches a growth cap, while thirteen other candidate attempts do. These results validate useful discrimination among the tested difficult geometries, while also showing that the proposal loses ordinary-case speedups worth preserving.

| Algorithm            | Cases | Median selected / fastest | Maximum selected / fastest |
| -------------------- | ----: | ------------------------: | -------------------------: |
| 0                    |     9 |                     1.000 |                      1.659 |
| 1, arithmetic means  |     9 |                     1.060 |                      2.450 |
| 1, coordinate maxima |     9 |                     1.046 |                      1.793 |
| 2                    |     9 |                     1.075 |                      2.526 |

The [complete validation tables](palette_dispatch_timing_tables.md#held-out-comparisons-at-10242048) show every candidate and cap. The statistic compares only the candidates actually attempted; it does not establish a global optimum or a bound for arbitrary future palettes. This matrix uses different palette parameters and ordering combinations, with one seed and one warm growth per candidate.

The first targeted 4096×4096 checks confirm that some grid opportunities persist. For algorithm 2 on the warm RGB ramp in hue order, Grid512 takes 19.719 seconds, the selected spread-axis tree 52.989 seconds, and Grid256 60.538 seconds. The fine grid is 2.69× faster than the proposed tree; the coarser grid is slower than the tree. Thus a rule that merely chooses a grid still needs the right resolution. For algorithm-1 Oklab means on the shuffled broad HSV palette, Grid128 takes 18.768 seconds, Adaptive256/32 36.283 seconds, and Octree256 35.911 seconds. Its small-image 2.45× gap becomes 1.93× at full size, remaining a useful improvement. The Oklab ribbon changes more strongly: Grid512 takes 43.178 seconds, the spread-axis tree 49.984 seconds, and Grid256 157.223 seconds. The finer grid still wins, but its 2.18× small-image advantage over the tree shrinks to 1.16× at full size.

The seeded spread-axis tree completes the full eight-color, zero-jitter algorithm-2 case in 110.609 seconds, compared with 119.035 for adaptive buckets and 119.615 for the live hierarchy in the initial full-size cohort. The ordinary fixed trees did not complete within 600 seconds. Its retained index arrays occupy 1,488 MiB, versus 2,968 MiB for adaptive buckets and 2,752 MiB for the hierarchy. This is a major rescue relative to the fixed trees and a storage improvement over the new live alternatives; the additional full-growth speed gain over those alternatives is modest. These complete-growth times include the common spatial work, so they do not isolate color-query time.

## Other metrics, jitter, and frontier choices

The metric and jitter controls use 512×512 images, seed 7, four neighbors, and 24 random starts. In the metric controls, RGB uses Oklab hue order (`ok_h~`), while Oklab uses literal shuffle (`~`); these are different orders, not a controlled RGB-versus-Oklab comparison. The jitter controls use literal shuffle in both spaces. They check exact completed outputs but do not establish full-resolution dispatch choices.

For algorithm 0 in shuffled Oklab, Grid128 takes 0.152 seconds under L1 and 0.127 under Linf, versus 0.529 and 0.484 for the policy's spread-axis tree. These 3.47× and 3.80× gaps identify worthwhile grid opportunities outside Euclidean distance. RGB hue order gives a more mixed result: Grid128 takes 0.176 seconds under L1 versus 0.294 for spread axes, but 0.389 under Linf versus 0.288 for spread axes. For algorithm-1 RGB means in hue order, the tight tree takes 0.880 seconds under L1 versus Grid64 at 1.971; the live hierarchy takes 0.614 under Linf versus Grid64 at 2.135. General-metric support alone therefore does not determine the fastest structure.

Larger jitter also leaves some grid wins intact. For algorithm 0 in shuffled RGB, `cj=0.01` takes 0.184 seconds with Grid64, 0.340 with Octree128, and 0.506 with spread axes. Grid128 instead takes 0.792 seconds: grid resolution still matters. At `cj=1`, Grid64 takes 0.162 seconds versus spread axes at 0.521. In shuffled Oklab, Grid128 takes 0.142 seconds at `cj=0.01` versus spread axes at 0.496, but their difference shrinks to 0.355 versus 0.534 at `cj=1`. These controls use actual jittered coordinates in a palette-fitted grid; they do not rely on RGB-lattice eligibility.

The later controls expose similar opportunities for algorithms 1 and 2. Shuffled Oklab means take 0.149 seconds with Grid64 under L1 and 0.107 under Linf, versus 0.530 and 0.520 for the selected tight tree. Shuffled Oklab maxima also favor Grid64, at 0.217 and 0.206 seconds versus 0.586 and 0.537 for the tight tree. Sand circles with RGB hue order takes 0.056 seconds with the RGB lattice under L1 and 0.073 under Linf, versus spread-axis times of 0.286 and 0.284. Thus the proposal's conservative non-Euclidean tree route leaves additional gains to investigate at full size.

Across all eight larger-jitter algorithm-1 controls, Grid64 is the fastest attempted candidate for means and maxima in both spaces. For Oklab means, it takes 0.122 seconds at `cj=0.01` and 0.148 at `cj=1`, versus adaptive buckets at 0.364 and 0.418. For Oklab maxima, it takes 0.211 and 0.178 seconds versus adaptive buckets at 0.378 and 0.431. The full-size Oklab minimum reversal remains a reason to verify resolution and representative method together before adopting a blanket jitter rule.

Sand circles also retains continuous-grid opportunities with larger jitter. In RGB, Grid128 takes 0.390 seconds at `cj=0.01` and 0.411 at `cj=1`, versus spread axes at 0.794 and 0.736. In Oklab at `cj=0.01`, Grid128 takes 0.336 seconds versus spread axes at 0.713. These small-image observations further limit a blanket tree fallback for arbitrary jitter.

Six algorithm-0 controls at 1024×2048 vary `fcp`, the power used to weight eligible frontier choices by their painted-neighbor counts. Negative infinity chooses among the lowest counts; zero gives equal weights. All six use seed 7. The earlier positive-infinity cohort uses seed 0, so these comparisons assess candidate selection within each new workload.

| Palette and order                       | Space | `fcp`  |    Grid, seconds | Tight tree, seconds | Adaptive128/32, seconds |
| --------------------------------------- | ----- | ------ | ---------------: | ------------------: | ----------------------: |
| allrgb, shuffle                         | RGB   | `-inf` |    Grid64: 1.427 |               3.478 |                   3.781 |
| allrgb, shuffle                         | Oklab | `-inf` |   Grid128: 1.258 |               3.667 |                   3.378 |
| allrgb, 24 interleaved hue bands        | RGB   | `-inf` |    Grid64: 1.235 |               3.915 |                   3.333 |
| Dense cloud with rare outliers, shuffle | Oklab | `-inf` | Grid128: cap 180 |               3.672 |                   8.177 |
| Thin sheet, ascending red               | RGB   | `-inf` |  Grid64: 137.520 |              36.660 |                   1.842 |
| allrgb, shuffle                         | RGB   | `0`    |    Grid64: 1.444 |               3.468 |                   3.804 |

The frozen policy selects the fastest attempted backend in all six. In particular, its geometry checks preserve the ordinary grid wins while avoiding a 74.7× grid penalty on the ordered sheet and the grid cap on the outlier cloud. The live hierarchy takes 3.744 seconds on that sheet, versus 7.007 for the fixed cycling-axis tree. This extends the evidence beyond the usual frontier weighting without proving that the policy covers every future frontier configuration.

## Numerical-scale checks

The twelve scale probes use 256×256 images and preserve the original float64 distance calculations. A tiny coordinate range interacts with the bucket implementations' absolute `1e-12` coordinate guard and minimum cube extent. Much smaller and much larger coordinates instead make squared Euclidean distances underflow to zero or overflow to infinity. Distinct coordinates can therefore produce computed-distance ties, even when a sample finds no duplicate points.

| Algorithm 2, Oklab; jitter scale | Fixed tree | Seeded spread tree | Adaptive128/32 | Grid128 |
| -------------------------------- | ---------: | -----------------: | -------------: | ------: |
| `1e-14`, tiny range              |      0.099 |              0.111 |          0.511 |  10.290 |
| `1e-200`, squared underflow      |     cap 30 |              0.052 |          0.081 |   9.682 |
| `1e160`, squared overflow        |     cap 30 |              0.069 |         cap 30 |   4.643 |

These are warm complete-growth seconds. The selected seeded tree completes all three, preserving the same paint and RNG as every other completed candidate. Algorithm-1 Oklab means show the same value of explicit tie pruning in the overflow probe: the live hierarchy takes 0.072 seconds, the tight tree 0.412, adaptive buckets 0.942, and Grid128 1.913. These large ratios arise on numerical stress inputs, not on ordinary color ranges.

The range check is inexpensive and catches a failure mechanism that duplicate counting alone misses. It chooses an implementation that handles the computed ties efficiently; it does not recover real-number distance information lost to floating-point underflow or overflow. The `1e-12` guard is applied to coordinate gaps before squaring, so it should not be interpreted as a tolerance in squared-distance units.

## Input families

The [screen manifest](results/palette_dispatch_screen_cases.json) records every generator and order parameter. It contains 126 configurations and 831 candidate attempts at 512×512, with more coverage for algorithm 0. RGB and Oklab are both represented; allrgb controls include shuffle, Oklab hue/chroma, interleaved hue bands with and without shuffling, white-corner distance, and alternating red-coordinate extremes.

The additional [palette and order code](experiments/palette_dispatch.py) generates uniform volumes, axis-aligned and tilted sheets, axis-aligned and diagonal lines, helices, spherical shells, tiny equal or unequal clusters, dense clouds with rare distant outliers, and quantized repeated palettes. Sheet/line thickness, cluster width and population skew, outlier fraction, and distinct quantized color count are explicit parameters. Exact duplicates with zero jitter are tested separately from nearly coincident values. All coordinates used by an index retain the requested colorspace conversion and jitter.

The numerical-scale probes jitter a black constant ramp by `1e-14`, `1e-200`, or `1e160` at 256×256. They test algorithm 0, algorithm-1 means and maxima, and algorithm 2. The first probes the grid prototypes' absolute `1e-12` width floor and distance guards; the others probe squared-distance underflow/overflow even when coordinates remain finite. They are deliberately extreme controls. Shape-normalized sample statistics alone cannot capture these numerical regimes, so the measured coordinate range must also be considered. Their completed results are reported above.

Custom schedules sort by an axis or reference-point distance, alternate opposite ends of that ranking, interleave equal-population rank bands, or visit opposite RGB octants in blocks. These complement the earlier hue-band orders. The proposed selector reads these results through measurements of the prepared color array. It recognizes only literal shuffle in the order specification and never examines the synthetic family's name.

Feature extraction scans full-array extrema, then samples one seeded random row from each of at most 16,384 equal-width sequence strata, together with each sampled row's immediate successor. It records coordinate extent ratios, covariance eigenvalues, occupied Grid32 buckets and their population concentration, exact sample duplicate fraction, radial quantiles, consecutive-color distance quantiles, and eight phase-specific median jumps. Stratification spreads the sample across the order while random offsets reduce alignment with periodic schedules. The full extrema scan catches a distant outlier even when the sample misses it. Sample population estimates can miss sufficiently rare subgroups and will be treated as predictors rather than eligibility proofs.

## Implications for integration

The useful outcome is a small portfolio of exact indexes, with a cheap choice before compilation. Retain the established allrgb grid/lattice routes: several full-size ordinary cases finish in 12–20 seconds, and replacing their grids with a general tree can more than double growth time. The new live hierarchy is valuable inside selected difficult buckets and for computed ties, but its 434-second ordered-cloud result and the adaptive index's 495-second sand-circles result rule out using height balance as a universal performance safeguard.

For arbitrary palettes, the most promising new discrimination is between a thin coherent set and a concentrated three-dimensional cloud. Global covariance alone merges these cases. Locally rescaling the most populated sampled cell before measuring its covariance distinguishes them, while coordinate/order correlation separates some shuffled and monotone cloud cases. Algorithm 0 benefits most clearly: the unchanged selection proposal stays within 1.66× of the fastest attempted backend on its nine held-out combinations. Algorithm 1 also needs its representative method in the decision, and algorithm 2 retains worthwhile fine-grid wins on arbitrary palettes that a blanket spread-tree fallback misses.

Duplicate fraction and coordinate range should be separate signals. Minimum-row pruning fixes huge equal-distance traversals with only one additional int32 array in the fixed tree. However, a duplicate-containing palette can still favor a grid: the full-size RGB shell/core case gives a 7.03× grid win over the selected seeded tree. A duplicate detector should identify a risk to the ordinary tree, rather than automatically exclude every grid. Likewise, low dimensionality alone should not exclude a fine grid: the full warm-ramp sand-circles result is a 2.69× counterexample to the frozen tree choice.

The frozen selector is an evaluated research proposal, not the final production dispatch table. Its failures remain useful evidence for the next revision. A production change should preserve the high-confidence public-parameter shortcuts, add computed-tie handling and the measured geometry checks, and separately validate changes aimed at the remaining grid misses. A short prefix rendered at lower resolution is insufficient for that validation: the full-size shuffled Oklab minimum case reverses the two-million-pixel grid/octree ranking.

Algorithm 2 offers a further inexpensive predictor to investigate: before querying color row i, its indexed color coordinates are exactly the preceding rows `colors[:i]`, as the [growth loop](../../src/vir/systems/rainbow_smoke/closest_pixel_to_best.py) shows. Sampled occupancy or proximity to earlier colors at several sequence positions could therefore describe its evolving color set without decoding the order DSL. Actual canvas labels still matter for exact ties. Such prefix features have not been measured here; they are a focused next test for the remaining arbitrary-palette grid misses. Algorithms 0 and 1 also depend on the evolving canvas boundary, so the same prefix argument does not determine their indexed sets.

Compute features and select the backend in Python before calling a compiled growth factory. The extended full-array extrema pass and bounded sample cost about 0.264 seconds at full resolution; it is inexpensive relative to the observed differences. Instantiate only the selected implementation so an ordinary render pays one compilation path. Cold costs still belong in the decision for short renders: a roughly five-second adaptive first call is material beside a fifteen-second growth, even though it is small beside a multi-minute adverse case.

The tested choices do not establish a useful fixed runtime bound for arbitrary future arrays. Features are sampled predictors, live representatives evolve, and exact trees can traverse many overlapping bounds. A further safeguard could count work during queries and switch from an expensive bucket traversal to an exact tree built over the current active state, without changing labels or consuming the growth RNG. That would bound wasted work in the first representation, while the fallback would retain its own worst cases and construction/storage cost, plus its first compilation if needed. It requires direct implementation and complete-growth measurements before making a bounded-runtime claim; it is not implemented by this study.

## Reproduction and evidence

The driver enforces one worker at a time, a 16 GiB RSS limit, setup/growth phase deadlines, source hashes, and cross-worker equality of prepared colors, starts, initial RNG state, final paint, and final RNG state. Each queue uses one JSONL ledger; transient stderr is retained inside an attempt record only when nonempty. A timed-out backend does not prevent another candidate from trying the same case.

```sh
UV_NO_CACHE=1 UV_NO_SYNC=1 uv run python research/2026-09-06_rainbow_smoke/experiments/adaptive_color_indexes.py
UV_NO_CACHE=1 UV_NO_SYNC=1 uv run python research/2026-09-06_rainbow_smoke/experiments/palette_dispatch.py \
  research/2026-09-06_rainbow_smoke/results/palette_dispatch_screen_cases.json \
  --output /tmp/palette_dispatch_screen.jsonl --cap 45 --deadline 1789169092
```

The [analysis source archive](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/palette_dispatch_analysis_sources.tar.gz") retains the selection evaluator, supplemental-table generator, source/identity auditor, and both historical queue controllers. Its README explains their inputs and outputs.

The deadline above is the original study cutoff; replace it with a future Unix timestamp for a reproduction. Set numerical-library thread counts to one in the launching environment as well as in workers when reproducing timings. Use the matching source snapshot for a historical batch; the current driver includes later input, feature, and tie-handling additions. The screen, scaling, full-size, and independent results are distinct evidence sets.
