# Generative art golden fixtures

These fixtures preserve the implemented Rainbow Smoke and Grid Trees outputs before the Python/dependency upgrade. They complement structural assertions, historical fixed expectations, index tests, and legacy/current comparisons. A recorded output characterizes the current implementation; the independent checks help establish its correctness.

## Running and recording

Run `uv run poe test` and `uv run poe test-jit` to compare with the checked-in expectations. Neither command updates fixtures. For the focused artwork suite:

```sh
uv run poe test tests/systems/grid_trees/test_grid_trees_golden.py tests/systems/rainbow_smoke/test_rainbow_smoke_golden.py tests/systems/rainbow_smoke_runtime/test_public_parity.py tests/test_golden_support.py
uv run poe test-jit tests/systems/grid_trees/test_grid_trees_golden.py tests/systems/rainbow_smoke/test_rainbow_smoke_golden.py tests/systems/rainbow_smoke_runtime/test_public_parity.py tests/test_golden_support.py
```

The five Hilbert-order cases are marked `large` in both execution modes. Run them explicitly with `uv run poe test -m large -k hilbert` or `uv run poe test-jit -m large -k hilbert`. To include them in a complete run or recording, append `-m 'large or not large'` to either command above.

To propose new expectations, append `--golden-record=/private/tmp/vir-goldens-python-new` to the complete non-JIT command and `-n 0 --golden-record=/private/tmp/vir-goldens-numba-new` to the complete JIT command. Recording requires serial execution so one process owns the proposal and its manifests. Each directory must be new and outside the repository. Recording checks all structural and legacy-equivalence assertions and rejects conflicting outputs for the same case. A failed run can leave a partial proposal; only successful complete runs are candidates for installation.

Review changes before copying proposed files into `tests/systems/<system>/fixtures/golden/`. Compare common Python/Numba files exactly, retain explicitly named mode-specific files from both runs, and merge the two manifests' case inventories and environment records. Repeat normal read-only tests in fresh processes after installation. Intentionally removed cases require removing their obsolete files and manifest entries. Do not regenerate fixtures simply because a dependency upgrade changes results.

## Stored contract

NPZ files contain named numeric arrays and require no pickle loading. Tests check exact array names, shapes, dtypes, and values; NaNs at the same locations compare equal. Archive compression and PNG encoding bytes are not part of the artwork contract.

Rainbow Smoke stores paint assignments, RGB image pixels, prepared matching colors, starting nodes, and all artwork and preparation RNG states. The new priority cases also store the dedicated priority RNG state. Each test compares legacy, current, and default-version output. Preparation snapshots help distinguish color conversion or ordering changes from growth changes. The historical literal paint arrays and RNG hashes in `systems/rainbow_smoke/test_growth.py` remain unchanged.

Historical Rainbow Smoke golden cases request node priority (`go=-1`) and the original int64 dtype unless a case specifies another width. The growth-priority additions cover earliest, latest, and random priority across all three growth rules, including migration with continuously updated representatives. Separate public-API tests check the int32 default and matching image output with explicit int64.

Grid Trees stores search order, parents, starting-node ownership, initialized graph edges in their actual neighbor order, graph degrees, walks, grayscale arrays, Vir-generated colors, and selected formatted pixels. Growth cases include an RNG continuation sample. Uninitialized graph capacity and private tree/heap storage are excluded. Structural assertions check permutations, edge symmetry and counts, cycle degrees, coordinate coverage, and tile containment.

**CMasher-colored pixels are excluded.** Their underlying grayscale arrays are golden; writer tests check colormapped image dimensions and dtype. Vir's corner/Moore colors, custom cycle colors, and filler colors remain golden. Image-file tests use temporary directories and compare decoded pixels; no generated PNGs are checked in.

## Coverage inventory

The executable inventories are [Rainbow Smoke cases](systems/rainbow_smoke/rainbow_smoke_golden_cases.py), [runtime cases](systems/rainbow_smoke_runtime/test_public_parity.py), and [Grid Trees cases](systems/grid_trees/grid_trees_golden_cases.py). Each project manifest records the concrete parameters and covered routes for every stored case. Registry-based case generation makes a newly registered neighborhood or Grid Trees transform require a corresponding fixture.

| System area             | Exercised routes                                                                                                                                                                                                                                                                                                                         |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Rainbow Smoke growth    | All three algorithms; legacy/current/default resolution; all six representatives; negative/zero/positive and infinite frontier powers; all four integer/float width combinations.                                                                                                                                                        |
| Color preparation       | RGB/Oklab; specialized L1/L2/L-infinity and general Lp; allrgb at several lattice sizes; constant/repeated/grayscale/line/clustered/sparse/corner palettes; the actual Iris scaffold.                                                                                                                                                    |
| Color ordering          | No order, shuffle, every supported RGB/HSV/CTL/Oklab/Oklch key in both directions, multikey orders, gray-hue randomization, hue offsets in both units, all eight Hilbert corner names, both orientations, and shuffled secondary keys.                                                                                                   |
| Canvas and starts       | Every registered neighborhood, with every component seeded; single/multiple/all/adjacent starts; each border and reversed border, reordered/duplicated/shuffled segments; rectangles, rows, and columns.                                                                                                                                 |
| Color indexes           | Direct grid search and query templates; adaptive buckets, including asserted promotion; live hierarchy; tight and fixed trees; RGB lattice; migration to all four applicable fallbacks; compact duplicate grids with and without migration.                                                                                              |
| Pixel indexes           | Legacy and tight trees, occupancy search, and the production packed-scan kernel; all specialized pixel metrics and general Lp; occupancy with packed fallback disabled.                                                                                                                                                                  |
| Grid Trees growth       | Specialized/general kernels; search/tree modes; minimum/maximum heaps; integer/fractional treap ranks and both clamping directions.                                                                                                                                                                                                      |
| Grid Trees priority     | Lp/knight/radial/circular/altered distances; similarity/value search; zero/single/multiple/unbounded history; average/zero initialization; inversion and both signs of growth bias; every noise option.                                                                                                                                  |
| Grid Trees transforms   | Every spiral/scaling function through both general and squared-radius paths; all radius-metric branches; every altered pre/post transform and combiner; unit/general altered exponents; long aliases and inferred metric; quantization and zoom.                                                                                         |
| Grid Trees geometry     | Random/duplicate/explicit/border/all/nearest starts; matched/shared/bounds/fractional/clipped origins; all neighborhoods; singleton, thin, square, and rectangular grids.                                                                                                                                                                |
| Artifacts and utilities | Automatic/explicit cycle, corner, and Moore flags; non-power-of-two behavior; nonconstant custom cycle colors; both file naming conventions, existing-file handling, and fillers; all spiral corners/directions; diamond transforms and perimeters; circular/linear mosaic walks, both shape priorities, and duplicate-removal branches. |

## Controlled interventions and limits

Most Rainbow Smoke public tests keep the real selector but reduce grid allocation to side 8. Forced-plan tests name the chosen family; migration tests use a zero point budget and assert that the live set actually migrated. Promotion tests lower the adaptive threshold to one and assert promotion before querying. Pixel-route tests explicitly choose the packed kernel or disable the occupancy index's packed fallback. These interventions make uncommon implementations reachable without huge artwork fixtures. Existing functional index tests exercise query guards and sparse-search mechanics, and selector tests cover full-resolution thresholds and capacity errors without allocating full images. Performance choices are not frozen into the image oracle.

Supplied-palette tests replace only Iris's generator/permuter boundary and retain the production conversion, ordering, growth, and rendering pipeline. Iris source execution is currently a zero-generator/identity-permuter scaffold; the tests do not claim coverage of the future language. Historical unused Grid Trees demonstration code and explicitly rejected options are outside the artwork inventory. Interactive plotting wrappers use the tested artifact generators; GUI screenshots are not golden outputs. Unsupported priority options have separate rejection tests. The Grid Trees writer currently assumes Moore output when cycles are requested; the supported artifact API's explicit no-Moore path is tested independently.

The five Hilbert-order tests execute the real 256-cubed ordering path, even though their output images are small. They are marked `large` because whichever case runs first pays for the expensive shared cube setup. Most other images are tiny; the largest Rainbow Smoke fixture is 64 by 64. Finite fixtures cannot exhaust arbitrary color sets, all numeric values, or every combination of options.

## Runtime and compilation reuse

`test-jit` groups cases by file and NumPy dtype parameters across up to eight worker processes, retaining compilation reuse within each group. `test-jit-ci` caps the same scheduler at three workers for the hosted macOS runner. Each worker defaults to two Numba execution threads to exercise concurrent kernels. Both profiles run the full selected suite; `-n 0` restores serial execution for debugging or golden recording. See the [scheduling study](../research/2026-10-03_jit_test_scheduling/README.md) for measurements.

Use `--durations=30` with either Poe test command to identify slow cases. The first Hilbert-order case builds the full 256-cubed canonical walk; subsequent cases reuse it but still transform the full walk and build its inverse lookup. A September 2026 run measured approximately 14 seconds for the first case and 3 seconds for each subsequent case without JIT. That work is palette preparation, independent of compilation. Computing Hilbert ranks directly for the supplied colors is a possible future production optimization; the existing fixtures can verify that it preserves output.

Numba dispatchers reuse compiled signatures within a process. Rainbow Smoke also caches generated classes and growth factories; growth factories use their executable choices as keys so different diagnostic reasons or unused public options can share the same kernel. Migration, promotion, and pixel-route tests create isolated bindings for their instrumented constructors while retaining ordinary production caches and legacy kernels. These caches reuse compiled code, never artwork state or expected outputs.

One serial before/after run of the same 604 focused tests measured 410.05 seconds before this cache reuse and 358.75 seconds afterward, approximately 12.5% faster. Both runs started fresh Python processes, used JIT, and retained every fixture and assertion. These are local measurements, not a runtime guarantee or timings for the full repository suite.

The production decorators do not enable Numba's persistent disk cache. It needs separate validation for dynamic class factories and invalidation across imported dependencies; see [Numba's caching limitations](https://numba.readthedocs.io/en/stable/developer/caching.html#caching-limitations). A fresh `test-jit` process therefore still pays for the distinct compiled signatures covered by the suite.

## Execution modes and provenance

Most cases share one expectation between Python and Numba. Explicit `__python` and `__numba` suffixes preserve existing differences in float32 Rainbow Smoke preparation/arithmetic and Grid Trees artifact RNG behavior. The recorder never selects a separate expectation merely because a comparison failed.

For example, the float32 Oklab baseline had a maximum coordinate difference of approximately `1.64e-7` after aligning source RGB colors. This changed the order of two nearly tied colors. Both legacy and optimized growth agreed within each mode. Grid Trees' Moore coloring draws through both ordinary NumPy and compiled functions, whose global RNG streams are separate with JIT enabled and shared with JIT disabled; rendered colors and continuation samples consequently differ. These are documented existing behaviors, not changes made to make the golden tests agree.

Each manifest records Python and package versions, platform, source revision, lockfile hash, source-file hashes, and execution mode. This is provenance, not a dependency freeze. After an upgrade, inspect the failing field and case before deciding whether an output change is intended; preserve the previous expectations in version history when intentionally replacing them.
