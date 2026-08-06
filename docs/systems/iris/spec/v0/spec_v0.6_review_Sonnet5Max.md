---
title: Review of Iris Language Specification v0.6
reviewer: Claude Sonnet 5 Max
status: stable
---

Read the whole thing (all 1192 lines) — this is a considerably more mature document than a typical draft. A few threads worth pulling on, roughly in order of how much I'd weight them:

**Numeric appendices check out.** I ran the OKLAB, HSV, and HSL formulas and the Ten/Sten mappings through actual round-trip tests rather than eyeballing them:

- OKLAB forward→inverse round-trips to ~4e-7 max error over 200k random samples (and the forward/inverse matrix pairs multiply out to identity). That residual is inherent to the standard published OKLab coefficients, not a spec bug — worth knowing about only if you ever need bit-exact provability for something like the NaN compile-time-proof analysis.
- HSV and HSL round-trip to float64 epsilon (~1e-16).
- The Ten `abc↔aqr` mapping and the Ten↔Sten `×7/×143 mod 1000` mapping are both confirmed full bijections by brute force over all 1000 triples, and the worked example (`(1,2,3)` → `123` → `861`) checks out exactly.

**The resolution-inference table's "before any required rebasing" caveat needs a worked example for binary operators, or it'll get misread.** Around line 300, that table gives binary operators/scaling/local-1-ary-functions the same rule: "finest of every subject, operand, and effective option value." The two rebasing examples worked through right after it (line 315) are coord assignment and grouping. But per the division-effects table, binary operators _reset segmentation_ — that's a division change, which by the general rule at line 296 should trigger rebasing too, and it isn't a no-op here. Concrete case: if `x` is segment-resolved (uniform per current segment, not the whole partition) and you write `x + y`, the segmentation resets to one segment spanning the partition immediately after. A reader taking the table at face value would report the sum as still "segment-resolved" — but that claim is now stated against a segmentation that no longer exists at that point in the pipeline. Atoms are untouched by the reset, so the value that survives is atom-resolved, not segment-resolved (segment-resolved would silently collapse to partition-resolved, which is a real, incorrect upgrade of confidence — exactly the kind of thing that'd cause a `strict`-policy program to compile when it shouldn't, or an implementation to skip a runtime check it actually needs). Local 1-ary functions in that same table row don't have this problem, since function application is division-preserving. Worth either adding a third worked example for the binary-operator case, or explicitly noting which constructs in that row are exempt.

Small adjacent gap: the division-effects table (~line 223) has no row for scaling literals at all — only "Function application" is marked "division preserved." I'd guess scaling is meant to behave like a local function (division preserved), but since the resolution table lumps scaling in with binary operators — which _do_ reset division — it's worth an explicit row so that's not left to inference.

**Line 503 example looks like a typo.** "To sort by `a .B`, write `x !{a + .B}`." Every other example in that paragraph uses "a .B" to mean _compose_ — extract `a`, then apply `.B` to it (that's literally what `(x!a).B` and the `x!a\.B` equivalence both demonstrate). But `{a + .B}` doesn't compose them — it sums coord `a` with `.B` applied separately to the same subject, which is a different key entirely. I think this should be `x!{a.B}` (bundling the composition into one primary so it becomes the whole key, rather than `!`'s tight binding only grabbing `a`).

**Minor loose end: chroma `c`.** The "Coord extractors" section states extraction pulls "any coord from any coord system in the currently active vector space" — implying extractability requires membership in some coord-system's tuple. But `c` is explicitly extractable ("the runtime computes it on the fly") while belonging to _no_ registered tuple (`rgb`/`hsv`/`htl` all omit it). Doesn't seem to cause any actual ambiguity — the domain appendix is unambiguous about `c` — but the general extraction rule as worded doesn't quite cover its own stated exception.

**Two things that don't match what I've got on file from earlier sessions** — most likely just the design having moved on since then, but flagging in case something got dropped rather than superseded:

- I have "coordinate override syntax changed to `a:=expr`" as a locked-in decision. There's no `:=` anywhere in v0.6 — coord overrides are all via the `_`-suffixed updater-assignment mechanism (`a_`, `a__`, …) instead, which is consistently used throughout. Same feature, different syntax, or did `:=` mean something else that's since been dropped?
- I have "K as the canonical 0-ary constant seed" — but in this draft `K` is a linear-ramp (linspace) function in both domain appendices, not a constant. Possibly this is just old shorthand for something that's now just "value literals are 0-ary constants" directly, with `K` separately repurposed for the ramp.

Nothing else jumped out on a close read — the array-division model in particular (the four grouping operators, piecewise-marker interaction with each, the empty-input/empty-division-unit split) held up under some fairly adversarial re-derivation on my end. Want me to go deeper on any one section, or stress-test more of the worked examples the way I did the color-space math?
