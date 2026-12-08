# Lattice and grid search for Rainbow Smoke classic algorithms

The [broader color-order comparison](order_comparison.md) extends these measurements with Euclidean four-neighbor growth, 26 algorithm-0 orders, both mean and minimum representatives, and repeated 1024×2048 comparisons. Its results inform the integration recommendations below; the original measurements in this document are retained.

Created: 2026-09-07. Part of the [Rainbow Smoke research project](../README.md). This follows the [classic-algorithm tree investigation](README.md) and compares lattice candidates against the tree implementations now available, before production integration. Production code is unchanged by this study.

**The useful distinction is between the original RGB lattice and a coarser spatial grid.** Algorithm 0 can use the RGB lattice with deletions and benefits substantially on structured color orders. Algorithm 1's default arithmetic means can be represented on finer lattices, but searching those sparse lattices is expensive. A coarse grid that retains the original coordinates and computes exact distances is a more promising option for algorithm 1. Bucketing changes how candidates are found; it does not round representative colors or change the artwork.

## Candidates and comparison method

The [comparison harness](experiments/compare_boundary_lattice.py) captures the actual palette, graph, starts, parameters, and growth-generator state prepared by `rainbow_smoke`. It clones the current [algorithm 0](../../../src/vir/systems/rainbow_smoke/best_neighbor.py) or [algorithm 1](../../../src/vir/systems/rainbow_smoke/best_neighborhood_representative.py) growth function and changes only its index construction and index operations. Representative arithmetic, frontier choice, tie behavior, and the supplied generator's draws remain the same.

| Variant    | Meaning                                                                                                                                                                          |
| ---------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `baseline` | Current dynamic AABB tree, including the already committed removal of redundant map resets.                                                                                      |
| `tight`    | The same production tree with `maintain_tight_bounds=True`; the proposed general improvement for algorithm 1.                                                                    |
| `adaptive` | Tight bounds plus the earlier experimental rebuild trigger after `max(4096, active_count)` sets.                                                                                 |
| `balanced` | The new production balanced tree over the complete palette, with activation and deactivation for algorithm 0. Moving algorithm-1 representatives cannot use this fixed geometry. |
| `lattice`  | Experimental mutable RGB lattice, with linked buckets for repeated cells and separate finer lattices where representatives require them.                                         |
| `gridN`    | Experimental uniform grid with N cells per axis, fitted to the palette's coordinate bounds. It uses the original float64 points and exact L1, L2, or Linf comparisons.           |

Both grid candidates are in [lattice_boundary_indexes.py](experiments/lattice_boundary_indexes.py). They support constant-time bucket insertion and removal, dense storage of active labels for fallback scans, and the smallest-label rule for equal computed distances. They use the committed lattice implementation's cached radius-16 metric-offset tables. The RGB lattice finishes the first occupied distance shell under a sufficient jitter bound. The coarse grid continues until a lower bound on every unvisited cell exceeds the best actual distance. If the radius limit does not certify a winner, it scans the active points exactly. An occupied bucket alone is not enough to stop a coarse-grid query.

For algorithm 1, bucketing happens after computing the representative with the existing arithmetic. For example, a representative `(0.235, 0.605, 0.855)` goes into bucket `(2, 6, 8)` in a grid with origin zero and width 0.1, but its stored coordinates remain `(0.235, 0.605, 0.855)`. Candidate distances use those coordinates. Averaging does not need to produce a lattice point, and several distinct representatives can share a bucket. When a representative changes, its stored point and bucket membership are updated. Exactness here preserves the existing floating-point coordinates and smallest-label distance-tie rule.

Each timing-table entry is the median of three serial repetitions, reversing variant order on alternate repetitions, with compilation warmed up separately. Times include per-image index construction, queries, updates, and growth; they exclude palette preparation, JIT compilation, rendering, and equality checks. Unless specified otherwise: 512×512, `allrgb`, q=0, cd=2, four neighbors, center seed, seed 0, jitter `1e-9`, int64/float64, fcp=inf for algorithm 0, and arithmetic mean for algorithm 1. Timed runs check a complete paint permutation and exact equality of paint and final supplied-generator state against the reference tree; instrumented runs compare candidate outputs and are cross-checked against the corresponding timing records. Instrumentation is separate from timings.

The environment is arm64, Python 3.12.13, NumPy 2.2.6, and Numba 0.61.2. Result headers record checkout, configuration, timestamps, and SHA-256 hashes of the harness, prototypes, and relevant production files. Runs span `6d0100c` and the subsequent documentation-only commit `e1244a0`; all eleven measured source hashes match across the records and the final working files. The older study's pinned harness and historical records remain unchanged.

## Algorithm 0: exact lattice versus both trees

The lattice wins on all five common 512×512 orders, including against the new balanced palette tree. A coarse grid is faster still for the shuffled order. These are whole-growth times, so the balanced tree's construction cost is included.

| Order     | Current dynamic | Tight AABB | Balanced palette tree | RGB lattice | Grid16 |
| --------- | --------------: | ---------: | --------------------: | ----------: | -----: |
| `~`       |          0.302s |     0.314s |                0.641s |      0.196s | 0.111s |
| `_h~`     |          0.361s |     0.370s |                0.289s |      0.070s | 0.148s |
| ``_`C~``  |          0.298s |     0.316s |                0.354s |      0.060s | 0.105s |
| `ok_a`    |          0.313s |     0.325s |                0.300s |      0.056s | 0.120s |
| ``ok_`A`` |          0.330s |     0.341s |                0.301s |      0.056s | 0.122s |

On the four structured orders, the lattice is 4.1–5.4× faster than the fastest measured tree, and 1.54× faster on `~`. The fixed balanced tree is not automatically the best tree here: algorithm 0 keeps only the live boundary, while constructing that tree processes the entire palette. [Common timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_common_512.jsonl").

The same lattice machinery works for cd=1 and cd=inf. At 512×512, L1 gives 0.205s for `~` and 0.059s for `_h~`, against 0.323s and 0.285s for the fastest measured trees. Linf gives 0.234s and 0.118s, against 0.283s and 0.290s. The jitter bound preserves shell order under each metric; all actual candidates in the winning shell still need comparison. [L1 timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a0_cd1_512.jsonl"), [Linf timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a0_cdinf_512.jsonl").

The historical hard case reverses the lattice-versus-balanced-tree ranking. With `o='ok_h~'`, cd=inf, fcp=-inf, and border seeds `s='b_~trbl'`, growth takes 1.334s with the current tree, 0.769s with tight bounds, 0.670s with adaptive rebuilding, 0.332s with the balanced palette tree, 0.669s with the RGB lattice, and 0.334s with Grid16. Thus the RGB lattice offers no material gain over the earlier adaptive-tree proposal for this case. [Outlier timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a0_hue_512.jsonl").

Coarse grids also help when the exact RGB lattice is ineligible. At q=1, Grid32 takes 0.110s for `~` and 0.120s for `ok_a`, against 0.313s and 0.287s for the fastest measured trees. This is an exact search over Oklab coordinates. [Oklab timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a0_oklab_512.jsonl").

## Algorithm 1: means need a different grid

An arithmetic mean of n RGB lattice colors lies on a lattice with channel spacing h/n before jitter. The prototype keeps one lattice per neighbor count, avoiding a single lattice based on the least common multiple of all counts. It queries each nonempty group and compares the actual winning distances. This makes the method feasible, but the extra fine-grid searches perform poorly.

| Order     | Tight AABB | Mean lattices | Grid16 | Tight / Grid16 |
| --------- | ---------: | ------------: | -----: | -------------: |
| `~`       |     0.439s |       19.683s | 0.128s |          3.44× |
| `_h~`     |     0.619s |        7.414s | 0.405s |          1.53× |
| ``_`C~``  |     0.417s |        1.946s | 0.129s |          3.23× |
| `ok_a`    |     0.505s |        2.885s | 0.252s |          2.00× |
| ``ok_`A`` |     0.530s |        3.290s | 0.283s |          1.87× |

Grid16 beats the proposed tightened tree by 1.5–3.4× here; the fine lattices are 4.7–44.8× slower than that tree. The repeated timings confirm the direction seen in the [32k-pixel screening run](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_pilot_32k.jsonl"), which used only one repetition and is not the basis of these ratios. [Common timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_common_512.jsonl").

The other representative rules favor the coarse grid too. Each cell below gives growth seconds for `~` / `_h~`, with the same remaining settings. Row labels link to the raw comparisons.

| Representative                                                                                                                                                    |    Tight AABB | Required RGB lattice |        Grid16 |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------: | -------------------: | ------------: |
| [Coordinate median](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_coordinate_median_512.jsonl")   | 0.593 / 0.771 |        1.734 / 1.196 | 0.203 / 0.611 |
| [Coordinate minimum](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_coordinate_minimum_512.jsonl") | 0.484 / 0.629 |        0.214 / 0.600 | 0.157 / 0.410 |
| [Coordinate maximum](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_coordinate_maximum_512.jsonl") | 0.478 / 0.653 |        0.238 / 0.787 | 0.157 / 0.537 |
| [Midrange](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_midrange_512.jsonl")                     | 0.488 / 0.708 |        1.592 / 1.257 | 0.165 / 0.445 |
| [Random member](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_random_member_512.jsonl")           | 0.437 / 0.588 |        0.232 / 0.656 | 0.136 / 0.459 |

Even representatives on the original lattice do not guarantee a lattice-search win: multiple frontier labels can occupy the same cell, and queries can be far from all currently represented colors.

L1 and Linf show the same distinction for arithmetic means. For `~` / `ok_a`, Grid16 takes 0.150s / 0.318s under L1 versus 0.449s / 0.585s for the tight tree; under Linf it takes 0.099s / 0.222s versus 0.412s / 0.487s. The fine mean lattices take 14.039s / 3.330s under L1 and 22.903s / 2.997s under Linf. [L1 timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_cd1_512.jsonl"), [Linf timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_cdinf_512.jsonl").

Large jitter does not prevent exact coarse-grid search. With jitter 0.2, the RGB-lattice guard rejects the cases, while the coarse grids preserve the tree's paint and generator state. Grid16 improves algorithm 0 from 0.297s to 0.110s for `~` and from 0.312s to 0.137s for `ok_a`, comparing with the current dynamic tree. It improves algorithm 1 from 0.426s to 0.125s and from 0.484s to 0.173s respectively, comparing with the proposed tight tree. [Large-jitter timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_large_jitter_512.jsonl").

## Grid resolution matters in the Oklab/knight outliers

At q=1 with knight connectivity and arithmetic means, the coarse grid is excellent for shuffled growth but does not consistently beat the tightened tree on the historical slow structured orders. Grid resolution changes the result substantially.

| Order  | Current dynamic | Tight AABB | Grid16 | Grid32 | Grid64 |
| ------ | --------------: | ---------: | -----: | -----: | -----: |
| `~`    |          0.888s |     0.988s | 0.630s | 0.331s | 0.255s |
| `ok_a` |          9.681s |     1.615s | 4.661s | 1.742s | 4.079s |
| `ok_b` |          6.875s |     1.537s | 2.810s | 1.396s | 3.126s |

The relevant comparison is against the tightened tree, not the old 6–10-second baseline. Grid32 is about 8% slower for `ok_a` and 10% faster for `ok_b`; Grid64 regresses both. [Repeated knight timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_knight_512.jsonl"). An [initial screening run](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_knight_grid8_screen_512.jsonl") also completed three repetitions for `~` and `ok_a` with Grid8 before being stopped at the start of `ok_b`; it motivated dropping that poor coarse resolution from the larger comparisons. The main table uses the subsequent complete run.

## Larger images change some decisions

At 1024×2048, the original lattice loses to the dynamic tree for shuffled algorithm 0. A coarse grid still wins. Hue-ordered growth retains a large lattice advantage.

| Algorithm 0 order | Current dynamic | Tight AABB | Balanced palette tree | RGB lattice | Grid16 | Grid32 |
| ----------------- | --------------: | ---------: | --------------------: | ----------: | -----: | -----: |
| `~`               |          2.775s |     2.800s |                9.948s |      4.435s | 1.066s | 0.927s |
| `_h~`             |          3.088s |     3.162s |                2.852s |      0.559s | 2.138s | 1.186s |

For `~`, the lattice is 1.60× slower than the current tree; Grid32 is 2.99× faster. For `_h~`, the lattice is 5.10× faster than the fastest measured tree. These measurements include the balanced tree's whole-palette construction and subsequent maintenance; they do not isolate construction time. [Larger algorithm-0 timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a0_common_2m.jsonl").

For default algorithm-1 means at that size, Grid16 is consistently faster than the tightened tree in these three cases, but the best resolution varies. The mean lattices are skipped because their bucket heads would exceed the memory cap: 800 MiB before label and point storage.

| Algorithm 1 order | Tight AABB | Grid16 | Grid32 |  Grid64 |
| ----------------- | ---------: | -----: | -----: | ------: |
| `~`               |     3.993s | 1.303s | 1.005s |  1.777s |
| `_h~`             |     6.448s | 5.641s | 7.244s | 11.027s |
| `ok_a`            |     5.053s | 3.382s | 2.633s |  3.026s |

Grid16's improvement ranges from 1.14× to 3.06×; Grid32 improves `~` by 3.97× but loses to the tree on `_h~`. [Larger mean timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_mean_2m.jsonl").

The large Oklab/knight `ok_a` case takes 25.133s with the tightened tree and 66.695s with Grid32: the grid is 2.65× slower. This compares with the new tree directly, using three repetitions each; the old unoptimized tree was not rerun at this size. [Larger knight timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_knight_2m.jsonl").

Random-member representatives show the same scaling risk for the original lattice. At 1024×2048, `~` takes 4.001s with the tight tree, 5.976s with the lattice, 1.446s with Grid16, and 1.210s with Grid32. For `_h~`, those times are 6.829s, 9.982s, 6.553s, and 6.648s respectively: the coarse-grid advantage over tight bounds has narrowed to about 3–4%. [Larger random-member timings](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a1_member_2m.jsonl").

The algorithm-0 Linf/border outlier strongly favors the balanced tree at this size. One complete comparison gave 14.302s for tight bounds, 12.410s with adaptive rebuilding, 3.563s for the balanced palette tree, 86.064s for the RGB lattice, 13.389s for Grid16, and 9.676s for Grid32. Further repetitions were stopped because the lattice's roughly 24× deficit to the balanced tree was already clear. These are single-pass observations, not medians; the raw file also retains two completed grid observations from the interrupted second pass. [Larger algorithm-0 outlier](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_a0_hue_2m.jsonl").

## Why the rankings change

Separate instrumented runs identify the work behind these timings. “Offsets” counts candidate offsets examined, including offsets outside the grid; point comparisons include any points revisited by fallback scans. Values below are means per query.

| Case                           | Index         | Offsets | Point comparisons | Point comparisons in fallback |
| ------------------------------ | ------------- | ------: | ----------------: | ----------------------------: |
| a=0, `~`, RGB/four             | Lattice       |     367 |               1.1 |                          0.02 |
| a=0, `~`, RGB/four             | Grid16        |      54 |              10.6 |                             0 |
| a=0, `ok_a`, RGB/four          | Lattice       |      29 |               1.5 |                           0.2 |
| a=1, `~`, RGB/four/mean        | Mean lattices |  20,744 |              71.6 |                          69.5 |
| a=1, `~`, RGB/four/mean        | Grid16        |      52 |              14.6 |                             0 |
| a=1, `ok_a`, Oklab/knight/mean | Grid16        |     261 |             3,712 |                             0 |
| a=1, `ok_a`, Oklab/knight/mean | Grid32        |   1,433 |               843 |                           0.8 |
| a=1, `ok_a`, Oklab/knight/mean | Grid64        |   4,196 |             6,045 |                         5,886 |

Algorithm 0's shuffled live boundary peaks at only 1,730 points out of 262,144 palette colors. The original lattice often probes hundreds of mostly empty positions to compare one or two points; coarsening trades those probes for a few more actual comparisons. In the structured `ok_a` case, about 29 offsets already find the winner, so the original lattice is much better. The arithmetic-mean lattices multiply sparse searches across finer spacings: shuffled algorithm 1 examines over 20,000 offsets per query despite a peak frontier of only 2,366 points. [Common counters](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_profiles_common_512.jsonl").

The Oklab/knight frontier peaks at 89,636 points and is highly uneven in color space. The largest queried Grid16 bucket contains 11,211 labels. Grid64 reduces that maximum to 841, but its smaller cells make the fixed-radius search cover less color-space distance: about 19% of queries then fall back to an active-point scan. This explains why merely increasing resolution can lose both the empty-space and crowded-bucket tradeoff. [Knight counters](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_profiles_knight_512.jsonl").

For algorithm 0's Linf/border outlier, the RGB lattice examines 1,551 offsets and compares 452 points per query, with 445 of those comparisons coming from fallback. Grid16 examines 188 offsets and compares 194 points, with no fallback. The bounded search radius matters here as well as shell size. [Outlier counters](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_profiles_a0_hue_512.jsonl").

## What is exactly representable, and at what cost?

| Algorithm-1 representative    | Required lattice before jitter                                            |
| ----------------------------- | ------------------------------------------------------------------------- |
| Random member                 | Original spacing h; several frontier pixels can select the same color.    |
| Coordinate minimum or maximum | Original spacing h; the three coordinates can come from different colors. |
| Coordinate median or midrange | Spacing h/2, including even-neighbor medians.                             |
| Arithmetic mean               | Spacing h/n for each possible neighbor count n.                           |

This describes q=0 RGB coordinates. A color order beginning with `ok_` does not itself change q. Oklab coordinates at q=1 do not have this RGB lattice structure. The coarse bucket grid works with either coordinate system and does not require the small-jitter shell-order guarantee.

With S palette values per channel, the prototype's dense mean lattices reserve `4 * S³ * sum(n³)` bytes for int32 bucket heads. Four-neighbor connectivity has `sum(n³)=100`; eight-neighbor connectivity has 1296. At 512×512 (S=64), those head tables alone occupy 100 MiB or 1,296 MiB respectively. At full allrgb (S=256), they occupy 6.25 GiB or 81 GiB. A common denominator would be worse: the least common multiple of 1 through 8 is 840. The research harness caps head-table allocation at 512 MiB and records ineligible cases rather than allocating them. These figures describe this dense representation; sparse cell storage was not benchmarked.

At 512×512, the tight tree has 38 MiB of retained array storage, the balanced palette tree 26.25 MiB, the mutable original lattice about 13 MiB, and Grid16 about 12.02 MiB. The four-neighbor mean lattices use about 112 MiB. These are allocated array payloads reported by the indexes after growth, not peak resident memory; they exclude graph, palette preparation, temporary construction buffers, compiler memory, and shared offset tables. Both experimental grids still reserve label/point storage proportional to the full canvas.

## Implications for the integration plan

The permuter specification will evolve into a DSL whose ordering behavior cannot generally be inferred. The user permits a special case for literal `~`. Backend selection should therefore treat every other permuter as an arbitrary order; the measured structured-order names describe experiments, not dispatch rules.

For algorithm 0's usual allrgb, Euclidean, central-seed, fcp=inf growth, the expanded evidence favors an exact coarse grid as the general path. Grids or the original lattice win all main algorithm-0 cases, and discontinuous orders expose substantial lattice and balanced-tree penalties. The balanced palette tree remains valuable for the measured border-seeded outliers, including the Linf case above. Palette eligibility alone does not predict the fastest backend across all growth parameters.

For algorithm 1, tight live AABB bounds with the existing rebuilding policy are the strongest supported general choice for large Oklab coordinate-minimum cases. Grids remain much faster for literal `~` and several chroma orders. RGB means favor grids across the expanded large sample, while Oklab means and RGB minima have mixed results. The [per-case tables and policy comparison](order_comparison.md#algorithm-1-at-10242048) distinguish measured speed advantages from conservative choices motivated by scaling; no single tree is demonstrated fastest generally for all representatives and coordinate spaces.

For literal `~`, the results support an exact coarse-grid shortcut for both algorithms within its supported coordinate and metric scope. Grid resolution still needs a rule based on known inputs such as image size and coordinate space. The experiments do not establish a universally optimal resolution or full 4096×4096 timings. The grid needs moving-point updates and multiple labels per cell for algorithm 1, while preserving the existing representative calculations.

This policy defers mutable RGB-lattice integration for algorithms 0 and 1 despite its favorable structured-order measurements. The existing append-only RGB index needs deletion support for algorithm 0, and eligibility alone does not predict its speed. The fine mean lattices do not merit production integration on this evidence. An adaptive strategy could react to measured query work without interpreting the DSL, but its monitoring, index maintenance, and switching costs have not been benchmarked.

The chosen backends can remain implementation choices within a=0 and a=1, preserving their current semantics and the planned `legacy_implementation=0` path. This research does not require a new algorithm number.

## Correctness and reproduction

The [independent verification program](experiments/verify_boundary_lattice.py), run with JIT and bounds checking enabled, checked 16,200 queries against exhaustive NumPy distances across 8,100 insert/replace/remove operations. It covered L1/L2/Linf, original and half-step lattices, four- and eight-group mean lattices, zero jitter and jitter near each sufficient bound, arbitrary bucket-grid coordinates, duplicate points, smallest-label ties, group changes, and storage invariants. Additional explicit cases exercised radius exhaustion, fallback scans, deletion of a tied winner, and empty indexes. Seventy small actual-growth runs across fourteen configurations matched the current reference paint and supplied-generator state, including all six representatives, q=0/1, cd=1/2/inf, jitter 0/1e-9/0.2, four/knight connectivity, multiple starts, and the border-seeded algorithm-0 outlier. [Verification records](../evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/classic/results/lattice_verification.jsonl").

A final record audit checked all 972 completed growth records across 22 complete comparison files and the two explicitly stopped files. It confirmed the expected repetitions for complete files, consistent measured source hashes, output equality across matching timing configurations, and all 24 instrumented outputs matching their corresponding timing records. The 972 records include screening and instrumented runs as well as the main timings.

These are research prototypes for the captured three-dimensional float64 inputs. They do not implement a complete production validation or dispatch API. The sufficient RGB-lattice jitter guard is checked before use, and palette/representative provenance is trusted in the experiment. Promotion would need the corresponding production eligibility checks. Sampling these configurations establishes the reported output matches; it does not establish the best backend for every order, seed, size, color space, or parameter combination. No independently implemented optimal dynamic balanced tree was tested.

Run from the repository root. The [serial study runner](experiments/run_boundary_lattice_study.py) lists the exact main configurations and writes separate JSONL files. Use a fresh output directory to preserve the recorded measurements:

```sh
UV_CACHE_DIR=/private/tmp/vir-sand-uv-cache NUMBA_CACHE_DIR=/private/tmp/vir-sand-numba-cache uv run --no-sync python research/2026-09-06_rainbow_smoke/classic/experiments/run_boundary_lattice_study.py --verify --output-dir /private/tmp/vir_boundary_lattice_reproduction
```

Add `--only lattice_common_512` to select a named comparison. For a custom case, run `compare_boundary_lattice.py` directly and redirect its JSONL output to a fresh file; `--instrument --repeats 1` records operation counters. The runner enables bounds checking only for verification and removes that setting for timing runs. Do not run timing jobs concurrently.
