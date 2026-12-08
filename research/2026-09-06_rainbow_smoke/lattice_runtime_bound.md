# Aggregate work of the expanding RGB lattice

This is a deterministic work analysis for the prototype in [expanding_rgb_lattice.py](experiments/expanding_rgb_lattice.py), developed during the [adversarial runtime investigation](runtime_adversaries.md). It uses the actual query-then-activate sequence of sand circles (`a=2`). It makes no probabilistic assumption about the ordering. Initial full-size timing and operation-count checks are complete; the statement bounds color-index work rather than the complete image renderer's elapsed time.

## Conditions

There is at most one prepared point per cell of an integer RGB lattice with side length `S`. The current implementation admits power-of-two sides from 2 through 256, uses float64, and validates its existing nonnegative jitter bound. That bound preserves the ordering of distinct nominal distance shells; actual jittered distances and label ties still decide within a shell. The current prototype preserves the frozen constructor's validation.

Start with a nonempty active subset. Every remaining point is queried at most once and activated immediately after its query, and active points are never removed. The [sand circles growth loop](implementations/rainbow_smoke/closest_pixel_to_best.py) has exactly this membership pattern: its canvas decision determines the new label but does not change which previous color rows are active. The 24 initial points do not require color queries. These conditions do not describe classic algorithm 0's removals or algorithm 1's moving representatives.

Write `M = S³` for the number of available lattice cells. For a full allrgb palette, the number of input points is also `M`. The analysis allows any ordering, any initial active subset, and every jitter realization admitted by the constructor.

## Packing lemma

For each queried point `i`, let `r_i` be the distance in the integer lattice to its nearest previously activated point, before jitter. Fix a radius `r`. The points whose queries have `r_i > r` are pairwise more than `r` apart: the earlier of any two is already active when the later point is queried.

For Euclidean distance, partition the lattice into cubes of at most

```text
w(r) = 1 + floor(sqrt(floor(r² / 3)))
```

cells per axis. The largest distance between two cells in the same cube is at most `r`, so each cube contains at most one of these query points. Consequently,

```text
K(r) = number of queries with r_i > r
     ≤ min(number of queries, ceil(S / w(r))³).
```

For L1 use `w(r) = 1 + floor(r / 3)`; for L-infinity use `w(r) = 1 + floor(r)`. This argument depends on insertion history and separation, rather than a fitted estimate of density or an assumed distribution of colors.

## Search and stopping rule

The common path remains the frozen radius-16 shell search. If it finds a point, completing that first occupied nominal shell gives the same exact answer as before. If it fails, the new fallback examines a cube of radius 32, then 64, then 128, and finally enough to cover the palette. Each radius is clipped to `S - 1`. Previously examined inner cubes are skipped; the current loop still incurs a constant-time skip check for their cells, which the operation counter includes.

After examining a cube of radius `R`, an answer in nominal Euclidean shell at most `R²` certifies completion: every point outside the cube has a coordinate offset greater than `R` and therefore belongs to a strictly farther nominal shell. The existing jitter eligibility preserves that inequality. If no such answer was found, the nearest predecessor has `r_i > R`. For L1 and L-infinity the shell threshold is `R`. A cube covering the entire palette finishes without a distance certificate.

Before examining a cube of volume `V`, the prototype may scan all active points if their number is at most `V / d`, where `d ≥ 1` is a fixed scan divisor. This retains cheap sparse-startup scans. Its work is bounded by the cube volume it replaces. It does not restore the old unconditional full scan after radius 16.

## Total work

At each doubling stage, the queries that reach it are separated at the previous stage's radius. There are `O(M / r³)` such queries, and each incurs at most `O(r³)` cell iterations and distance evaluations. A stage therefore costs `O(M)` work. The local radius-16 search can be grouped by distance scales in the same way. There are `O(log S)` stages, giving

```text
aggregate color-query work: O(M log S)
initialization and activation: O(M)
index storage: O(M)
```

For full allrgb this is `O(N log N)` aggregate color-index work. The constants depend on the norm and fixed local-search/scan parameters. A single query may still examine much of the lattice; the insertion pattern limits how often expensive queries can occur. An arbitrary sequence of repeated queries without activation does not have this aggregate guarantee.

An explicit conservative Euclidean bound can be reproduced as follows. Let `B(r)` count integer offsets inside the radius-`r` Euclidean ball, including zero. An upper bound on local offset iterations is

```text
L = M × (B(1) + 1)
    + sum over r in {1, 2, 4, 8} of K(r) × (B(2r) - B(r)).
```

The extra one covers the loop's final shell-exit check. For side 256, an upper bound on the fallback's cube-volume charges is

```text
F = sum over r in {16, 32, 64, 128} of
    K(r) × min(256, 2 × min(2r, 255) + 1)³.
```

These expressions give `L ≤ 4,322,783,648` and `F ≤ 17,545,650,528`. Counting a cell/offset iteration and a point-distance evaluation as separate work units gives the deliberately loose upper bound `2 × (L + F) = 43,736,868,352`. This is a code-level work bound, not a claim that any tested input approaches it, nor a conversion to seconds. Boundary clipping, occupied-shell exit, and the scan divisor substantially reduce actual work.

## Why the frozen fallback lacks this result

The frozen implementation scans every active row whenever the radius-16 ball is empty. Packing limits the number of these events, but does not restrict each scan to work proportional to the empty region's volume. An adversarial order can fill the region outside many disjoint balls first and query their centers late. Every center is more than 16 lattice units from the already active colors, and each failed local query scans a large active population. The [late-hole experiment](experiments/lattice_runtime.py) constructs precisely that order while retaining every allrgb row.

The expanding fallback changes this cost relationship. The radius-16 fast path and exact distance/label semantics stay intact; the extra work is paid for by the empty region around the newly inserted color. The full-size comparisons include shuffle, hue, and chroma controls as well as several hole sizes and scan divisors.

## Initial full-size measurements

All 20 ordinary growths and four instrumented growths completed and matched paint and RNG hashes. The following table gives complete-growth seconds at 4096×4096, with 24 random starts and the same `hybrid_scan32` canvas index. Controls report the median of two repeats in reversed candidate order. Attack rows have one repeat each; these small differences should not be treated as precise speed estimates.

| Input                       | Frozen lattice | Expanding, divisor 8 |
| --------------------------- | -------------: | -------------------: |
| Radius-16 holes, spacing 33 |          34.68 |                33.02 |
| Radius-24 holes, spacing 49 |          29.67 |                29.15 |
| Radius-32 holes, spacing 65 |          29.39 |                29.48 |
| Shuffle                     |          36.00 |                36.23 |
| Oklab hue order             |           5.49 |                 5.44 |
| Oklab chroma order          |           9.83 |                 9.79 |

The radius-16 instrumented pair had the same 1,439 failed local searches, 277,326,224 local offset iterations, and 54,764,108 local point comparisons. The old fallback compared 4,345,641,190 points. Expansion compared 59,264,997 points and incurred 110,805,823 cube-cell iterations, including checks that skip previously examined inner cubes. It retained 924 inexpensive startup scans and used 515 expansions. Thus fallback point comparisons fell about 73-fold, while the ordinary complete growth improved only about 5%. Sequential scans and random indexed accesses have different costs per operation; the counters do not isolate canvas time or prove which component dominates.

Shuffle used the same 1,062 startup scans and 1,207,480 fallback comparisons in both implementations, with no cube expansion. Divisors 1 and 64 completed the radius-16 attack in 33.29 and 33.16 seconds. The default divisor 8 was chosen before these comparisons, and remains fixed for prospective validation. The [ordinary ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/lattice_runtime_comparisons.jsonl") and [instrumented ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/lattice_runtime_profiles.jsonl") retain complete records, environments, and source-archive companions.

## Limits and remaining checks

This bound does not cover palette generation, color conversion, feature extraction, JIT compilation, canvas-frontier queries, arbitrary floating-point palettes, or classic algorithms' membership changes. Their costs must be measured or analyzed separately. The complete image's correctness still requires matching paint and RNG hashes against the frozen candidate.

The direct fallback checks cover L1, Euclidean and L-infinity distances, admitted jitter, exact label ties, sparse startup, and forced cube expansion, with and without Numba. The prospective comparison finished at 09:20 Pacific on September 18: all twelve growths completed with matching paint and RNG identities. The [ledger](evidence_archive.md#reading-archived-results "research/2026-09-06_rainbow_smoke/results/lattice_runtime_validation.jsonl") records these fresh hole sizes, spacing, seed, and metrics.

| Metric     | Hole radius / spacing | Frozen lattice seconds | Expanding seconds |
| ---------- | --------------------- | ---------------------: | ----------------: |
| Euclidean  | 19 / 41               |                 34.278 |            37.997 |
| Euclidean  | 47 / 103              |                 32.085 |            30.540 |
| L1         | 19 / 41               |                 37.906 |            36.616 |
| L1         | 47 / 103              |                 35.516 |            34.221 |
| L-infinity | 19 / 41               |                 34.862 |            34.104 |
| L-infinity | 47 / 103              |                 34.129 |            34.302 |

These are single pairs. Expansion is 10.8% slower on the first Euclidean case; the other changes range from a 4.8% improvement to a 0.5% slowdown. The bounded fallback therefore has a measured tradeoff, rather than being a uniform speed improvement. Sequential full scans and indexed cell visits have different hardware costs, so fewer comparisons do not guarantee a faster render. A small universal work bound for all three algorithms and arbitrary color sets has not been established by this narrower argument.

## A broader insertion-only construction, not yet implemented

The same separation argument suggests a concrete bound for arbitrary distinct coordinates under exact Euclidean arithmetic, rather than only lattice coordinates. This is a separate analytical construction, not a guarantee for any measured tree. It assumes constant-cost exact cell arithmetic and explicitly pays for membership at every spatial scale. Efficiently representing those scales and preserving the existing float64 distance semantics remain implementation problems.

Let `U` be the number of distinct coordinates. Choose a finest grid width `h` such that each cell contains at most one distinct input coordinate, and double the width through `L + 1` levels until the grid neighborhood covers the entire input. Maintain active point lists for occupied cells at every level. For a new coordinate, start at width `h`; at width `r`, examine all active points in the query cell and its 26 neighboring cells. Finish if the best distance is at most `r`, otherwise double the width. The examined cells contain the radius-`r` Euclidean ball, so that stopping certificate is exact, including equal-distance labels. Repeated coordinates can instead return the smallest active label stored for that coordinate, because their exact distance is zero; updating that label does not duplicate spatial membership.

At any level after the finest, a query reaching width `r` has nearest-predecessor distance greater than `r / 2`. These query sites are pairwise more than `r / 2` apart. If a particular active point is compared at this level, the query is within `2r` of it on every axis. Partition that surrounding cube of side `4r` into `14³` cubes; each small cube has diagonal less than `r / 2`. At most one reaching query lies in each small cube. Therefore a point is compared at most `14³` times per level, regardless of palette density or order. At the finest level, the one-input-per-cell condition gives the simpler bound of 27 possible query cells per point. This deliberately loose charging argument bounds all point comparisons by `O(U(L + 1))`, rather than bounding one query.

Cell probes and membership updates also total `O(U(L + 1))`; repeated coordinates add `O(N)` accesses once their coordinate identities are known. A dictionary with expected constant-time operations gives the same expected execution bound in this arithmetic model. Deterministic balanced dictionaries add their lookup factor. Storing lists and occupied-cell records separately at every level costs `O(U(L + 1))` memory. With extent `D` and minimum distinct-point separation `δ`, choosing `h < δ / sqrt(3)` permits `L = O(1 + log(D / δ))`. Establishing coordinate identities and an adequate finest scale also needs preprocessing; neither is free.

This construction makes both its work accounting and its storage cost explicit. Dozens or hundreds of stored levels can be unacceptable at 16.8 million points. The compressed construction below reduces storage, with a different query-work argument. Both require separate treatment of float64 underflow and overflow, which can make distinct points have computed distance zero or infinity and invalidate the exact-arithmetic shortcuts. The separately declared extreme-scale experiments test that issue. Algorithms 0 and 1 still lack the insertion-only premise, and the canvas frontier remains outside this analysis.

## Compressed octree with linear index storage

The following is an analytical construction for the same exact-arithmetic, query-then-activate sequence. It is not implemented or benchmarked here. For `U = 1`, a direct minimum-label entry already gives `O(N)` color-index work. Otherwise, build a spatial octree for all distinct input coordinates, continuing until every leaf contains one coordinate. Choose a root cube with width within a constant factor of the input extent, so its maximum uncompressed depth `L` is `O(1 + log(D / δ))`. Remove empty subtrees and bypass chains with only one occupied child. Every retained node keeps its original dyadic cube and depth. There are at most `U - 1` branching nodes and `U` leaves, although depth can remain large. These are the usual compressed-quadtree principles described in [Har-Peled's chapter 2](https://www.cs.cmu.edu/afs/cs/user/glmiller/public/computational-geometry/15-852-F12/Handouts/Har-Peled-Chap2.pdf); the insertion-sequence charging argument below is derived here, rather than attributed to that source.

Maintain active membership and the smallest active canvas label at each coordinate. Query an as-yet-inactive coordinate with a min-heap ordered by exact distance to the node's cube. Expand only nodes with active descendants, test active leaf points, and finish when the heap's smallest lower bound exceeds the best point distance. Equal distances remain eligible until their labels have been resolved. Repeated coordinates use their direct minimum-label lookup. Construction and coordinate grouping happen before growth.

Let `r_i > 0` be a new coordinate's nearest-predecessor distance. Every expanded node has cube distance at most `r_i`: until a true nearest point is found, an ancestor of that point remains in the heap with a lower bound at most `r_i`; afterward, the stopping rule prevents further expansion above `r_i`. With at most eight children per expanded node, pushed heap entries are bounded by a constant times expansions, including children ultimately rejected. There may also be one final stopping check per query.

Partition expansions into two cases:

1. **Cube width greater than `r_i`.** At a fixed original octree depth, the radius-`r_i` ball intersects at most 27 cells of that width. There are at most `L + 1` original depths, so these expansions total `O(U(L + 1))` across all new coordinates.
1. **Cube width at most `r_i`.** Fix a retained cube, then group queries by nearest-distance intervals `R ≤ r_i < 2R`, where `R` ranges over this octree's dyadic widths. For a cube in this case, its width is at most `R`. Query centers reaching it lie in the cube enlarged by `2R` on each side, a region of side at most `5R`. Those centers are pairwise at least `R` apart, because each earlier query was activated. Partition that region into `9³` cubes; their diagonals are less than `R`, so each contains at most one query center. Each retained node therefore receives at most 729 expansions per distance interval. There are `O(L + 1)` intervals and `O(U)` retained nodes, again giving `O(U(L + 1))` total expansions.

The result is `O(U(L + 1))` node expansions and distance evaluations. A binary heap contributes a worst-case `log(U + 1)` factor, giving aggregate search work `O(N + U(L + 1) log(U + 1))` once coordinate identities and the tree are built. Updating active counts along ancestors on each first activation adds `O(U(L + 1))`; repeated coordinates need only update their coordinate's minimum label. This construction does not require maintaining a minimum label on every internal node. Such pruning could help in practice, but would add ancestor work when a duplicate's minimum label decreases. Index and heap storage are `O(U)`, in addition to the input and its row-to-coordinate mapping. A straightforward construction can still take `O(U(L + 1))` time; grouping coordinates and implementing compressed construction require their own preprocessing account.

Thus storage compression need not destroy the aggregate bound. The guarantee is conditional on a specific spatial decomposition, best-first traversal, exact lower bounds, duplicate treatment, and insertion history. It does not follow from balanced height alone or apply to the measured adaptive bucket forest, whose crowded leaves use a different hierarchy. `L` depends on geometric spread, the constants are loose, and no seconds estimate follows from this analysis. A practical prototype and a numerical argument for preserving the frozen float64 distance/label semantics are still needed before recommending it over the existing fast paths.

The spread factor is a real limitation. Consider exact coordinates `(2^-i, 0, 0)` for `i = 1, …, U`, in that activation order, with the first point initially active and a root cube `[0, 1)³`. The static compressed octree has a branching node at every occupied dyadic scale. A root-first query for point `i` follows `i - 1` branching nodes before reaching its nearest active predecessor, giving `i` visited nodes including that leaf. Summed over the remaining points this is `U(U + 1)/2 - 1`, despite linear index storage. Here `L` grows with `U`, so the stated bound allows quadratic work. Float64 limits representable scales, but its computed-distance semantics introduce the separate difficulties above. This construction therefore does not establish a spread-independent near-linear bound for arbitrary color sets.
