# Rainbow Smoke experiment guide

Created: 2026-09-08. A reference for the data structures, color sets, and orders in this [research project](README.md). Read this to understand what a candidate does; use the [full-size report](full_resolution.md) and [worst-case comparisons](full_resolution_robustness.md) to assess its measured speed. Research names identify implementations and inputs in the harnesses; they are not additional public `a` values or permuter syntax.

- [What the algorithms ask the index](#what-the-algorithms-ask-the-index)
- [Data structures](#data-structures)
- [Color sets and coordinates](#color-sets-and-coordinates)
- [Color orders](#color-orders)
- [Reading a measurement](#reading-a-measurement)

## What the algorithms ask the index

Every step consumes the next color in a prepared sequence. The nearest-color index returns a pixel label, but the meaning of that indexed pixel differs:

| Algorithm          | Indexed coordinates                                                              | How the winner is used                                                                                  | Membership changes                                                                                                   |
| ------------------ | -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Classic `a=0`      | Colors of painted pixels with at least one unpainted neighbor: the **boundary**. | Choose an unpainted neighbor of the winning boundary pixel, using `fcp`.                                | Insert a newly painted boundary pixel; remove a painted pixel when all its neighbors are painted. Colors stay fixed. |
| Classic `a=1`      | Representative colors of unpainted pixels adjacent to paint: the **frontier**.   | Paint the winning frontier pixel.                                                                       | Remove the painted pixel; recompute and replace representatives for its unpainted neighbors.                         |
| Sand circles `a=2` | Colors of **all painted pixels**.                                                | Find the unpainted frontier pixel spatially nearest to the winning painted pixel, using a second index. | Color membership only grows. Spatial-frontier membership grows and shrinks.                                          |

For `a=1`, `nra='a'` is a per-coordinate arithmetic mean of painted neighbors; `nra='mn'` and `'mx'` take each coordinate's minimum or maximum. The coordinates can come from different neighbors. Representatives are computed in the distance coordinate system, so q=1 means an Oklab mean or minimum. The selected representative guides placement; the painted color is still the next palette color.

The color indexes compare actual stored floating-point coordinates. Exact computed-distance ties choose the smallest pixel label. The fixed-palette indexes additionally use input-row order if labels repeat. “Exact” here means retaining the reference distance calculation and tie rule, including jitter; it does not mean infinite-precision arithmetic. A region whose distance bound equals the current best must still be searched unless a cached minimum label proves that it cannot contain a better tie.

The [precision follow-up](precision_and_jitter.md) specializes the measured float64 candidates for float32 coordinates, representatives, and stored point bounds. Geometry tables and distance accumulators retain float64. It adjusts pruning margins and lattice eligibility for that arithmetic, records transformed sources, and checks candidates against an exhaustive oracle within each dtype. Changing precision can change distance ties, growth trajectories, and the image. Its controlled final-coordinate casts and native float32 preparation are separate cohorts.

## Data structures

### Dynamic k-d trees: Baseline, Tight, Adaptive

A node holds one color, its pixel label, two child references, a split axis, and a live/deleted flag. A direct array maps pixel labels to their current nodes. Insertions follow cyclic coordinate splits. Deletion marks a node inactive; replacement deletes the old entry and inserts the new coordinates. Before insertion, the tree compacts its live entries and rebuilds by median partitioning when storage is full or allocated entries exceed twice the live count. It can become unbalanced between rebuilds; `a=2`'s append-only color tree normally never reaches either trigger during growth.

The AABB version also stores an **axis-aligned bounding box** at each node: coordinate minima and maxima enclosing that subtree. A query compares the live node's actual color, then searches children whose box could contain an equally near or nearer point. For Euclidean distance, the box bound is the sum of squared gaps from the query to each coordinate interval; a coordinate inside its interval contributes zero. Children on the query's side of the split are visited first.

| Candidate  | Box maintenance                                                                                                                                                    | Consequence                                                                                                                     |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------- |
| `baseline` | Insertions expand ancestor boxes. Deleted points continue to influence boxes until rebuilding.                                                                     | Cheap updates; obsolete extents and empty branches can cause unnecessary searches.                                              |
| `tight`    | Parent links allow deletion/replacement to recompute live bounds upward, stopping at the first unchanged box. Empty subtrees have inverted bounds and are skipped. | More update work in exchange for stronger pruning. The insertion and rebuild policies remain the same.                          |
| `adaptive` | Tight bounds plus an extra full rebuild after `max(4096, active_count)` set operations.                                                                            | Limits time spent with a deteriorating topology, while paying for additional rebuilds. This is a specific experimental trigger. |

These structures support moving representatives and arbitrary finite coordinates. Tight boxes improve pruning without guaranteeing a short search for every point distribution. Sources: [dynamic AABB tree](implementations/nearest_neighbor/kd_tree_with_labeled_points_aabb.py), [adaptive transformation](classic/experiments/compare_boundary_lattice.py).

The earlier `hyperplane` and `hyperplane_live` controls use the same insertion/deletion/rebuild approach, but test distance to a **split plane** instead of a stored box. The live variant adds a parent reference and one “subtree contains live points” boolean per node. Updates propagate only until that boolean stops changing. It can skip entirely empty branches, but has no stored bounds describing the extent of a nonempty branch. Source: [hyperplane tree](implementations/nearest_neighbor/kd_tree_with_labeled_points_hyperplane.py).

### Balanced: a fixed palette tree with changing membership

`balanced` builds a median-partitioned k-d tree over the **entire prepared palette once**, initially with every row inactive. Input-row positions and tree topology stay fixed. Activating a row assigns its painted-pixel label; deactivating it removes that row from queries. Each update refits live bounding boxes along its ancestor path, stopping when a box is unchanged.

Queries visit the child with the nearer live box first, skip empty boxes, and recheck queued bounds after finding better candidates. Building over the whole palette makes topology independent of insertion order. Its costs include whole-palette construction/storage and ancestor maintenance even when only a small boundary is active. A balanced topology does not guarantee logarithmic nearest-neighbor queries.

This directly fits `a=0` and `a=2`: their indexed coordinates are known palette rows. The measured implementation cannot store `a=1`'s changing representative coordinates. Source: [fixed active-point tree](implementations/nearest_neighbor/kd_tree_with_active_points.py). Its median selection shares the [random-pivot quickselect helper](implementations/nearest_neighbor/quickselect.py) with the dynamic trees.

### Spread and Hierarchy: geometry and balancing candidates

The [color geometry study](palette_dispatch.md#candidate-changes) adds two candidates. `spread` changes the fixed palette tree's median partition axis to the widest coordinate range; its active bounds and query rules otherwise remain those of `balanced`. `hierarchy` stores points in leaves of a binary tree with tight internal boxes. It chooses insertion paths by box enlargement and rotates after insertion/deletion to keep child heights within one. It supports moving representatives, while `spread` uses fixed palette coordinates.

The hierarchy also caches each subtree's smallest label. Distance-bound ties can then be pruned when that label cannot improve the current winner, which is particularly relevant for exact repeated colors. Balancing bounds update depth; it does not prevent nearest queries from visiting many overlapping regions. Both candidates preserve actual floating-point coordinates. Source: [adaptive color indexes](experiments/adaptive_color_indexes.py).

### Tie-pruned fixed trees

`tie_pruned` adds each subtree's smallest `(label, input row)` to the fixed cycling-axis tree; `spread_tie` combines that bookkeeping with spread-axis construction. The minimum includes an active point at the internal node itself as well as its children. Activation and deletion propagate both bounds and minimum rows, stopping only when both summaries are unchanged. This adds one int32 array: 64 MiB for 16,777,216 palette rows.

A query starts with the root's minimum row as a valid candidate. It visits equally distant child boxes in minimum-row order and rejects a tied box when that subtree cannot improve the current `(label, row)` winner. Matching constant palettes can therefore be answered at the root. Other queries retain the ordinary exact bounds search. The prototypes use float64, support fixed palette membership in algorithms 0 and 2, and have brute-force checks for L1, L2, and Linf. Source: [minimum-row implementation and verifier](experiments/adaptive_color_indexes.py).

### Lattice: known RGB sites and exact-distance shells

With `allrgb` and q=0, unjittered colors occupy known lattice sites with channel spacing `h`. A dense table maps each integer RGB address to its active entry. A query examines precomputed integer offsets in metric-distance order:

| `cd`  | Shell key for offset `(dr, dg, db)` |
| ----- | ----------------------------------- |
| `1`   | `abs(dr) + abs(dg) + abs(db)`       |
| `2`   | `dr² + dg² + db²`                   |
| `inf` | `max(abs(dr), abs(dg), abs(db))`    |

After reaching the first occupied shell, it checks **every occupied entry in that shell**, compares actual jittered distances, and stops before the next shell. Small jitter guarantees that a later shell cannot win. Ignoring rounding margins, sufficient conditions for per-component nonnegative jitter up to `J` are `6J < h` for L1, `12J + 6J² < h²` for squared L2, and `2J < h` for Linf. The implementations tighten these bounds with floating-point margins. Larger jitter is rejected by eligibility checks; this first-shell shortcut does not remain valid for arbitrary jitter.

Offset tables cover a radius-16 ball in the selected metric. If no active point is found there, the query scans the active points exactly. This is a local address search with an exhaustive fallback. Sparse boundaries can require many empty-cell probes; accumulating painted colors often make local searches short. Euclidean shells have variable populations: the offsets at squared radius 2 already contain 12 sites before clipping at palette edges.

Two implementations share the name:

- **Sand circles:** the [append-only lattice](implementations/nearest_neighbor/rgb_lattice.py) validates distinct palette cells, stores one active palette row per cell, and queries by input-row ID. Activation is a direct table update; fallback scans the active-row array. The earliest [prototype](sand_circles/experiments/rgb_lattice.py) instead uses the already-painted palette prefix for fallback.
- **Classic algorithms:** the [mutable lattice prototype](classic/experiments/lattice_boundary_indexes.py) supports deletion, replacement, and multiple pixel labels at one site using bucket-linked lists. Algorithm 0 uses the original spacing. Algorithm 1 needs spacing `h` for random-member/minimum/maximum representatives, `h/2` for medians or midranges, or separate `h/n` lattices for each possible painted-neighbor count `n` when using means. It queries each nonempty group and compares the winners.

Those finer mean lattices can be extremely sparse and expensive: their dense int32 head tables reserve `4 × S³ × sum(n³)` bytes for a palette with `S` samples per axis. Four-neighbor means require 6.25 GiB of heads alone at full allrgb size. The mean-lattice experiments cap head storage at 512 MiB and use float64. The later [precision follow-up](precision_and_jitter.md) implements float32 for the activation-only algorithm-2 lattice. Neither Oklab coordinates nor arbitrary generated palettes establish the required RGB lattice.

### GridN: a flat grid of buckets containing actual points

`gridN` divides a palette-fitted cube into **N buckets per axis**, independent of the palette's channel count. Its origin is the palette's per-coordinate minimum; the cube's side length is the largest coordinate range, with a small minimum extent for degenerate palettes. A point is assigned by flooring its offset divided by bucket width, then clamping to the endpoint cells. The measured colors and representatives stay inside this fitted cube.

Each cell has an int32 head label, with `-1` meaning empty. Actual float64 coordinates and previous/next links are stored by pixel label. Insertions link a label into its bucket; removals unlink it directly; replacements remove and reinsert it. A packed active-label array, maintained by swapping out removed entries, supports exhaustive fallback without scanning inactive labels.

A query starts at its bucket and enumerates the same precomputed radius-16 offset shells used above. **It does not stop at the first occupied shell.** At shell boundaries, a conservative lower bound accounts for bucket width and the query's position within its bucket. Search stops only when all remaining cells must be farther than the best actual point. If the bounded search cannot certify that, it scans the active set. The prototype supports cd=1/2/inf.

Specifically, let `w` be bucket width and `f` the query's offset from its bucket's lower corner. Set each coordinate error to `max(abs(f_i), abs(w − f_i))`, and let `e` be that error vector's norm under the selected metric. For a shell with integer-offset norm `r`, the distance lower bound is `max(0, w × r − e)`, with a small downward rounding guard. Euclidean queries square this bound for comparison. Later shells have no smaller `r`, so this single bound covers all unvisited cells conservatively.

An empty head skips point comparisons, but the query still visits that cell address. There is no hierarchy to jump over large empty regions. Increasing N reduces points per bucket while increasing empty-space probes, dense table memory, and the risk of exhausting the fixed search radius. Decreasing N does the reverse. Heads alone cost `4N³` bytes: Grid128 uses 8 MiB, Grid256 64 MiB, and Grid512 512 MiB. Label storage is additionally reserved for the whole canvas.

**Averages retain exact distances:** if an algorithm-1 representative is `(0.1234, 0.4567, 0.8912)`, those coordinates are stored and compared unchanged. The bucket groups nearby points; it does not replace them with its center or average its occupants. Large jitter does not require a shell-order guarantee here.

**Grid256 and the RGB lattice differ:** the former partitions a continuous cube and uses region bounds; the latter identifies known discrete sites and can stop after the first occupied exact-distance shell. For full unjittered allrgb their cell addresses can coincide, but their boundaries and stopping rules still differ. At 1024×2048, the original RGB lattice has only 128 sites per axis. Source: [mutable grid and lattice implementation](classic/experiments/lattice_boundary_indexes.py).

### GridN with individual occupied-cell boxes

`gridN_box` uses the ordinary grid's storage, insertion/removal/replacement, shell traversal, and fallback. Before scanning an occupied cell, it calculates the shortest distance from the query to that cell's cube. If this bound is strictly greater than the current best actual distance, the whole linked list is skipped. This can remove costly scans of crowded neighboring cells that share a shell with a much closer cell. Equal-distance possibilities remain eligible, and stored float64 points still determine the answer.

The cell box comes from the existing origin, width, and cell address; there are no extra per-label arrays or hierarchy. A conservative padding scaled by coordinate magnitudes protects cell-edge rounding and computed-distance ties. Stored points and queries must stay within the fitted cube, as in the measured growth loops. Empty-cell probes and exhaustive fallbacks remain, so sparse support can still be expensive. The prototype supports all three norms in its small checks; its full-size comparisons use Euclidean distance. Source and results: [box adapter](experiments/grid_box_pruning.py), [dispatch refinement](dispatch_refinement.md#occupied-cell-box-prototype).

### GridN with query-position templates

`phaseP_gridN[_box][_guard]` keeps the linked buckets above and changes their visiting order. Divide the query's bucket into P subcells per axis, with P=2 or 4. For each of the resulting 8 or 64 query subcells, precompute the minimum Euclidean distance from that entire subcell to each nearby bucket, then sort the buckets by this lower bound. A query chooses the appropriate table from its fractional position inside its bucket. Stored colors, representatives, actual distance calculations, and the smallest-label tie rule stay unchanged.

The table covers offsets in `[-16,16]^3`. A sorted bound greater than the best actual distance excludes all remaining listed buckets; a separate bound of sixteen bucket widths excludes buckets outside that cube. Both certificates are needed to finish locally. If certification fails, the query retains the exhaustive active-point scan. Conservative roundoff padding and strict distance comparisons preserve equal-distance candidates. Optional `_box` also tests the particular query against each occupied bucket's box before scanning its points.

The tables use about 3.0 MiB for P=2 or 24.1 MiB for P=4, cached independently of the number of indexed points. Their construction is recorded separately from first-call compilation and hot growth. This prototype supports three-dimensional float64 coordinates, Euclidean distance, and points and queries within the palette-fitted cube, including arithmetic-mean representatives. Sources: [query-position adapter](experiments/allrgb_phase_grid.py), [nearest-label checks](checks/test_allrgb_phase_grid.py), [allrgb comparisons](allrgb_strategy.md).

### Compacting GridN for sand circles

`grid256_unique` and `grid512_unique` retain one entry per exactly equal coordinate triple, carrying the smallest painted-pixel label at that coordinate. Inserting a duplicate either leaves the representative alone or replaces it with a smaller label. Queries use the ordinary grid traversal, distance calculation, and tie rule. This reduces scans of repeated colors, including exhaustive fallbacks; it adds an equality search within the insertion bucket. Distinct coordinates whose computed distances tie remain separate.

This candidate supports algorithm 2's additive membership with fresh labels. Classic algorithms remove or move points, which would require retaining the suppressed labels too. The prototype reserves the same per-label arrays as the ordinary grid, so reduced membership does not imply smaller reserved storage. See the [dispatch refinement comparison](dispatch_refinement.md#duplicate-compacting-grid-candidate) for measured benefits and remaining slow cases.

`gridN_unique_box` combines this exact-duplicate membership rule with the occupied-cell box query above. It preserves actual distinct coordinates, including tiny differences introduced by jitter. The [safeguards study](dispatch_safeguards.md#mixed-palettes-and-near-quantized-eligibility) tests how partial equality affects its usefulness on mixed and nearly quantized palettes.

### OctreeN and HeapN: a hierarchy over fixed buckets

These use the same palette-fitted cube and retain actual float64 points in linked leaf buckets. Each subdivision halves all three axes, producing eight children. `octree128`, for example, has depth 7 and 128 leaf buckets per axis. The hierarchy has fixed depth and resolution; crowded leaves are not adaptively subdivided.

The arrays reserve all `N³` leaf heads plus **one occupancy byte per internal node**. Each bit says whether a child subtree contains any points. The implementation therefore has dense storage with occupancy-aware traversal. If insertion makes an empty leaf nonempty, or removal empties it, the corresponding bit changes in its parent. Propagation continues only while ancestors themselves change between empty and nonempty.

Queries skip unoccupied children and use distances to regular child cubes to prune. These cubes are fixed regions, not boxes fitted tightly around their current points. Surviving leaves compare every member's actual squared Euclidean distance.

| Traversal | What is visited next                                                                                  | Cost being traded                                                                                   |
| --------- | ----------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| `octreeN` | A depth-first stack; at each branch, sort its occupied children so the nearest cube is visited first. | Cheap local ordering; it may explore a subtree before another queued region with a better bound.    |
| `heapN`   | A min-heap over all pending regions, always taking the globally smallest bound.                       | More queue maintenance and potentially more queue memory, in exchange for more selective traversal. |

Both prune using the current best distance, preserving equal-distance candidates. They have no radius-16 cutoff or full-active-set fallback. They can still scan many points when representatives cluster in the same leaves. The measured prototype supports three-dimensional float64 coordinates and cd=2; stored points must remain inside the root cube. Means and coordinate minima/maxima satisfy that condition. Clamping a point from outside the cube would not make the region-bound proof valid. Source: [bucket octree](experiments/bucket_octree.py).

### Adaptive octree leaves

The [color geometry study](palette_dispatch.md) adds `adaptiveN_T`: start with OctreeN's occupied-cell hierarchy and linked leaf membership, then promote a leaf when its population exceeds T. A promoted leaf has its own balanced AABB tree, with roots stored per cell and nodes allocated from one shared pool. The point array is shared with the octree. Updates maintain both membership links and the promoted tree; an emptied tree stays eligible for reuse. Queries retain the original octree bounds and traversal, then query the local tree instead of scanning every point in a crowded leaf.

For example, `adaptive128_32` uses 128 cells per axis and promotes beyond 32 points. It adds root/count tables and a label-to-leaf map even when nothing is promoted; node storage grows with promoted membership. This candidate handles moving representatives, uses float64 Euclidean distances, and caches subtree minimum labels for exact ties. It is distinct from the older `adaptive` name for periodic whole-tree rebuilding. Source: [adaptive bucket index](experiments/adaptive_bucket_index.py).

`adaptive_bound128_32` adds one test before querying a promoted tree: compare the query with that tree's current tight root box and cached minimum label. It can skip the local tree entirely, using bounds already maintained by the index. Outer octree regions and traversal remain unchanged. `adaptive_bound_heap128_32` also uses heap traversal. The [root-bound prototype](experiments/adaptive_root_bounds.py) and [safeguards comparisons](dispatch_safeguards.md#promoted-root-bounds) measure these optional controls.

### Guarded grids with one-time migration

`guardN_toM_pP_fD` starts with a boxed GridN and can switch once to `adaptiveM_32`. Its query counts local point comparisons, exhaustive-fallback comparisons, and bucket-offset probes in 4,096-query windows. `pP` allows P charged point comparisons per query on average. Full scans receive a 65,536-query startup grace period and then contribute their comparison count divided by D; local comparisons receive neither discount nor grace. Offset allowance scales with grid cells per live entry. Checks occur periodically inside the search, so an expensive query can be interrupted before finishing. `_plain` uses the original grid query without individual-cell box pruning.

For example, `guard512_to256_p512_f64` permits 512 charged comparisons per query and charges full scans at one sixty-fourth of their raw count. All coordinates remain float64. On a trigger, the wrapper builds the adaptive index, copies every current live label and its actual coordinates, releases the grid, and repeats the interrupted query. Algorithm-1 representatives therefore migrate in their current state. Future updates use the adaptive index. The fallback is allocated only on migration, although its code contributes to first-call compilation.

Monitoring adds work to successful grid queries, and migration temporarily retains both structures. The guard limits excessive grid work under its allowances; fallback queries and rebuilding can still be expensive. The [implementation](experiments/grid_migration.py), [exactness checks](checks/test_grid_migration.py), and [measured tradeoffs](dispatch_safeguards.md) document that distinction and the chosen budgets.

### Later runtime safeguards and distance bounds

The [adversarial runtime study](runtime_adversaries.md) reuses these structures and tests the following changes. A work limit retires an index and repeats the interrupted query exactly; it does not terminate a render or approximate the chosen color.

| Research name                               | What changes                                                                                                                                       | Scope and cost                                                                                                                                                  |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lattice_expand8`                           | After the radius-16 miss, visit progressively larger cubes; use an active-point scan when its population is at most one eighth of the cube volume. | Algorithm 2's admitted RGB lattice. The insertion sequence permits an aggregate color-query work bound; cells and actual distances remain exact.                |
| R6 / `offsetbounded_…`                      | After startup, cap each 4,096-query window's offset probes using the existing point-budget number.                                                 | Monitored classic grids. It prevents sparse live populations from perpetually enlarging the offset allowance, but can retire a later-fast grid early.           |
| `image_budget`                              | Cap cumulative offset probes at point budget times allocated label capacity, including startup, while retaining the original local safeguards.     | Monitored classic grids. Allows a costly early phase; can spend longer on persistently bad grids than R6.                                                       |
| `fallback_rebuild` / `image_budget_rebuild` | On algorithm-0 grid retirement, construct the existing periodically rebuilt tight KD tree and copy current live entries.                           | The first uses R6's offset rule; the second uses the whole-image allowance. Tree construction and temporary overlap are charged to growth.                      |
| `image_budget_hierarchy`                    | On algorithm-0 grid retirement, copy live entries into the existing height-balanced live AABB hierarchy, with subtree minimum labels.              | Uses the whole-image allowance. Rotations control update depth and minimum labels prune exact ties; nearest queries can still visit many branches.              |
| `spreadguard`                               | On compacting-grid retirement, build the protected spread tree and activate its retained representatives.                                          | Algorithm 2. Adds a label-to-input-row map, 64 MiB at full size. The tree is built only if the grid retires.                                                    |
| `lifted_hierarchy`                          | Add each node's minimum squared radius about the palette-box center. Combine it with the ordinary box to lower-bound squared distance.             | Euclidean moving or fixed points. Adds two float64 values per node. Uses a rounding allowance and disables the extra bound outside its supported numeric range. |

The `image_budget_protected_kd` companion adds live minimum labels to the existing rebuilt KD fallback, maintains them with tight boxes, and uses them to seed/prune Euclidean queries. It retains the same insertion/rebuild policies and whole-image allowance. The extra label array costs 64 MiB at full int32 capacity when the fallback is constructed; insertion chains remain possible.

`image_budget_random_equal` adds a NumPy coin flip when an inserted point equals a node on its split axis, so those insertions do not always follow the right child. It otherwise uses the protected KD above. Either side preserves the split invariant; this gives expected balancing for equal-axis insertions, without guaranteeing height or fast nearest queries. The change also affects distinct points sharing one coordinate. The [final comparisons](runtime_adversaries.md#randomizing-equal-axis-kd-insertions) report its duplicate/clump tradeoff and limited fresh validation.

The [whole-image budget checks](checks/test_image_offset_budget.py) exercise startup, window resets, and exact migration. The lifted bound's [formula and numerical range](runtime_adversaries.md#testing-an-additional-distance-bound) explain why it can help hollow distributions and why it is not a general shell detector. The [lattice work argument](lattice_runtime_bound.md) separates aggregate query work from preparation, compilation, canvas search, and full-render time.

The [allrgb refinement](allrgb_strategy.md) combines these mechanisms. `imageonly_guardN_toM_oB` replaces the density-sensitive local offset limit with a cumulative allowance of B times image label capacity, while retaining the point-work budget of 512 per query over the existing window and full-scan divisor 16. `template4_gridN[_box]_oB` uses that accounting with four query subcells per axis. Both still migrate to the existing adaptive buckets and retry exactly. Their measured allowances are 128 and 512; the periodic checks can exceed the offset allowance by at most 256 probes before retirement. Sources: [offset accounting](experiments/allrgb_offset_allowance.py), [combined template/accounting adapter](experiments/allrgb_template_budget.py).

In this study, `proposed` resolves the [frozen allrgb rule](experiments/allrgb_selected_strategy.py): for classic Euclidean growth with zero or tiny jitter, boxed Grid64/128 in RGB/Oklab, four query subcells per axis, and allowance 128. RGB sand circles uses the expanding lattice for L1, L2, and L-infinity with the same jitter range. Other settings retain the previous selection. The rule is independent of the order recipe; [selection checks](checks/test_allrgb_selection.py) and complete-growth comparisons verify its dispatch boundaries and behavior.

The `tail_adaptive`, `tail_tight`, and `tail_rebuild` controls change only algorithm 1's destination index after the incumbent grid retires. The [matched-tail adapter](experiments/allrgb_tail_fallback.py) lets the harness verify identical migration positions and prefix work before comparing the remaining growth. The separate `skip_…` [update control](experiments/allrgb_unchanged_updates.py) performs the original representative calculation and RNG calls, compares the result with the existing indexed point, and omits the remove/set pair when its coordinates are equal. It adds no point cache. These are independently measured research controls, not additional public algorithms.

### Fallback depth and query candidates

The [selection-tail study](selection_tail_followup.md) separates three questions: when to leave an index, how its queries traverse nodes, and whether it is a good default across inputs. Its `depth_guard` retains the protected, periodically rebuilt KD with randomized equal-axis insertion, counts actual insertion depth, and migrates all live labels once into the existing height-balanced hierarchy after an insertion exceeds 256. It releases the KD after migration. This prevents retaining a long insertion chain; it does not bound nearest-query work. `minmax_guard` additionally substitutes this KD for direct adaptive choices in eligible general-palette Euclidean algorithm-1 minima/maxima. The grid's existing fallback and mean representatives retain their prior paths. Source: [depth wrapper](experiments/selection_tail_depth_guard.py), [minimum/maximum eligibility](experiments/selection_tail_minmax_guard.py).

`ordered_guard` and `ordered_minmax_guard` keep that insertion, rebuilding, migration, and eligibility logic. Their Euclidean KD query visits the child with the nearer actual AABB first, caches each queued child's lower bound, and checks it again when popped after intervening discoveries. A now-uncompetitive subtree can be skipped without entering it. Minimum-label tie rules remain unchanged. The additional float64 bound stack reserves eight bytes per KD row, or 128 MiB at full capacity; reserved array size and resident memory differ. Source: [ordered traversal](experiments/selection_tail_ordered_kd.py). Its measured component improvements do not make the broader KD substitution consistently faster than the selected adaptive index.

`seeded_adaptiveN_32` passes the outer octree's current exact best distance and label into a promoted bucket's local hierarchy search, instead of starting that search with infinite distance. All promoted trees share the same point storage, so the incumbent may come from another bucket. The local search returns it unchanged unless it finds a better distance/label pair. No additional index arrays are needed. [Source and checks](experiments/selection_tail_seeded_adaptive.py); measured node-visit reductions did not establish a runtime gain.

`radial_hierarchy` strengthens the existing lifted hierarchy using the interval of radii already stored around its palette-box center. If the query's radius is outside that interval, the squared gap to its nearest endpoint supplies another lower bound by the reverse triangle inequality. It takes the maximum with the existing bound, retains conservative float64 rounding allowances, and adds no storage. [Source](experiments/selection_tail_radial.py); it was slower on all five measured full-size pairs.

### Metric grids and backups in the allrgb audit

`audit_guardN_hierarchy`, `audit_guardN_tight`, and `audit_guardN_adaptive` extend the four-subcell query tables to L1 and L-infinity. For the three nonnegative axis gaps between a query subcell and a bucket, their lower bound is the sum for L1 or maximum for L-infinity. Actual stored points still determine exact distances and ties. The grid uses occupied-cell boxes, a cumulative allowance of `128 × label capacity` offset probes, and the existing point-work windows with full-scan divisor 16. On retirement, the suffix selects a live AABB hierarchy, dynamic tight KD tree, or adaptive buckets. The grid and interrupted query migrate exactly as above. [Metric grid source and checks](experiments/allrgb_audit.py).

`audit_adaptiveN` retains the occupancy octree and promotion threshold of 32 points per bucket. Its octree bounds, point comparisons, and promoted local hierarchies use the chosen metric; updates, label ties, and storage follow the existing adaptive index. In the guarded version, RGB uses Adaptive128 and Oklab uses Adaptive256 regardless of the initial grid resolution N. These implementations use float64. [Adaptive metric adapter](experiments/allrgb_metric_adaptive.py), [mutation and migration checks](checks/test_allrgb_metric_adaptive.py).

`audit_spreadguardN` applies the metric-aware grid to algorithm 2's insertion-only workload. It records which palette row belongs to each painted-pixel label. If grid work triggers retirement, it builds the protected spread-axis fixed-palette tree and activates those rows with their pixel labels. It keeps the cumulative offset allowance and uses full-scan divisor 64. This variant does not compact equal coordinates; the separate earlier `spreadguard` does. [Additive adapter](experiments/allrgb_additive_metric.py). The [allrgb audit](allrgb_audit.md) compares these mechanisms before choosing a final parameter-based rule.

### Square-grid spatial frontier indexes

The [spatial-frontier study](sand_circles/pixel_frontier.md) compares the separate index over pixel locations used by `a=2`. Its `quad8` stores 8×8 pixel occupancy masks beneath an implicit quadtree of nonempty-child masks. Coordinates, labels, and region bounds follow from integer addresses. `hybrid8` first checks at most nine nearby tiles, returning only when a distance bound certifies the answer; otherwise it searches the hierarchy. `flat8` expands tile rings without the hierarchy.

`scan` maintains contiguous live coordinate and label arrays with swap removal, then reduces exact integer distance-and-label keys. `hybrid_scan32` maintains both that set and the occupancy quadtree, switching an expensive tree query to a complete scan after a frontier-size-based work budget. `unpainted` variants instead start with every pixel available and delete each painted pixel; their use requires the report's geometric proof that the nearest unpainted pixel belongs to the frontier. These candidates retain the reference smallest-label tie rule. Their storage, eligibility conditions, and measured tradeoffs are detailed in the study.

The `hybrid_scanD` number is a divisor: scan when visited tree regions exceed `max(4, active frontier size // D)`. A larger D therefore switches earlier; `hybrid8` has no packed-scan fallback. These square-grid specializations support pixel metrics 1, 2, and infinity. The [carryover adapter](experiments/selection_tail_carryover.py) routes other Lp exponents to the portable tight AABB pixel index.

The [L3 extension](experiments/allrgb_pixel_l3.py) reuses occupancy, region bounds and optional scanning for `pd=3`, comparing `abs(dy)**3 + abs(dx)**3` with int64 arithmetic. Through 4096×4096, combining this distance with the pixel label still fits below the packed scan's `2**62` sentinel. The local-search gap sentinel is reduced before cubing to prevent overflow. It preserves the smallest-label rule, including equal sums of different cubes; other general exponents retain the portable index. The [compiled constructor adapter](experiments/allrgb_pixel_l3_growth.py) explicitly supplies the initialization flag required by the Numba caller. The audit retains the original failed integration pilot and separately records the corrected full-growth comparisons.

### Names in the earlier studies

Historical records retain their original implementations. In particular, an early `baseline` predates the shared map-reset removal, and `prebuilt` predates the dedicated fixed active-point tree.

| Name or component            | Specific change                                                                                                                                                              |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `no_map_reset`               | Stop clearing the whole pixel-label map during rebuild; removals already clear dead labels and rebuilding remaps live ones.                                                  |
| `pop_prune` / `pop_no_reset` | Recheck a queued subtree's AABB against the latest best distance when popping it. The latter also omits the map reset. These early transformations target Euclidean queries. |
| `prebuilt`, `prebuilt_pop`   | Build the entire palette into an inactive tree, then activate painted rows. The second also enables pop-time pruning.                                                        |
| `rebuild_8192`               | Rebuild the entire placed-color tree every 8,192 insertions.                                                                                                                 |
| `refit`                      | Early prototype of Tight's live-bound maintenance.                                                                                                                           |
| `live_counts`                | Track live descendant counts to skip empty subtrees while retaining loose AABBs. Distinct from the hyperplane tree's boolean tracking.                                       |
| `refit_inplace`              | Replace a representative's coordinates in its existing node and refit boxes. Points can cross the old splits; boxes keep queries exact, but topology can deteriorate.        |
| `refit_inplace_adaptive`     | Add rebuilding after `max(4096, active_count)` sets to the in-place variant. In a=0 there are no representative replacements.                                                |
| `hinted`                     | Start the query with the most recently inserted or updated live point as a candidate distance. Combined names add this to other variants.                                    |

Sources: [early sand-circles transformations](sand_circles/experiments/benchmark.py), [early classic transformations](classic/experiments/boundary_indexes.py). The separate frontier-choice and direct-mean experiments optimize small neighbor loops, not the index data structures.

## Color sets and coordinates

`c` determines which colors exist; the order determines their sequence; `q` determines coordinates used for growth distances. These are independent. Ordering by Oklab hue while q=0 still queries RGB coordinates. Custom orders are applied before coordinate conversion for growth and before jitter.

| `c`                 | Colors before jitter                                                                                                                                  | What it exercises                                                                                                                                                                      |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `allrgb`            | Every combination of S channel values, where S is a power of two and the canvas has S³ pixels. Channel values are `i × (256/S) / 255`, for `i=0…S−1`. | A regular, unique RGB lattice. 4096×4096 uses S=256; 1024×2048 uses S=128; 512×512 uses S=64. Smaller palettes are subsampled 8-bit RGB, not evenly spaced endpoint-inclusive samples. |
| `research:uniform`  | Independent uniform R, G, B samples in `[0,1)`.                                                                                                       | General continuous coordinates without known lattice sites.                                                                                                                            |
| `research:thin`     | Uniform R and G, with B fixed at 0.5.                                                                                                                 | A thin distribution: a plane in RGB before jitter. Oklab conversion can change its geometry.                                                                                           |
| `research:clusters` | Each coordinate is `0.85 × b + 0.01 × u`, with independent `b` chosen from 0/1 and uniform `u` in `[0,1)`.                                            | Eight small separated cubes with coordinate intervals `[0,0.01)` or `[0.85,0.86)`, exposing empty regions and crowded buckets.                                                         |
| `research:constant` | Every row is `(0.5,0.5,0.5)`.                                                                                                                         | Repeated coordinates and ties before jitter; the usual positive jitter turns them into a tiny cloud.                                                                                   |

The four synthetic sets are implemented by explicit research generator hooks with seed `64189 + x`, not by assuming arbitrary Iris generator strings already implement those distributions. Each has one row per canvas pixel, including repeated colors. In the original order study, synthetic controls use 128×256 images and the full 4096×4096 comparisons use allrgb. The subsequent color geometry study also measures arbitrary palettes at full resolution. Sources: [input preparation](experiments/color_order_inputs.py), [synthetic case selection](experiments/make_palette_color_cases.py), [production allrgb preparation](../../src/vir/systems/rainbow_smoke/rainbow_smoke_play.py).

For growth, q=0 selects normalized sRGB coordinates and q=1 selects Oklab. After ordering and conversion, independent positive uniform component jitter in `[0,cj)` is added in that selected space. Most comparisons use `cj=1e-9`; the earlier lattice study also checks zero and larger jitter. The original RGB lattice's guarantee applies to q=0.

The [color geometry study's inputs](palette_dispatch.md#input-families) add variable-thickness sheets, lines, helices, shells, unequal clusters, rare outliers, and repeated quantized palettes, together with explicit parameters in its manifest. These extend the earlier generated palettes to test concentration, intrinsic dimensionality, and exact duplicates. Its axis/radial zipper schedules alternate the ends of a ranking; rank bands stride equal-population sections; octant blocks visit opposite cube regions in succession.

The [dispatch refinement inputs](dispatch_refinement.md#added-inputs-and-features) add weighted mixtures of those generators and power volumes, which raise independent uniform RGB coordinates to specified exponents to vary density continuously. Block-band orders visit several consecutive rows from each ranked hue/chroma band per cycle. Phase orders split a sequence into weighted sections and sort or shuffle each section independently. These probe how occupancy and search difficulty change during growth; their explicit recipes remain in the case manifests.

`shell_core` mixes a radius-0.4 sphere centered at `(0.5, 0.5, 0.5)` with an interior cube. The mechanism screen assigns about 10% of points to a constant center or a cube of width `1e-6`, then sorts by decreasing RGB distance from the center so the shell is followed by central queries. Sphere thickness, core width, population fraction, jitter, and colorspace remain explicit parameters. This probes late queries whose nearest indexed points may still lie on a surrounding shell.

`antipodal_pairs` sorts palette rows lexicographically in RGB and pairs opposite ends, checking that every pair sums to the same RGB vector. For full allrgb, the partner of `(r, g, b)` is `(1-r, 1-g, 1-b)`. Whole pairs are shuffled or sorted by their first endpoint's Oklab hue; endpoints then alternate in the final sequence. The generator rejects an odd palette size or failed symmetry check. These orders preserve every palette row and probe whether opposing consecutive colors affect moving neighborhood representatives.

## Color orders

Every transformation preserves all input row identities exactly once. It changes temporal locality: whether the next query is near an already represented color region, jumps to a different region, or approaches regions currently absent from the active index. The explicit specifications live in the [589-order catalog](results/hue_order_catalog.json), generated by [make_color_order_cases.py](experiments/make_color_order_cases.py) and executed by [color_order_inputs.py](experiments/color_order_inputs.py). Not every catalog order was measured at every image size.

### Existing order controls

`shuffle` means literal `~`. `hsv_hue` means `_h~`; `oklab_hue` means `ok_h~`, using the hue angle of Oklab's polar form, OKLCH. `oklab_chroma` means `ok_c`; its descending counterpart is recorded as ``ok_`C``. RGB chroma is `max(R,G,B) − min(R,G,B)`; Oklab chroma is `sqrt(a²+b²)`.

Legacy keys are lexicographic, leftmost first: `_hc~` sorts by HSV hue, then RGB chroma, then a random tie key. A trailing `~` shuffles equal preceding keys; literal `~` shuffles the entire palette. Uppercase selects descending keys, with a preceding backtick in recorded spellings. `_rgb`, saturation orders, and Oklab a/b/lightness orders provide other controls. Hue preparation assigns randomized hue to gray colors, using the existing helper's gray-hue generator. Source: [frozen legacy order helper](implementations/rainbow_smoke/rainbow_smoke_helper.py).

### Hue bands: partition, order within bands, and schedule

A hue-band order first sorts by HSV or Oklab hue, then forms B bands. Its name records independent switches:

| Field                      | Meaning                                                                                                                                                                          |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `hsv` / `oklab`            | Which hue coordinate supplies the sorting key.                                                                                                                                   |
| `b2`, `b3`, …              | Band count: 2, 3, 4, 6, 8, 12, 16, or 32.                                                                                                                                        |
| `population` / `angle`     | Split the sorted sequence into nearly equal-sized consecutive groups, or split the hue circle into equal angular sectors. Angular bands may contain different numbers of colors. |
| `ascending` / `descending` | Ascending uses increasing hue. Descending reverses each band's contents and the band visit order before the requested shuffles.                                                  |
| `concat` / `interleave`    | Emit one whole band at a time, or take one color per band per cycle, skipping exhausted bands.                                                                                   |
| `w0` / `w1`                | Keep the within-band order or shuffle each band's contents once.                                                                                                                 |
| final `b0` / `b1`          | Keep the band visit order or shuffle that order once; repeat the resulting visit cycle.                                                                                          |

For example, `oklab_b8_angle_descending_interleave_w1_b1` makes eight angular Oklab-hue bands, applies descending traversal, shuffles contents and band visits, then cycles between bands. The first `b8` counts bands; the last `b1` enables shuffling their visits. With both shuffles enabled, “descending” describes the pre-shuffle reversal, not a monotone final sequence.

The Cartesian product of these switches gives 512 specifications. Within-band shuffling uses an independent generator seeded by `91731 + x`; band visits use `21937 + x`. They do not consume the supplied growth generator. Distinct specifications can produce identical sequences, so the studies compare input hashes before counting independent workloads.

### Hue strides are a separate operation

`hsv_strideB_ascending` or `oklab_strideB_descending` sorts the whole sequence in the named direction, takes offsets `0…B−1`, and **concatenates** `sorted[offset::B]`. The same eight B values, two hue spaces, and two directions give 32 specifications.

For a sorted sequence numbered 0 through 7 and B=2:

| Operation                            | Output            |
| ------------------------------------ | ----------------- |
| Concatenate two population bands     | `0,1,2,3,4,5,6,7` |
| Interleave those bands               | `0,4,1,5,2,6,3,7` |
| Concatenate two strided subsequences | `0,2,4,6,1,3,5,7` |

### Distance from reference points and interleaved corners

Single-point orders sort by **squared RGB distance** to the named point, even when q=1. `away` starts near the point and increases distance; `toward` starts far away and decreases it. There are 20 specifications: both directions for eight corners, `center=(0.5,0.5,0.5)`, and `interior=(0.2,0.35,0.75)`.

Corner numbers use binary RGB coordinates:

| Corner | RGB       | Color   |
| ------ | --------- | ------- |
| 0      | `(0,0,0)` | Black   |
| 1      | `(0,0,1)` | Blue    |
| 2      | `(0,1,0)` | Green   |
| 3      | `(0,1,1)` | Cyan    |
| 4      | `(1,0,0)` | Red     |
| 5      | `(1,0,1)` | Magenta |
| 6      | `(1,1,0)` | Yellow  |
| 7      | `(1,1,1)` | White   |

The two interleaved-corner constructions use different lists:

- **`corners_nearest_…`:** assign each color to its nearest RGB corner, resolving equal corner distances by the lowest corner number. Sort each disjoint group's colors away from or toward its assigned corner, then cycle through the groups.
- **`corners_rankings_…`:** each corner ranks the entire palette by its own distance. Cycle through the eight rankings; each takes its next unused color, skipping rows already emitted by another corner. A color can appear in all eight rankings but is emitted only once.

Corner visits use `binary` order `0,1,2,3,4,5,6,7`, `gray` order `0,1,3,2,6,7,5,4`, `opposites` order `0,7,1,6,2,5,3,4`, or one seeded `shuffle` of the eight visits. Thus `corners_rankings_toward_binary` repeatedly asks corners 0 through 7 for their farthest remaining colors. Away/toward × two assignments × four visit orders gives 16 specifications. Four `corners_concat_…` controls instead concatenate nearest-corner groups, crossing away/toward with binary/shuffled visits. Stable distance sorts inherit their equal-key order from the initial shuffled palette.

### Complementary blocks

`complement_blocks` groups the RGB-complementary pairs described above into blocks. Within each block it emits every first endpoint, followed by every complementary endpoint; `reverse_partner` reverses that second part. For pairs `(A0,B0), (A1,B1), (A2,B2)`, block size 3 emits `A0,A1,A2,B0,B1,B2`, while size 1 emits `A0,B0,A1,B1,A2,B2`. Whole pairs are first shuffled or sorted by their first endpoint's Oklab hue. A final partial block retains all remaining rows.

This preserves allrgb while controlling how long opposite regions are separated in the sequence. Ordering occurs in RGB before the growth color-space conversion and jitter; it does not assume Oklab complements are symmetric. Source and checks: [allrgb order adapter](experiments/allrgb_strategy.py), [pair and permutation checks](checks/test_allrgb_strategy.py).

### Spiral and prepared-space stress orders

The `spiral` order sorts by `(hue + turns * lightness) % 1`, using Oklab lightness and Oklch hue in turns. Hue bands therefore shift with lightness, repeatedly separating nearby colors. The allrgb validation uses `turns=5.7`. This is an ordering key; the stored colors retain their original coordinates. Source: [gallery order helper](experiments/gallery_inputs.py).

The following [prepared-space orders](experiments/runtime_adversaries_inputs.py) rearrange rows after color-space conversion and jitter. For allrgb, the fixture rejects geometry replacement and retains every prepared row. Thus RGB and Oklab versions can produce different permutations even with the same specification.

| Order          | Construction and intended stress                                                                                                                                                                                                                                                |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `checkerboard` | Partition the palette-fitted cube into `side` cells per axis, emit one parity of the sum of cell coordinates, then the other; within each parity visit cells by their linear address. This creates many temporarily empty regions. The final checks use sides 61, 127, and 257. |
| `hollow`       | Sort by squared distance to the specified center, reserve the closest `core_fraction` of rows, shuffle the outside rows, then emit the reserved core from outside inward. Large reserved cores delay most colors until a long inward sweep.                                     |
| `digital`      | Quantize coordinates only to construct a traversal key, optionally Gray-code them, then interleave coordinate bits. Reversing bit significance and permuting axis order introduce repeated long jumps; actual stored coordinates stay unchanged.                                |
| `projection`   | Sort by a linear projection, optionally modulo a period. The modulo version interleaves separated slabs.                                                                                                                                                                        |
| `late`         | Emit a shuffled fraction of all rows, then apply a specified order to the remaining rows. The final check makes the last 9% a modulo-projection sweep.                                                                                                                          |
| `camouflage`   | Move a random subset of rows into the positions observed by the earlier feature sampler, retaining the relative order of all other rows. This attacks sample-based selection; the final proposal does not use that sampler.                                                     |

### Earlier chroma and discontinuity probes

The preceding classic study stores these as an `order_transform` alongside its base `o` value. Most start from ascending Oklab chroma:

| Transformation       | Operation                                                                                                     |
| -------------------- | ------------------------------------------------------------------------------------------------------------- |
| `band_shuffle`       | Divide the chroma-sorted sequence into 16 equal consecutive bands and shuffle within each.                    |
| `block_shuffle`      | Divide it into blocks of 256 and shuffle whole blocks, retaining each block's internal order.                 |
| `stride`             | Concatenate the 32 strided subsequences of the chroma-sorted sequence.                                        |
| `alternate_halves`   | Alternate one entry from its low-chroma half with one from its high-chroma half.                              |
| `block_reverse`      | Reverse each consecutive block of 256 colors.                                                                 |
| `chroma_modulo`      | Sort by RGB chroma modulo `1/16`, with a random secondary key. Similar keys recur at separated chroma levels. |
| `sort_random_blocks` | Start from a shuffled palette and sort each block of 256 by Oklab chroma.                                     |

These use a separate generator seeded by `91731 + x`. Sources: [earlier input transformations](classic/experiments/compare_boundary_orders.py), [case manifest](classic/results/orders_screen_cases.json).

## Reading a measurement

For example, `a1_mn_q1_corner1_away__octree256__r2` means classic algorithm 1 with coordinate-minimum representatives, Oklab growth distances, colors ordered outward from RGB blue, and the depth-first octree with 256 leaves per axis, on repetition index 2. Random seed `x`, image shape, jitter, and connectivity are recorded separately in the case metadata; `r2` identifies the third timing repetition.

The hue-band and initial full-size cohorts use 25 distinct random starts, generally g='f' (four neighbors), cd=2, float64 coordinates, and int32 index references/labels; paint and graph buffers remain int64. Their a=2 candidates use the same tight AABB spatial-frontier tree, so `grid128` or `balanced` names the **color** index. The timer includes per-image index construction, membership maintenance, and growth; preparation, reusable offset setup, JIT warmup, rendering, and correctness comparisons are outside it. Earlier cohorts have different starts, integer widths, and frontier options, specified in their reports.

The allrgb refinement uses 24 random starts for its usual cases and fixes a=2's spatial frontier to `hybrid_scan32`. Hot growth includes any migration. Fresh-worker first-call timers include compilation and a small growth call; its verification and template construction are timed outside that call. Repeated controls help distinguish implementation gains from timing variation. Exact input, paint, and growth-RNG hashes establish that a comparison used the same workload and produced the same result, while timed-out candidates remain censored observations.

The harness checks paint output and supplied growth-generator state against the reference. Operation-count runs are separate from timing runs. Neither a bounded-radius grid nor a balanced tree guarantees low worst-case query cost; use the [full-resolution timing tables](full_resolution_timing_tables.md) for completed comparisons and the [robustness report](full_resolution_robustness.md) for difficult orders and timeouts. The [research overview](README.md) links the earlier cohorts and their reproduction instructions.
