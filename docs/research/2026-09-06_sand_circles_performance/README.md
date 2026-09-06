# Sand circles performance investigation

Created: 2026-09-06. Scope: Rainbow Smoke algorithm 2, color lookup, and color-order sensitivity.

The Rust implementation exploits the discrete RGB lattice to make nearest-color lookup cheap. Vir instead inserts colors into a general k-d tree that never rebalances during algorithm 2. Ordered inputs also produce bounding boxes that prune poorly. These differences explain both the Rust implementation's competitiveness and Vir's extreme sensitivity to color order.

An experimental RGB implementation reproduced two archived 4096×4096 images exactly. Shuffled RGB took 65.59 seconds for setup and growth; descending RGB chroma took 77.42 seconds. Their archived filename durations are 3m20.2s and 208m17.1s respectively. Production source and Git state were not changed.

**Measurements and limits.** Measurements were taken on September 6, 2026 using the existing arm64 Vir environment: Python 3.12.13, Numba 0.61.2, NumPy 2.2.6, JIT enabled, and the default int64/float64 types. [metadata.json](results/metadata.json) records the checkout commit and source hashes. Benchmarks ran serially after a small JIT warmup; they are single observations, not statistical performance estimates. Counters were collected in separate instrumented copies. The Rust source was inspected at commit `9b69be92c6be340039dfee5b46060d9ba636991f`; its checkout had no built binary, and no Rust toolchain was available. Its README's 4m30s timing was last edited in July 2017 and cannot establish a controlled Rust-versus-Numba ratio on the measurement machine.

**What Rust actually searches.** In [find_target_cell_and_frontier](https://github.com/yumichael/sand-circles/blob/9b69be92c6be340039dfee5b46060d9ba636991f/src/main.rs#L240), Rust enumerates precomputed integer RGB offsets ordered by squared Euclidean distance, probes `assigned_colors`, and stops at the first occupied color. It does not compare the new color with every painted pixel. Randomly placed colors make nearby lattice cells likely to be occupied: ignoring duplicate offsets and boundary effects, a fill fraction p suggests roughly 1/p distinct valid probes until a hit. This is a heuristic explanation of the cheap queries, not a measured Rust instruction count. Offset generation and sorting are paid once.

For pixel placement, [Frontier::extract_nearest_neighbor](https://github.com/yumichael/sand-circles/blob/9b69be92c6be340039dfee5b46060d9ba636991f/src/main.rs#L134) scans contiguous vectors of boundary pixels. The code keeps a frontier per connected region and merges regions when they meet. Thus a query initially searches a smaller region's boundary. It also implements a uniform spatial grid through `-f`; the README command omits that option, so it uses one bucket per region. The README describes approximately square-root frontier growth and an overall O(N^1.5) algorithm; that is a growth-shape assumption, not a worst-case guarantee for arbitrary frontiers. The simple integer distance loop has much less per-candidate work than following general k-d tree nodes and computing several bounding-box bounds. The size-16 command uses a 4096×4096 canvas and 32 seeds.

Numba already compiles Vir's growth loop to native code. The useful comparison is the work and memory traffic performed by each implementation. The Rust and Vir runs additionally differ in seed selection, tie handling, jitter, and supported metrics. [Rust README](https://github.com/yumichael/sand-circles/blob/9b69be92c6be340039dfee5b46060d9ba636991f/README.md#L4) supplies the historical timing.

**The principal Vir bottleneck.** [Algorithm 2](../../../src/vir/systems/rainbow_smoke/rainbow_smoke.py) creates a color tree containing every painted pixel and a coordinate tree containing the frontier. Each pixel requires a query in both trees. The color tree only receives insertions. Its [rebuild trigger](../../../src/vir/core/structures/nearest_neighbor/kd_tree_with_labeled_points_aabb.py) checks exhausted capacity or a high deleted-to-live ratio. Neither happens before algorithm 2 finishes: allocated capacity is the final pixel count, and there are no color deletions. The placed-color tree never rebuilds.

Insertion follows existing split planes without balancing. Sorted or correlated colors therefore create deeper paths than shuffled colors. Tree depth is only part of the problem: the bounding boxes of these insertion-built subtrees can contain large empty regions of color space, making nearest-neighbor pruning ineffective. Descending chroma, for example, fills outer parts of the RGB cube before its interior. Sorting by an Oklab component while measuring RGB distance produces another structured geometry. The instrumentation shows the extra work is predominantly in the color tree for these cases.

At 512×512, with a center seed, q=0, cd=2, four neighbors, and jitter 1e-9:

| Order     | Mean color insertion depth | Maximum insertion depth | Mean color query node visits | Mean frontier query node visits |
| --------- | -------------------------: | ----------------------: | ---------------------------: | ------------------------------: |
| `~`       |                       21.6 |                      44 |                         51.0 |                            43.5 |
| `_h~`     |                       35.0 |                     114 |                        114.5 |                            71.3 |
| ``_`C~``  |                       42.1 |                      88 |                        354.1 |                            21.9 |
| `ok_a`    |                       68.4 |                     187 |                        334.0 |                            43.0 |
| ``ok_`A`` |                       66.5 |                     162 |                        353.3 |                            35.2 |

Every placed-color tree above had zero rebuilds. Descending chroma needed about 92.8 million color-node visits versus 13.4 million for shuffled colors, while requiring fewer frontier-node visits. This rules out a larger pixel frontier as the main explanation for that case. [Raw counters](results/growth_instrumented.jsonl).

The `~` in `_h~` or descending-chroma order only shuffles equal primary-key values. The [lexicographic sorter](../../../src/vir/systems/rainbow_smoke/rainbow_smoke_helper.py) preserves the global hue/chroma ordering. Likewise, `o='ok_a'` chooses an ordering property; `q` independently chooses the space used for nearest-color distance. Backticks in the archived strings escape uppercase letters for case-insensitive filenames.

The archive contains 203 algorithm-2 timing filenames. Examples at 4096×4096 include 13m32.2s for center-seeded RGB hue order, 100m54.3s for center-seeded Oklab-a order with RGB distance, 118m54.9s for its descending counterpart, and 208m17.1s for descending RGB chroma with 25 seeds. Current preparation took about 12–13 seconds in the two full-size runs below; the ordering/preparation stage does not explain the archived multi-hour durations. The filename uses the notebook's total `play['time']`, which includes preparation and rendering and can include cold JIT compilation. [Parsed archive inventory](results/archive_a2_timings.json).

**A tested exact RGB specialization.** [rgb_lattice.py](experiments/rgb_lattice.py) replaces the placed-color k-d tree with a dense int32 table indexed by the original RGB lattice coordinates. It probes nearby offsets in increasing squared distance. To preserve Vir's result with jitter, it checks every occupied color on the first occupied integer-distance shell and compares the original float64 colors, including the smallest-pixel-label tie rule. If a radius-16 search finds nothing, it scans the already placed prefix exactly. It retains the existing frontier algorithm and pixel-distance query.

The prototype is specifically for `allrgb`, RGB Euclidean color distance, and the tested jitter 1e-9. Different integer distance shells cannot exchange order at that jitter: the minimum squared shell gap is at least 1/255², whereas a conservative two-candidate perturbation bound is 12J + 6J² with J=1e-9. A production dispatcher should explicitly validate this condition, the representation, metric, palette, and integer range, and fall back to the general index otherwise. Merely rounding away jitter and accepting the first integer tie would change the artwork.

The full-size prototype also omits a redundant full label-map reset during frontier rebuilds. Both images contained every color once and matched the corresponding archived RGB PNG with zero differing pixels:

| Exact archived configuration | Archived filename duration | Current preparation | Current growth | Preparation + growth |
| ---------------------------- | -------------------------: | ------------------: | -------------: | -------------------: |
| `~`, q=0, center seed        |                    3m20.2s |              12.00s |         53.59s |               65.59s |
| ``_`C~``, q=0, 25 seeds      |                  208m17.1s |              13.33s |         64.10s |               77.42s |

These are historical-versus-current timings with slightly different stage boundaries; the prototype column excludes rendering and image comparison. They should not be presented as a controlled language speedup. Exact archived image equality is independent of that timing caveat. [Full results](results/full_size.jsonl), [reproduction script](experiments/verify_full_size.py).

The shuffled full-size run averaged 16.35 offset visits per color query, including tie-shell checks and out-of-bounds offsets. Only 1,100 queries used the exact fallback, for 1.28 million total fallback point comparisons. Descending chroma averaged 7.05 offsets and used 26 fallbacks. The structured orders that hurt this particular k-d tree can work very well with discrete RGB lookup.

Controlled current-code comparisons at 512×512, excluding preparation and JIT compilation, also preserved the entire paint permutation:

| Order, q=0 | Original growth | RGB table + omitted map reset | Speedup |
| ---------- | --------------: | ----------------------------: | ------: |
| `~`        |          1.091s |                        0.347s |    3.1× |
| `_h~`      |          1.436s |                        0.390s |    3.7× |
| ``_`C~``   |          4.993s |                        0.226s |   22.1× |
| `ok_a`     |          3.936s |                        0.283s |   13.9× |
| ``ok_`A``  |          4.070s |                        0.260s |   15.6× |

[Raw timings](results/lattice_512.jsonl), [comparison script](experiments/compare_rgb.py). RGB-table runs retaining the original map reset were also tested; most of the gain in this table comes from replacing the color lookup.

**A general solution for Oklab and other color sets.** All input colors are known before painting starts. The general prototype builds a balanced color tree once, initially marks every point inactive, and activates each color only when it is placed. It maintains bounding boxes of active points along parent paths. Future colors therefore cannot be returned by a query. The geometry stays balanced independently of color order. This is implemented by `make_grow(static=True, ...)` in [benchmark.py](experiments/benchmark.py).

For q=1, at 512×512 with the same remaining parameters, the balanced-tree variant with pop-time pruning and the omitted map reset produced identical paint permutations:

| Order, q=1 | Original growth | Balanced prototype |
| ---------- | --------------: | -----------------: |
| `~`        |          1.052s |             1.366s |
| `ok_a`     |          3.663s |             0.729s |
| ``ok_`A``  |          2.184s |             0.706s |
| ``_`C~``   |          2.287s |             0.690s |

Thus the tested slow Oklab-distance orders improved by about 3–5×, while shuffled colors were slower with this general prototype. At 1024×2048, RGB hue order improved from 28.37s to 7.20s with identical paint; shuffled RGB went from 16.29s to 17.96s. Choosing the strategy by supported input case is preferable to assuming one tree strategy wins everywhere. [Oklab results](results/oklab_512.jsonl), [completed larger results](results/comparison_2m.jsonl).

The larger baseline batch's descending-chroma case did not complete; the process exited with code 139 after an interruption attempt. That unfinished experimental run contributes no timing or speedup to this report. The full-size RGB-table runs subsequently completed normally. The interrupted exit was not separately diagnosed.

**Secondary costs and priorities.** [Frontier rebuild](../../../src/vir/core/structures/nearest_neighbor/kd_tree_with_labeled_points_aabb.py) clears a label map whose length is the whole canvas, even when only a small frontier is live. Deletion already clears removed labels, and rebuilding rewrites live labels, so the full clear is redundant in the tested algorithm-2 path. Avoid it after validating the broader index's update/remove invariants. Both k-d trees also reserve arrays for the full final pixel count. At 4096×4096 with default dtypes, the two constructors reserve approximately 4.125 GiB of NumPy array payload, before the graph, colors, and other inputs. This is reserved array storage, not a measurement of resident memory; zero/empty allocations may be backed lazily.

Deletion only marks nodes invalid, leaving old bounding boxes until a rebuild. In the instrumented shuffled run, 54% of frontier query visits were to deleted nodes; hue order increased that to 81%. The nearest query also tests child bounds when pushing them onto the stack but does not recheck a queued node after a better candidate is found. Adding a pop-time bound check preserved results but was a small or inconsistent performance improvement. These are secondary targets after the color index.

Rebuilding the entire placed-color tree every 8,192 insertions helped some sorted 512×512 cases but made shuffled growth more than twice as slow. Repeated full rebuilds at a fixed interval also scale poorly. A maintained general index could instead use depth-triggered subtree rebuilding; for algorithm 2, knowing the complete color set makes the prebuilt inactive tree a particularly natural option.

Recommended implementation order: add an explicitly guarded exact RGB-lattice path for `allrgb`/q=0/cd=2; add the balanced inactive-color tree for supported general cases; then reduce frontier allocation/reset costs and tune deletion/pruning behavior. The RGB path works with Oklab-derived ordering strings when q remains 0. Oklab distance itself needs the general path. The demonstrated improvements preserve the color order, jitter, distance metric, and exact output.

## Reproduction

Run commands from the repository root using the [project environment](../../../README.md#setup). The scripts locate the checkout relative to their own files, verify the recorded source hashes, and create generated modules in a process-local temporary directory. A changed baseline requires reviewing the source transformations and provenance before rerunning. Numba JIT must be enabled.

| Script                                                 | Purpose                                               | Recorded results                                                                                        |
| ------------------------------------------------------ | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| [benchmark.py](experiments/benchmark.py)               | Shared harness and baseline operation counters        | [growth_instrumented.jsonl](results/growth_instrumented.jsonl)                                          |
| [compare_trees.py](experiments/compare_trees.py)       | Compare tree strategies                               | [comparison_512.jsonl](results/comparison_512.jsonl), [partial larger run](results/comparison_2m.jsonl) |
| [compare_rgb.py](experiments/compare_rgb.py)           | Compare RGB lattice lookup and map-reset variants     | [lattice_512.jsonl](results/lattice_512.jsonl)                                                          |
| [compare_oklab.py](experiments/compare_oklab.py)       | Compare general trees with Oklab distance             | [oklab_512.jsonl](results/oklab_512.jsonl)                                                              |
| [verify_full_size.py](experiments/verify_full_size.py) | Compare the two full-size RGB images with the archive | [full_size.jsonl](results/full_size.jsonl)                                                              |

[rgb_lattice.py](experiments/rgb_lattice.py) supplies the RGB prototype. The records retain the original measurements; script paths and command-line interfaces were adapted when this research was added to the repository. New measurements are emitted as JSON Lines on standard output, and a paint or archive mismatch produces a failing exit status. Run timing experiments serially and direct new output to a separate file.

The default comparison size is 512×512:

```sh
uv run python docs/research/2026-09-06_sand_circles_performance/experiments/compare_rgb.py
uv run python docs/research/2026-09-06_sand_circles_performance/experiments/compare_trees.py
uv run python docs/research/2026-09-06_sand_circles_performance/experiments/compare_oklab.py
```

Use `--shape HEIGHT WIDTH` to select a canvas that fits an `allrgb` palette and `--orders` to select color orders. For a quick check of the instrumented baseline:

```sh
uv run python docs/research/2026-09-06_sand_circles_performance/experiments/benchmark.py --shape 64 64 --orders '~' 'ok_a'
```

The completed cases from the larger tree comparison can be repeated with:

```sh
uv run python docs/research/2026-09-06_sand_circles_performance/experiments/compare_trees.py --shape 1024 2048 --suite large --orders '~' '_h~'
```

Full-size verification needs the two RGB PNGs named by the `archive_file` fields in [full_size.jsonl](results/full_size.jsonl). Pass their containing directory explicitly:

```sh
uv run python docs/research/2026-09-06_sand_circles_performance/experiments/verify_full_size.py --archive '/path/to/2026-08-01 native color (breaking change)'
```

The verifier checks that the references exist with the recorded dimensions before starting growth. These scripts remain investigation prototypes with the input constraints described above.
