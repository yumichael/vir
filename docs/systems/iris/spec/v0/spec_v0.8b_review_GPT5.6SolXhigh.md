---
title: Review of Iris Language Specification v0.8b
reviewer: GPT 5.6 Sol Xhigh
status: stable
---

I reviewed only `spec_v0.8b.md`. No files were changed.

## Findings

1. **[P1] “Empty partition” conflates zero entries with zero atoms.**\
   Empty siblings and explicit empty atoms are structurally significant ([line 270](spec_v0.8b.md#L270)), but blocking and striding on an empty partition produce a canonical segment containing zero atoms ([line 567](spec_v0.8b.md#L567)). For input `[({} {})]`, `#1` should retain two empty atoms in two blocks under the normal blocking rule, yet the empty-partition rule erases both. Likewise, resequencing says an empty partition admits no point index ([line 856](spec_v0.8b.md#L856)), although this partition has `N=2` indexable atoms. Define separate concepts such as **entry-empty** and **atomless**, then make resets preserve the atom list and apply the shortcuts only when `N=0`.

2. **[P1] Extraction of a coord shared by multiple coord systems has no selection rule.**\
   Registration order selects a coord system for assignments ([line 128](spec_v0.8b.md#L128)), while consistent shared-coordinate behavior is only a “should” ([line 130](spec_v0.8b.md#L130)). Extraction merely says to apply whatever mapping is needed ([line 708](spec_v0.8b.md#L708)). A permitted domain with two non-equivalent systems containing `x` therefore gives `v x` multiple meanings. Either apply the ordered-candidate rule to extraction too, or require all registrations of a readable letter to produce the same value. Derived-coordinate collisions also need a prohibition or priority rule.

3. **[P2] Ratio-to-count multiplication does not normatively identify its precision.**\
   The rule calls `q × N` a “theoretical product” but then says to multiply the `value_dtype` value by `N` ([line 466](spec_v0.8b.md#L466)). With `float32`, `.1 × 10` is exactly `1` if rounded as a `float32` multiplication, but the exact-real product of the stored float is slightly above `1`. Under `inexact_index_policy=error`, one interpretation succeeds and the other fails. State explicitly whether multiplication is IEEE `value_dtype` arithmetic or exact arithmetic on the stored float’s mathematical value.

4. **[P2] Count-derived and reduction functions lack enough floating-point detail for conformance.**\
   `P` says only to “sum” representatives ([line 1517](spec_v0.8b.md#L1517)); it does not define reduction order or accumulator dtype. For example, summing `[1e308, 1e308, -1e308]` left-to-right versus using a pairwise reduction can produce `inf` versus `1e308`. Similarly, `C` does not define conversion of a `count_dtype` count to `value_dtype`, despite the general claim that numeric-kind conversion occurs only in declared argument slots ([line 227](spec_v0.8b.md#L227)). The `numpy.linspace` descriptions for `K/J/O` also leave intermediate precision unclear when `value_dtype=float32` ([line 1446](spec_v0.8b.md#L1446)). Define evaluation order, accumulator dtype, and count-to-value conversion.

5. **[P2] Minimum and maximum do not define signed-zero ties.**\
   The spec makes negative zero observable in tagged output, but `&`, `|`, and the RGB `min`/`max` formulas specify only NaN behavior ([line 1376](spec_v0.8b.md#L1376), [line 1541](spec_v0.8b.md#L1541)). Different common minimum implementations return different signs for `min(-0.0, +0.0)`, and that difference is observable through division or printing. Specify the zero-tie result, ideally `min(-0,+0)=-0` and `max(-0,+0)=+0`, everywhere these operations appear.

6. **[P3] Tagged-array notation lacks a lexical contract for coord-system names.**\
   Coord systems are described as “named” ([line 126](spec_v0.8b.md#L126)), and the supposedly parseable notation embeds that name inside `space(coords)` ([line 374](spec_v0.8b.md#L374)), but no allowed alphabet or escaping rule is given. Define the name grammar—perhaps nonempty ASCII letters—or state that the spelling is necessarily the concatenated coord tuple.

Overall, v0.8b is internally cohesive for such a structurally rich language. The empty-unit distinction is the main blocking semantic issue; it currently changes or destroys explicitly significant structure.
