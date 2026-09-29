# Rainbow Smoke integer storage and benchmark

Status: Completed

Created: 2026-09-28

Author: Codex (GPT-6 Astra; Extra High effort)

## Outcome

Support selectable signed index storage in the production Rainbow Smoke index portfolio and measure int32 versus int64 on the current Python environment before changing public defaults.

## Decisions

- Add `count_type` to index factories that previously fixed their address and label arrays to int32. Use the existing NumPy scalar-class convention. Preserve existing factory defaults and public dispatch choices.
- Propagate storage width into nested indexes and migration fallbacks. Retain fixed-width masks, offset templates, wide distance keys, and cumulative work counters.
- Compare current mixed storage, changed indexes alone, and coordinated graph/growth/index widths. Hold floating coordinates, source colors, ordering, seeds, and growth rules constant.
- At the user's request, this experiment imports production directly and records source hashes; it does not add another source snapshot. Keep its runner, measurements, and report under the existing Rainbow Smoke research project.
- Run serial warmed measurements with full-resolution confirmations, separate first-call overhead, exact output/RNG checks, and declared time/memory caps.

## Milestones

- [x] Parameterize production indexes and bindings without changing current selection defaults.
- [x] Verify both widths under mutation, migration, complete growth, golden fixtures, and JIT.
- [x] Measure representative full-resolution and difficult workloads, then investigate material differences.
- [x] Record recommendations, coverage limits, and the research progression summary.

## Completion criteria

Both widths retain exact artwork and RNG results for checked inputs; measurements distinguish compiled growth from preparation and compilation; code passes maintained checks; the report states whether integer width warrants a public setting or a per-index policy.

## Result

The [research report](../../research/2026-09-06_rainbow_smoke/integer_width.md) records 335 exact growths, including 171 at 4096×4096. Int64 adds 8% at the full-size median; coordinated int32 saves 1.2% at the median, with mixed effects and a confirmed eight-neighbor algorithm-0 benefit. Keep current defaults while exposing dtype selection in production factories and internal bindings. No implementation snapshot or dependency freeze was added.
