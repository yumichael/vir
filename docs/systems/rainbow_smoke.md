# Rainbow Smoke implementations

`rainbow_smoke` creates an image by placing an ordered sequence of colors onto a canvas. It first paints the chosen starting locations, then repeatedly chooses a location for the next color until the canvas is filled. The palette and its ordering determine the color sequence; the growth algorithm determines where each color goes.

## Growth rules

Neighbors are defined by the canvas connectivity parameter `g`. A **boundary pixel** is a painted pixel with at least one unpainted neighbor. A **frontier pixel** is an unpainted pixel with at least one painted neighbor.

| Algorithm                               | Rule for placing the next color                                                                                                                                                                                                                                        |
| --------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `a=0`: best boundary neighbor           | Find the boundary pixel whose color is closest to the next color. Choose one of its unpainted neighbors using the frontier-choice rule controlled by `fcp`.                                                                                                            |
| `a=1`: best neighborhood representative | Give every frontier pixel a representative color computed from its painted neighbors. Place the next color at the frontier pixel with the closest representative. `nra` selects the representative, such as mean, coordinate-wise minimum, or coordinate-wise maximum. |
| `a=2`: sand circles                     | Find the closest color among all painted pixels, then place the next color at the frontier pixel spatially closest to that painted pixel.                                                                                                                              |

This project calls `a=0` and `a=1` the **Rainbow Smoke classic algorithms**, and `a=2` **sand circles**. The parameter `q` selects RGB or Oklab coordinates for color comparison, `cd` selects the color-distance exponent, and `pd` selects the spatial-distance exponent for `a=2`.

Each rule requires exact nearest-neighbor searches, but their workloads differ: `a=0` adds and removes fixed boundary colors; `a=1` also changes representatives as neighbors are painted; `a=2` adds painted colors and separately updates the spatial frontier. The implementation selector chooses indexes for those workloads. The [research progression](../../research/2026-09-06_rainbow_smoke/resource_usage_summary.md) records the performance evidence and remaining limits.

## Growth priority

`growth_priority`, aliased as `go`, determines which pixel wins when nearest-neighbor distances are equal. It applies to the boundary color search in `a=0`, the frontier representative search in `a=1`, and both the painted color and spatial frontier searches in `a=2`. In `a=0`, `fcp` still chooses an unpainted neighbor of the winning boundary pixel.

| Value      | Alias | Pixel selected on a distance tie                                                                                                                                                    |
| ---------- | ----: | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `node`     |  `-1` | The smallest row-major node index. Use `go=-1` to reproduce artwork made before growth priority was added.                                                                          |
| `earliest` |   `0` | The earliest painted pixel or the earliest discovered frontier pixel. This is the default.                                                                                          |
| `latest`   |   `1` | The latest painted pixel or the latest discovered frontier pixel.                                                                                                                   |
| `random`   |   `2` | The pixel with the best rank in a uniformly shuffled permutation of all canvas nodes. Each node keeps its rank throughout growth, and both searches in `a=2` share the permutation. |

Painting order follows the incoming color index, including starting pixels. Frontier discovery happens when a pixel first gains a painted neighbor. Pixels discovered by the same placement are put in uniformly random order, and frontier pixels retain their priority as their representative colors change. Both the per-placement shuffle and the canvas-wide permutation use a dedicated seeded random stream.

## Choosing an implementation

`legacy_algorithm`, aliased as `la`, selects an integer implementation version independently for the chosen `a`:

| Value             | Behavior                                                                              |
| ----------------- | ------------------------------------------------------------------------------------- |
| Omitted or `None` | Latest implementation for that growth algorithm; currently version 1.                 |
| `0`               | Original dynamic AABB color and canvas trees.                                         |
| `1`               | Researched index portfolio and guarded migration described below.                     |

For example, `rainbow_smoke(a=2, o='~', la=0, ...)` requests the original implementation, while `la=1` fixes the current optimized version. Unsupported versions raise an error. The `a` values continue to identify artistic growth rules, and version numbers can evolve separately for each rule.

The returned `implementation` dictionary records the resolved version, initial color index, fallback configuration, canvas index, and selection reason. It describes the selected strategy; it does not record whether a grid migrated during growth. `timings['select_implementation']` measures selection. As before, the first `grow` timing includes any deferred Numba compilation; repeat an identical configuration for a hot measurement.

All implementation versions use the selected growth priority. The seed mapping for the existing artwork and preparation streams remains the same, and `go=-1` preserves their exact RNG draws. Feature sampling uses separate fixed generators. The planned [RNG migration](../plans/2026-08-02_custom_random_number_generation.md) remains separate.

## Version 1 selection

For allrgb, selection uses known palette geometry, coordinate precision, and public parameters. It does not inspect or parse the color order. For `cd=1`, `2`, and infinity, the principal paths are:

| Growth and coordinates                                            | Initial color index                       | Fallback                                    |
| ----------------------------------------------------------------- | ----------------------------------------- | ------------------------------------------- |
| Classic `a=0,1`, RGB                                              | Grid64 with four-subcell query templates  | Adaptive Grid128 buckets                    |
| Classic `a=0,1`, Oklab                                            | Grid128 with four-subcell query templates | Adaptive Grid256 buckets                    |
| `a=1`, Oklab, infinity distance, `nra='mn','mx','md','x'`         | Same Grid128                              | Dynamic tree with tight live bounds         |
| Sand circles, RGB, eligible jitter and precision                  | Expanding RGB lattice                     | Active-row scan when cheaper than expansion |
| Sand circles, RGB, `cd=2`, outside lattice eligibility            | Guarded Grid256                           | Adaptive Grid128 buckets                    |
| Sand circles, Oklab, `cd=2`                                       | Guarded Grid512                           | Adaptive Grid256 buckets                    |
| Sand circles, `cd=1` or infinity, outside RGB lattice eligibility | Grid512 with four-subcell query templates | Balanced fixed-palette tree                 |

Classic allrgb grids retire after their cumulative offset allowance is exhausted, or when their query work exceeds the monitored point budget. Migration copies current live membership into the selected fallback and retries the interrupted query. The classic rules retain their original boundary removal and representative-update behavior.

Arbitrary palettes use bounded samples of the actual prepared coordinates, including jitter, to estimate duplicates, concentration, local dimensionality, order coherence, and bucket work. Some `a=2` grid candidates also receive a complete bucket-population check. The resulting choice can be a guarded grid, adaptive buckets, a balanced fixed-palette tree, a mutable hierarchy, or the existing tight-bounds tree. Broad repeated palettes can use exact duplicate compaction for insertion-only `a=2`. The highest-priority pixel at each color remains its representative. These criteria predict cost and the guards limit abandoned grid work. They do not bound the subsequent fallback's total runtime for arbitrary inputs.

Other distance exponents use the existing general-Lp tree kernels. Allrgb `a=0` directly selects the tight-bounds tree; other cases use the compatible subset of the coordinate-based selector. Both float64 and float32 are supported, but precision can change nearest-color ties, artwork, and lattice eligibility. The lattice constructor validates the actual palette against a sufficient jitter and rounding bound; exceeding that bound selects a general index. RGB Grid256 outside lattice eligibility remains a provisional performance choice from the precision and jitter follow-up.

For `a=2`, square-grid canvases up to 4096 pixels per dimension and pixel distances 1, 2, 3, or infinity use 8×8 occupancy tiles, a quadtree of occupied tiles, and an exact packed scan fallback. Larger dimensions or other pixel metrics use the dynamic AABB tree. Connectivity affects the growth graph but does not require four-neighbor adjacency for this coordinate search.

Color indexes use the priority rank as the label. The occupancy index keeps spatial node IDs for geometry and uses the rank to compare tied candidates and build packed scan keys. For a full tile at Chebyshev distance, the non-node modes compare all pixels in the closest rectangle.

## Code boundaries

| Location                                                                             | Responsibility                                                                                                                              |
| ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| [`src/vir/systems/rainbow_smoke`](../../src/vir/systems/rainbow_smoke)               | Artistic growth definitions, color preparation, starts, RNG use, and public parameters. Growth factories accept bound index constructors.   |
| [`rainbow_smoke_runtime`](../../src/vir/systems/rainbow_smoke_runtime)               | Per-algorithm versions, prepared-coordinate features, selection, and adapters binding index operations before Numba compiles a growth loop. |
| [`core/structures/nearest_neighbor`](../../src/vir/core/structures/nearest_neighbor) | Reusable exact indexes, work guards, migration, and distance/label tie handling.                                                            |

The existing active-points tree now partitions on the widest axis and prunes using live bounds and minimum labels. The RGB lattice now expands through empty regions and supports precision-specific bounds. Both are used by version 1. Existing AABB and hyperplane trees and shared quickselect remain useful; no earlier data structure is removed merely because the default changed.

Grid cells retain original coordinates. Cell bounds only skip candidates that cannot win; they do not quantize representative colors or replace distances with bucket-center distances. Fixed-palette indexes receive input-row identity, while mutable indexes receive updated coordinates.

## Integer storage and capacity

The public integer dtype (`int`, default `np.int32`) also controls the configurable integer fields in the color and pixel indexes, including nested indexes and migration fallbacks. The internal binding factories take that choice directly as their single `count_type` argument. Explicit `int=np.int64` widens these fields. The int32 default halves those arrays' storage and follows the [integer-width benchmark recommendation](../../research/2026-09-06_rainbow_smoke/integer_width.md#recommendation); individual workloads can differ. Work counters and packed canvas distance keys use wider types where required; occupancy masks and fixed offset tables retain their fixed widths. Standalone data-structure factories retain their own defaults.

Version 1 conservatively limits the canvas to `2**30` pixels so every candidate and fallback can address its internal nodes: a binary leaf hierarchy may need `2N - 1` nodes. Larger canvases raise a capacity error before canvas allocation. They require further optimized-index work; changing `int` to int64 does not remove this limit. The public paint dtype must also represent the pixel count. Explicit version 0 continues to use its requested int32 or int64 tree storage.

Standalone grid and tree constructors derive label capacity from `count_type`; live hierarchies, adaptive buckets, and guards using either as a fallback reserve room for `2N - 1` nodes. The int32 limits remain `2**31 - 1` and `2**30` respectively. Constructors check these capacities before allocating their arrays. The RGB lattice uses `count_type` for its cell tables as well as active rows. Fixed-width offset tables and occupancy masks retain their existing representation. The occupancy canvas index separately requires dimensions no larger than 4096 because of its packed distance representation.

## Verification

Production imports maintained source only. The frozen research implementations remain independent. Focused tests live in [`tests/core/structures`](../../tests/core/structures) and [`tests/systems/rainbow_smoke_runtime`](../../tests/systems/rainbow_smoke_runtime); they cover exhaustive nearest-query comparisons, updates, duplicate ties, forced migration in both precisions, capacity rejection, selection eligibility, and exact growth/RNG parity with version 0. Public-API comparisons include preparation, ordering, rendered color arrays, and every index/fallback family through small test configurations. Existing golden fixtures also check artwork against recorded baselines. Integer-width comparisons require exact paint assignments and RNG continuation, and index tests verify the selected storage dtype through mutations and migration. Run them through `uv run poe test` and `uv run poe test-jit`.
