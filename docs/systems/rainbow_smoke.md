# Rainbow Smoke implementations

`rainbow_smoke` retains its three growth algorithms: best boundary neighbor (`a=0`), best frontier neighborhood representative (`a=1`), and sand circles (`a=2`). Its implementation selector chooses exact color and canvas indexes from the parameters and prepared color coordinates. The [research progression](../../research/2026-09-06_rainbow_smoke/resource_usage_summary.md) records the evidence and remaining performance limits.

## Choosing an implementation

`legacy_algorithm`, aliased as `la`, selects an integer implementation version independently for the chosen `a`:

| Value             | Behavior                                                                              |
| ----------------- | ------------------------------------------------------------------------------------- |
| Omitted or `None` | Latest implementation for that growth algorithm; currently version 1.                 |
| `0`               | Original dynamic AABB color and canvas trees, with the original growth and RNG rules. |
| `1`               | Researched index portfolio and guarded migration described below.                     |

For example, `rainbow_smoke(a=2, o='~', la=0, ...)` requests the original implementation, while `la=1` fixes the current optimized version. Unsupported versions raise an error. The `a` values continue to identify artistic growth rules, and version numbers can evolve separately for each rule.

The returned `implementation` dictionary records the resolved version, initial color index, fallback configuration, canvas index, and selection reason. It describes the selected strategy; it does not record whether a grid migrated during growth. `timings['select_implementation']` measures selection. As before, the first `grow` timing includes any deferred Numba compilation; repeat an identical configuration for a hot measurement.

The seed mapping and artwork RNG draws are unchanged. Feature sampling uses separate fixed generators. The planned [RNG migration](../plans/2026-08-02_custom_random_number_generation.md) remains separate; an algorithm version does not select an RNG version.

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

Arbitrary palettes use bounded samples of the actual prepared coordinates, including jitter, to estimate duplicates, concentration, local dimensionality, order coherence, and bucket work. Some `a=2` grid candidates also receive a complete bucket-population check. The resulting choice can be a guarded grid, adaptive buckets, a balanced fixed-palette tree, a mutable hierarchy, or the existing tight-bounds tree. Broad repeated palettes can use exact duplicate compaction for insertion-only `a=2`; the smallest pixel label remains the representative. These criteria predict cost and the guards limit abandoned grid work. They do not bound the subsequent fallback's total runtime for arbitrary inputs.

Other distance exponents use the existing general-Lp tree kernels. Allrgb `a=0` directly selects the tight-bounds tree; other cases use the compatible subset of the coordinate-based selector. Both float64 and float32 are supported, but precision can change nearest-color ties, artwork, and lattice eligibility. The lattice constructor validates the actual palette against a sufficient jitter and rounding bound; exceeding that bound selects a general index. RGB Grid256 outside lattice eligibility remains a provisional performance choice from the precision and jitter follow-up.

For `a=2`, square-grid canvases up to 4096 pixels per dimension and pixel distances 1, 2, 3, or infinity use 8×8 occupancy tiles, a quadtree of occupied tiles, and an exact packed scan fallback. Larger dimensions or other pixel metrics use the dynamic AABB tree. Connectivity affects the growth graph but does not require four-neighbor adjacency for this coordinate search.

## Code boundaries

| Location                                                                             | Responsibility                                                                                                                              |
| ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------- |
| [`src/vir/systems/rainbow_smoke`](../../src/vir/systems/rainbow_smoke)               | Artistic growth definitions, color preparation, starts, RNG use, and public parameters. Growth factories accept bound index constructors.   |
| [`rainbow_smoke_runtime`](../../src/vir/systems/rainbow_smoke_runtime)               | Per-algorithm versions, prepared-coordinate features, selection, and adapters binding index operations before Numba compiles a growth loop. |
| [`core/structures/nearest_neighbor`](../../src/vir/core/structures/nearest_neighbor) | Reusable exact indexes, work guards, migration, and distance/label tie handling.                                                            |

The existing active-points tree now partitions on the widest axis and prunes using live bounds and minimum labels. The RGB lattice now expands through empty regions and supports precision-specific bounds. Both are used by version 1. Existing AABB and hyperplane trees and shared quickselect remain useful; no earlier data structure is removed merely because the default changed.

Grid cells retain original coordinates. Cell bounds only skip candidates that cannot win; they do not quantize representative colors or replace distances with bucket-center distances. Fixed-palette indexes receive input-row identity, while mutable indexes receive updated coordinates. Optimized indexes use int32 membership labels within their declared capacity, independently of the public paint dtype. The selector uses the original indexes beyond that label capacity.

Production imports maintained source only. The frozen research implementations remain independent. Focused tests live in [`tests/core/structures`](../../tests/core/structures) and [`tests/systems/rainbow_smoke_runtime`](../../tests/systems/rainbow_smoke_runtime); they cover exhaustive nearest-query comparisons, updates, duplicate ties, forced migration, selection eligibility, and growth/RNG parity with version 0. Run them through `uv run poe test` and `uv run poe test-jit`.
