# Rainbow Smoke research

Created: 2026-09-06. This project investigates Rainbow Smoke performance, color-order sensitivity, and exact nearest-neighbor indexes. The Rainbow Smoke classic algorithms are `a=0` and `a=1`; sand circles is `a=2`.

The algorithms share palette preparation, distance metrics, and index implementations, but give the color index different update workloads:

| Algorithm          | Color index contents                               | Updates during growth                                                                    |
| ------------------ | -------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Classic `a=0`      | Colors of painted boundary pixels                  | Add and remove points whose coordinates stay fixed.                                      |
| Classic `a=1`      | Representative colors of unpainted frontier pixels | Add, remove, and replace representatives as painted neighbors change.                    |
| Sand circles `a=2` | Colors of all painted pixels                       | Add points whose coordinates stay fixed; a separate spatial index searches the frontier. |

These differences explain why an index that works well for one algorithm can perform poorly for another. The project compares dynamic and fixed palette trees, exact RGB lattices, coarse grids, and bucket octrees while checking paint output, tie behavior, and the supplied growth generator.

## Reports

Start with the [resource-usage research summary](resource_usage_summary.md) for how the recommended implementations changed across studies, the tradeoffs behind those changes, and the current direction.

The [experiment guide](experiment_guide.md) describes the data structures, their query and update rules, custom color orders, and synthetic palettes, with examples and source links.

The [selection-tail and parameter-carryover study](selection_tail_followup.md), completed September 25, retains the current portfolio after 36 reserved inputs and broader RGB controls. Improved KD traversal repeatedly saves 14–18%, while replacing adaptive indexes trades large clump gains for mixed-palette losses. It confirms eight-neighbor rankings, exposes non-Euclidean selection gaps, and provides a full-size runtime map, first-call costs, memory, and retained capped outcomes under the changed background load.

The completed [allrgb strategy refinement](allrgb_strategy.md) favors coarse grids with query-position templates and revised migration accounting for usual classic growth. Its 36-input prospective validation improves median algorithm-0/1 time by 14.5%/11.8%; the proposal stays within 17.4% of the fastest tested alternative, with a 10.1% worst slowdown against the incumbent. It also widens RGB lattice eligibility to zero jitter and L1/L-infinity distances. The study records 1,208 completed full-resolution growths and 29 censored alternatives, plus smaller pilots and carryover checks. [Selected-path timing tables](allrgb_strategy_timing_tables.md) separate hot growth, first-call cost, setup, and memory. Development, prospective validation, and final confirmations retain separate scores.

The [adversarial runtime investigation](runtime_adversaries.md) challenges R4's selection assumptions with new prepared palettes and allrgb orders, separates tuning from validation, and examines bounds on actual work and fallback behavior. It includes full-size fallback comparisons, a shell-sensitive distance bound, and an aggregate RGB-lattice work argument. Its resumed round completed numerical work on September 19, 2026 at 15:09 Pacific. The new duplicate and phase-change attacks expose opposing fallback failures; the report distinguishes measured safeguards from conditional aggregate bounds.

The completed [dispatch safeguards follow-up](dispatch_safeguards.md) adds 755 ordinary full-resolution growths covering box pruning, exact-duplicate compaction, and work-triggered migration from grids to adaptive indexes. Its separately frozen R3 and R4 validations contain 46 and 30 new inputs. R4's selected/fastest ratio has median 1.018 and maximum 1.164 on its new cohort, with every chosen candidate completing; the report retains earlier unchanged misses, cold costs, and the remaining absence of a universal runtime bound. Its integration recommendation and [candidate timing tables](dispatch_safeguards_timing_tables.md) are the baseline; read the adversarial investigation above for the later safeguards and unresolved fallback tradeoffs.

The completed [dispatch refinement study](dispatch_refinement.md) adds 339 ordinary full-resolution runs, revised coordinate/order rules, duplicate-compacting grids, and occupied-cell box pruning. R2's worst selected/fastest ratio is 1.534 on 15 new parameter combinations against the declared ordinary candidates; later compaction comparisons expose further 2.42–3.36× opportunities. Box pruning produces repeated 3.20–3.77× grid speedups on two Oklab cases. The report gives integration recommendations, unresolved slow cases, source/identity audits, and [complete candidate timing tables](dispatch_refinement_timing_tables.md).

The completed [color geometry and runtime-dispatch study](palette_dispatch.md) extends arbitrary-palette coverage across all algorithms, adds spread-axis, live-bound, adaptive-bucket, and minimum-row candidates, and tests inexpensive measurements of prepared colors and their order. It records 288 completed full-resolution growths across 74 configurations and a separate 36-configuration held-out comparison. Its [complete timing tables](palette_dispatch_timing_tables.md) retain every full-size and validation candidate, all 345 supplemental attempts, selected memory comparisons, and the remaining dispatch failures.

The [image gallery notes](gallery.md) describe the overnight full-resolution rendering queue, its 24-start configurations, new palettes and orders, and reproducible image catalog.

The completed [sand circles spatial-frontier study](sand_circles/pixel_frontier.md) compares the separate 2D pixel index through 4096×4096, with 352 exact full-size growth comparisons. It recommends a compact occupancy quadtree with local search and a scan fallback for general square-grid use, documents substantial worst-case reversals, and assesses future non-square canvases without benchmarking them.

The completed [4096×4096 study](full_resolution.md) records 666 completed measurements across 81 configurations, with serial workers, selected repetitions, difficult-order confirmations, and six 30-minute follow-ups. It favors grids for classic algorithm 0, occupancy octrees for general classic algorithm 1 orders, and the RGB lattice or Grid512 for sand circles. The report specifies the measured settings and literal `~` exceptions; the broader planned sweep was limited by the one-day budget.

Its [timing tables](full_resolution_timing_tables.md), [worst-case report](full_resolution_robustness.md), and [comparison figure](results/full_resolution_tradeoffs.png) give completed runtimes, repeat ranges, shared-workload comparisons, and unresolved timeouts equal prominence. The full-size results change several bucket-size choices and reveal difficult minimum-representative corner cases that favorable orders miss.

The preceding [hue bands, RGB reference points, and octrees study](hue_bands_and_octrees.md), with [complete timing tables](hue_timing_tables.md), uses 25 random starts and a broader smaller-image screen up to 1024×2048. It supplies complementary order, palette, and operation-count evidence across both classic algorithms and sand circles.

| Study                                                                            | Report                                                                                                                                                                                                                 |
| -------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Classic algorithms: color-order comparison](classic/order_comparison.md)        | Expanded Euclidean comparisons across random, hue, chroma, and discontinuous orders; means and coordinate minima; scaling, operation counters, and integration recommendations. Previous cohort with one central seed. |
| [Classic algorithms: complete timing tables](classic/order_timings.md)           | Per-candidate measurements for the expanded study, linked to raw records.                                                                                                                                              |
| [Classic algorithms: lattice and grid comparison](classic/lattice_comparison.md) | Exact grid search, lattice eligibility, other metrics and representatives, and difficult growth configurations.                                                                                                        |
| [Classic algorithms: initial tree investigation](classic/README.md)              | Deletion-aware bounds, rebuilding, frontier selection, and historical performance outliers.                                                                                                                            |
| [Sand circles](sand_circles/README.md)                                           | Rust versus Vir, color-order sensitivity, RGB lattice search, balanced palette trees, and full-size verification.                                                                                                      |

## Organization and reproduction

After each experiment on Rainbow Smoke runtime or memory usage, update the [resource-usage summary](resource_usage_summary.md) with how the findings change or confirm the recommendations and their tradeoffs. Keep it chronological and about two pages, linking detailed reports for the evidence.

Studies covering all algorithms use reports, `experiments/`, and `results/` at this project root. `classic/` and `sand_circles/` retain their family-specific reports and evidence. Reuse applicable experiment helpers across the algorithm families; the initial classic harness already imports helpers from the sand-circles harness. Each report identifies the measured baseline and gives commands to run from the repository root. Run timing jobs serially and write reproductions to fresh output paths.

The [independent implementations](implementations/README.md) supply growth, preparation, the Iris scaffold, and nearest-neighbor indexes with their distance/quickselect helpers to the experiment harnesses. Framework helpers and general core utilities remain shared production dependencies under the [research guidelines](../README.md#implementation-and-environment-guidelines). The [candidate checks](checks/README.md) provide a small exact-output comparison with optional JIT compilation.

Recorded evidence retains its original paths, timestamps, and source hashes. This project moved from `docs/research/` to top-level `research/` on 2026-09-12. The former `2026-09-06_rainbow_smoke_boundary_performance/` directory is now `classic/`, and `2026-09-06_sand_circles_performance/` is now `sand_circles/`. Historical paths in result metadata identify the runs as recorded; current report links and experiment entry points use this project layout. Source-audit scripts for historical runs may require the corresponding archived sources or original checkout.

Plans containing historical source hashes intentionally reject the changed sources. Create a new plan with current hashes for a new measurement batch; retain the historical plan and its results together.
