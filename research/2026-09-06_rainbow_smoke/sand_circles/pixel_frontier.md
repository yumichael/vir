# Algorithm 2 spatial frontier indexes

Completed: 2026-09-10. This study compares the index over two-dimensional pixel locations in sand circles (`a=2`). The earlier color-index studies held this index fixed. Serial experiments ran from September 9 into September 10 and finished at 11:37 PDT, within the 22-hour budget.

## Recommendation

Replacing the spatial index is worthwhile after color lookup is accelerated. For square pixels, use the implicit 8×8-tile occupancy quadtree with bounded local probing and a packed-scan fallback (`hybrid_scan32`) as the general candidate for integration. It preserves exact distances and smallest-label ties without inspecting the color-order DSL. Keep explicit frontier membership and replace the pixel index in [`closest_pixel_to_best.make_grow`](../../../src/vir/systems/rainbow_smoke/closest_pixel_to_best.py), retaining the existing `a=2` behavior and implementation-version mechanism.

The main 4096×4096 cohort's full-growth medians illustrate the tradeoff:

| Case                               | Tight AABB, float64 coordinates | Tight AABB, int32 coordinates | Recommended fallback |
| ---------------------------------- | ------------------------------: | ----------------------------: | -------------------: |
| Shuffled RGB                       |                        49.245 s |                      45.658 s |             39.137 s |
| HSV hue                            |                        50.440 s |                      42.887 s |              6.753 s |
| Shuffled RGB, pd=1                 |                       100.415 s |                      91.256 s |             56.547 s |
| Constant color, exact color oracle |                       286.688 s |                     276.879 s |             57.165 s |

The fallback beat integer AABB in every completed main-case median. Relative to the same hierarchy without the scan fallback, its ordinary-case overhead reached about 10%, while the constant-color control became more than seven times faster. This makes it the better general compromise when worst cases matter. Its reserved pixel-index arrays occupy about 258 MiB at full resolution, versus 1 GiB for integer AABB. These figures describe the tested implementations and workloads, not a guarantee for arbitrary future orders.

When minimizing memory, `hybrid8` uses only about 2.09 MiB and often runs slightly faster on ordinary cases, but its constant-color growth took 420 seconds. The unpainted specialization can be fastest on hue, yet took 669 seconds on the same stress case and has geometric eligibility restrictions. Neither is a good unconditional default. Raw scanning has the opposite extremes: 17 seconds on constant color and 302 seconds on HSV hue. The current fallback still spends avoidable time traversing regions before scanning in the constant case; improving its switching policy is a possible later refinement.

For future arbitrary point layouts, start with the tight AABB spatial tree as the portable baseline. A balanced fixed-point tree remains a feasible candidate when locations are known in advance, but this square-grid study gives no basis for automatically preferring it. Local graph edges keep update counts small; they do not guarantee nearby spatial queries or transfer the exact performance ranking. The [non-square assessment](#future-non-square-canvases) gives the geometric conditions in more detail. Production code is unchanged by this study.

## Scope and method

The primary workload uses square pixels, 24 distinct random starting locations, `cd=2`, `pd=2`, `g='f'`, and float64 colors. Cases reuse the project's shuffled, hue-band, hue-stride, chroma, corner, and custom-palette generators. A smaller set of configurations also covers `pd=1`, `pd=inf`, and `g='e'` at full resolution. Non-square lattices and irregular point sets are assessed conceptually below and are not benchmarked.

Color lookup is held fixed within each case: full `allrgb` uses the exact RGB lattice for `q=0` and Grid512 for Oklab distance (`q=1`); custom palettes use the balanced color tree. `cd=2` applies in that selected color space. The constant-color stress control uses the exact color oracle described below. Thus the complete-growth timings include the same accelerated color work for every spatial candidate in a case; they are not timings of the legacy production combination.

The reference growth implementation records the painted pixel selected by each nearest-color query. Replays consume that identical query sequence and reproduce the reference frontier updates. Every returned nearest pixel is compared with the reference, including ties. Replays with queries disabled retain the same allocations, graph traversal, insertions, and removals. Their difference from complete replays estimates the incremental query cost; it is not an independently timed sum of individual query calls. Sixteen equal growth intervals expose changes as the frontier evolves. Complete growth comparisons then validate both performance and the entire paint permutation for selected candidates.

Timing workers run serially on an Apple M5 Pro with 48 GiB of RAM, with numerical-library thread counts fixed at one. The environment is Python 3.12, Numba 0.61.2, and NumPy 2.2.6. Compilation and common color preparation are excluded from growth timings. Pixel-index construction is included in replay timings; shared replay buffers are allocated outside those timings. Instrumented operation counts are collected separately. Each worker has a hard phase timeout, and records its inputs, implementation hashes, output hashes, memory allocation, and peak process RSS. Repetitions alternate candidate and query/update-only ordering.

## Candidates

| Candidate    | Stored state and updates                                                                                                                                                            | Exact query                                                                                                                                          |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| `aabb_tight` | The existing dynamic tree, with int32 references/labels, float64 coordinates, and live subtree bounds.                                                                              | Existing AABB pruning. This is the previous full-size study's common spatial index.                                                                  |
| `aabb_loose` | The existing tree with its default cheaper bounds-update policy.                                                                                                                    | Existing AABB pruning with boxes that can retain deleted extent.                                                                                     |
| `aabb_int`   | The tight AABB tree using int32 pixel coordinates as well as int32 references/labels.                                                                                               | The same Euclidean/L1/Linf comparisons. Pixel squared distances at 4096×4096 fit in signed int32.                                                    |
| `hyperplane` | The existing hyperplane tree with compact live-subtree tracking.                                                                                                                    | Split-plane pruning with empty-subtree skipping.                                                                                                     |
| `flat8`      | One uint64 occupancy mask per 8×8 tile; pixel labels and coordinates are implicit.                                                                                                  | Expand rings of tiles, skip empty tiles, and compare actual occupied pixels. Stop only when every unvisited tile is farther than the best candidate. |
| `quad8`      | The same tile masks and one byte per internal quadtree node, indicating its nonempty children. Propagate membership changes only when a subtree changes between empty and nonempty. | Visit fixed square regions by their exact distance lower bounds, then inspect occupied pixels in surviving tiles.                                    |
| `unpainted8` | The same quadtree initialized with every pixel available. Delete each pixel when painted.                                                                                           | Search all unpainted pixels, using the equivalence proved below. Frontier insertions and graph-neighbor bookkeeping disappear.                       |

The quadtree is implicit: complete four-way subdivisions determine node addresses and bounds. It does not allocate individual nodes or rebuild its topology. A 4096×4096 occupancy map uses 2 MiB of tile bits plus approximately 85 KiB of internal masks and small query buffers. Full tiles answer by clamping to their rectangle; partial tiles enumerate set bits. Equal-distance regions remain eligible unless their smallest possible pixel label cannot beat the incumbent.

`balanced` adapts the existing fixed-point tree to the complete array of pixel coordinates, activating and deactivating rows by pixel label. `hybrid8` uses the frontier quadtree, first checking the query's tile and at most its eight neighboring tiles. It returns immediately only when the distance bound proves the local answer globally nearest; otherwise the quadtree continues with the local candidate as its incumbent. The local search has a fixed work limit and needs no knowledge of the color-order expression. `unpainted_hybrid8` applies the same query shortcut to unpainted membership.

Suffixes `4` and `1` select 4×4 and 1×1 leaves for the refinement controls. These prototypes retain uint64 storage per leaf, so their memory use rises as leaves shrink. The experimental comparison concerns the implemented layouts, including that cost.

`scan` keeps frontier coordinates and labels in contiguous int32 arrays, with a label-to-position map for constant-time append and swap removal. A query scans the live prefix. It encodes the exact pair `(distance, pixel label)` in an int64 key and reduces the minimum, preserving ties. The integer encoding is valid for the tested canvas dimensions through 4096×4096 and all three spatial metrics. Its arrays reserve 16 bytes per canvas pixel; only the live prefix of the coordinate and label arrays participates in a query.

Inspection of the compiled Euclidean scan found ARM vector loads, four-lane integer multiply/add instructions, and two-lane minimum comparisons. The [verification record](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_scan_verification.jsonl") includes an assembly digest and instruction samples. Contiguous storage and this vectorized reduction help explain the scan's low per-candidate cost; its total cost still grows with frontier size.

`hybrid_scan16` and `hybrid_scan32` combine that packed set with `hybrid8`. After the bounded local search, the quadtree may visit at most approximately `frontier size / 16` or `/ 32` regions before falling back to a complete packed scan, with a minimum budget of four regions. This caps expensive branch traversal while retaining exact results. Both memberships are maintained, so the fallback has an update and memory cost even when it is unused.

## Screening results

The [initial 512×512 sweep](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_screen_512.jsonl") completed 26 configurations, 540 complete growth runs, and 540 query replays, with exact reference agreement throughout. Another 540 replays omitted queries to measure update work. Separate [refinement](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_refinement_512.jsonl") and [local-search comparisons](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_local_512.jsonl") add 132 matching growth runs and 132 matching query replays.

The refinement's median complete growth times, in seconds, use the same inputs and alternating candidate order:

| Case                               | Tight AABB | Balanced fixed tree | Frontier quadtree | Bounded local search + quadtree |
| ---------------------------------- | ---------: | ------------------: | ----------------: | ------------------------------: |
| Shuffled RGB                       |      0.400 |               0.350 |             0.245 |                           0.234 |
| HSV hue                            |      0.340 |               0.218 |             0.142 |                           0.060 |
| Shuffled Oklab                     |      1.026 |               0.991 |             0.833 |                           0.829 |
| Constant color, exact color oracle |      0.678 |               0.926 |             0.764 |                           0.802 |

The constant-color case prevents a universal claim for the quadtree. It maintains a long-distance search across a growing solid painted region. Smaller leaves increased traversal enough to make this case worse: `quad4` took 1.291 seconds and `quad1` took 2.132 seconds. Removing frontier insertions was insufficient to compensate for the additional unpainted candidates inside partial tiles.

The initial shuffled run had a median spatial distance of 35.4 pixels, a 99th percentile of 454.0 pixels, and a maximum of 709.9 pixels. The flat grid visited approximately 639 tiles per query on average, including 563 empty tiles. The frontier quadtree visited approximately 29 regions and compared 41 actual pixels. The unpainted quadtree compared 160 pixels per query, despite visiting the same number of leaf tiles. These are operation counts from separately instrumented replays, not hardware instruction counts.

The same screen's tight-AABB shuffled replay took 0.318 seconds, versus 0.103 with queries omitted; complete growth took 0.370 seconds. HSV hue took 0.302 seconds for the spatial replay and 0.124 for updates alone, versus 0.323 for complete growth. Thus spatial work is substantial after RGB color lookup has been accelerated. Oklab and custom-palette growth can spend much more time in the color index, reducing the effect on total runtime.

### 1024×2048 comparisons

The [larger initial sweep](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_screen_2m.jsonl") completed 14 configurations with 166 exact growth comparisons. A separate [scan and fallback comparison](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_scan_2m.jsonl") added 60 exact growth comparisons across six configurations. The following medians are from that latter cohort alone, with two repetitions per candidate, in seconds.

| Case                               | Tight AABB | Local search + quadtree | Packed scan | Local search + quadtree + scan fallback |
| ---------------------------------- | ---------: | ----------------------: | ----------: | --------------------------------------: |
| Shuffled RGB                       |      4.357 |                   3.120 |       3.695 |                                   3.185 |
| HSV hue                            |      3.804 |                   0.645 |       8.693 |                                   0.742 |
| Shuffled/interleaved HSV bands     |      4.671 |                   3.245 |       3.871 |                                   3.299 |
| Shuffled RGB, pd=1                 |      6.021 |                   3.838 |       3.968 |                                   3.756 |
| Shuffled RGB, pd=inf               |      9.129 |                   4.090 |       4.399 |                                   3.885 |
| Constant color, exact color oracle |      9.893 |                  14.313 |       0.702 |                                   2.285 |

The plain scan overtakes the existing tree on the constant-color stress control, but falls behind the hierarchy on ordinary larger frontiers. The fallback trades some ordinary-case speed and additional storage for substantially better behavior on that control. The two tested fallback budgets retain the same exact query semantics.

The [exhaustive query checks](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_verification.jsonl") cover arbitrary occupied subsets, updates, ties, full tiles, and partial edge tiles. The [bounds-checking pass](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_bounds_verification.jsonl") additionally enables Numba array bounds checks and includes the unpainted local-search variant. It completed 43,200 query comparisons. The [expanded bounds-checking pass](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_scan_verification.jsonl") includes the packed scan, both fallback budgets, and a larger partial-tile canvas, completing another 80,996 comparisons.

## Full-resolution results

The [4096×4096 campaign](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_full_4096.jsonl") completed all planned comparisons for 25 configurations, with 246 exact complete-growth comparisons in those finished cases. A twenty-sixth case, thin sheet, preserved one exact baseline before its remaining measurements were moved into the targeted follow-up below. Each uses 24 random starts. The table reports median growth times in seconds from two repetitions. The subsequent controls below add alternative indexes, another random seed, repeatability checks, and deliberately difficult cases.

| Case                                        | Tight AABB | Integer AABB | Local search + quadtree | With scan fallback | Unpainted local search + quadtree |
| ------------------------------------------- | ---------: | -----------: | ----------------------: | -----------------: | --------------------------------: |
| Shuffled RGB                                |     49.245 |       45.658 |                  40.382 |             39.137 |                            43.080 |
| HSV hue                                     |     50.440 |       42.887 |                   6.291 |              6.753 |                             5.278 |
| Oklab hue                                   |     41.116 |       37.453 |                   6.491 |              7.064 |                             5.699 |
| Descending RGB chroma                       |     38.914 |       35.012 |                   9.234 |              9.742 |                             8.371 |
| Descending Oklab chroma                     |     27.044 |       25.072 |                  10.396 |             11.048 |                            10.428 |
| Interleaved HSV bands                       |     35.740 |       32.690 |                  15.907 |             17.077 |                            16.715 |
| Shuffled/interleaved HSV bands              |     44.472 |       44.094 |                  36.850 |             37.924 |                            40.350 |
| Shuffled Oklab hue bands                    |     49.739 |       46.208 |                  30.294 |             31.182 |                            33.570 |
| Oklab hue stride 32                         |     46.347 |       42.400 |                  35.302 |             36.504 |                            40.137 |
| Interleaved corner rankings, toward         |     35.153 |       31.537 |                   9.414 |             10.022 |                             8.967 |
| Nearest-corner groups, away                 |     37.957 |       34.259 |                   9.806 |             10.547 |                             9.128 |
| Toward the white corner                     |     29.570 |       27.707 |                   7.081 |              7.767 |                             6.564 |
| Away from the RGB center                    |     37.904 |       34.011 |                  12.568 |             13.035 |                            12.753 |
| Shuffled colors, Oklab distance             |     93.683 |       89.503 |                  80.749 |             84.454 |                            86.483 |
| Oklab hue, Oklab distance                   |     77.741 |       69.982 |                  15.808 |             17.069 |                            15.341 |
| Interleaved corner rankings, Oklab distance |     69.469 |       67.891 |                  36.040 |             36.170 |                            33.177 |
| Gray ramp, shuffled                         |     95.826 |       91.000 |                  83.184 |             85.029 |                            87.186 |
| Eight narrow color clouds, shuffled         |    140.373 |      136.655 |                 127.731 |            131.107 |                           131.414 |
| Constant color, exact color oracle          |    286.688 |      276.879 |                 420.121 |             57.165 |                           669.347 |
| Shuffled RGB, pd=1                          |    100.415 |       91.256 |                  65.563 |             56.547 |                            91.798 |
| Interleaved corner rankings, pd=1           |     40.770 |       37.026 |                  11.183 |             11.756 |                            10.985 |
| Shuffled RGB, pd=inf                        |     91.534 |       82.780 |                  48.720 |             48.974 |                        Ineligible |
| Interleaved corner rankings, pd=inf         |     45.497 |       41.374 |                   9.548 |             10.181 |                        Ineligible |
| Shuffled RGB, eight neighbors               |     50.135 |       47.253 |                  39.067 |             40.493 |                            42.224 |
| Shuffled RGB, eight neighbors, pd=inf       |     90.634 |       84.222 |                  50.300 |             51.194 |                            67.109 |

At this resolution, the tight float64 AABB index reserves 1.4375 GiB of array payload, versus 1 GiB with int32 coordinates. The occupancy hierarchy uses approximately 2.09 MiB; adding the packed scan reserves another 256 MiB. These are per-index NumPy array sizes, not process RSS or guarantees about resident memory savings. The largest lifetime peak RSS recorded in this main campaign was 6.01 GiB; it includes common inputs and earlier candidates in the same worker.

The shuffled case has a mean frontier of 14,427 pixels and median query distance of 227.5 pixels. HSV hue has a much larger mean frontier of 74,756 pixels but median distance of only 2.24 pixels. That distinction favors local search for hue and explains why frontier size alone is insufficient to choose a query strategy.

For HSV hue, the tight AABB index takes only 0.13 seconds to construct, so most of its 50.44-second growth time is continuing work. Its spatial replay takes 45.68 seconds, including 14.77 seconds when queries are omitted; the local-search quadtree takes 4.93 seconds for the replay and 1.11 seconds with queries omitted. These separate timings diagnose the workload without decomposing complete growth into exactly additive stages.

The full-size constant-color control has a mean frontier of only 3,639 pixels, versus 14,427 for shuffled RGB, yet its median spatial-query distance is 3,267.5 pixels. The first tight-AABB growth took 287.66 seconds and its spatial replay took 284.36 seconds. Thus a much smaller frontier can produce much more expensive searches when the query lies far inside the painted region.

This case reverses the unpainted specialization's advantage on hue orders and makes the scan fallback materially useful. The frontier hierarchy alone also loses to the existing tree here. The fallback retains the same result while bounding how long it spends on expensive branch traversal. In the instrumented replay, the plain local-search hierarchy visited about 1,197 regions and compared 3,455 points per query, almost the entire mean frontier of 3,639 points. The fallback reduced this to about 118 region visits. It performed approximately 15% more point comparisons overall, but moved most of them into the compact vectorized scan.

### Alternative-index controls

The [full-size control cohort](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_controls_4096.jsonl") completed eight candidates on three identical-input workloads, with two exact growth repetitions per candidate: 48 complete-growth comparisons and 48 query replays. The following medians, in seconds, come from this cohort alone.

| Pixel index             | Shuffled RGB | HSV hue | Shuffled Oklab |
| ----------------------- | -----------: | ------: | -------------: |
| Integer AABB            |       42.570 |  41.617 |         88.493 |
| Balanced fixed tree     |       64.885 |  25.885 |        117.853 |
| Quadtree                |       36.042 |  13.536 |         79.147 |
| Packed scan             |       67.146 | 302.418 |        118.724 |
| Local search + quadtree |       37.756 |   6.159 |         81.854 |
| With scan fallback      |       38.436 |   6.692 |         84.198 |
| Loose AABB              |       51.952 |  96.751 |         99.464 |
| Hyperplane              |      155.265 |  93.410 |        203.444 |

The balanced tree improves on integer AABB for hue, but the occupancy hierarchy is faster in all three cases. Its approximately 3.55-second build contributes to the hue timing without accounting for most of the difference. Plain quadtree search is slightly faster than the bounded local variant on shuffled inputs, where the initial tile probes add overhead. For hue, those probes more than halve the quadtree's total growth time. The packed scan reverses its advantage from the constant-color screen and becomes the slowest candidate on hue. These results support a workload-sensitive query path within one index, without parsing the color-order DSL.

These controls also show why small timing differences across separate cohorts should be treated cautiously. Integer AABB on shuffled RGB took 42.57 seconds here versus 45.66 in the main campaign; the corresponding hierarchy medians shifted in the same direction. Inputs, starts, queries, and final paint hashes remained identical.

### Constant-color comparison

The [full-size constant-color cohort](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_constant_4096.jsonl") completed two exact growth repetitions for four candidates, using the same analytic color oracle and identical inputs and paint hashes as the main campaign. Medians are in seconds.

| Pixel index         | Complete growth with exact color oracle |
| ------------------- | --------------------------------------: |
| Integer AABB        |                                 282.336 |
| Balanced fixed tree |                                 650.513 |
| Packed scan         |                                  17.121 |
| With scan fallback  |                                  58.739 |

Scanning immediately is fastest on this control. The fallback's preliminary region traversal costs enough to leave it approximately 3.43 times slower than the plain scan, while still outperforming integer AABB by approximately 4.81 times. The balanced tree is worse than both the dynamic tree and the hierarchy-only variants from the main campaign. This is a counterexample to selecting a tree solely because its point partition remains balanced.

Together with the 302.42-second raw-scan hue result, this control establishes a real tradeoff. A fixed choice of either full scan or hierarchy-only search is inadequate for arbitrary palettes and orderings. The tested fallback improves the bad hierarchy case while preserving most ordinary-case speed; it does not establish an optimal switching rule or eliminate all possible worst cases.

### Repeatability control

The main campaign's median two-run spread was 0.68%, measured as `(maximum - minimum) / minimum`, across the 123 finished case/candidate groups. The largest spread was 20.01% for integer AABB on interleaved corner rankings with Oklab distance. A [three-repetition follow-up](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_repeat_4096.jsonl") reproduced all inputs and paint hashes and gave the following medians and ranges.

| Pixel index                       | Median growth, seconds | Minimum–maximum, seconds |
| --------------------------------- | ---------------------: | -----------------------: |
| Tight AABB                        |                 66.474 |            65.625–70.616 |
| Integer AABB                      |                 63.152 |            61.190–65.925 |
| Local search + quadtree           |                 33.907 |            33.866–35.488 |
| With scan fallback                |                 36.422 |            36.121–39.305 |
| Unpainted local search + quadtree |                 33.650 |            33.582–35.023 |

The repeated runs retain a substantial advantage over both AABB variants, but the hierarchy variants are close enough that small differences should not determine a specialization for this case. The follow-up does not replace or pool with the original cohort.

### Second random seed

The [seed-7 cohort](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_seed7_4096.jsonl") changes the 24 random starts and the randomized color inputs. All five cases have different starts, color-array hashes, and final paint hashes from seed 0. Within each new case, all three candidates reproduce its reference exactly. Two repetitions give these median full-growth times in seconds.

| Case                                | Integer AABB | Local search + quadtree | With scan fallback |
| ----------------------------------- | -----------: | ----------------------: | -----------------: |
| Shuffled RGB                        |       45.327 |                  37.447 |             38.979 |
| HSV hue                             |       37.622 |                   5.926 |              6.550 |
| Shuffled/interleaved HSV bands      |       42.993 |                  37.100 |             38.359 |
| Interleaved corner rankings, toward |       32.334 |                   8.926 |              9.757 |
| Shuffled Oklab                      |       90.348 |                  82.510 |             85.596 |

The hierarchy variants retain their advantage across these different realizations. Their small ordering differences are not universal: for example, the fallback is slightly faster than `hybrid8` on shuffled RGB in the main cohort, but slightly slower for seed 7 and in the independent seed-0 control cohort. The evidence supports the fallback for its difficult-case protection rather than a claim that it wins every ordinary comparison.

### Flat-grid limits

The [full-size flat-grid control](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_flat_4096.jsonl") completed HSV hue with a 36.290-second growth median and a 34.425-second spatial replay median. Its shuffled-RGB and constant-color query replays each reached the 600-second phase limit before completing. Those are censored replay measurements, not 600-second growth timings, and neither has a complete-growth result in this cohort. Their source hashes still matched when audited after the workers exited.

The flat grid reads occupancy bits and skips point comparisons in empty tiles, but it still visits the intervening tile addresses. Large query distances therefore remain expensive. The quadtree's internal occupancy masks skip whole empty regions, which is materially different work despite both layouts using the same tile bits.

## Thin-sheet control

The full-size thin-sheet palette has uniform red and green channels and blue fixed at 0.5 before the usual 1e-9 jitter. With the common balanced color index, its traced reference growth took 1,209.20 seconds and its first untraced tight-AABB growth took 1,233.45 seconds, preserving the complete paint permutation. The corresponding spatial replay took 39.14 seconds, or 9.67 seconds with queries omitted. This is predominantly a color-search workload, so improving the spatial index can address only a small part of its total time.

After saving that full-size baseline, the remaining end-to-end repetitions for this case were deliberately curtailed so the serial queue could advance to spatial stress cases. The raw file contains a `case_curtailed` record with the preserved result and source-hash check; its worker termination is intentional. The [targeted follow-up](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/pixel_frontier_thin_sheet_4096.jsonl") completed two exact spatial replays for each candidate and one full growth each for `hybrid8` and `hybrid_scan32`. Colors, starts, initial RNG state, query sequence, and final paint hashes matched the original baseline.

| Pixel index                       | Spatial replay median, seconds | Complete growth, seconds |
| --------------------------------- | -----------------------------: | -----------------------: |
| Tight AABB                        |                         38.752 | 1,233.45, earlier cohort |
| Integer AABB                      |                         35.709 |                        — |
| Local search + quadtree           |                         31.741 |                 1,145.71 |
| With scan fallback                |                         33.023 |                 1,153.30 |
| Unpainted local search + quadtree |                         35.747 |                        — |

The full-growth reduction between cohorts is much larger than the roughly seven-second spatial-replay difference. It cannot all be credited to the spatial change: the common color work and timing variation dominate, and the long growth runs were not repeated. The supported conclusion is that the exact spatial alternatives work on this palette but address only a small fraction of its runtime.

One hypothesis for future color-index work is the fixed tree's [cyclic choice of splitting axis](../implementations/nearest_neighbor/kd_tree_with_active_points.py). Every third level partitions the almost-constant blue channel by tiny jitter, which may leave broad, overlapping red/green extents. Choosing an axis from the point distribution could help this case, but that change is outside this spatial-index study and has not been benchmarked here.

## When all unpainted pixels are equivalent to the frontier

For a rectangular square-pixel grid with all four axial neighbors available and `pd=1` or `pd=2`, every nearest unpainted pixel is on the frontier. Let `q` be the painted query pixel and `u` a nearest unpainted pixel. Since `q != u`, some coordinate differs. An axial step from `u` toward `q` stays on the canvas and strictly reduces distance. That neighbor must be painted, because an unpainted neighbor would contradict the choice of `u`. Thus `u` belongs to the frontier. The argument applies to every nearest tie, preserving the smallest-label rule.

Eight-neighbor grids additionally support this argument for `pd=inf`: take a simultaneous step toward `q` in every differing coordinate. Four-neighbor grids do not guarantee strict descent for that metric, so their `pd=inf` runs retain explicit frontier membership. These are geometric eligibility conditions, independent of color orders and palettes.

For a concrete four-neighbor counterexample, paint the central 3×3 block of a 5×5 canvas and query its center. Every outer-ring pixel has Chebyshev distance 2. The smallest unpainted label is the upper-left corner, which has no painted axial neighbor; the smallest frontier label is the next pixel to its right. Searching all unpainted pixels would change the tie result.

The constant-palette control uses zero jitter and an exact color oracle: all color distances tie, so the closest-color pixel is the smallest painted label. This avoids measuring the general color index's duplicate-color cost while producing the same spatial workload. Its complete-growth timing is identified separately from the lattice, grid, and balanced color backends.

## Future non-square canvases

Local graph neighborhoods still make each paint operation affect relatively few frontier entries, which favors reusing the general dynamic spatial indexes. Fixed known point locations also permit building a geometric hierarchy once and toggling membership. Regular hexagonal or triangular arrangements can retain integer addresses, but nearest-neighbor distances must use their actual geometric embedding.

A nearest-color match can lie deep inside an already painted region, so its subsequent spatial query may reach far away even when graph edges are short. The integer tile masks exploit known square-grid geometry; an index for arbitrary coordinates would need to store those coordinates and use bounds in their actual embedding. The packed-set idea also transfers, although the particular integer distance-and-label encoding used here requires a different reduction for floating-point distances.

Local edges alone do not imply the unpainted/frontier equivalence. A sufficient condition is that, for every painted query location `q` and every different location `u`, the graph contains a neighbor of `u` strictly closer to `q` under the selected spatial metric. The square-grid argument proves this condition for the stated cases. A flow-based or irregular layout needs its own proof or must retain explicit frontier membership. No non-square examples are executed in this study.

There is a concrete theoretical route for irregular sites: a full Delaunay neighbor graph has that strict-descent property under Euclidean distance, as proved by Bose and Morin in [Theorem 2.2 of *Online Routing in Triangulations*](https://www.comp.nus.edu.sg/~bleong/geographic/related/bose99triangulations.pdf). Combining that result with the argument above establishes nearest-unpainted/frontier equivalence in exact Euclidean geometry. This is a deduction, not a measured implementation result. Removing Delaunay edges to impose a different neighborhood can lose the property, and a floating-point implementation must still establish its computed-distance tie behavior.

Similar update counts do not establish similar query timings: density variation, elongated regions, gaps, and graph connectivity change the spatial frontier. Irregular coordinates also do not inherently prevent millions of points; practical limits depend on layout generation, graph storage, and rendering. The square-grid results will inform general candidates without claiming that their exact ranking transfers.

## Coverage and integrity

The retained results contain 1,325 complete-growth comparisons, 1,334 query replays, 1,334 update-only replays, and 259 separately instrumented profiles across 512×512, 1024×2048, and 4096×4096 canvases. Of these, 352 growth comparisons and 361 query replays use the full 16,777,216-pixel canvas. Every completed growth reproduced its entire reference paint permutation; every completed query replay returned the same pixels and smallest-label ties. Smaller oracle checks add 163,796 brute-force nearest-pixel comparisons across the three recorded verification stages.

The only nonzero benchmark exits are the intentionally curtailed thin-sheet worker and the two flat-grid phase limits described above. They are retained in the data. The source checks for completed workers passed, and a final audit matched all full-size dependencies on disk. Only optional Python launcher controls for selective growth changed between the main and follow-up cohorts; the measured index implementations stayed unchanged. Same-seed follow-ups matched the common inputs, query sequence, and paint hashes; seed 7 intentionally changed the inputs. The maximum recorded full-size process RSS was 6.01 GiB.

The study adds two experiment modules and sixteen consolidated JSONL result files totaling approximately 3.7 MiB. There are no per-image traces, image outputs, lock files, or separate stderr files. The small screens guided prototype selection; full-size cohorts carry the final recommendation. Timing differences within a few percent, unmeasured hardware, different palette geometry, and arbitrary future DSL programs remain limits of the evidence.

## Reproduction

The study adds two experiment modules: [index prototypes](experiments/pixel_frontier_indexes.py) and the [comparison harness](experiments/compare_pixel_frontiers.py). Input generation and production trees are reused from existing code. Results are consolidated JSONL files; no per-image traces are retained on disk.

```sh
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_pixel_frontiers.py --verify
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_pixel_frontiers.py --shape 512 512 --only shuffle hsv_hue --growth --output /tmp/pixel_frontier_reproduction.jsonl
```

To reproduce the main full-size cohort, select its five variants and two repetitions. Use `--only` to limit cases, `--seed 7` for the second realization, and `--phase-limit` to cap each phase. `--deadline` accepts an absolute Unix timestamp. The environment record at the start of each result file contains the exact arguments used; replace the historical deadline and choose a fresh output path when rerunning.

```sh
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_pixel_frontiers.py --shape 4096 4096 --variants aabb_tight aabb_int hybrid8 hybrid_scan32 unpainted_hybrid8 --growth --instrument --repeats 2 --phase-limit 1800 --output /tmp/pixel_frontier_full.jsonl
```

`--growth-variants` and `--growth-repeats` limit expensive complete-growth work while retaining every requested spatial replay. The thin-sheet follow-up used both hierarchy variants for one full growth each and all five main variants for two spatial replays each. The harness runs case workers serially with numerical-library threads set to one; keep other CPU-heavy work idle when collecting timings.
