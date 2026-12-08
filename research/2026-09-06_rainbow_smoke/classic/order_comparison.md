# Rainbow Smoke classic algorithms: color-order performance

For 25 random starts, interleaved hue bands and RGB-corner orders, Grid128/256, and octrees, see the [cross-algorithm extension](../hue_bands_and_octrees.md). This report records the preceding cohort and its settings.

Created: 2026-09-07. Part of the [Rainbow Smoke research project](../README.md). This expands the [lattice comparison](lattice_comparison.md) for the classic algorithms (`a=0`, `a=1`) around `allrgb`, cd=2, four-neighbor growth, and hue/chroma permutations. It evaluates the proposed trees directly, including their per-image construction and maintenance. Production code is unchanged.

The previous recommendation to use trees generally was a robustness proposal, not a demonstrated general speed advantage. Its strongest counterexamples to grids used Linf/border growth for algorithm 0 or Oklab/knight growth for algorithm 1. Those cases do not establish which backend is fastest for Euclidean four-neighbor growth. The expanded comparison therefore measures both ordinary orders and deliberately discontinuous orders before choosing a default.

The expanded results favor a coarse grid for the usual algorithm-0 settings. Algorithm 1 needs a more selective choice: grids remain strong for RGB representatives and random order, while tightened AABB trees avoid substantial large-image penalties for Oklab hue orders, especially with coordinate minima. The [recommendations](#recommendations-for-integration) distinguish those measured wins from still-unverified choices for 4096×4096.

## Method and scope

The [new harness](experiments/compare_boundary_orders.py) reuses the previous study's exact growth and index clones. Every completed growth checks that paint is a complete permutation and matches the reference backend exactly, including the final supplied growth-generator state. It times construction plus growth after JIT warmup. Palette generation, color conversion, permutation, jitter, rendering, and output checks are outside those timings. The reference is the existing tree unless a record explicitly selects the tightened tree. The actual colors and starts are hashed, so differently named orders that produce the same inputs can be identified.

The main cases use `c='allrgb'`, cd=2, g='f', one central seed, seed 0, jitter `1e-9`, int64 growth buffers and tree labels/counts, and float64 coordinates. The experimental grids use int32 internal references; a separate control below also measures int32 trees. Algorithm 0 retains fcp=inf. Algorithm 1 uses both `nra='a'` and `nra='mn'`; the latter means coordinate minimum, rather than selection of one neighboring color. Both q=0 RGB and q=1 Oklab distance coordinates are covered. Additional seeds, starts, eight-neighbor growth, and synthetic palettes are cross-checks rather than equal-weight additions to the main comparison.

The palette remains allrgb when an order uses Oklab hue or chroma. Only q changes the distance coordinates. An original RGB lattice is eligible for q=0 with sufficient jitter bounds; a coarse grid stores actual floating-point coordinates and also supports q=1 and arbitrary representatives. Fine arithmetic-mean lattices are omitted here because the previous investigation established their poor performance and prohibitive dense-head storage at larger sizes.

| Candidate    | Behavior                                                                                                                                                       |
| ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Baseline     | Existing dynamic AABB tree, with the redundant map reset already removed.                                                                                      |
| Tight        | Dynamic AABB tree with deletion-aware live bounds and the existing rebuilding policy.                                                                          |
| Adaptive     | Tight tree plus a rebuild after `max(4096, active_count)` insertions. This is still a research prototype.                                                      |
| Balanced     | Production fixed palette tree with activation/deactivation for algorithm 0. Its full palette is built for each image.                                          |
| Lattice      | Previous study's mutable RGB lattice with exact shell search and a bounded-radius fallback scan. Coordinate minima stay on the original lattice before jitter. |
| Grid16/32/64 | Previous study's exact coarse grid with 16/32/64 cells per coordinate axis and the same bounded-radius fallback.                                               |

The measurements compare these particular implementations. A uniform grid with a different search strategy, adaptive cells, or a tree fallback could perform differently. A balanced tree also does not guarantee logarithmic exact nearest-neighbor query time for every active-point distribution or distance-tie pattern.

## Order diversity

The main sample includes random order; ascending and descending HSV hue, RGB chroma, Oklab hue and chroma; hue/chroma compound keys; both saturation directions; and RGB lexicographic, Oklab a, and Oklab lightness controls. Hue/chroma/random cases receive most of the coverage. Backticks in recorded legacy strings escape uppercase letters, which select descending keys.

The current [Iris compilation runtime](../../../src/vir/systems/iris/compilation.py) returns identity permutations and zero-valued generated palettes as scaffolding. Consequently, different Iris strings are not evidence of distinct workload coverage yet. The harness implements explicit research-only input transformations for discontinuity tests, before the existing jitter stage, and records them separately from `o`. These are workload probes, not new production permuter syntax or branches selected by parsing a future DSL.

| Research transformation   | Starting order and operation                                                            |
| ------------------------- | --------------------------------------------------------------------------------------- |
| Chroma bands              | Sort by Oklab chroma, divide into 16 consecutive equal bands, shuffle within each band. |
| Chroma blocks             | Sort by Oklab chroma, then shuffle whole blocks of 256 colors.                          |
| Chroma strides            | Sort by Oklab chroma, then concatenate the 32 strided subsequences.                     |
| Alternating chroma halves | Interleave corresponding entries from the low- and high-chroma halves.                  |
| Chroma block reversals    | Reverse each consecutive block of 256 chroma-sorted colors.                             |
| Chroma modulo             | Sort by RGB chroma modulo 1/16, with random secondary ordering.                         |
| Random blocks sorted      | Shuffle the palette, then sort each block of 256 colors by Oklab chroma.                |

Research transformations use an independent generator with seed `91731 + x`. They preserve every input color exactly once and do not consume the growth generator. The [case manifests](results/orders_screen_cases.json) specify the base order, transformation, and remaining parameters without inferring a backend from the order's spelling.

## Broad 512×512 screening

After small runs checked the transformations and backend equivalence, the [512×512 screen](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_screen_512.jsonl") evaluated 104 configurations: 26 orders for algorithm 0 in each coordinate space, and 13 orders for each combination of algorithm-1 representative and coordinate space. These are single observations per candidate, used to find trends and outliers; the larger confirmations use three repetitions. This screen compares Grid16 and Grid32; Grid64 is added to the large comparison and selected controls. The [complete tables](order_timings.md) retain every candidate's time rather than listing only selected wins.

| Configuration    | Cases | Fastest measured backend                 |
| ---------------- | ----: | ---------------------------------------- |
| a=0, q=0         |    26 | Lattice in 21; Grid16 in 4; Grid32 in 1. |
| a=0, q=1         |    26 | Grid32 in all 26.                        |
| a=1, nra=a, q=0  |    13 | Grid16 in 11; Grid32 in 2.               |
| a=1, nra=a, q=1  |    13 | Grid32 in all 13.                        |
| a=1, nra=mn, q=0 |    13 | Grid16 in 10; lattice in 2; Grid32 in 1. |
| a=1, nra=mn, q=1 |    13 | Grid32 in 11; adaptive tight tree in 2.  |

No tree won any of the 52 algorithm-0 cases. Even within the tree family, the balanced palette tree was fastest in only 23 of 52: the existing dynamic tree also won 23, adaptive rebuilding won five, and tight bounds won one. These win counts treat near ties literally and are descriptive of this deliberately selected sample, not estimates of how frequently a backend will win for arbitrary user workloads.

The algorithm-1 tree wins occurred with coordinate minima, q=1, and descending HSV or Oklab hue. For descending Oklab hue, the tightened tree took 0.653s, adaptive rebuilding 0.649s, Grid16 1.740s, and Grid32 0.908s. With arithmetic means under the same order and coordinate space, Grid32 took 0.465s versus 0.625s for the tight tree. Representative choice changes the useful distribution of indexed points; performance conclusions for arithmetic means do not transfer automatically to minima.

## Algorithm 0 at 1024×2048

The [large comparison](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_confirm_2m.jsonl") repeats each candidate three times. These columns use the existing int64 tree defaults; the integer-width control is separate. In the ten main RGB-distance cases, lattice search wins six and Grid32 wins four. The fastest tree is the existing dynamic tree in six cases, the balanced palette tree in three, and the tight dynamic tree in one. Trees do not win any of these ten cases overall.

| q=0 order                 | Baseline | Tight | Balanced | Lattice | Grid16 | Grid32 | Grid64 |
| ------------------------- | -------: | ----: | -------: | ------: | -----: | -----: | -----: |
| `~`                       |    2.720 | 2.884 |   11.453 |   4.626 |  1.110 |  1.007 |  1.841 |
| `_h~`                     |    3.048 | 3.122 |    2.831 |   0.557 |  2.120 |  1.203 |  0.844 |
| `_c~`                     |    2.667 | 2.776 |    3.956 |   0.673 |  1.203 |  0.931 |  0.763 |
| `ok_h~`                   |    3.576 | 3.377 |    2.923 |   0.686 |  2.553 |  1.411 |  1.009 |
| Descending Oklab hue      |    3.371 | 3.184 |    2.817 |   0.626 |  2.225 |  1.260 |  0.914 |
| `ok_c`                    |    2.553 | 2.686 |    3.762 |   0.610 |  1.302 |  0.924 |  0.748 |
| Descending Oklab chroma   |    2.711 | 2.823 |    3.750 |   0.638 |  1.511 |  1.057 |  0.814 |
| Chroma blocks             |    2.744 | 2.891 |    8.528 |   3.909 |  1.054 |  0.871 |  1.530 |
| Alternating chroma halves |    2.606 | 2.636 |    5.505 |   1.366 |  1.202 |  0.887 |  0.927 |
| Chroma modulo             |    2.990 | 2.890 |    4.125 |   1.381 |  0.898 |  0.732 |  0.880 |

Lattice eligibility does not imply consistently good speed. Shuffling whole chroma blocks leaves every point on the same RGB lattice, yet lattice growth is 4.49× slower than Grid32. Literal `~` is not the only way an arbitrary future permuter can produce a difficult lattice workload. On the smooth hue/chroma orders, the lattice remains an excellent specialized option: ascending Oklab hue is 4.26× faster than the fastest tree, and ascending Oklab chroma is 4.19× faster.

For q=1, Grid64 wins all ten main cases. The smaller grids sometimes lose to the balanced tree, which explains why comparing only one grid resolution could support the wrong conclusion about the tree family.

| q=1 order                 | Baseline | Tight | Balanced | Grid16 | Grid32 | Grid64 |
| ------------------------- | -------: | ----: | -------: | -----: | -----: | -----: |
| `~`                       |    2.924 | 2.933 |   11.178 |  2.486 |  1.285 |  0.916 |
| `_h~`                     |    2.894 | 2.845 |    2.602 |  6.479 |  2.566 |  1.319 |
| `_c~`                     |    2.509 | 2.626 |    4.133 |  2.728 |  1.421 |  0.960 |
| `ok_h~`                   |    2.986 | 2.881 |    2.568 |  6.538 |  2.713 |  1.327 |
| Descending Oklab hue      |    2.877 | 2.812 |    2.566 |  6.569 |  2.599 |  1.334 |
| `ok_c`                    |    2.517 | 2.600 |    3.542 |  2.942 |  1.596 |  1.061 |
| Descending Oklab chroma   |    2.584 | 2.653 |    3.527 |  3.524 |  1.817 |  1.151 |
| Chroma blocks             |    2.779 | 2.867 |    8.039 |  2.147 |  1.213 |  0.852 |
| Alternating chroma halves |    2.514 | 2.604 |    4.548 |  2.234 |  1.282 |  0.917 |
| Chroma modulo             |    2.997 | 2.942 |    4.469 |  2.380 |  1.224 |  0.816 |

Across these q=1 cases, Grid64 is 1.92–3.61× faster than the fastest measured tree for each case. The balanced tree again wins among trees on hue orders, while the dynamic tree avoids its larger whole-palette maintenance cost on shuffled and discontinuous orders. The grid wins across both patterns.

A [further large probe](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_extra_2m.jsonl") shuffles the palette and then sorts each 256-color block by Oklab chroma. This tests a locally sorted order that repeatedly jumps across color space. At q=0, Grid32 takes 0.914s, Grid64 1.752s, the baseline tree 2.633s, the lattice 4.738s, and the balanced tree 10.403s. At q=1, Grid64 takes 0.906s versus 2.777s for the baseline and 10.362s for the balanced tree. All are medians of three repetitions. Local sorting does not make this workload behave like a globally sorted hue/chroma sequence.

Across all eleven large q=0 cases, a policy using Grid32 for literal `~` and Grid64 for other orders has a geometric-mean slowdown of 1.34× and a worst slowdown of 1.92× relative to each case's fastest candidate. Using Grid32 throughout gives 1.37× and 2.16×; replacing the nonrandom default with the lattice gives 1.47× and 5.18×, and with the balanced tree gives 5.24× and 11.39×. These policies treat the additional research transformation as a distinct arbitrary order, not as literal `~`. At q=1, Grid64 wins all eleven cases. This is stronger evidence for a coarse-grid general path than for choosing either lattice or balanced-tree search solely from palette eligibility.

## Algorithm 1 at 1024×2048

Algorithm 1 has a different result. These are medians of three whole-growth measurements from the same [large comparison](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_confirm_2m.jsonl"), in seconds. The fixed palette tree is inapplicable because representatives move. The old baseline is omitted at this size: the relevant proposed tree is the tightened dynamic AABB tree, whose advantage over the baseline is already established by the smaller comparisons and counters below.

| Mean representative     |    q | Tight | Adaptive | Grid16 | Grid32 | Grid64 |
| ----------------------- | ---: | ----: | -------: | -----: | -----: | -----: |
| `~`                     |    0 | 3.861 |    3.832 |  1.292 |  1.007 |  1.736 |
| Ascending Oklab hue     |    0 | 7.736 |    7.758 |  6.634 |  8.693 | 15.506 |
| Ascending Oklab chroma  |    0 | 5.433 |    5.358 |  2.847 |  2.976 |  3.592 |
| Descending Oklab chroma |    0 | 4.605 |    4.656 |  2.160 |  1.556 |  1.342 |
| `~`                     |    1 | 3.929 |    4.008 |  2.928 |  1.549 |  1.062 |
| Ascending Oklab hue     |    1 | 7.255 |    7.410 | 55.112 | 14.382 | 21.628 |
| Ascending Oklab chroma  |    1 | 5.706 |    5.921 | 18.963 |  4.789 |  3.813 |
| Descending Oklab chroma |    1 | 5.472 |    5.522 | 15.827 |  4.925 |  2.471 |

With RGB means, a grid wins every case, although no single resolution wins them all. Grid32 is within 1.31× of the fastest candidate across these four cases. The tight tree is 3.43× slower than the fastest grid on descending Oklab chroma, even after allowing a special case for `~`. Calling that tree the fastest general RGB-mean solution would overstate the evidence.

Oklab means reveal the scaling problem: ascending Oklab hue takes 7.255s with tight bounds and 14.382s with the best grid. Grid64, which wins the other three cases, takes 21.628s. At 512×512, Grid32 had beaten the tight tree on this same order. Neither the smaller-size winner nor a resolution that works well for chroma orders reliably predicts the large hue case.

| Coordinate-minimum representative |    q | Tight | Adaptive | Lattice |  Grid16 | Grid32 | Grid64 |
| --------------------------------- | ---: | ----: | -------: | ------: | ------: | -----: | -----: |
| `~`                               |    0 | 4.228 |    4.131 |   4.385 |   1.570 |  1.207 |  1.900 |
| Ascending Oklab hue               |    0 | 6.996 |    6.748 |  15.932 |   7.770 | 10.200 | 13.433 |
| Descending Oklab hue              |    0 | 6.678 |    6.850 |  14.564 |   7.108 |  7.563 | 11.821 |
| Ascending Oklab chroma            |    0 | 6.931 |    6.242 |   7.081 |   4.891 |  4.995 |  6.477 |
| Descending Oklab chroma           |    0 | 5.296 |    5.322 |   1.883 |   3.252 |  2.254 |  2.040 |
| `~`                               |    1 | 6.377 |    6.303 |       — |  21.124 |  5.821 |  2.948 |
| Ascending Oklab hue               |    1 | 8.011 |    7.810 |       — |  75.348 | 22.334 | 23.972 |
| Descending Oklab hue              |    1 | 7.862 |    7.782 |       — | 125.065 | 41.127 | 57.348 |
| Ascending Oklab chroma            |    1 | 7.338 |    7.275 |       — |  38.789 | 11.118 |  8.748 |
| Descending Oklab chroma           |    1 | 6.261 |    6.422 |       — |  31.027 |  8.585 |  4.184 |

Coordinate minima strengthen the case for the tree. Both RGB hue directions favor trees, and three of four nonrandom Oklab cases do. The most important new outlier is descending Oklab hue with q=1: the best grid is 5.29× slower than the best tree, while Grid64 is 7.37× slower and Grid16 is 16.07× slower. This occurs with ordinary Euclidean four-neighbor growth, without the previous study's knight or Linf settings.

Remaining on the RGB lattice does not rescue minimum representatives generally. Several frontier pixels can have nearby or identical representative coordinates, and their distribution changes throughout growth. The lattice is excellent for descending chroma but slower than the tight tree in both hue directions. This is a spatial-search workload distinction, not a failure to retain exact distances.

The following compares simple policies that do not inspect a permuter DSL. Each ratio divides the selected time by the fastest candidate measured for that same case; 1 is ideal. Geometric means and worst ratios describe this chosen sample, not a distribution of future user inputs. Each policy uses Grid32 for literal `~` at q=0 and Grid64 for literal `~` at q=1.

| Remaining orders use | Mean, q=0: geometric / worst | Minimum, q=0: geometric / worst | Mean, q=1: geometric / worst | Minimum, q=1: geometric / worst |
| -------------------- | ---------------------------: | ------------------------------: | ---------------------------: | ------------------------------: |
| Tight tree           |                  1.66 / 3.43 |                     1.33 / 2.81 |                  1.35 / 2.22 |                     1.09 / 1.50 |
| Grid16               |                  1.13 / 1.61 |                     1.16 / 1.73 |                  3.94 / 7.60 |                    5.72 / 16.07 |
| Grid32               |                  1.12 / 1.31 |                     1.16 / 1.51 |                  1.49 / 1.99 |                     2.16 / 5.29 |
| Grid64               |                  1.31 / 2.34 |                     1.38 / 1.99 |                  1.31 / 2.98 |                     1.94 / 7.37 |

For Oklab minima, the tightened tree plus the random-order shortcut is clearly the strongest of these fixed policies. For Oklab means, the choice is a tradeoff: Grid64 has a slightly better geometric mean on this small sample, while the tree avoids its large hue penalty. For RGB representatives, the grids have the stronger aggregate results at the tested size; a tree default there would be a conservative scaling choice, not a demonstrated overall speed win.

## What the trees actually save and spend

The [tree profiler](experiments/profile_boundary_orders.py) counts work in separate instrumented runs and verifies that instrumentation preserves the original output. The [512×512 profiles](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_tree_profiles_512.jsonl") show that the fixed palette tree's cost is not explained primarily by its initial construction.

| a=0, shuffled RGB                | Dynamic baseline | Tight dynamic | Balanced palette |
| -------------------------------- | ---------------: | ------------: | ---------------: |
| Visited nodes per query          |             24.0 |          22.6 |             36.1 |
| Actual point distances per query |             13.8 |          13.4 |              1.7 |
| Insertion-path nodes per set     |             10.8 |          10.8 |                0 |
| Refit-path nodes per set/remove  |                0 |           2.0 |             11.1 |
| Peak live boundary               |            1,730 |         1,730 |            1,730 |

The balanced tree visits structural nodes in a topology containing all 262,144 palette points, even though only a small boundary subset is live. Its queries avoid many point distances, but must traverse boxes, and updates walk substantially longer ancestor paths. Building the shuffled palette tree alone took a median 0.077s, about 10% of its 0.807s whole growth in the corresponding screen. Its construction is therefore a real cost, but eliminating that cost alone would not make it the fastest candidate. Hue-ordered growth is more favorable: active colors are more coherent in color space, and the fixed tree's refit walk falls to 7.5 nodes per update in the profiled Oklab-hue/RGB-distance case.

The [1024×2048 profiles](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_tree_profiles_2m.jsonl") reinforce that explanation. For shuffled RGB growth, the baseline visits 27.1 nodes per query and the balanced tree 42.5; balanced refitting walks 12.9 nodes per update. Its separate construction median is 0.832s, still a small fraction of its roughly 10–11s whole growth. For ascending Oklab hue, balanced construction takes 0.718s and refitting walks 8.2 nodes per update. Tight bounds cut the baseline's worst query from 4,433 to 153 visited nodes in this hue case, while leaving the same 402 rebuilds. This is useful protection even where whole-growth timing favors the balanced tree or grid. No hardware cache-miss or peak-RSS measurements were collected, so larger working arrays remain a plausible additional cost rather than a quantified explanation.

For algorithm 1, deletion-aware bounds remove much more query work. The original dynamic tree can retain extents contributed by obsolete representatives until rebuilding. Maintaining live boxes makes these branches rejectable immediately:

| Algorithm-1 case                   | Baseline nodes/query | Tight nodes/query | Adaptive nodes/query | Peak frontier |
| ---------------------------------- | -------------------: | ----------------: | -------------------: | ------------: |
| Mean, q=1, ascending Oklab hue     |                359.4 |              47.9 |                 47.3 |        29,483 |
| Minimum, q=0, ascending Oklab hue  |                189.3 |              45.3 |                 45.0 |        18,841 |
| Minimum, q=1, descending Oklab hue |                561.0 |              55.6 |                 54.6 |        33,638 |

The added rebuild trigger changes these counts little beyond tight bounds. For the descending-hue minimum case, the existing trigger rebuilt 140 times and the adaptive trigger 142 times. This supports keeping tight bounds as the main tree improvement; additional rebuilding needs a measured reason rather than being assumed to provide a large further win.

## Why the grid rankings change

The [512×512](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_grid_profiles_512.jsonl") and [1024×2048 grid profiles](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_grid_profiles_2m.jsonl") count work separately from the timing runs. A query visits candidate cells, examines their actual stored coordinates, and stops only when a distance lower bound certifies that unvisited cells cannot contain a better point. If the radius-16 search table is exhausted without that certificate, it scans all live points. This keeps the result exact, but can be expensive. Counts below are per query; fallback comparisons are already included in total point comparisons.

| 1024×2048 case                           | Index   | Cell offsets | Point comparisons | Of which fallback comparisons | Queries needing fallback |
| ---------------------------------------- | ------- | -----------: | ----------------: | ----------------------------: | -----------------------: |
| a=0, q=0, `~`                            | Grid16  |         35.5 |              17.1 |                           0.0 |                   <0.01% |
| a=0, q=0, `~`                            | Grid32  |         93.4 |               5.6 |                           0.0 |                   <0.01% |
| a=0, q=0, `~`                            | Grid64  |        349.4 |               2.6 |                           0.0 |                    0.01% |
| a=0, q=0, `~`                            | Lattice |      1,042.5 |               1.6 |                           0.6 |                    0.20% |
| a=0, q=0, chroma blocks                  | Grid32  |         80.5 |               5.9 |                           0.0 |                   <0.01% |
| a=0, q=0, chroma blocks                  | Lattice |        832.4 |               1.8 |                           0.8 |                    0.12% |
| a=1, RGB mean, ascending Oklab hue       | Grid16  |        281.4 |             374.0 |                          24.3 |                    0.26% |
| a=1, RGB mean, ascending Oklab hue       | Grid32  |        718.1 |           1,166.3 |                       1,099.8 |                    2.99% |
| a=1, RGB mean, ascending Oklab hue       | Grid64  |        956.8 |           2,618.8 |                       2,602.1 |                    5.00% |
| a=1, Oklab minimum, descending Oklab hue | Grid32  |        735.6 |           2,937.1 |                         111.6 |                    0.56% |
| a=1, Oklab minimum, descending Oklab hue | Grid64  |      1,709.7 |           8,974.7 |                       8,662.1 |                    8.73% |

For algorithm 0's shuffled RGB palette, the peak live boundary is only 3,575 points. A finer grid reduces the number of actual point distances but spends more time looking through empty color space. The original lattice saves only about four point comparisons per query over Grid32 while examining over eleven times as many offsets. Most lattice queries still avoid the full scan: empty-cell traversal itself is enough to hurt performance. Grid insertion and removal use direct bucket links, avoiding the tree's insertion, ancestor-refit, and rebuilding work. Cell offsets and tree-node visits have different costs, so these counts explain work patterns rather than forming a common unit of CPU time.

For algorithm 1's RGB means under ascending Oklab hue, the peak frontier reaches 118,159 points. Grid32 falls back on only about 3% of queries, yet those scans account for about 94% of its point comparisons. Making cells smaller reduces local occupancy but makes the bounded search cover less color-space distance, so Grid64 scans even more points overall. Simply increasing grid resolution is not a general fix.

The descending-hue Oklab-minimum outlier also has a bucket-occupancy problem. Its peak frontier grows from 33,638 points at 512×512 to 239,083 at 1024×2048, and the largest queried Grid32 bucket grows from 272 to 3,248 points. Total comparisons rise from 480.5 to 2,937.1 per query while the fallback fraction stays near 0.5%. Most of this variant's slowdown therefore comes from scanning crowded local buckets, rather than radius exhaustion. Grid64 reduces the largest bucket to 802 points but falls back on 8.73% of queries, producing still more comparisons overall. A general improvement must address both crowded buckets and expensive distant-query fallback.

## Integer width and palette controls

The [integer-width control](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_tree_widths.jsonl") changes only tree-internal counts and labels to int32; colors remain float64, and paint/graph buffers remain int64. Each variant is repeated three times and checked against the corresponding int64 tree. The following are paired comparisons within that serial control run, rather than ratios between experiments run at different times.

| 1024×2048 case                          | Tree     | int64 seconds | int32 seconds | Best grid measured in this control |
| --------------------------------------- | -------- | ------------: | ------------: | ---------------------------------: |
| a=0, q=0, `~`                           | Baseline |         2.655 |         2.543 |                      Grid32: 0.929 |
| a=0, q=0, `~`                           | Balanced |         9.920 |         9.231 |                      Grid32: 0.929 |
| a=0, q=0, ascending Oklab hue           | Balanced |         2.827 |         2.642 |                      Grid64: 0.958 |
| a=0, q=1, ascending Oklab hue           | Balanced |         2.663 |         2.555 |                      Grid64: 1.338 |
| a=1, minimum, q=1, descending Oklab hue | Tight    |         7.922 |         7.269 |          Not rerun in this control |

Across the large controls, narrowing the tree saves about 3–10% of growth time. This is useful independently of backend selection, but does not account for the grids' algorithm-0 advantage. The 512×512 shuffled balanced tree benefits more, from 0.552s to 0.452s, and still trails Grid32's 0.126s. Small differences between experiments should not be treated as stable rankings: these are wall-clock measurements on the user's machine, and even the int64 shuffled balanced tree varies appreciably between the main and control runs.

The smaller [synthetic-palette screen](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_palettes_32k.jsonl") covers 128×256 images with uniform RGB points, points on a thin RGB plane, eight narrow separated clusters, and a constant palette before jitter. Each is tested at q=0/1, with `~` and Oklab chroma order, for a=0 and a=1 coordinate minima. These palettes are produced by explicit research generator hooks because Iris generation is currently scaffolding. Constant palettes become small random clouds under the ordinary `1e-9` jitter; their differently named orders do not create distinct color sequences.

Grids win all 16 algorithm-0 observations in this small screen, including the thin and clustered palettes. The only overall tree win is clustered RGB minima with chroma order: adaptive bounds take 0.075s, tight bounds 0.081s, and Grid32 0.083s. This narrow, single-pass difference is not strong evidence for a universal tree fallback. The screen establishes that the grid advantage is not confined to allrgb, but does not establish a large-image default for arbitrary generated palettes. No large non-allrgb extrapolation is justified from these 32,768-pixel cases.

## Seeds, starts, connectivity, and hyperplane trees

The [512×512 cross-checks](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_crosschecks_512.jsonl") repeat each candidate three times. Four selected eight-neighbor cases preserve the four-neighbor pattern: grids win shuffled algorithm 0, Oklab-hue algorithm 0, and RGB-mean algorithm 1; the tightened tree wins descending-hue algorithm 1 with Oklab minima. For that last case, tight bounds take 1.064s versus 1.466s for Grid32. Eight-neighbor coverage is intentionally small.

Seeds 1 and 42 preserve the same family rankings for chroma-block algorithm 0, Oklab-hue algorithm 0, and descending-hue Oklab-minimum algorithm 1. The last case takes 0.687/0.683s with tight bounds versus 1.265/1.167s with Grid32. This supports the identified outlier being more than a seed-0 accident; it does not characterize the distribution over seeds.

Algorithm 0 with 16 random starts, fcp=0, h=1/3, and ascending Oklab hue still favors grids or lattice over trees at both q values. Border starts with fcp=-inf are different: the balanced tree takes 0.299s at q=0 and 0.284s at q=1, beating the Grid16/32 candidates in this control. A [separate wider-grid confirmation](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_border_grid_512.jsonl") gives balanced/Grid16/Grid32/Grid64 times of 0.334/0.355/0.409/0.577s at q=0 and 0.284/1.107/0.371/0.299s at q=1. The best grid is therefore only about 5–6% behind balanced at this size, rather than catastrophically slower, but the usual-growth rankings are not universal. These border cases also change fcp, so the comparison does not isolate seed layout as the cause. The previous study's much larger Linf/border penalty remains relevant outside this new Euclidean scope.

The hyperplane tree is also measured directly, including the compact live-subtree flag implementation. That flag skips empty subtrees while retaining split-plane distance pruning; it does not add AABB bounds.

| 512×512 case                            | AABB baseline | Tight AABB | Hyperplane | Hyperplane with live flags |
| --------------------------------------- | ------------: | ---------: | ---------: | -------------------------: |
| a=0, q=0, `~`                           |         0.287 |      0.300 |      0.505 |                      0.514 |
| a=0, q=1, ascending Oklab hue           |         0.316 |      0.317 |      0.546 |                      0.510 |
| a=1, mean, q=1, ascending Oklab hue     |         1.896 |      0.665 |      2.743 |                      1.501 |
| a=1, minimum, q=1, descending Oklab hue |         2.734 |      0.655 |      4.283 |                      2.392 |

Empty-subtree pruning is valuable for the difficult algorithm-1 cases, but the tighter geometric bounds are substantially more effective here. Neither hyperplane variant wins any of these controls, so this evidence does not support selecting it as Rainbow Smoke's general backend.

## Scaling toward 4096×4096

The largest measured image is 1024×2048, or 2,097,152 pixels. A 4096×4096 image has another eight times as many pixels. No full-resolution time is measured or predicted here. The 512×512-to-1024×2048 comparison also changes the allrgb palette from 64 to 128 levels per channel and changes the aspect ratio, so it does not isolate pixel count or justify fitting a scaling exponent.

It nevertheless exposes important ranking changes. For ascending Oklab hue with q=1 and mean representatives, Grid32 rises from 0.438s to 14.382s, about 33×, while the tight tree rises from 0.620s to 7.255s, about 12×. For descending Oklab hue with Oklab minima, Grid32 rises from 0.908s to 41.127s, about 45×, while tight bounds rise from 0.653s to 7.862s, about 12×. Multiplying a 512×512 grid time by the pixel-count ratio would miss both slow cases badly.

Algorithm 0 has a different grid-resolution problem. For Oklab hue with q=1, Grid32 rises from about 0.137s to 2.713s; moving to Grid64 at the larger size lowers that to 1.327s. A fixed cell count is therefore not an established full-resolution rule. The evidence supports measuring grid size as a function of known palette size and coordinate space, without inspecting the permuter. It does not yet choose an optimal resolution at 4096×4096.

The retained array payloads also favor grids. The following extrapolates the current arrays' allocation formulas to 16,777,216 points; these are storage calculations, not measured peak RSS or timing projections.

| Index                                     |     Approximate array payload at 4096×4096 |
| ----------------------------------------- | -----------------------------------------: |
| Tight dynamic tree, int64                 |                                  2.375 GiB |
| Tight dynamic tree, int32                 |                                  1.813 GiB |
| Balanced palette tree, int64              |                                  1.641 GiB |
| Balanced palette tree, int32              |                                  1.391 GiB |
| Grid64, int32 references / float64 points | 0.750 GiB plus about 1 MiB of bucket heads |
| Mutable original RGB lattice              |                                  0.813 GiB |

These exclude the canvas graph, paint, palette preparation, temporary construction buffers, JIT/compiler memory, and shared offset tables. Both experimental grids still allocate point/label storage for the whole canvas. Growing that storage with the live frontier instead could reduce capacity overhead, but has not been implemented or timed here. The [integer-width records](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/orders_tree_widths.jsonl") report the actual arrays at the measured sizes.

## Recommendations for integration

Use a, the known palette case c, and q to separate the principal choices, while treating the permuter as opaque except for literal `~`. Representative choice also matters for algorithm 1. The following are recommendations among the measured implementations; they preserve algorithm semantics and do not require new a values.

| Case                                        | Recommendation                                                                                                                                    | Evidence and limit                                                                                                                                                                                      |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| a=0, allrgb, q=0, ordinary Euclidean growth | Prioritize a coarse grid as the general implementation. At the tested large size, use Grid32 for `~` and Grid64 as the leading general candidate. | All eleven large cases favor grids or lattice over trees; the grid policy avoids the largest discontinuous-order lattice penalties. Full-resolution grid sizing remains open.                           |
| a=0, allrgb, q=1, ordinary Euclidean growth | Prioritize the coarse grid; Grid64 is the leading large-size candidate.                                                                           | It wins all eleven large cases, including random, hue, chroma, and discontinuous orders.                                                                                                                |
| a=0, broader growth settings                | Retain the balanced palette tree as an available alternative.                                                                                     | It wins the border controls here and the stronger Linf/border outlier in the preceding study. The usual-growth result should not silently replace the backend for unmeasured settings.                  |
| a=1, allrgb, q=0, mean or minimum           | Grid32 is the strongest simple general candidate at the tested cap; keep the tight-tree alternative for large frontiers.                          | RGB means show no overall tree win. RGB minima favor trees on hue, but grids give better aggregate and worst-case ratios across the selected sample. A tree-only default is not established as fastest. |
| a=1, allrgb, q=1, minimum                   | Tight AABB with the existing rebuild policy; Grid64 for literal `~`.                                                                              | The policy is within 1.50× of the fastest candidate in every large case and avoids 5–7× grid penalties on descending hue.                                                                               |
| a=1, allrgb, q=1, mean                      | For the intended 4096×4096 use, prefer tight AABB plus the `~` grid shortcut as a scaling precaution.                                             | This is a judgment based on the hue ranking reversal, not a claim of best aggregate timing: Grid64 has a slightly better geometric mean at the tested cap, and Grid32 a slightly better worst ratio.    |
| Other generated palettes                    | Keep a generic tree fallback available while extending grid support without RGB-lattice assumptions.                                              | The small synthetic screen favors grids in nearly all cases but cannot choose a large-image default for arbitrary generators. `c != 'allrgb'` alone is not evidence that trees will be faster.          |

Here, ordinary Euclidean growth means the main allrgb, cd=2, center-seed, fcp=inf, small-jitter settings; the limited g='e' checks support the same direction. This scope matters because a/c/q alone do not describe boundary geometry. Float64 is the measured coordinate type. The older study supplies additional metric, jitter, and representative checks, but this comparison does not establish a new default for every such combination.

The RGB lattice remains a useful specialized or explicitly selectable option for algorithm 0. It should not become the default merely because allrgb/q=0 makes it eligible. Fine mean lattices should remain out of the proposed integration. Similarly, the balanced palette tree is useful infrastructure but is not justified as the universal algorithm-0 replacement by these measurements. Adaptive rebuilding provides much less benefit than tight bounds in the profiled algorithm-1 cases, so the ordinary rebuild policy is the simpler starting point.

The most useful further speed work is now specific. For algorithm 0, establish a grid-size rule across palette size and coordinate space. For algorithm 1, address crowded buckets and full-frontier fallback before assuming a grid can safely replace the tree on arbitrary orders. A query-work budget with an exact tree fallback is a possible approach, but building or maintaining that fallback has a cost; no hybrid speedup is claimed here. Runtime work measurements would respect an opaque DSL, whereas hard-coded recognition of hue/chroma strings would not.

## Verification and reproduction

The completed [record audit](results/orders_audit.json) covers 3,524 growth records across twelve files, including 829 small growth checks with JIT bounds checking enabled, plus 29 separate tree-counter records. Every recorded growth is a complete pixel permutation and agrees with its reference paint and supplied-generator state. Matching configurations also agree across files, and all tree-counter outputs match the corresponding timing outputs. This checks the experiments' exact-output claim; it does not replace a production API test suite for a future integration.

All 29 measured production source files have identical hashes across the runs and still match the current checkout. Result headers retain the checkout, environment, source hashes, and manifest hash as run; every case record includes its complete effective configuration. Some harness metadata/formatting and manifest formatting changed between batches, so their recorded hashes are historical provenance rather than a claim that every current harness byte is unchanged. The growth transformations and index arithmetic are consistent across these batches. The environment is arm64 Python 3.12.13, NumPy 2.2.6, Numba 0.61.2, with JIT enabled. Timed runs are serial, reverse candidate order on alternate repetitions, and exclude index destruction after the returned result.

The [manifests](results/orders_2m_cases.json), [comparison harness](experiments/compare_boundary_orders.py), [tree profiler](experiments/profile_boundary_orders.py), and [integer-width wrapper](experiments/compare_boundary_tree_widths.py) make the configurations reproducible. The [table generator](experiments/summarize_boundary_orders.py) rejects incomplete studies, missing candidates/repetitions, and inconsistent outputs. It also compares matching configurations across its input files. Use fresh output paths to preserve the recorded measurements, and do not run timing jobs concurrently.

For one large algorithm-0 hue case, run from the repository root with bounds checking unset for timing:

```sh
env -u NUMBA_BOUNDSCHECK UV_CACHE_DIR=/private/tmp/vir-sand-uv-cache NUMBA_CACHE_DIR=/private/tmp/vir-sand-numba-cache uv run --no-sync python research/2026-09-06_rainbow_smoke/classic/experiments/compare_boundary_orders.py research/2026-09-06_rainbow_smoke/classic/results/orders_2m_cases.json --only a0_q0_ok_hue_up > /private/tmp/vir_order_hue_reproduction.jsonl
```

Omit `--only` for the full main large study. Substitute `orders_512_cases.json` or `orders_screen_cases.json` for either screening stage. To repeat the small growth verification, use `orders_screen_cases.json --shape 16 32` with `NUMBA_BOUNDSCHECK=1`. The additional controls and profiles run serially through:

```sh
UV_CACHE_DIR=/private/tmp/vir-sand-uv-cache NUMBA_CACHE_DIR=/private/tmp/vir-sand-numba-cache uv run --no-sync python research/2026-09-06_rainbow_smoke/classic/experiments/run_boundary_order_followups.py --output-dir /private/tmp/vir_order_followups_reproduction
```

The runner supports `--only` with the job names in its source. It enables bounds checking for verification and removes it for timing. The [complete per-case tables](order_timings.md) cover the 512×512 main screen, repeated large cases, and timing controls; the preliminary 128×256 screen and instrumented counters remain in their linked raw records.
