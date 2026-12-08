# Hue bands, RGB reference points, and octrees

Created: 2026-09-07. Part of the [Rainbow Smoke research project](README.md). This study extends the earlier [classic color-order comparison](classic/order_comparison.md) to interleaved hue bands and RGB reference-point orders, with 25 random starting pixels. It measures both classic algorithms (`a=0`, `a=1`) and sand circles (`a=2`). Production code is unchanged.

## Scope and method

The main palette is `allrgb`, with Euclidean distance (`cd=2`), four neighbors (`g='f'`), jitter `1e-9`, float64 coordinates, and 25 distinct random starting pixels (`sn=25`). Both RGB (`q=0`) and Oklab (`q=1`) distance coordinates are measured. Algorithm 0 uses `fcp=inf`; algorithm 1 uses arithmetic means (`nra='a'`) and coordinate minima (`nra='mn'`); algorithm 2 uses Euclidean spatial distance (`pd=2`). Seed 0 fixes the main comparison. Starting locations are sampled without replacement by the normal palette-independent start RNG, and the harness checks their count and uniqueness.

All color indexes use int32 internal references and labels; growth and graph buffers remain int64. Algorithm 2 uses the same tight int32 AABB spatial-frontier tree for every color-index candidate. These choices differ from the previous study's primary one-center-seed, int64-tree configuration. Cross-study timing differences cannot be attributed solely to the new orders or index changes.

The [harness](experiments/compare_color_orders.py) obtains inputs from the actual `rainbow_smoke` preparation path and clones its three growth functions, replacing only the color-index operations under comparison. It times index construction plus complete growth after JIT warmup. Palette generation, color conversion, permutation, jitter, rendering, checks, and disposal of the returned color index are outside the timer. Algorithm 2's shared spatial-frontier work is inside the timer. Every completed run must use every color exactly once and match the reference's paint array and final supplied growth-generator state exactly. Raw records include all case settings, palette/start/RNG hashes, source hashes, and compilation records.

Run timing jobs serially. Small screens identify candidate failures and select larger confirmations; they do not establish the best backend at 4096×4096. No image exceeds 1024×2048 in this study.

## Order definitions

The [catalog](results/hue_order_catalog.json) contains 589 explicit specifications. They are research input transformations before jitter, implemented in [color_order_inputs.py](experiments/color_order_inputs.py). They introduce no public permuter syntax. Hue orders use the existing HSV or Oklab hue calculation, including its treatment of gray colors and shuffled tie ordering. RGB reference-point distances are computed in RGB even when growth uses Oklab distance coordinates.

| Family                       | Specifications | Definition                                                                                                                                                                              |
| ---------------------------- | -------------: | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Hue bands                    |            512 | HSV/Oklab hue × 2/3/4/6/8/12/16/32 bands × equal population/equal angle × ascending/descending × concatenation/interleaving × ordered/shuffled contents × ordered/shuffled band visits. |
| Strided sorted sequences     |             32 | Both hue coordinates and directions, with the same eight stride sizes; concatenate `sorted[offset::stride]` for successive offsets.                                                     |
| Single reference points      |             20 | Increasing/decreasing squared RGB distance from each of the eight corners, the center, and `(0.2, 0.35, 0.75)`.                                                                         |
| Interleaved corner rankings  |             16 | Two assignment rules × away/toward × binary/Gray/opposite-pair/shuffled corner visits.                                                                                                  |
| Concatenated corner controls |              4 | Nearest-corner assignment, away/toward, binary/shuffled corner visits.                                                                                                                  |
| Previous-order controls      |              5 | Literal `~`, HSV hue, Oklab hue, and both Oklab chroma directions.                                                                                                                      |

An equal-population band is a contiguous segment of the hue-sorted sequence. An equal-angle band is a fixed angular sector; those sectors can contain different numbers of colors. Interleaving takes the next unused color from band 1, band 2, and so on, then returns to band 1; exhausted bands are skipped. Shuffling band visits permutes this cycle once. Shuffling contents randomizes the sequence within each band. Descending traversal reverses the band order and its internal hue direction before any requested shuffle. This distinguishes interleaving hue regions from taking every kth element of one sorted sequence.

Nearest-corner assignment partitions the palette into eight disjoint regions, sorts each region by distance from its corner, and then schedules those lists. Full-ranking interleaving instead gives each corner a ranking of the entire palette. Each corner takes its next unused color, skipping colors already taken by another corner. Both methods emit every color once. “Away” starts near the reference point and increases distance; “toward” starts far away and decreases distance. The [semantic check](experiments/verify_color_orders.py) uses hand-constructed band and corner inputs to check these meanings independently of image comparisons.

The finite matrix crosses every listed switch; it does not enumerate every possible number of bands, angular offset, shuffle seed, or RGB reference point. Input hashes identify specifications that produce identical ordered colors. Aggregate comparisons combine such aliases rather than treating them as independent workloads.

## Candidate indexes

| Name     | Implementation                                                                                                                                                                    |
| -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Baseline | Existing dynamic AABB tree; used for algorithm 0 comparisons and small equivalence checks.                                                                                        |
| Tight    | Dynamic AABB tree maintaining live subtree bounds; algorithm 1's proposed tree.                                                                                                   |
| Balanced | Production fixed palette tree with activation/deactivation for algorithm 0 and activation for algorithm 2. Inapplicable to moving algorithm-1 representatives.                    |
| GridN    | Previous study's mutable flat grid, with N buckets per axis, actual float64 points, exact lower-bound stopping, and a full active-point fallback after the bounded search radius. |
| Lattice  | Original RGB-lattice shell search when eligible. Classic algorithms use the previous mutable research index; algorithm 2 uses the production append-only row-indexed lattice.     |
| OctreeN  | New regular bucket octree, with N leaf buckets per axis and near-first depth-first traversal.                                                                                     |
| HeapN    | The same octree with a global minimum-distance heap instead of a depth-first stack.                                                                                               |

The [octree prototype](experiments/bucket_octree.py) stores a linked list of actual points per occupied leaf and one child-occupancy byte per internal node. Empty subtrees can be skipped without visiting their leaf buckets. Insertions and removals propagate occupancy changes only while ancestors become nonempty or empty. Queries compare actual squared distances and retain the smallest label on ties. Internal nodes use the bounds of regular cubic regions, not point-fitted bounds. Both traversals prune only when the region's conservative lower bound exceeds the best actual distance found so far.

This is a tree: progressively larger occupied blocks are precisely its spatial hierarchy. An octree with bucket leaves and occupied-child traversal is a standard design; [PCL's octree documentation](https://pointclouds.org/documentation/group__octree.html) and [search tutorial](https://pointclouds.org/documentation/tutorials/octree.html) describe this family. The implementations measured here are specific prototypes, not a comparison against every possible adaptive octree or an optimized external library. Stored points must stay in the palette-fitted root cube, as these algorithms' palette colors, means, and coordinate minima do.

## Grid256 and the RGB lattice

Grid256 specifies a bucket count. The RGB lattice specifies the known discrete positions of the generated colors and a search rule that exploits them. The coarse grid fits its origin and cubic extent to the actual palette, maps points by floor-and-clamp, and retains actual distances. The lattice uses the generator's RGB spacing and a jitter bound to establish when the first occupied exact-distance shell is sufficient.

For the complete, unjittered 256×256×256 RGB palette, Grid256's cell addresses can coincide with the lattice indices: `floor(256*i/255) = i` for `i < 255`, with the last coordinate clamped to 255. Their physical bucket boundaries and stopping rules still differ. At 1024×2048, `allrgb` has 128 samples per RGB axis; the matching original lattice has 128 cells per axis. Grid256 is finer than that lattice and therefore adds empty buckets. Oklab coordinates and arithmetic-mean representatives generally do not lie on the original RGB lattice, but both remain valid inputs to Grid256 and the octrees.

Every bucket stores the actual floating-point representatives. Averaging in algorithm 1 changes a point's coordinates and bucket membership; it does not round the representative to a bucket center. That is why coarse grids and octrees retain exact distances.

## Factorial screen and scaling cohort

The [64×64 factorial screen](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_screen_64.jsonl.gz") completed 37,107 growths: all 589 specifications for each of eight algorithm/representative/coordinate configurations. Every growth matched exactly. Each configuration had 485 distinct ordered inputs after merging aliases, for 3,880 distinct workloads overall. The [summary](results/hue_screen_summary.json) preserves the aggregate statistics. These small images expose empty-cell and allocation costs disproportionately; their winners should not be used as large-image defaults.

The [selection script](experiments/select_color_order_cases.py) combined prespecified hue/corner families with the worst slowdown for each candidate and the slowest workload even with its best candidate. That produced [204 configurations](results/hue_medium_cases.json), first measured at [128×256](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_medium_32k.jsonl"), then at [512×512](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_screen_512.jsonl"). There are 200 distinct inputs in this cohort. Algorithm 0 has 63 named cases, algorithm 1 has 79 across its two representatives, and algorithm 2 has 62.

The 512×512 stage retains Grid128, the relevant proposed tree, Grid32/64, and both Octree64 traversals throughout the cohort. Grid256 appears for seven prespecified families per configuration. Additional octree leaf resolutions 32/128 appear for four families, and resolution 256 for shuffle and smooth Oklab hue. RGB classic cases also include Grid16. The [complete tables](hue_timing_tables.md) show every measured candidate, including omitted/ineligible cells; [case metadata](results/hue_512_cases.json) records the selection rules.

| Configuration     | Distinct inputs | Fastest measured candidate at 512×512                   |
| ----------------- | --------------: | ------------------------------------------------------- |
| a=0, q=0          |              28 | Lattice 21; Grid32 7.                                   |
| a=0, q=1          |              33 | Grid64 18; Grid128 15.                                  |
| a=1, mean, q=0    |              19 | Grid32 11; Grid16 4; Octree64 3; Octree32 1.            |
| a=1, mean, q=1    |              21 | Grid64 15; Octree64 5; Octree32 1.                      |
| a=1, minimum, q=0 |              20 | Lattice 11; Octree64 4; Octree32 2; Grid32 2; Grid16 1. |
| a=1, minimum, q=1 |              19 | Octree64 12; Grid64 7.                                  |
| a=2, q=0          |              29 | Lattice 29.                                             |
| a=2, q=1          |              31 | Grid128 25; Grid256 6.                                  |

These are single observations and literal winner counts, not statistical estimates of future order frequencies. Extra octree depths and Grid256 were measured on a subset, so a row's candidate set matters. No k-d tree won a case in this cohort. Octree64 beat the tight tree on every algorithm-1 input, by 1.30–2.86×, but flat grids still won many shuffled-band cases. A faster replacement for the tight tree is not automatically faster than the best grid.

| Oklab-hue order at 512×512 | Tight | Best flat grid | Octree32 | Octree64 | Heap64 |
| -------------------------- | ----: | -------------: | -------: | -------: | -----: |
| a=1, mean, q=0             | 0.770 | 0.519 (Grid16) |    0.301 |    0.345 |  0.575 |
| a=1, mean, q=1             | 0.726 | 0.609 (Grid32) |    0.247 |    0.253 |  0.379 |
| a=1, minimum, q=0          | 0.745 | 0.955 (Grid16) |    0.422 |    0.484 |  1.056 |
| a=1, minimum, q=1          | 0.787 | 0.720 (Grid32) |    0.345 |    0.332 |  0.569 |

For algorithm 0, finer buckets help some orders but hurt others. With q=1, smooth Oklab hue takes 0.096s with Grid128 versus 0.105s with Grid64. Interleaving eight equal-population Oklab hue bands while shuffling their contents takes 0.160s with Grid128 versus 0.109s with Grid64. With q=0, that shuffled-band case takes 1.084s with Grid128, 0.239s with Grid64, 0.122s with Grid32, and 0.127s with the lattice. It is the actual ordered stream and evolving active set that matter, not the fact that the order mentions hue.

Algorithm 2 needs its own measurements. It keeps every painted color, so bucket populations grow with the image rather than tracking just the boundary. The original RGB lattice wins all 29 q=0 inputs here. For q=1, Grid128/256 are substantially better candidates than the smaller resolutions used in the earlier classic study. Thus the a=0 recommendation cannot simply be transferred to sand circles.

## Large confirmations

The [combined large measurements](results/hue_large_measurements.json) cover 40 configurations at 1024×2048. Seven shuffled configurations have three observations per candidate; the remaining configurations have one observation, with two additional repetitions for four key comparisons. The [complete tables](hue_timing_tables.md) mark single observations with a dagger and preserve every measured candidate. Individual values, ranges, repetition counts, and source logs are retained in the combined JSON.

The [initial run](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_confirm_2m_initial.jsonl") completed seven configurations before it was stopped during algorithm-2 Oklab/Grid32 growth. No timing is assigned to that interrupted growth. The [interruption record](results/hue_large_interruption.json) and [continuation](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_confirm_2m_continuation.jsonl") document the reduced matrix: algorithm 2 retains the relevant finer grids, and repetitions concentrate on the important comparisons. Completed observations from the initial run remain part of the evidence.

### Algorithm 0

In RGB distance coordinates, interleaved sorted bands and corner rankings often favor the lattice, while shuffling band contents makes a coarse grid more competitive. These are single observations except the shuffled control, which has three repetitions.

| q=0 order                                            | Balanced | Baseline | Grid32 | Grid64 | Grid128 | Octree64 | Lattice |
| ---------------------------------------------------- | -------: | -------: | -----: | -----: | ------: | -------: | ------: |
| Shuffle                                              |   11.145 |    3.331 |  1.213 |  1.554 |   4.757 |    3.192 |   2.978 |
| Oklab hue                                            |    3.180 |    5.501 |  1.916 |  1.532 |   1.652 |    2.376 |   1.234 |
| Eight HSV population bands, sorted/interleaved       |    5.014 |    2.969 |  1.230 |  1.009 |   1.700 |    2.315 |   1.003 |
| Eight Oklab angular bands, both shuffles/interleaved |   10.173 |    3.289 |  1.153 |  1.325 |   3.738 |    2.995 |   2.141 |
| Nearest-corner regions, away/interleaved             |    4.596 |    3.738 |  1.927 |  1.335 |   1.356 |    2.757 |   0.869 |
| Full corner rankings, toward/interleaved             |    5.409 |    3.450 |  1.865 |  1.351 |   1.500 |    2.842 |   0.926 |

With a Grid32 shortcut for literal `~`, using the lattice for the remaining five orders gives a geometric-mean slowdown of 1.11× and a worst slowdown of 1.86× relative to each row's fastest candidate. Using Grid64 gives 1.21× and 1.54×; Grid32 gives 1.43× and 2.22×. The lattice has the stronger average on this hue/corner-heavy sample, while Grid64 has the smaller worst penalty. Neither is an order-independent guarantee. The larger 512×512 cohort and the earlier study remain relevant when choosing how much weight to give arbitrary discontinuous orders.

For q=1, Grid128 wins all six large orders, including the shuffled control where its 1.479s and Grid64's 1.514s are close. This changes the resolution recommendation from the preceding Grid64-only comparison. For eight interleaved HSV bands, the repeated comparison gives 1.168s with Grid128, 1.479s with Grid64, 2.500s with Octree64, and 5.131s with the balanced palette tree. For nearest-corner regions, Grid128 takes 1.245s versus 1.901s with Grid64. The finer grid is useful here even though it was not the best fixed resolution across the whole 512×512 cohort.

### Algorithm 1

The large hue cases favor the octree strongly. The following table distinguishes repeated comparisons from single observations; “best flat grid” means the fastest measured flat-grid candidate in that configuration, before the separately bounded fine-grid probes.

| Representative and coordinates, Oklab hue |  Tight |   Best flat grid | Octree32 | Octree64 | Octree128 |
| ----------------------------------------- | -----: | ---------------: | -------: | -------: | --------: |
| Mean, q=0                                 |  9.592 |  13.744 (Grid16) |    2.946 |    3.296 |    3.619† |
| Minimum, q=0                              | 9.201† | 24.567† (Grid16) |   4.635† |   4.578† |    5.187† |
| Mean, q=1                                 | 9.272† | 13.801† (Grid64) |   4.107† |   2.411† |    2.417† |
| Minimum, q=1                              |  9.758 | 20.484† (Grid64) |    7.881 |    3.881 |    3.444† |

Unmarked entries are medians of three observations; † marks one observation. RGB means give a repeated 3.26× speedup over the tight tree and 4.67× over Grid16 with Octree32. Oklab minima give a repeated 2.51× speedup over the tight tree with Octree64. Leaf resolution matters: Octree32 was competitive at 512×512 but is 2.03× slower than Octree64 on the repeated large Oklab-minimum case. A good octree depth should not be inferred solely from small images.

Shuffled band contents still favor grids. With RGB means and eight interleaved Oklab angular bands with both shuffles, Grid32 takes 1.454s, Octree32 2.903s, Octree64 3.170s, and the tight tree 4.698s. With Oklab means, the same order takes 1.934s with Grid64 versus 2.924s with Octree64 and 5.019s with the tight tree. These arbitrary transformed orders are not the literal `~` shortcut, so a general implementation still faces a real tradeoff.

Corner orders add a different stress case. With coordinate minima and eight full corner rankings interleaved toward their corners, q=0 takes 6.667s with Octree32, 10.468s with the tight tree, and 26.117s with the best measured grid. For q=1, Octree64 takes 5.551s, the tight tree 10.884s, and Grid64 16.353s. These are single observations. Their sizeable differences make the corner construction a useful test beyond conventional hue/chroma sorting.

### Algorithm 2

The production RGB lattice wins all six q=0 large cases. Depending on the order, it takes 3.27–4.33s; the balanced palette tree takes 6.40–12.85s. In the shuffled control, which has three observations, Grid32 takes 50.984s, Grid128 5.972s, the balanced tree 12.852s, and the lattice 4.279s. A small fixed grid becomes costly when it retains millions of colors. This differs fundamentally from the classic boundary indexes' active-set sizes.

For q=1, Grid256 wins all six configurations in the main large matrix. Its 4.42–8.19s range compares with 7.07–25.54s for Grid128 and 6.35–14.47s for the balanced tree. The repeated full-corner-ranking comparison gives 4.514s with Grid256, 8.368s with Grid128, and 7.658s with the balanced tree. Grid256 is therefore a serious candidate for sand circles in Oklab coordinates, even though those coordinates are not the RGB lattice.

The main matrix's Octree64 can suffer from large leaf populations in this workload. Separate probes compare Octree128/256 and Heap256 before drawing a conclusion about the octree family at this size.

## Fine-grid limits and octree depth

The [bounded probes](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_bounded_2m.jsonl") contain 15 configurations: eleven completed and four reached the 60-second growth-phase limit. The [runner](experiments/run_bounded_color_cases.py) limits wall time after the growth-start event, which includes subsequent verification and event delivery; a censored run has no measured growth time. A [short control](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_bounded_control.jsonl") first verified that the runner records a completed reference and stops its slower child process. Compressed per-case logs preserve completed observations and the interrupted state.

| Large probe                           | Observed time or outcome                     |
| ------------------------------------- | -------------------------------------------- |
| a=0, shuffled RGB, Grid256            | 31.234s; Grid32's repeated median is 1.213s. |
| a=0, shuffled Oklab, Grid256          | 3.601s; Grid128's repeated median is 1.479s. |
| a=1, RGB means, Oklab hue, Grid128    | Censored at the 60-second phase limit.       |
| a=1, RGB minima, Oklab hue, Grid128   | Censored at the 60-second phase limit.       |
| a=1, RGB minima, Oklab hue, lattice   | Censored at the 60-second phase limit.       |
| a=1, Oklab means, Oklab hue, Grid128  | 54.588s.                                     |
| a=1, Oklab minima, Oklab hue, Grid128 | 51.982s.                                     |
| a=1, Oklab minima, Oklab hue, Grid256 | Censored at the 60-second phase limit.       |

For shuffled algorithm-1 inputs, Grid128 took 4.142s with RGB means and 4.395s with RGB minima, slower than the main Grid32 observations. In Oklab coordinates it took 1.306s with means and 3.301s with minima, improving on the main Grid64 medians of 1.885s and 3.830s. These Grid128 probes are single observations, so the smaller difference for minima deserves confirmation before fixing a long-term resolution policy.

Finer octrees improve algorithm 2 too, but the tested Grid256 still wins these allrgb comparisons. Each additional octree entry below is a single observation; the corner Grid256 value is a three-observation median.

| a=2, q=1 order                          | Octree128 | Octree256 | Heap256 | Grid256 |
| --------------------------------------- | --------: | --------: | ------: | ------: |
| Shuffle                                 |    12.308 |     8.865 |  10.338 |   8.190 |
| Oklab hue                               |     6.219 |     6.129 |   6.934 |   4.826 |
| Full corner rankings toward the corners |     6.527 |     5.992 |   6.905 |   4.514 |

This supports a fine grid for allrgb sand circles in Oklab space at the tested size. It does not establish that every octree implementation loses, or that Octree64 alone was a fair representative of finer bucket sizes.

![Measured grid-resolution scaling for three contrasting workloads](results/hue_grid_scaling.png)

The [plot](experiments/plot_color_order_scaling.py) shows measured observations only, with logarithmic time axes. Large repeated entries use medians; other entries are single observations. Censored/unmeasured points are omitted. The optimum resolution changes with both the algorithm and the active-point distribution.

## What the counters explain

The [14 separate 512×512 profiles](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_profiles_512.jsonl") check output equality while counting queries, candidates, grid offsets, fallback scans, octree visits, occupancy updates, and queue size. Their times are excluded from the timing comparison. “Offsets” counts attempted grid offsets, including positions rejected as outside the grid. Fallback comparisons are included in total point comparisons.

| Workload and candidate                 | Offsets/query | Actual points/query | Fallback queries | Octree nodes/query |
| -------------------------------------- | ------------: | ------------------: | ---------------: | -----------------: |
| a=0, shuffled RGB, Grid32              |        102.61 |                6.43 |            0.00% |                  — |
| a=0, shuffled RGB, Grid128             |       1831.03 |                4.94 |            1.31% |                  — |
| a=0, shuffled RGB, Grid256             |       7640.50 |              292.16 |           16.13% |                  — |
| a=0, shuffled RGB, Octree64            |             — |                2.59 |                — |              19.35 |
| a=1, RGB means, Oklab hue, Grid32      |       1667.76 |              792.80 |            6.31% |                  — |
| a=1, RGB means, Oklab hue, Grid128     |       2960.88 |             2809.04 |           15.22% |                  — |
| a=1, RGB means, Oklab hue, Octree64    |             — |                6.61 |                — |              28.38 |
| a=1, Oklab minima, Oklab hue, Grid128  |       2155.32 |             1561.91 |           10.46% |                  — |
| a=1, Oklab minima, Oklab hue, Octree64 |             — |               33.02 |                — |              24.88 |
| a=2, shuffled Oklab, Grid32            |         15.11 |              902.59 |            0.00% |                  — |
| a=2, shuffled Oklab, Grid128           |         38.33 |               35.96 |            0.00% |                  — |
| a=2, shuffled Oklab, Grid256           |        111.25 |                9.97 |            0.03% |                  — |
| a=2, shuffled Oklab, Octree256         |             — |                4.65 |                — |              21.16 |

Algorithm 0's shuffled RGB boundary peaks at 4,189 points in these profiles. Fine grids spend most of their work looking through empty positions, and Grid256 sometimes abandons its bounded shell search and scans the active set. Skipping empty subtrees reduces that search, but octree traversal and maintenance still cost more than a well-sized Grid32 on this workload.

Algorithm 1's RGB-mean hue frontier peaks at 38,359 points. Grid128's fallback alone accounts for 2805.37 of its 2809.04 point comparisons per query. The problem is not primarily crowded buckets: the largest queried bucket contains only twelve points. The bounded search fails to certify a nearest point and scans a much larger frontier. The octree can navigate occupied regions and finish the same exact query without that global scan. Oklab minima also have populated buckets, but fine-grid fallback still accounts for almost all of Grid128's comparisons in the profiled hue case.

Algorithm 2 has all 262,144 colors active by completion. With Oklab coordinates, Grid32's largest queried bucket contains 1,176 points; its cost is candidate scanning rather than empty-space search. Grid256 reduces those scans substantially. Even with unjittered RGB, a fixed Grid32 has eight palette points per bucket at 512×512 and 64 at 1024×2048. Both the number of queries and the possible bucket population grow, explaining why a small fixed grid scales poorly for the accumulating color index.

Best-first traversal reduces some search work but pays for queue maintenance. For the RGB-mean hue case, Heap64 visits 23.48 nodes and 4.95 points per query, versus 28.38 and 6.61 for depth-first Octree64. Its peak queue has 455 entries versus 41, and its measured growth is slower. Fewer point comparisons alone do not imply a faster implementation.

Grid128's dense int32 heads occupy 8 MiB; Grid256's occupy 64 MiB. The octree adds an occupancy byte per internal node: about 0.286 MiB at depth 7 and 2.286 MiB at depth 8. These are head/mask costs, not total index memory. Full array inventories are in every growth record; they describe retained array storage, not peak process RSS or shared-buffer ownership.

## Other palettes and random seeds

The [64 synthetic-palette configurations](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_palettes_32k.jsonl") use 128×256 images with 25 random starts. They include uniform random RGB, a thin palette with constant blue before jitter, eight compact RGB clusters, and a constant palette before jitter. Algorithm 0 and algorithm 2 cover all four; algorithm 1 covers the thin and clustered cases with both representatives. The orders are shuffle, eight interleaved HSV population bands, and interleaved full corner rankings; constant palettes need only the shuffled control.

These controls support keeping a general fallback distinct from the allrgb choices. The balanced palette tree wins all six clustered-palette algorithm-2 cases. For Oklab distance and interleaved hue bands, it takes 0.0599s versus 0.2077s with Grid128 and 0.1995s with Octree64. Uniform and thin palettes often favor grids instead. Octree64 beats the tight tree in all 24 algorithm-1 thin/cluster controls, but Heap64 wins two clustered Oklab cases. For example, Oklab means with interleaved hue bands take 0.0417s with Heap64, 0.0524s with Octree64, and 0.0585s with the tight tree. Best-first traversal therefore has useful counterexamples even though depth-first is stronger in the main allrgb sample.

The [sixteen seed checks](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/hue_seeds_512.jsonl") repeat the shuffled/interleaved Oklab-band workload at 512×512 with seeds 1 and 2. These change starts, jitter, tie ordering, and independent order shuffles together. They preserve the main distinctions: Grid32 wins the RGB algorithm-1 cases, Grid64 wins the Oklab algorithm-1 cases, and the lattice wins RGB algorithm 2. Algorithm-0 RGB changes from a close grid/lattice contest to lattice wins for these seeds, so small differences should not be treated as universal ordering laws.

## Recommendation for the next integration step

These recommendations concern the measured `cd=2`, `g='f'`, 25-random-start setting. They require no interpretation of an arbitrary permuter DSL; only literal `~` receives an order-based shortcut.

| Case                  | Recommendation supported by this study                                                                                                                                                                                                                                                                                                     |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| a=0, allrgb, q=0      | Keep the RGB lattice as a strong eligible option. At two million pixels, `~` → Grid32 and other orders → Grid64 has a smaller worst measured penalty than the lattice policy; the lattice policy has the better average on this hue/corner-heavy sample. Choose that tradeoff explicitly rather than declaring either universally fastest. |
| a=0, allrgb, q=1      | Promote Grid128 into the large-image path. Grid64 remains competitive at 512×512; the best resolution changes with size.                                                                                                                                                                                                                   |
| a=1, mean or minimum  | Use the mutable octree as the leading replacement candidate for the tight tree. Keep a grid shortcut for literal `~`: Grid32 for RGB, and test Grid128 for large Oklab images. Arbitrary shuffled-band orders can still favor grids, so this is a more robust general path rather than a claim to win every order.                         |
| a=1 octree resolution | Compare 32/64 leaves per axis for RGB and 64/128 for Oklab at the tested large size. The optimal resolution depends on representatives and size; a fixed small-image winner is insufficient.                                                                                                                                               |
| a=2, allrgb, q=0      | Use the production RGB lattice when its geometry and jitter checks permit it, across the tested orders.                                                                                                                                                                                                                                    |
| a=2, allrgb, q=1      | Use Grid256 as the leading large-image candidate; it beats the balanced tree and the tested fine octrees on these allrgb orders.                                                                                                                                                                                                           |
| a=2, other palettes   | Retain the balanced palette tree as a general fallback. The clustered controls directly contradict a universal grid/octree recommendation.                                                                                                                                                                                                 |

The octree and mutable grids remain research prototypes. These results change which implementations deserve integration; they do not change the public `a` algorithms or implement the pending integration. The 4096×4096 target is still unmeasured: larger frontiers and denser buckets can change the best resolution again. A sensible next full-size check compares neighboring resolutions for the selected index family, rather than repeating every known slow candidate.

## Verification and reproduction

The [audit](results/hue_audit.json) checks 42,003 successful growth records, cross-run equality for identical inputs, independence of starting locations from the order/algorithm, current measured-source hashes, and input manifests. It records the whitespace-only formatting change to the initial verification manifest. Standalone checks cover 16,212 exhaustive nearest-neighbor comparisons with Numba bounds checking, linked-list/mask invariants through updates and deletions, empty indexes, ties, queue growth, and fourteen hand-constructed order cases. No production source or Git state was changed.

Run from the repository root using the checked-in manifests, which specify the actual selections. Timing and instrumented runs must be separate and serial. Use fresh output paths for reproductions. The complete factorial log is compressed JSONL; the summary tools read it directly.

```sh
export UV_CACHE_DIR=/private/tmp/vir-sand-uv-cache
export NUMBA_CACHE_DIR=/private/tmp/vir-sand-numba-cache
uv run --no-sync python research/2026-09-06_rainbow_smoke/experiments/compare_color_orders.py research/2026-09-06_rainbow_smoke/results/hue_512_cases.json > /private/tmp/hue_512_reproduction.jsonl
uv run --no-sync python research/2026-09-06_rainbow_smoke/experiments/compare_color_orders.py research/2026-09-06_rainbow_smoke/results/hue_large_continuation_cases.json > /private/tmp/hue_large_reproduction.jsonl
uv run --no-sync python research/2026-09-06_rainbow_smoke/experiments/run_bounded_color_cases.py research/2026-09-06_rainbow_smoke/results/hue_bounded_selected_cases.json /private/tmp/hue_bounded_reproduction --limit 60 > /private/tmp/hue_bounded_reproduction.jsonl
NUMBA_BOUNDSCHECK=1 uv run --no-sync python research/2026-09-06_rainbow_smoke/experiments/verify_bucket_octree.py
```

Add `--only CASE_ID` to the main harness for a focused reproduction, `--instrument` for separate counter runs, or `--inputs-only` to inspect palette/start hashes without growing an image. The source hashes and per-case records identify the exact implementations and inputs behind each result.
