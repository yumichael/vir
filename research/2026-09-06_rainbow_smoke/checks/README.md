# Candidate checks

These checks are pytest-compatible and stay within the research project. Run from the repository root using the current project environment and the existing Poe tasks:

```sh
uv run poe test research/2026-09-06_rainbow_smoke/checks -q
uv run poe test-jit research/2026-09-06_rainbow_smoke/checks --jit -q
```

The local [pytest setup](conftest.py) defaults to `--no-jit` and sets `NUMBA_DISABLE_JIT` before collecting tests. `--jit` overrides an inherited disabled setting; use separate processes for the two modes. Run this suite separately from production tests because Numba configuration and imported modules are shared within a process. JIT checks take longer because many candidate factories compile independently.

Every candidate/configuration pair in [test_candidates.py](test_candidates.py) has a readable pytest ID. Use standard selection and collection options, for example:

```sh
uv run poe test research/2026-09-06_rainbow_smoke/checks -q -k 'color and a1 and mn'
uv run poe test research/2026-09-06_rainbow_smoke/checks --collect-only -q
```

Shared fixtures prepare inputs and compute the reference output once per selected workload. Each candidate receives fresh paint storage and a restored RNG state. Collection only constructs case descriptions; it does not prepare palettes or compile candidates.

Each candidate must return a complete permutation of color-row IDs, exactly the same paint array as its case baseline, and the same final growth RNG state. Comparisons stay within one `a` value and representative method. The runner rejects production imports of Rainbow Smoke, Iris, and the nearest-neighbor implementations, while allowing shared dependencies such as framework helpers. A mismatch or exception exits unsuccessfully.

| Group     | Coverage                                                                                                                                                                                                                                                                                                                               |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `color`   | All three algorithms, including algorithm 1 means/minima/maxima; loose/tight/rebuilding trees, fixed/spread/tie-pruned trees, live hierarchy, coarse/box-pruned/duplicate-compacting grids, depth-first and heap octrees, promoted buckets, and eligible RGB lattices. Uses shuffled allrgb and an ordered duplicate palette in Oklab. |
| `classic` | Early map-reset, pop-pruning, hinted, live-count, refitted, in-place, adaptive-rebuilding, inlined/direct frontier-choice, and direct-mean candidates; split-plane controls; lattice/grid checks for fractional representatives and L1/L-infinity distances.                                                                           |
| `sand`    | Early map-reset, pop-pruning, periodic-rebuild, prebuilt-tree, and RGB-lattice growth, including L1/L-infinity lattice comparisons.                                                                                                                                                                                                    |
| `pixel`   | Algorithm 2 with float/integer AABB trees, hyperplane/fixed trees, packed scan, occupancy quadtree, flat tiles, local probing, scan fallback, and all-unpainted membership. Includes Euclidean/four-neighbor and L-infinity/eight-neighbor configurations.                                                                             |

These are small research checks, separate from production tests and CI. They exercise each candidate implementation family using representative small sizes, rather than every bucket size, parameter combination, profiling counter, or full-resolution performance path. Color checks use 8×8 canvases; pixel checks use 16×32 to cross tile boundaries. Use the individual `verify_*.py` experiments for deeper data-structure oracles and the recorded manifests for performance studies.

The dispatch refinement adds [duplicate-compaction oracles](test_compacting_grid.py) and [occupied-cell box oracles](test_grid_box_pruning.py). They cover representative replacement, linked membership, computed-distance ties, removal/replacement, extreme coordinate scales, and skipped point comparisons. The shared distance oracle uses sequential floating-point accumulation to match the measured kernels.

The dispatch safeguards add [grid-migration checks](test_grid_migration.py) for work counters, interrupted queries, live representative updates, exact migration, and both plain and boxed queries. [Promoted-root checks](test_adaptive_root_bounds.py) compare optional root pruning with the existing traversal, including complete growth. Both files support the same JIT toggle and can be selected directly through the Poe commands above. Bounds-checked JIT pilots in the experiment manifests also exercise the measured guard parameters before full-size timing.

The adversarial-runtime follow-up adds focused checks for [expanding lattice queries](test_expanding_rgb_lattice.py), [compaction migration](test_compacting_migration.py), [R6 offset limits](test_runtime_adversaries_r6.py), [whole-image offset budgets](test_image_offset_budget.py), [live-hierarchy migration](test_hierarchy_fallback.py), [KD minimum-label pruning](test_protected_kd.py), [randomized equal-axis insertion](test_random_equal_kd.py), [fixed-palette migration](test_spread_migration.py), and [lifted distance bounds](test_lifted_bounds.py). Each supports the same JIT toggle. These direct checks complement the frozen experiment manifests' whole-growth pilots and full-size paint/RNG comparisons. Run numerical checks separately from timing workers so they do not compete for the machine.

The allrgb refinement adds [complement-block order checks](test_allrgb_strategy.py) for palette preservation, paired RGB complements, partial blocks, and reversed partner order. Its experiment pilots compare complete growth across the existing index candidates and explicit whole-image guard configurations.

The [query-position grid checks](test_allrgb_phase_grid.py) compare mutable nearest-label queries with exhaustive search, including fractional representatives, equal-distance labels, removal, distant-cell fallback, and forced migration. Both JIT modes use the same oracles. The matching experiment controller requires both modes to succeed for the current source hashes before freezing its performance declaration.

The [allrgb guard checks](test_allrgb_guards.py) exercise global-only offset limits, exact retirement boundaries across local-window resets, and live updates through adaptive and KD backups, including empty-index reuse. These complement the complete paint/RNG comparisons in the small growth pilots; they use the same pytest JIT toggle.

The [allrgb selection checks](test_allrgb_selection.py) cover order independence, colorspace/metric/jitter boundaries, and retention of the incumbent outside the prospective rule. The validation runner checks those boundaries in both modes and separately exercises complete growth with bounds-checked pilots before timing the reserved inputs.

The [float32 checks](test_precision_jitter.py) compare specialized mutable grids, hierarchy backups, and RGB lattices with an exhaustive oracle using the same coordinate arithmetic. They cover all three principal color metrics, updates, removal, ties, and actual point storage. Their fixture isolates imported research modules and source caches so the specialized implementation can run alongside ordinary float64 checks. Use the same `--jit`/`--no-jit` options; complete-growth precision and larger-jitter comparisons live in the `precision_jitter_*` experiment manifests.
