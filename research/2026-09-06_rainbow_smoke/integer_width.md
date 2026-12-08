# Production integer-width comparison

Measurements completed September 28, 2026. All 335 growths, including 171 at 4096×4096, matched exactly; no worker reached a time or memory cap.

This study measures the current production Rainbow Smoke indexes with int32 and int64 address/label storage. It uses Python 3.14.7, NumPy 2.5.3, Numba 0.67.0, and llvmlite 0.49.0 on macOS arm64. Floating coordinates stay float64. Existing production defaults remain unchanged during the study.

## Implementation and scope

The user explicitly chose to parameterize production indexes instead of keeping another research copy. The [runner](experiments/integer_width.py) imports production directly and records hashes of the production sources, itself, `pyproject.toml`, and `uv.lock` before running. It rejects source changes between jobs. Result metadata also records the starting Git commit and actual dependency versions. Historical experiment snapshots remain untouched; reproducing this study requires matching its recorded production source. Dependency versions are observations rather than a separately pinned environment.

The measured implementation is preserved in commit `5f6f3dac9cdb80dbcea5f528678c40c5784b8412` ("Rainbow smoke: Add int32/int64 switch and researched comparison"). All 101 source-file hashes in each of the six batch manifests match that commit exactly. Measurements used the then-uncommitted dtype implementation, so the starting HEAD recorded in the manifests identifies its base commit; use the commit above to retrieve the measured code. Markdown reports are outside the source-hash scope.

Factories for color grids, adaptive buckets, live hierarchies, guarded migration, and the canvas occupancy/packed scan now accept `count_type`. Nested indexes and fallback storage use the requested type. The RGB lattice's dense cell tables follow its existing `count_type` argument. Fixed-palette and dynamic trees already had configurable signed storage. Runtime bindings accept an internal `index_type` override; the public `int` behavior is unchanged.

The coordinated int32 variant builds the same graph through its existing generic production factory using the production neighborhood definitions. Public canvas preparation retains its existing dtype. Making the public `int` parameter govern every index and graph remains a separate API/default decision. Backend selection stays fixed within each comparison; re-ranking the complete backend portfolio at int64 is outside this study.

The comparison concerns index storage and its resulting compiled code. It does not force every arithmetic expression into the storage dtype: Numba may promote scalar operations, work counters remain int64, traversal records containing cubic pixel distances remain int64, packed comparison keys remain int64, and occupancy masks and fixed offset tables keep their existing widths. The canvas index's 4096-per-dimension limit remains.

| Variant   | Color indexes and fallbacks                                                                  | Pixel index      | Graph and growth buffers |
| --------- | -------------------------------------------------------------------------------------------- | ---------------- | ------------------------ |
| `current` | Existing choices: compact indexes int32; direct mutable trees follow the public integer type | Existing choices | int64                    |
| `index32` | int32                                                                                        | int32            | int64                    |
| `int32`   | int32                                                                                        | int32            | int32                    |
| `int64`   | int64                                                                                        | int64            | int64                    |
| `color64` | int64                                                                                        | int32            | int64                    |
| `pixel64` | int32                                                                                        | int64            | int64                    |

All signed index arrays are widened where the factory controls storage. Fixed-size bit encodings retain their required representation. A grid migration cannot silently revert to int32.

## Method

The runner declares workloads before timing, runs a single worker at a time, alternates candidate order between cases, and emits incremental JSON records. Each worker prepares one workload, compiles the exact selected growth specialization on a small canvas, runs it again to estimate first-call excess, then measures repeated complete growths with fresh paint arrays and identical RNG state. Hot growth includes index construction and any migration inside the growth function. Palette preparation, selection, graph construction, and compilation are reported separately; image encoding and file writing are excluded. The total-computation field includes the measured preparation and selection calls, which may themselves include first-use compilation, so it is not a fully warmed public-API measurement.

First-call excess is a practical estimate for the growth specialization, not compiler instrumentation or the entire first-image delay. Factory setup, query-template preparation, imports, and canvas-builder compilation occur outside that measurement. A second integer width creates another compiled specialization when requested; merely making a factory configurable does not eagerly compile both widths.

Matched comparisons require identical prepared-color hashes, normalized paint hashes, placed-color hashes, and final growth-generator state, plus NumPy/Numba random-stream continuation. Tree pivot randomness is seeded before each growth. The placed-color hash uses floating search coordinates; exact paint equality on the shared input ordering also establishes identical rendered RGB assignments. Width changes may alter storage, not color geometry or random choices. Peak RSS is the whole isolated worker's high-water mark, including preparation, JIT, and post-run hashing. Each worker has a wall-time cap and a 16 GiB RSS guard; capped workers remain explicit censored records.

Primary cases use allrgb, 24 seeded random starts, four-neighbor connectivity, jitter of 1e-9, RGB/Oklab coordinates, and Euclidean color distance. Algorithm 0 uses its default `fcp=inf`; algorithm 1 includes means, minima, and maxima. Pixel distance is Euclidean except for the explicit L3 case. Carryover cases include eight neighbors, non-Euclidean distances, and arbitrary palettes. Two explicit index choices cover storage routes independently of the selector. They are labeled forced diagnostics, not recommended dispatch outcomes.

The ordinary orders use production `get_color_reorder`: `~`, Oklab hue with shuffled secondary key (`ok_h~`), and descending Oklab chroma with shuffled secondary key (`ok_C~`). The custom hue stride sorts by Oklab hue, splits that sequence into 24 near-equal bands, and interleaves their rows, appending any unequal tails. The corner stride partitions allrgb by nearest RGB corner, orders each equal-size partition by distance to its corner, then interleaves the eight partitions. Arbitrary palettes are uniform samples within eight tight clumps, a diagonal line, 64 repeated random colors, and a constant color. Repeated/constant cases use zero jitter so their exact duplicates survive preparation.

Commands accept explicit case lists, widths, repetition counts, and fresh output paths. `--list` prints the workload declarations. Use `--bits 6` for 512×512, `--bits 7` for 1024×2048, and `--bits 8` for 4096×4096.

```sh
uv run python research/2026-09-06_rainbow_smoke/experiments/integer_width.py --list
uv run python research/2026-09-06_rainbow_smoke/experiments/integer_width.py --bits 7 --variants index32,int64 --repeats 2 --output /tmp/integer_width_screen.jsonl
```

## Results

The [1024×2048 screen](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_screen.jsonl") completed 132 growths across 33 cases and two storage variants. Widening only the indexes, while keeping graph/growth storage int64, had a median runtime ratio of 1.078: 7.8% slower. Ratios ranged from 0.997 to 1.163. The [512×512 pilot](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_pilot.jsonl") added 32 exact growths across four cases and four variants. All comparisons matched paint, placed colors, the supplied generator state, and NumPy/Numba continuations; neither batch hit a resource cap.

The [4096×4096 sweep](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_full.jsonl") completed all 144 growths: 24 cases × three variants × two repeats. Every output and random-stream continuation matched; no worker reached a cap. Relative to current storage, int64 was 8.0% slower at the median, with ratios from 0.991 to 1.179. In 21 of 24 cases, both int64 repeats were slower than both current-storage repeats. Coordinated int32 was 1.2% faster at the median, with observed changes from 8.5% faster to 5.0% slower. Those small mixed effects do not establish a universally faster whole-path dtype.

Median hot growth times in seconds:

| Full-resolution case                            | Current | Coordinated int32 |  int64 |
| ----------------------------------------------- | ------: | ----------------: | -----: |
| a=0, RGB, shuffle                               |   11.64 |             11.55 |  13.19 |
| a=0, Oklab, hue                                 |    9.31 |              9.37 |  10.29 |
| a=0, Oklab, descending chroma                   |   11.19 |             11.75 |  13.05 |
| a=1, RGB, shuffle, mean                         |   12.76 |             12.36 |  13.45 |
| a=1, Oklab, hue, mean                           |   19.36 |             19.38 |  19.82 |
| a=1, Oklab, descending chroma, mean             |   14.54 |             14.30 |  15.73 |
| a=1, RGB, shuffle, min                          |   13.04 |             12.55 |  13.80 |
| a=1, Oklab, hue, min                            |   39.69 |             37.02 |  39.32 |
| a=1, Oklab, descending chroma, min              |   31.33 |             30.91 |  36.46 |
| a=1, RGB, shuffle, max                          |   15.64 |             15.18 |  16.97 |
| a=1, Oklab, hue, max                            |   39.57 |             38.08 |  39.97 |
| a=1, Oklab, descending chroma, max              |   26.20 |             25.78 |  28.25 |
| a=2, RGB, shuffle                               |   38.54 |             38.41 |  38.56 |
| a=2, Oklab, hue                                 |   10.74 |             10.73 |  11.44 |
| a=2, Oklab, descending chroma                   |   13.97 |             14.25 |  15.19 |
| a=0, RGB, interleaved hue                       |   10.23 |              9.90 |  11.04 |
| a=1, Oklab, interleaved hue, min                |   30.80 |             31.87 |  36.31 |
| a=2, RGB, interleaved corners                   |    8.61 |              8.32 |   9.41 |
| a=0, clumps                                     |   32.69 |             32.12 |  34.57 |
| a=1, line, min                                  |  157.59 |            155.98 | 172.26 |
| a=2, constant                                   |   59.82 |             60.17 |  68.74 |
| a=0, RGB, shuffle, 8 neighbors                  |   11.97 |             10.95 |  12.81 |
| a=1, Oklab, descending chroma, min, 8 neighbors |   51.51 |             51.12 |  56.05 |
| a=2, Oklab, hue, 8 neighbors                    |   11.29 |             11.26 |  11.85 |

The [fresh-seed minimum confirmation](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_confirmation.jsonl") gives 43.25 seconds currently, 42.60 with coordinated int32, and 45.27 with int64. Its coordinated-int32 gain shrinks from 6.7% to 1.5%. The [eight-neighbor confirmation](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_eight_confirmation.jsonl") retains a clearer algorithm-0 gain: 6.6%, following 8.5% in the initial sweep. These confirmations use seed 1873 instead of 591.

The [algorithm-2 attribution](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/integer_width_attribution.jsonl"), also on seed 1873, measures three repeats per variant. RGB shuffle takes 35.56 seconds currently, 35.44 when only the color lattice is widened, 35.95 when only the canvas index is widened, 36.14 with coordinated int32, and 36.45 with int64 throughout. Neither isolated widening reveals a substantial speed win on this workload; its small width effects contrast with the 15% int64 penalty on the initial constant-color case.

The [complete timing tables](integer_width_timing_tables.md) retain repeat ranges, first-call excess, peak RSS, and links to every workload/source manifest. The [identity and source audit](results/integer_width_summary.json) reports no mismatched outputs or changed source hashes across all six batches. Existing defaults remain unchanged.

Background activity is uncontrolled; the runner records load averages alongside each repeat. These are paired timings on this machine and environment, not a universal statement that narrower integers always execute faster. Repeat ranges matter when interpreting small differences.

## First-call cost and memory

The full-resolution workers measured these growth first-call excesses, in seconds. Each range spans the relevant selected paths in the main sweep; the methodological exclusions above apply.

| Path                       |   Current | Coordinated int32 |     int64 |
| -------------------------- | --------: | ----------------: | --------: |
| Classic guarded grids      | 6.95–7.78 |         7.09–7.65 | 6.63–8.35 |
| Classic adaptive indexes   | 4.69–5.11 |         4.81–5.02 | 4.57–4.85 |
| Algorithm 2, RGB lattice   | 2.34–2.35 |         2.50–2.65 | 2.28–2.43 |
| Algorithm 2, guarded grids | 7.58–7.61 |         9.20–9.36 | 7.23–7.33 |
| Algorithm 2, fixed tree    |      3.11 |              3.64 |      2.99 |

Coordinated int32 adds roughly 1.6–1.8 seconds of first-call cost for the measured algorithm-2 grid paths. That matters for a one-off render even when its hot growth is almost tied. Main-sweep whole-worker peak RSS ranges were 2.68–4.62 GiB for current storage, 2.69–4.29 GiB for coordinated int32, and 2.79–4.97 GiB for int64. Preparation can dominate that peak, so these ranges do not isolate index memory savings.

### Storage accounting

At 4096×4096, one full-size signed array uses 64 MiB in int32 or 128 MiB in int64. The four-neighbor graph's neighbor table and count array use 320/640 MiB; the eight-neighbor graph uses 576/1,152 MiB. Paint adds 64/128 MiB, and algorithm 0's separate neighbor-count array adds another 64/128 MiB. These are reserved payload sizes, independent of allocator and process-RSS noise; untouched pages in an `np.empty` allocation need not become resident.

The pixel scan's four full-size signed arrays use 256/512 MiB, while its occupancy bitsets remain unchanged. The full RGB lattice's four signed tables also use 256/512 MiB when counts and labels share a width. A plain color grid's five label-sized signed arrays use 320/640 MiB, plus its bucket-head table: Grid64 adds 1/2 MiB, Grid128 adds 8/16 MiB, Grid256 adds 64/128 MiB, and Grid512 adds 512/1,024 MiB. Float coordinates, migration overlap, compact-palette tables, and hierarchy allocations are additional costs. These storage differences do not imply an equivalent proportional change in whole-worker peak RSS or runtime.

## Recommendation

Keep int32 as the default signed storage for the optimized indexes at currently supported image sizes. The full-size comparison finds a material typical int64 cost and no reliable speed advantage for widening; the smaller screen reaches the same broad conclusion. Parameterized factories make int64 available for explicit use and future capacity work without keeping another implementation copy.

Retain the current graph/growth defaults pending a deliberate public-API decision. Coordinated int32 offers a small median hot-growth gain, occasional regressions, and a measurable extra first-call cost on algorithm-2 grids. Eight-neighbor algorithm 0 is the clearest tested opportunity, with 6.6–8.5% gains across two seeds; that is evidence for considering a targeted change, not for tuning a collection of dtype heuristics to this cohort.

If the public `int` parameter later becomes the single requested storage width, use it consistently through the graph, growth buffers, indexes, and fallbacks, while retaining the fixed-width representations described above. That requires choosing its default deliberately: wiring today's int64 default directly into every optimized index would introduce the measured slowdown. This experiment adds the factory capability and internal override while preserving the existing public policy and capacity errors.

## Verification

Tests exercise both widths under insertion, removal, updates, exact ties, hierarchy pool growth, duplicate compaction, and forced migration into every backup family. Complete growth comparisons cover algorithms 0/1/2 and both widths; existing golden fixtures remain unchanged. Both `uv run poe test` and `uv run poe test-jit` report 1,708 passed, 718 skipped, and 19 deselected. The final compiled pass ran after timing. Maintained type checking reports zero errors, warnings, or notes; Ruff, Markdown, Prettier, and whitespace checks are clean.
