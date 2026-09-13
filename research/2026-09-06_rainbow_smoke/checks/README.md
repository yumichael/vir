# Candidate checks

Run from the repository root using the current project environment:

```sh
uv run python research/2026-09-06_rainbow_smoke/checks/check_candidates.py
uv run python research/2026-09-06_rainbow_smoke/checks/check_candidates.py --jit
```

The default is `--no-jit`. The runner sets `NUMBA_DISABLE_JIT` before importing candidates, so `--jit` also overrides an inherited disabled setting. JIT checks take longer because many candidate factories compile independently. Select a smaller group with `--group color`, `--group classic`, `--group sand`, or `--group pixel`; multiple groups can be listed together.

Each candidate must return a complete permutation of color-row IDs, exactly the same paint array as its case baseline, and the same final growth RNG state. Comparisons stay within one `a` value and representative method. The runner rejects production imports of Rainbow Smoke, Iris, and the nearest-neighbor implementations, while allowing shared dependencies such as framework helpers. A mismatch or exception exits unsuccessfully.

| Group     | Coverage                                                                                                                                                                                                                                                                                              |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `color`   | All three algorithms, including algorithm 1 means/minima/maxima; loose/tight/rebuilding trees, fixed/spread/tie-pruned trees, live hierarchy, coarse grid, depth-first and heap octrees, promoted buckets, and eligible RGB lattices. Uses shuffled allrgb and an ordered duplicate palette in Oklab. |
| `classic` | Early map-reset, pop-pruning, hinted, live-count, refitted, in-place, adaptive-rebuilding, inlined/direct frontier-choice, and direct-mean candidates; split-plane controls; lattice/grid checks for fractional representatives and L1/L-infinity distances.                                          |
| `sand`    | Early map-reset, pop-pruning, periodic-rebuild, prebuilt-tree, and RGB-lattice growth, including L1/L-infinity lattice comparisons.                                                                                                                                                                   |
| `pixel`   | Algorithm 2 with float/integer AABB trees, hyperplane/fixed trees, packed scan, occupancy quadtree, flat tiles, local probing, scan fallback, and all-unpainted membership. Includes Euclidean/four-neighbor and L-infinity/eight-neighbor configurations.                                            |

These are small research checks, separate from production tests and CI. They exercise each candidate implementation family using representative small sizes, rather than every bucket size, parameter combination, profiling counter, or full-resolution performance path. Color checks use 8×8 canvases; pixel checks use 16×32 to cross tile boundaries. Use the individual `verify_*.py` experiments for deeper data-structure oracles and the recorded manifests for performance studies.
