# Rainbow Smoke boundary algorithm performance

Created: 2026-09-06. Scope: `a=0` (`grow_by_best_neighbor_from_ordered_colors`) and `a=1` (`grow_by_best_neighborhood_representative_from_ordered_colors`). This follows the [algorithm-2 investigation](../2026-09-06_sand_circles_performance/README.md).

Follow-ups: the [lattice and grid comparison](lattice_comparison.md) benchmarks both algorithms against the implemented tight-bounds and balanced-tree backends. The [broader color-order comparison](order_comparison.md) expands the Euclidean four-neighbor evidence, including hue/chroma orders, coordinate minima, larger images, and complete candidate timing tables. The measurements below retain the September 6 baseline.

Algorithm 1 has substantial speedup potential from maintaining tighter bounding boxes when frontier representatives are removed or replaced. At 1024×2048, an exact-output prototype reduced an Oklab/knight case from 875.9 seconds to 26.9 seconds, a 32.5× improvement. Repeated 512×512 comparisons improved the slow Oklab/knight cases by 4.60–6.14× and RGB hue order with four neighbors by 2.48×. Algorithm 0's common settings improved modestly, but its unusually slow Oklab-hue-order/Linf case improved by 2.10× with tighter bounds and additional rebalancing. Maintaining bounds also has a cost: shuffled algorithm-1 cases became about 2–10% slower. These results support a selective optimization, with more work needed to choose a reliable dispatch policy.

**What each algorithm indexes.** [Algorithm 0](../../../src/vir/systems/rainbow_smoke/rainbow_smoke.py) queries the colors of painted boundary pixels, then chooses an adjacent unpainted pixel using `frontier_choice_power`. A painted pixel leaves the index when it has no unpainted neighbors. Algorithm 1 queries the representative colors of unpainted frontier pixels. Painting a pixel removes its frontier entry and changes the representatives of its remaining unpainted neighbors. Each placement can therefore cause several removals and insertions; knight connectivity gives up to eight such neighbor updates.

Both algorithms use a changing subset of pixels. Their [current k-d tree](../../../src/vir/core/structures/nearest_neighbor/kd_tree_with_labeled_points_aabb.py) rebuilds when stored entries exceed twice the active count, or storage fills. They already rebalance during growth. Their important weakness is that deletion only invalidates a node: its point continues to influence ancestor bounding boxes until the next rebuild. Queries can traverse subtrees whose bounding boxes look promising because of colors that are no longer active. Algorithm 1 continually produces these obsolete entries as representatives change.

Instrumenting algorithm 1 at 512×512, q=1, cd=2, knight neighbors, center seed, and arithmetic-mean representatives makes the difference clear:

| Order  | Current mean query visits | Visits to invalid nodes | Mean visits with tight bounds | Rebuilds, both variants |
| ------ | ------------------------: | ----------------------: | ----------------------------: | ----------------------: |
| `~`    |                      34.4 |                   37.8% |                          31.7 |                     179 |
| `ok_a` |                   1,639.9 |                   95.8% |                          74.1 |                      37 |
| `ok_b` |                   1,153.2 |                   94.7% |                          70.2 |                      41 |

For `ok_a`, the two variants have identical insertion-depth counters and the same 37 rebuilds, while query visits fall from 430 million to 19 million. The improvement comes from removing obsolete extent and empty branches from the search, without changing insertion topology. The peak live frontier has 89,636 pixels; the global rebuild ratio does not prevent individual heavily searched subtrees from accumulating obsolete entries. Shuffled growth visits far fewer nodes already, so tightening bounds saves little query work. [Knight counters](results/a1_knight_profile.jsonl).

For comparison, algorithm 0's five common orders at 128×256 had peak active boundaries of only 411–861 pixels, 82–134 rebuilds, and 17–24 node visits per query. Algorithm 1's RGB-hue case at that size visited 71.3 nodes per query, versus 32.1 with tight bounds. These smaller profiles reinforce why one strategy does not win everywhere. [Common-case counters](results/common_profile.jsonl), [algorithm-0 outlier counters](results/a0_hue_profile.jsonl).

**Controlled timings.** These are growth times, including per-image index construction and maintenance, excluding palette preparation, JIT compilation, image rendering, and equality checks. Each 512×512 value is the median of three serial repetitions, reversing variant execution order on alternate repetitions. All use `allrgb`, jitter `1e-9`, seed 0, and int64/float64. The supplied growth generator is restored before each run. Index counters were measured separately, because instrumentation changes performance.

The main algorithm-1 results are:

| Configuration                 | Order     | Current growth | Tight bounds (`refit`) | Speedup |
| ----------------------------- | --------- | -------------: | ---------------------: | ------: |
| RGB, cd=2, four neighbors     | `~`       |         0.427s |                 0.437s |   0.98× |
| RGB, cd=2, four neighbors     | `_h~`     |         1.539s |                 0.620s |   2.48× |
| RGB, cd=2, four neighbors     | ``_`C~``  |         0.417s |                 0.434s |   0.96× |
| RGB, cd=2, four neighbors     | `ok_a`    |         0.706s |                 0.518s |   1.36× |
| RGB, cd=2, four neighbors     | ``ok_`A`` |         0.753s |                 0.550s |   1.37× |
| Oklab, cd=2, knight neighbors | `~`       |         0.857s |                 0.939s |   0.91× |
| Oklab, cd=2, knight neighbors | `ok_a`    |         8.938s |                 1.455s |   6.14× |
| Oklab, cd=2, knight neighbors | `ok_b`    |         6.547s |                 1.425s |   4.60× |

These use a center seed and arithmetic-mean representatives. `q=0` selects RGB distance; `q=1` selects Oklab distance independently of the ordering string. [Four-neighbor timings](results/common_512.jsonl), [knight timings](results/a1_knight_512.jsonl).

At 1024×2048, `a=1`, `o='ok_a'`, q=1, cd=2, knight neighbors, and the same remaining settings gave 875.916 seconds for the current index and 26.932 seconds for `refit`: 32.52× faster, with identical paint and supplied generator state. This is one completed growth run per variant, with `refit` executed first, not a median. Palette preparation was 0.607 seconds and excluded from both growth values. The gain increased considerably with size in this configuration; it does not establish the speedup at 4096×4096. [Larger comparison](results/a1_knight_2m.jsonl).

Algorithm 0's common q=0/cd=2/four-neighbor/center-seed/fcp=inf cases took 0.305–0.349 seconds in the index comparison. Omitting a redundant full label-map reset improved them by 3–7%; tighter boxes and extra rebuilding offered little additional benefit. A separate experiment inlined frontier-selection helpers and specialized `fcp=±inf` to two scalar passes, preserving the original random draw and tie order. Combined with omitting the map reset, this improved the five common orders by 2–11%. Most of that is a small absolute saving, with some run-to-run variation. [Index comparison](results/common_512.jsonl), [frontier-selection comparison](results/a0_frontier_choice_512.jsonl).

At 1024×2048, the redundant map reset matters more. With the same common algorithm-0 settings, median growth over three repetitions improved from 3.210 to 2.667 seconds for `~` and from 3.313 to 2.730 seconds for descending chroma by omitting that reset alone, about 1.20–1.21×. Adding the scalar frontier choice gave 2.672 and 2.570 seconds respectively: no further benefit for `~`, and a combined 1.29× gain for descending chroma. [Larger algorithm-0 comparison](results/a0_frontier_choice_2m.jsonl).

For algorithm 0 with `o='ok_h~'`, q=0, cd=inf, four neighbors, `fcp=-inf`, and border seeds `s='b_~trbl'`, the result is more substantial:

| Variant                                | Growth | Speedup |
| -------------------------------------- | -----: | ------: |
| Current tree                           | 1.275s |   1.00× |
| Omit map reset                         | 1.271s |   1.00× |
| Track live subtree counts              | 0.772s |   1.65× |
| Tighten active bounding boxes          | 0.708s |   1.80× |
| Tighten boxes and rebuild periodically | 0.608s |   2.10× |

The shuffled control with the same other parameters took 0.312 seconds; tightening boxes alone made it about 2% slower. [Raw timings](results/a0_hue_512.jsonl).

**What the prototypes change.** [boundary_indexes.py](experiments/boundary_indexes.py) generates temporary copies of the production index. The `refit` variant adds parent links and walks upward after deletion, recomputing each ancestor's bounds from its valid point and nonempty children. It stops when a box no longer changes, and queries skip empty subtrees. Insertions and the existing rebuild trigger remain in use. It also omits the full label-map reset during rebuild: removals already clear deleted labels and rebuilding rewrites live labels. That reset is measured separately by `no_map_reset`, so its small contribution is distinguishable from better pruning.

The cheaper-looking `live_counts` variant only tracks how many valid points remain below each node and skips empty subtrees. It improved the slow knight cases by 3.35–4.56×, but tightening the actual bounds was faster. Knowing a subtree is nonempty does not remove obsolete extent from its box.

Replacing algorithm-1 representatives in place avoids generating most obsolete entries, but points then move across the existing partition geometry. Tight bounding boxes keep queries exact, while the unchanged topology can become inefficient. Adding periodic rebuilding improved this variant, but at 512×512 its 4.22–5.28× knight-case gains still fell short of plain `refit`. The experimental trigger rebuilds after `max(4096, active_count)` sets. In algorithm 0 there are no representative replacements, so `refit_inplace_adaptive` means tight bounds plus that extra rebuilding alone. The trigger is a candidate to tune, not a demonstrated optimum.

**Why the archive has much worse algorithm-1 outliers.** The filename inventory contains 74 algorithm-0 images and 159 algorithm-1 images. The longest algorithm-1 durations are 641m1.9s for `ok_b` and 530m9.7s for `ok_a`, both at 4096×4096 with q=1, cd=2, knight connectivity, arithmetic-mean representatives, and a center seed. The longest algorithm-0 duration is 42m46.1s for the Oklab-hue/Linf/border case tested above; its next-longest recorded duration is only 1m10.0s. Those historical runs motivated the controlled configurations. Filename times include preparation/rendering and can include cold compilation, so they do not establish current speedup ratios. [Inventory](results/archive_timings.jsonl), [inventory script](experiments/archive_inventory.py).

**Other opportunities and limits.** A fixed tree over the full palette is a natural fit for algorithm 2 because inserted colors never move. Algorithm 0 can also use that geometry with both activation and deactivation, but its active color set is much smaller and the dynamic tree already rebuilds. A direct RGB lattice is likewise possible for algorithm 0, but a sparse active boundary can require searching much farther through empty color cells than algorithm 2's growing set of all painted colors. The [follow-up comparison](lattice_comparison.md) measures both alternatives for algorithm 0 and tests exact bucket grids and finer representative lattices for algorithm 1.

Algorithm 1's arithmetic means and several other representatives generally lie off the original RGB lattice and change after each placement. Its exact general solution needs an index over those current representative coordinates. The measured bound maintenance applies to arbitrary coordinates and is not restricted by the previous RGB-lattice jitter guard. A dynamic balanced tree with tight active bounds is a promising longer-term design; a fixed tree over the input palette cannot directly represent moving means. The report does not compare the prototype with an independently implemented optimal dynamic tree.

The [direct-mean experiment](experiments/compare_representative_mean.py) removes neighborhood-color copies and sums directly into the representative buffer, retaining the original per-channel addition order and final division. At 512×512, q=0, cd=2, and four neighbors, it saved only about 0.5–2% beyond the same index variant across `~`, `_h~`, and `ok_a`, with matching paint and generator state. That is a small gain close to timing variation, not the main bottleneck. Maintaining running sums across placements would change addition order and can change the representative, nearest-neighbor winner, and subsequent artwork. Optimizations that accept different output deserve a separate comparison. [Mean timings](results/a1_mean_512.jsonl).

The current index also reserves storage proportional to the whole canvas, even when the live boundary is small. For one three-dimensional index at 4096×4096 with default types, its array payload is approximately 2.25 GiB before graph, palette, paint, and temporary allocations; `refit` adds a 128 MiB parent array. This is allocated array capacity, not measured resident memory. Storage proportional to the live frontier, with a separate label map and controlled growth, is another opportunity that these prototypes do not implement.

**Recommended implementation order.** Prioritize deletion-aware bounds for algorithm 1's slow structured orders and representative updates, retaining a cheaper path where maintenance costs more than it saves. Then address the exceptional algorithm-0 case with tight bounds and a measured rebalancing policy. Removing redundant map resets is a smaller shared improvement. Frontier-choice specialization is a modest algorithm-0 refinement. Production integration should preserve the smallest-label tie rule, the supplied generator's draw sequence, and representative arithmetic order, and should include a regression budget for shuffled cases.

**Correctness checks.** All completed comparisons preserved the reference paint permutation, its completeness and uniqueness, and the final state of the supplied growth generator. In addition to the timings and counter runs, [35 small growth checks](results/growth_verification.jsonl) cover ten configurations with all six neighborhood representatives, q=0/1, cd=1/2/inf, jitter 0/1e-9/0.2, multiple connectivity and seed layouts, and finite/zero/infinite frontier-choice powers. This is sampled coverage, not the full Cartesian product. [Independent index checks](results/index_verification.jsonl) exercised eight variants through 2,000 insert/replace/remove mutations each, checking 12,000 queries against exhaustive distances under all three metrics, including exact ties and arbitrary finite coordinates. They also checked label maps, active counts, and tight-bound/live-count invariants. These prototypes have not been integrated into the production index or run through its complete public-API test suite.

**Reproduction.** Experiments use the existing arm64 environment: Python 3.12.13, Numba 0.61.2, NumPy 2.2.6, JIT enabled. [Metadata](results/metadata.jsonl) records the baseline checkout and source hashes; result headers record configurations and experimental source hashes. The shared harness verifies the four production source hashes recorded by the earlier investigation before transforming source, captures actual `rainbow_smoke` inputs, and runs the original growth branch with only the selected transformation. Production files are unchanged.

Run from the repository root with its existing uv environment. Output is JSONL; redirect it to a fresh file to retain a measurement. Do not run timing jobs concurrently.

```sh
uv run python docs/research/2026-09-06_rainbow_smoke_boundary_performance/experiments/compare_boundary.py --shape 512 512 --variants baseline no_map_reset refit refit_inplace_adaptive --repeats 3
uv run python docs/research/2026-09-06_rainbow_smoke_boundary_performance/experiments/compare_boundary.py --shape 512 512 --algorithms 1 --orders '~' ok_a ok_b --q 1 --connectivity k --variants baseline no_map_reset live_counts refit refit_inplace_adaptive --repeats 3
uv run python docs/research/2026-09-06_rainbow_smoke_boundary_performance/experiments/compare_boundary.py --shape 512 512 --algorithms 0 --orders '~' 'ok_h~' --cd inf --fcp=-inf --start 'b_~trbl' --variants baseline no_map_reset live_counts refit refit_inplace_adaptive --repeats 3
uv run python docs/research/2026-09-06_rainbow_smoke_boundary_performance/experiments/compare_frontier_choice.py
uv run python docs/research/2026-09-06_rainbow_smoke_boundary_performance/experiments/compare_representative_mean.py
uv run python docs/research/2026-09-06_rainbow_smoke_boundary_performance/experiments/verify_boundary_indexes.py
uv run python docs/research/2026-09-06_rainbow_smoke_boundary_performance/experiments/verify_boundary_growth.py
```

For operation counts, add `--instrument` to `compare_boundary.py`; use an allrgb-compatible shape such as 128×256 for a quick profile. The recorded timing jobs used `UV_CACHE_DIR=/private/tmp/vir-sand-uv-cache`, `NUMBA_CACHE_DIR=/private/tmp/vir-sand-numba-cache`, and `uv run --no-sync` to use the installed environment within the sandbox.

For the larger algorithm-1 run, use `compare_boundary.py --shape 1024 2048 --algorithms 1 --orders ok_a --q 1 --connectivity k --variants refit baseline --repeats 1`; the original baseline takes roughly 15 minutes in this environment. For the larger algorithm-0 run, use ``compare_frontier_choice.py --shape 1024 2048 --orders '~' '_`C~'``. A source hash mismatch intentionally stops the harness: review the transformations against the changed source before establishing a new baseline.
