# Research projects

Keep each research project in `YYYY-MM-DD_<snake_case_topic>/`, using its creation date and retaining that date when revising it. Related investigations share one project and its `README.md` overview. Group studies into named subfolders when useful, keeping reports, implementation code, and reproducible scripts in the project. Scripts generate temporary modules outside the repository and write new measurements to standard output or the study's `results/` directory.

Keep the project list in chronological order, oldest first, using the nominal date in each project's directory name.

## Implementation and environment guidelines

Create research as independently runnable code within its project directory. Freeze a copy only when the code is directly under study or is an actively developed dependency. Import stable dependencies from their maintained location, regardless of their package. Keep experimental candidates in the project too, and record where copied code came from and why it is included.

Ideally, each experiment runner explicitly declares which source files or packages its project copies, making that boundary reviewable. Rainbow Smoke retains copies of its growth and preparation code, the Iris scaffold, and the spatial indexes with their distance/quickselect helpers. It imports framework helpers and general core utilities directly from `src`.

Use the repository's current dependencies and environment. Record the environment used for measurements in the research notes and result metadata; do not maintain separate research dependency pins, lockfiles, or environment snapshots. Changes to shared code or external dependencies can affect results and make earlier measurements less applicable.

Research code need not stay up to date or runnable indefinitely. Do not proactively repair it when a shared dependency changes. Repair a project when revisiting it, preserving the implementation being studied and recording consequential changes. Independent research code provides a reference for comparisons with production at later Git checkpoints; such comparisons still share the current environment and any directly imported production dependencies.

Production unit tests are not required for research code. Keep useful lightweight checks in the research project itself, with a way to disable JIT when compilation dominates checking time. Rainbow Smoke's [candidate checks](2026-09-06_rainbow_smoke/checks/README.md) compare exact output within each algorithm and configuration.

## Recorded evidence

Use `evidence/` for selected figures, compact result summaries, and small data files that support the reports. Keep existing selected files at their established paths when scripts depend on them. Generated files under `results/` are ignored by default. Explicitly stage an individual compact result when reproduction requires it at that path.

Archive raw logs, bulk measurements, generated source bundles, and other bulky evidence outside Git. Preserve original relative paths, record checksums and the run provenance, and link the archive and retrieval instructions from the research report. Keep recorded evidence unchanged when reorganizing code. Historical paths, commit IDs, and source hashes describe the original runs.

The commit gate and CI check the indexed research files against a 512 KiB per-file limit and a 24 MiB repository-wide research budget. The total includes reports and code as well as evidence, so the same limits apply anywhere within a research project.

## Projects

| Project                                                         | Scope                                                                                                             |
| --------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| [Rainbow Smoke](2026-09-06_rainbow_smoke/README.md)             | Performance and exact nearest-neighbor search for the classic algorithms (`a=0`, `a=1`) and sand circles (`a=2`). |
| [JIT test scheduling](2026-10-03_jit_test_scheduling/README.md) | Full-suite compilation reuse, worker scheduling, and separate local/CI profiles.                                  |
