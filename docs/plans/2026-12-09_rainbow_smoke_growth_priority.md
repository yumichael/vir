# Rainbow Smoke growth priority feature prompts

Status: Completed

Created: 2026-12-09

Add a `growth_priority` parameter to the Rainbow Smoke system to control tie-breaking in nearest-neighbor searches. Currently, ties favor the smallest spatial node index, introducing an undesirable directional bias.

## Parameter and semantics

Add `growth_priority`, with parameter alias `go` and the following values:

| Value      | Numerical alias | Priority                             |
| ---------- | --------------: | ------------------------------------ |
| `node`     |              -1 | Smallest spatial node index          |
| `earliest` |               0 | Earliest painted or discovered pixel |
| `latest`   |               1 | Latest painted or discovered pixel   |
| `random`   |               2 | Fixed, uniformly randomized priority |

Make `earliest` the default.

For painted pixels, temporal priority is determined by their incoming color order index (equivalently, their painting order). For unpainted frontier pixels, temporal priority is determined by the order in which they first enter the frontier. Randomly order pixels that enter the frontier during the same placement to avoid introducing directional bias through neighbor enumeration order.

In `random` mode, assign a uniformly random permutation of priorities to all canvas nodes before growth begins. Each node retains its priority throughout growth.

Frontier priorities must remain unchanged when representative colors are updated. In `a=2`, share the random priority assignment between the painted-color and spatial-frontier indexes.

The parameter should affect only the resolution of equal nearest-neighbor distances. In particular, leave the `fcp`-controlled frontier selection in `a=0` unchanged.

## Implementation

Prefer reusing the existing minimum-label tie-breaking machinery by remapping labels at the Rainbow Smoke runtime adapter level, rather than augmenting every underlying nearest-neighbor data structure with an additional priority field.

For `earliest` and `latest`, construct the forward and inverse mappings incrementally as pixels are painted or discovered. For `random`, construct them before growth. Reuse existing arrays where practical to minimize memory overhead.

Pay particular attention to the specialized spatial frontier index in `pixel_frontier.py` and its packed scan fallback, which exploit the relationship between spatial node labels and coordinates. Ensure that their tie-breaking, pruning, packed keys, and full-tile shortcuts remain correct under all priority modes. Preserve their performance as much as practical.

Use a dedicated seeded RNG stream for priority-related randomness, independent of the existing RNG streams.

The `node` option must reproduce the current behavior exactly, including artwork and existing RNG states. Prefer bypassing the priority-remapping machinery entirely in this mode.

Apply the parameter independently of `legacy_algorithm`. Do not introduce a new algorithm implementation version for this change.

## Verification

Preserve the existing golden fixtures by explicitly selecting `go=-1` in their test configurations. Do not regenerate historical fixtures.

Add tests covering:

- All four priority modes across all three growth algorithms.
- Exact nearest-neighbor tie-breaking against independent brute-force references.
- Priority assignment and preservation during frontier discovery, representative updates, and index migration.
- Seed-based reproducibility and RNG isolation.
- Agreement between the legacy and optimized implementations under each priority mode.
- Correctness of the optimized spatial frontier index and its fallback, including full-tile shortcuts and all supported distance metrics.
- Preservation of existing artwork and RNG behavior with `go=-1`.

Add new golden cases covering the new priority modes. Run the full test suites with and without JIT, along with the repository's linting, formatting, and type-checking checks.

## Performance

Benchmark runtime and peak memory overhead across all three growth algorithms, the four priority modes, and both implementation versions, including representative full-resolution allRGB workloads. Compare against the existing implementation.

The objective is to identify and address meaningful regressions, not to conduct another exhaustive nearest-neighbor index research campaign. Pay particular attention to label translation overhead, additional array allocations, and spatial search pruning.

## Documentation and interface

Update the Rainbow Smoke documentation, play notebook, and relevant parameter specifications. Describe the four priority modes and their precise semantics, including the default and the ability to reproduce existing artworks using `go=-1`.

Keep the artistic growth rules independent of the underlying index implementations. At the end, summarize the implementation decisions, test results, benchmark results, and any remaining limitations.

## Result

The default is `go=0` (earliest) for both implementation versions. Color indexes use the existing minimum-label tie rule with ranks derived from painting order, first frontier discovery, or a shared random permutation. The occupancy index retains spatial coordinates for geometry and compares ranks on ties, including in packed scan keys. Node priority bypasses rank allocation and preserves the original RNG streams and artwork. See the [Rainbow Smoke growth priority reference](../systems/rainbow_smoke.md#growth-priority).

The standard test suites each passed 1,802 tests with 718 skips, and the five large Hilbert golden cases passed separately in both execution modes. Twelve new goldens matched with and without JIT. Exhaustive growth and spatial references check all priority modes, all four specialized spatial metrics, full-tile ties, and the packed scan. Forced migration tests cover retained ranks on updated representatives. Ruff, rumdl, Prettier, and basedpyright passed.

The [growth priority benchmark report](../../research/2026-09-06_rainbow_smoke/growth_priority.md) records the runtime, peak memory, and tradeoffs for both implementation versions.
