# Implementation plans

Implementation plans coordinate multi-step repository changes. They record intended outcomes, major decisions, and checkable milestones, but they are not normative specifications. Stable API and language contracts belong in the relevant system documentation; a plan should link to those documents when they exist.

## Plan index

| Plan                                                                                                       | Status    | Outcome                                                                                                                |
| ---------------------------------------------------------------------------------------------------------- | --------- | ---------------------------------------------------------------------------------------------------------------------- |
| [Native color representations and conversions](2026-08-01_native_color_representations_and_conversions.md) | Completed | Replace third-party runtime color conversion with tagged color arrays and native Numba kernels.                        |
| [Custom random-number generation](2026-08-02_custom_random_number_generation.md)                           | Planned   | Introduce a versioned, Numba-compatible keyed RNG service, migrate Rainbow Smoke, and provide Iris's RNG foundation.   |
| [Iris language implementation](2026-08-11_iris_language_implementation.md)                                 | Planned   | Compile and execute Iris source in the Digits and Color environments, with the conformance suite authored and passing. |
| [Formatting and linting coverage](2026-09-06_formatting_and_linting_coverage.md)                           | On hold   | Extend correctness checks to shell scripts and configuration files, with compatible VS Code support.                   |
| [Generative art golden fixtures](2026-09-27_generative_art_golden_fixtures.md)                             | Completed | Capture Grid Trees and Rainbow Smoke output baselines before environment upgrades.                                     |
| [Rainbow Smoke production indexes](2026-09-27_rainbow_smoke_production_indexes.md)                         | Completed | Integrate researched exact indexes and selection while preserving growth logic and selectable legacy behavior.         |
| [Rainbow Smoke integer storage](2026-09-28_rainbow_smoke_integer_width.md)                                 | Completed | Parameterize production indexes and measure integer-width speed tradeoffs.                                             |
| [Rainbow Smoke growth priority](2026-12-09_rainbow_smoke_growth_priority.md)                               | Completed | Add configurable nearest-neighbor tie-breaking and preserve historical artwork through node priority.                  |

## Convention

- Keep the plan index in chronological order, oldest first, using the nominal date in each plan's filename.
- Keep plans directly in `docs/plans/` with filenames of the form `YYYY-MM-DD_<name>.md`, using the plan's `Created` date and a descriptive `snake_case` name. Keep the original date when revising a plan and retain `README.md` as the directory index. Add subject subdirectories only if the flat directory becomes difficult to scan.
- Give every plan one lifecycle status: `Planned`, `On hold`, `In progress`, `Completed`, or `Superseded`. `On hold` preserves deferred work and research without scheduling implementation; resume it when the repository owner reprioritizes it.
- Record who wrote a plan when it was not written by the repository owner, naming a model together with its effort level as the [specification reviews](../systems/iris/spec/README.md#reviews) do.
- Use the common sections `Outcome`, `Decisions`, `Milestones`, and `Completion criteria`. Add other sections only when they materially help execution.
- Keep milestones large enough to represent meaningful integration points. Detailed task tracking belongs in the working task or pull request rather than the plan.
- Update the plan and index when its status changes. Retain completed plans as implementation history; a superseded plan should link to its replacement.
