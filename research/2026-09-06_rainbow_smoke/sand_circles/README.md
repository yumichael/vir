# Sand circles performance investigation

For 25 random starts, a wider hue/corner order matrix, Grid128/256, and octrees, see the [cross-algorithm extension](../hue_bands_and_octrees.md).

For the separate index over 2D pixel locations, see the [spatial-frontier study](pixel_frontier.md), which uses 24 random starts and assesses future non-square canvases conceptually.

Created: 2026-09-06. Part of the [Rainbow Smoke research project](../README.md). Scope: sand circles (`a=2`), color lookup, and color-order sensitivity.

The Rust implementation exploits the discrete RGB lattice to make nearest-color lookup cheap. Vir instead inserts colors into a general k-d tree that never rebalances during algorithm 2. Ordered inputs also produce bounding boxes that prune poorly. These differences explain both the Rust implementation's competitiveness and Vir's extreme sensitivity to color order.

An experimental RGB implementation reproduced two archived 4096×4096 images exactly. Shuffled RGB took 65.59 seconds for setup and growth; descending RGB chroma took 77.42 seconds. Their archived filename durations are 3m20.2s and 208m17.1s respectively. Production source and Git state were not changed.

For choosing between the proposed solutions, a direct 512×512 comparison found the RGB lattice 1.95–4.53× faster than the prebuilt balanced color tree across all five orders and cd=1, 2, and inf. At 1024×2048, the shuffled and descending-chroma cases improved by 4.04–5.15×. Both candidates used the same frontier pruning and map-reset options, and every paint permutation matched. The larger speedups against the current insertion-built tree measure improvement over the existing implementation.

**Measurements and limits.** Measurements were taken on September 6, 2026 using the existing arm64 Vir environment: Python 3.12.13, Numba 0.61.2, NumPy 2.2.6, JIT enabled, and the default int64/float64 types. [metadata.json](results/metadata.json) records the checkout commit and source hashes. Benchmarks ran serially after a small JIT warmup; they are single observations, not statistical performance estimates. Counters were collected in separate instrumented copies. The Rust source was inspected at commit `9b69be92c6be340039dfee5b46060d9ba636991f`; its checkout had no built binary, and no Rust toolchain was available. Its README's 4m30s timing was last edited in July 2017 and cannot establish a controlled Rust-versus-Numba ratio on the measurement machine.

**What Rust actually searches.** In [find_target_cell_and_frontier](https://github.com/yumichael/sand-circles/blob/9b69be92c6be340039dfee5b46060d9ba636991f/src/main.rs#L240), Rust enumerates precomputed integer RGB offsets ordered by squared Euclidean distance, probes `assigned_colors`, and stops at the first occupied color. It does not compare the new color with every painted pixel. Randomly placed colors make nearby lattice cells likely to be occupied: ignoring duplicate offsets and boundary effects, a fill fraction p suggests roughly 1/p distinct valid probes until a hit. This is a heuristic explanation of the cheap queries, not a measured Rust instruction count. Offset generation and sorting are paid once.

For pixel placement, [Frontier::extract_nearest_neighbor](https://github.com/yumichael/sand-circles/blob/9b69be92c6be340039dfee5b46060d9ba636991f/src/main.rs#L134) scans contiguous vectors of boundary pixels. The code keeps a frontier per connected region and merges regions when they meet. Thus a query initially searches a smaller region's boundary. It also implements a uniform spatial grid through `-f`; the README command omits that option, so it uses one bucket per region. The README describes approximately square-root frontier growth and an overall O(N^1.5) algorithm; that is a growth-shape assumption, not a worst-case guarantee for arbitrary frontiers. The simple integer distance loop has much less per-candidate work than following general k-d tree nodes and computing several bounding-box bounds. The size-16 command uses a 4096×4096 canvas and 32 seeds.

Numba already compiles Vir's growth loop to native code. The useful comparison is the work and memory traffic performed by each implementation. The Rust and Vir runs additionally differ in seed selection, tie handling, jitter, and supported metrics. [Rust README](https://github.com/yumichael/sand-circles/blob/9b69be92c6be340039dfee5b46060d9ba636991f/README.md#L4) supplies the historical timing.

**The principal Vir bottleneck.** [Algorithm 2](../implementations/early_baseline/rainbow_smoke.py) creates a color tree containing every painted pixel and a coordinate tree containing the frontier. Each pixel requires a query in both trees. The color tree only receives insertions. Its [rebuild trigger](../implementations/early_baseline/kd_tree_with_labeled_points_aabb.py) checks exhausted capacity or a high deleted-to-live ratio. Neither happens before algorithm 2 finishes: allocated capacity is the final pixel count, and there are no color deletions. The placed-color tree never rebuilds.

Insertion follows existing split planes without balancing. Sorted or correlated colors therefore create deeper paths than shuffled colors. Tree depth is only part of the problem: the bounding boxes of these insertion-built subtrees can contain large empty regions of color space, making nearest-neighbor pruning ineffective. Descending chroma, for example, fills outer parts of the RGB cube before its interior. Sorting by an Oklab component while measuring RGB distance produces another structured geometry. The instrumentation shows the extra work is predominantly in the color tree for these cases.

At 512×512, with a center seed, q=0, cd=2, four neighbors, and jitter 1e-9:

| Order     | Mean color insertion depth | Maximum insertion depth | Mean color query node visits | Mean frontier query node visits |
| --------- | -------------------------: | ----------------------: | ---------------------------: | ------------------------------: |
| `~`       |                       21.6 |                      44 |                         51.0 |                            43.5 |
| `_h~`     |                       35.0 |                     114 |                        114.5 |                            71.3 |
| ``_`C~``  |                       42.1 |                      88 |                        354.1 |                            21.9 |
| `ok_a`    |                       68.4 |                     187 |                        334.0 |                            43.0 |
| ``ok_`A`` |                       66.5 |                     162 |                        353.3 |                            35.2 |

Every placed-color tree above had zero rebuilds. Descending chroma needed about 92.8 million color-node visits versus 13.4 million for shuffled colors, while requiring fewer frontier-node visits. This rules out a larger pixel frontier as the main explanation for that case. [Raw counters](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/growth_instrumented.jsonl").

The `~` in `_h~` or descending-chroma order only shuffles equal primary-key values. The [lexicographic sorter](../implementations/early_baseline/rainbow_smoke_helper.py) preserves the global hue/chroma ordering. Likewise, `o='ok_a'` chooses an ordering property; `q` independently chooses the space used for nearest-color distance. Backticks in the archived strings escape uppercase letters for case-insensitive filenames.

The archive contains 203 algorithm-2 timing filenames. Examples at 4096×4096 include 13m32.2s for center-seeded RGB hue order, 100m54.3s for center-seeded Oklab-a order with RGB distance, 118m54.9s for its descending counterpart, and 208m17.1s for descending RGB chroma with 25 seeds. Current preparation took about 12–13 seconds in the two full-size runs below; the ordering/preparation stage does not explain the archived multi-hour durations. The filename uses the notebook's total `play['time']`, which includes preparation and rendering and can include cold JIT compilation. [Parsed archive inventory](results/archive_a2_timings.json).

**A tested exact RGB specialization.** [rgb_lattice.py](experiments/rgb_lattice.py) replaces the placed-color k-d tree with a dense int32 table indexed by the original RGB lattice coordinates. It probes nearby offsets in increasing distance under the selected metric, using squared distance for Euclidean queries. To preserve Vir's result with jitter, it checks every occupied color on the first occupied integer-distance shell and compares the original float64 colors, including the smallest-pixel-label tie rule. If a radius-16 search under that metric finds nothing, it scans the already placed prefix exactly. It retains the existing frontier algorithm and pixel-distance query.

The prototype supports `allrgb`, q=0, and cd=1, 2, or inf, with a conservative jitter guard for each metric. The following full-size measurements use cd=2 and jitter 1e-9. Different Euclidean integer-distance shells cannot exchange order at that jitter: the minimum squared shell gap is at least 1/255², whereas a conservative two-candidate perturbation bound is 12J + 6J² with J=1e-9. The caller must supply the stated palette, representation, and jitter amplitude; the factory does not infer those properties from arbitrary input arrays. A production dispatcher should validate these properties and the integer range, and fall back to the general index otherwise. Merely rounding away jitter and accepting the first integer tie would change the artwork.

The full-size prototype also omits a redundant full label-map reset during frontier rebuilds. Both images contained every color once and matched the corresponding archived RGB PNG with zero differing pixels:

| Exact archived configuration | Archived filename duration | Current preparation | Current growth | Preparation + growth |
| ---------------------------- | -------------------------: | ------------------: | -------------: | -------------------: |
| `~`, q=0, center seed        |                    3m20.2s |              12.00s |         53.59s |               65.59s |
| ``_`C~``, q=0, 25 seeds      |                  208m17.1s |              13.33s |         64.10s |               77.42s |

These are historical-versus-current timings with slightly different stage boundaries; the prototype column excludes rendering and image comparison. They should not be presented as a controlled language speedup. Exact archived image equality is independent of that timing caveat. [Full results](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/full_size.jsonl"), [reproduction script](experiments/verify_full_size.py).

The shuffled full-size run averaged 16.35 offset visits per color query, including tie-shell checks and out-of-bounds offsets. Only 1,100 queries used the exact fallback, for 1.28 million total fallback point comparisons. Descending chroma averaged 7.05 offsets and used 26 fallbacks. The structured orders that hurt this particular k-d tree can work very well with discrete RGB lookup.

The RGB table is itself a spatial index: the query enumerates nearby addresses in precomputed distance order, with constant-time occupancy lookup at each address. Its scan length depends on how far away the nearest placed color is. Shuffling is not required for short searches. A color order can keep the next query beside an already processed region even while most of the RGB cube is empty, as the ordered cases' low probe counts demonstrate.

Controlled current-code comparisons at 512×512, excluding preparation and JIT compilation, also preserved the entire paint permutation:

| Order, q=0 | Original growth | RGB table + omitted map reset | Speedup |
| ---------- | --------------: | ----------------------------: | ------: |
| `~`        |          1.091s |                        0.347s |    3.1× |
| `_h~`      |          1.436s |                        0.390s |    3.7× |
| ``_`C~``   |          4.993s |                        0.226s |   22.1× |
| `ok_a`     |          3.936s |                        0.283s |   13.9× |
| ``ok_`A``  |          4.070s |                        0.260s |   15.6× |

[Raw timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/lattice_512.jsonl"), [comparison script](experiments/compare_rgb.py). RGB-table runs retaining the original map reset were also tested; most of the gain in this table comes from replacing the color lookup.

**Manhattan and Chebyshev color distance.** The metric extension orders offsets by `abs(dr) + abs(dg) + abs(db)` for cd=1 and `max(abs(dr), abs(dg), abs(db))` for cd=inf, and uses that same metric for actual jittered-distance comparisons. Both searches remain exact under their jitter bounds. A positive integer-radius shell contains 4r² + 2 points for cd=1 and 24r² + 2 for cd=inf, before clipping to the palette. Their radius-1 shells therefore contain only 6 and 26 neighbors. Euclidean shell counts vary with radius: radius √2 has 12 points, and radius √14 has 48.

A follow-up 512×512 comparison used the same five orders, q=0, four pixel neighbors, center seed, pixel distance 2, jitter 1e-9, and seed 0. Both variants retain the original frontier map reset, so this comparison isolates replacing the color index. These are median growth times from three repetitions, alternating variant order and excluding preparation and JIT compilation:

| cd  | Order     | Current tree | RGB lattice | Speedup | Mean grid offsets |
| --- | --------- | -----------: | ----------: | ------: | ----------------: |
| 1   | `~`       |       1.353s |      0.392s |    3.5× |             17.57 |
| 1   | `_h~`     |       1.514s |      0.383s |    4.0× |              7.55 |
| 1   | ``_`C~``  |       7.558s |      0.253s |   29.9× |              7.39 |
| 1   | `ok_a`    |       5.152s |      0.321s |   16.1× |              7.02 |
| 1   | ``ok_`A`` |       6.104s |      0.279s |   21.9× |              7.00 |
| inf | `~`       |       1.136s |      0.417s |    2.7× |             40.08 |
| inf | `_h~`     |       1.319s |      0.399s |    3.3× |             27.90 |
| inf | ``_`C~``  |       5.357s |      0.288s |   18.6× |             29.18 |
| inf | `ok_a`    |       3.854s |      0.295s |   13.0× |             27.14 |
| inf | ``ok_`A`` |       4.450s |      0.310s |   14.3× |             27.00 |

Grid offsets include empty cells and out-of-bounds checks; fallback comparisons are recorded separately. The batch also reran cd=2 after the extension. All 90 growth runs preserved the baseline's complete paint permutation. The larger cd=inf shell increases query work, but the observed 27–40 offsets per query are still cheap enough to improve every tested order. These speedups compare with Vir's current tree. The direct balanced-tree comparison below measures the additional gain from specializing the index. [Raw timings and source hashes](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/lattice_metrics_512.jsonl"), [comparison script](experiments/compare_rgb_metrics.py).

The jitter bounds are more permissive for these metrics. Let h be the normalized channel spacing and let each point's component jitter lie in [0, J), as in Vir. The change in a point-to-query difference is at most J per coordinate, so its L1 distance changes by at most 3J and its Linf distance by at most J. Consecutive integer shells are h apart. Sufficient conditions to keep the first occupied shell nearest are therefore 6J < h for cd=1 and 2J < h for cd=inf. Both also preserve recovery of the original lattice coordinates by rounding. At full 8-bit spacing h=1/255, the thresholds are approximately 0.000653595 and 0.001960784 respectively. They are conservative sufficient bounds; the implementation subtracts a small floating-point margin from the shell gap.

Zero-jitter 64×64 growth checks matched all five orders under all three metrics. A separate full 8-bit grid check compared 6,885 queries with exhaustive distances, using sparse and clustered points, palette boundaries, and randomized pixel labels. Every query matched, including J=0.0005 for cd=1 and J=0.0015 for cd=inf. It also exercised fallback searches and rejected amplitudes outside the prototype's guard. These larger-jitter checks validate query correctness; their timings are not used as growth benchmarks. [Zero-jitter results](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/lattice_metrics_zero_jitter_64.jsonl"), [exhaustive query checks](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/lattice_metric_queries.jsonl"), [query verification script](experiments/verify_rgb_metric_queries.py).

**A general solution for Oklab and other color sets.** All input colors are known before painting starts. The general prototype builds a balanced color tree once, initially marks every point inactive, and activates each color only when it is placed. It maintains bounding boxes of active points along parent paths. Future colors therefore cannot be returned by a query. The geometry stays balanced independently of color order. This is implemented by `make_grow(static=True, ...)` in [benchmark.py](experiments/benchmark.py).

For q=1, at 512×512 with the same remaining parameters, the balanced-tree variant with pop-time pruning and the omitted map reset produced identical paint permutations:

| Order, q=1 | Original growth | Balanced prototype |
| ---------- | --------------: | -----------------: |
| `~`        |          1.052s |             1.366s |
| `ok_a`     |          3.663s |             0.729s |
| ``ok_`A``  |          2.184s |             0.706s |
| ``_`C~``   |          2.287s |             0.690s |

Thus the tested slow Oklab-distance orders improved by about 3–5×, while shuffled colors were slower with this general prototype. At 1024×2048, RGB hue order improved from 28.37s to 7.20s with identical paint; shuffled RGB went from 16.29s to 17.96s. Choosing the strategy by supported input case is preferable to assuming one tree strategy wins everywhere. [Oklab results](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/oklab_512.jsonl"), [completed larger results](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/comparison_2m.jsonl").

The larger baseline batch's descending-chroma case did not complete; the process exited with code 139 after an interruption attempt. That unfinished experimental run contributes no timing or speedup to this report. The full-size RGB-table runs subsequently completed normally. The interrupted exit was not separately diagnosed.

**Balanced color tree versus RGB lattice.** The relevant comparison for choosing between the proposed solutions uses `make_grow(static=True, pop_prune=True, map_reset=False)` against the lattice with the same frontier options. Both use Euclidean pop-time pruning for the pixel frontier and omit its full-map reset. The balanced candidate's color pop-time pruning applies to cd=2; its cd=1 and cd=inf queries use the existing metric-specific AABB traversal. This compares the proposed implementations, including their index allocations and updates.

These 512×512 measurements use allrgb/q=0, jitter 1e-9, center seed, four pixel neighbors, pixel distance 2, and seed 0. Times are medians of three repetitions with alternating variant order. Per-image index construction, including the balanced build, is timed along with growth. Common palette preparation, JIT compilation, and the reusable lattice-offset precomputation are excluded.

| cd  | Order     | Balanced tree | RGB lattice | Lattice speedup |
| --- | --------- | ------------: | ----------: | --------------: |
| 1   | `~`       |        1.608s |      0.355s |           4.53× |
| 1   | `_h~`     |        0.775s |      0.371s |           2.09× |
| 1   | ``_`C~``  |        0.772s |      0.226s |           3.42× |
| 1   | `ok_a`    |        0.761s |      0.301s |           2.52× |
| 1   | ``ok_`A`` |        0.701s |      0.246s |           2.85× |
| 2   | `~`       |        1.484s |      0.354s |           4.19× |
| 2   | `_h~`     |        0.753s |      0.386s |           1.95× |
| 2   | ``_`C~``  |        0.686s |      0.222s |           3.09× |
| 2   | `ok_a`    |        0.678s |      0.284s |           2.39× |
| 2   | ``ok_`A`` |        0.660s |      0.259s |           2.55× |
| inf | `~`       |        1.489s |      0.389s |           3.83× |
| inf | `_h~`     |        0.759s |      0.380s |           2.00× |
| inf | ``_`C~``  |        0.769s |      0.260s |           2.95× |
| inf | `ok_a`    |        0.676s |      0.264s |           2.56× |
| inf | ``ok_`A`` |        0.703s |      0.284s |           2.47× |

All 90 growth runs produced identical paint permutations. The lattice retained an additional 1.95–4.53× advantage over the balanced candidate. The earlier large improvements on ordered inputs combine avoiding the current tree's degeneration with the additional benefit of direct RGB lookup; they are not the speedup over the balanced proposal. [Direct comparison records](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/balanced_rgb_512.jsonl").

At 1024×2048, with the same remaining settings and three repetitions, the shuffled and descending-chroma cases retained or increased this advantage:

| cd  | Order    | Balanced tree | RGB lattice | Lattice speedup |
| --- | -------- | ------------: | ----------: | --------------: |
| 1   | `~`      |       20.744s |      4.027s |           5.15× |
| 1   | ``_`C~`` |       10.281s |      2.306s |           4.46× |
| 2   | `~`      |       18.342s |      3.998s |           4.59× |
| 2   | ``_`C~`` |        9.232s |      2.286s |           4.04× |
| inf | `~`      |       19.154s |      4.492s |           4.26× |
| inf | ``_`C~`` |       10.157s |      2.513s |           4.04× |

All 36 larger growth runs also matched, giving 126 matching runs across the two sizes. The lattice remains the faster measured candidate for these supported RGB configurations. Balancing removes the insertion-order problem but still requires building the tree, traversing it for each color query, and updating active bounds along ancestor paths; the lattice uses direct table updates and short local searches. The general balanced candidate also supports color sets outside this lattice specialization. [Larger direct comparison records](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/balanced_rgb_2m.jsonl").

**Secondary costs and priorities.** [Frontier rebuild](../implementations/early_baseline/kd_tree_with_labeled_points_aabb.py) clears a label map whose length is the whole canvas, even when only a small frontier is live. Deletion already clears removed labels, and rebuilding rewrites live labels, so the full clear is redundant in the tested algorithm-2 path. Avoid it after validating the broader index's update/remove invariants. Both k-d trees also reserve arrays for the full final pixel count. At 4096×4096 with default dtypes, the two constructors reserve approximately 4.125 GiB of NumPy array payload, before the graph, colors, and other inputs. This is reserved array storage, not a measurement of resident memory; zero/empty allocations may be backed lazily.

Deletion only marks nodes invalid, leaving old bounding boxes until a rebuild. In the instrumented shuffled run, 54% of frontier query visits were to deleted nodes; hue order increased that to 81%. The nearest query also tests child bounds when pushing them onto the stack but does not recheck a queued node after a better candidate is found. Adding a pop-time bound check preserved results but was a small or inconsistent performance improvement. These are secondary targets after the color index.

Rebuilding the entire placed-color tree every 8,192 insertions helped some sorted 512×512 cases but made shuffled growth more than twice as slow. Repeated full rebuilds at a fixed interval also scale poorly. A maintained general index could instead use depth-triggered subtree rebuilding; for algorithm 2, knowing the complete color set makes the prebuilt inactive tree a particularly natural option.

Recommended implementation order: add an explicitly guarded exact RGB-lattice path for `allrgb`/q=0 with cd=1, 2, or inf; add the balanced inactive-color tree for supported general cases; then reduce frontier allocation/reset costs and tune deletion/pruning behavior. The RGB path works with Oklab-derived ordering strings when q remains 0. Oklab distance itself needs the general path. The demonstrated improvements preserve the color order, jitter, distance metric, and exact output.

## Reproduction

Run commands from the repository root using the [project environment](../../../README.md#setup). The scripts locate the checkout relative to their own files, transform the [independent early baseline](../implementations/README.md), and create generated modules in a process-local temporary directory. Record the current environment for new measurements. Enable Numba JIT for timing runs; the project's [candidate checks](../checks/README.md) also support Python execution.

| Script                                                                       | Purpose                                                   | Recorded results                                                                                                                                                                                                                                                                                                                     |
| ---------------------------------------------------------------------------- | --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [benchmark.py](experiments/benchmark.py)                                     | Shared harness and baseline operation counters            | [growth_instrumented.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/growth_instrumented.jsonl")                                                                                                                                                                      |
| [compare_trees.py](experiments/compare_trees.py)                             | Compare tree strategies                                   | [comparison_512.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/comparison_512.jsonl"), [partial larger run](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/comparison_2m.jsonl")                            |
| [compare_rgb.py](experiments/compare_rgb.py)                                 | Compare RGB lattice lookup and map-reset variants         | [lattice_512.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/lattice_512.jsonl")                                                                                                                                                                                      |
| [compare_rgb_metrics.py](experiments/compare_rgb_metrics.py)                 | Compare cd=1, 2, and inf with identical frontier behavior | [lattice_metrics_512.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/lattice_metrics_512.jsonl"), [zero-jitter checks](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/lattice_metrics_zero_jitter_64.jsonl") |
| [compare_rgb_metrics.py --tree balanced](experiments/compare_rgb_metrics.py) | Compare the proposed balanced tree with RGB lattice       | [balanced_rgb_512.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/balanced_rgb_512.jsonl"), [balanced_rgb_2m.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/balanced_rgb_2m.jsonl")                   |
| [verify_rgb_metric_queries.py](experiments/verify_rgb_metric_queries.py)     | Compare full 8-bit grid queries with exhaustive distances | [lattice_metric_queries.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/lattice_metric_queries.jsonl")                                                                                                                                                                |
| [compare_oklab.py](experiments/compare_oklab.py)                             | Compare general trees with Oklab distance                 | [oklab_512.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/oklab_512.jsonl")                                                                                                                                                                                          |
| [verify_full_size.py](experiments/verify_full_size.py)                       | Compare the two full-size RGB images with the archive     | [full_size.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/full_size.jsonl")                                                                                                                                                                                          |

[rgb_lattice.py](experiments/rgb_lattice.py) supplies the RGB prototype. The records retain the original measurements; script paths and command-line interfaces were adapted when this research was added to the repository. New measurements are emitted as JSON Lines on standard output, and a paint or archive mismatch produces a failing exit status. Run timing experiments serially and direct new output to a separate file.

The default comparison size is 512×512:

```sh
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_rgb.py
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_rgb_metrics.py
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_trees.py
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_oklab.py
```

Use `--shape HEIGHT WIDTH` to select a canvas that fits an `allrgb` palette and `--orders` to select color orders. For a quick check of the instrumented baseline:

```sh
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/benchmark.py --shape 64 64 --orders '~' 'ok_a'
```

The metric comparison accepts `--metrics 1 2 inf`, `--repeats N`, and `--jitter J`. Its default is three repetitions at jitter 1e-9. Reproduce the additional correctness checks with:

```sh
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_rgb_metrics.py --shape 64 64 --jitter 0 --repeats 1
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/verify_rgb_metric_queries.py
```

Select `--tree balanced --optimized-frontier` for the direct comparison between the proposed solutions. The frontier flag enables Euclidean pop-time pruning and removes full-map resets in both candidates:

```sh
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_rgb_metrics.py --tree balanced --optimized-frontier
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_rgb_metrics.py --tree balanced --optimized-frontier --shape 1024 2048 --orders '~' '_`C~'
```

The completed cases from the larger tree comparison can be repeated with:

```sh
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/compare_trees.py --shape 1024 2048 --suite large --orders '~' '_h~'
```

Full-size verification needs the two RGB PNGs named by the `archive_file` fields in [full_size.jsonl](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/sand_circles/results/full_size.jsonl"). Pass their containing directory explicitly:

```sh
uv run python research/2026-09-06_rainbow_smoke/sand_circles/experiments/verify_full_size.py --archive '/path/to/2026-08-01 native color (breaking change)'
```

The verifier checks that the references exist with the recorded dimensions before starting growth. These scripts remain investigation prototypes with the input constraints described above.
