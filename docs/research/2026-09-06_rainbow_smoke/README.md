# Rainbow Smoke research

Created: 2026-09-06. This project investigates Rainbow Smoke performance, color-order sensitivity, and exact nearest-neighbor indexes. The Rainbow Smoke classic algorithms are `a=0` and `a=1`; sand circles is `a=2`.

The algorithms share palette preparation, distance metrics, and index implementations, but give the color index different update workloads:

| Algorithm          | Color index contents                               | Updates during growth                                                                    |
| ------------------ | -------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Classic `a=0`      | Colors of painted boundary pixels                  | Add and remove points whose coordinates stay fixed.                                      |
| Classic `a=1`      | Representative colors of unpainted frontier pixels | Add, remove, and replace representatives as painted neighbors change.                    |
| Sand circles `a=2` | Colors of all painted pixels                       | Add points whose coordinates stay fixed; a separate spatial index searches the frontier. |

These differences explain why an index that works well for one algorithm can perform poorly for another. The project compares dynamic and fixed palette trees, exact RGB lattices, and coarse grids while checking paint output, tie behavior, and the supplied growth generator.

## Reports

| Study                                                                            | Report                                                                                                                                                                                                                                |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Classic algorithms: color-order comparison](classic/order_comparison.md)        | Expanded Euclidean comparisons across random, hue, chroma, and discontinuous orders; means and coordinate minima; scaling, operation counters, and integration recommendations. Start here for the latest classic-algorithm findings. |
| [Classic algorithms: complete timing tables](classic/order_timings.md)           | Per-candidate measurements for the expanded study, linked to raw records.                                                                                                                                                             |
| [Classic algorithms: lattice and grid comparison](classic/lattice_comparison.md) | Exact grid search, lattice eligibility, other metrics and representatives, and difficult growth configurations.                                                                                                                       |
| [Classic algorithms: initial tree investigation](classic/README.md)              | Deletion-aware bounds, rebuilding, frontier selection, and historical performance outliers.                                                                                                                                           |
| [Sand circles](sand_circles/README.md)                                           | Rust versus Vir, color-order sensitivity, RGB lattice search, balanced palette trees, and full-size verification.                                                                                                                     |

## Organization and reproduction

`classic/` and `sand_circles/` each keep their reports, `experiments/`, and `results/`. Continue related studies within this project. Reuse applicable experiment helpers across the two algorithm families; the initial classic harness already imports helpers from the sand-circles harness. Each report identifies the measured baseline and gives commands to run from the repository root. Run timing jobs serially and write reproductions to fresh output paths.

Recorded evidence retains its original paths, timestamps, and source hashes. The former `2026-09-06_rainbow_smoke_boundary_performance/` directory is now `classic/`, and `2026-09-06_sand_circles_performance/` is now `sand_circles/`. Those historical paths in result metadata identify the runs as recorded; current report links and experiment entry points use this project layout. Source-hash guards in older experiments still require their recorded baseline.
