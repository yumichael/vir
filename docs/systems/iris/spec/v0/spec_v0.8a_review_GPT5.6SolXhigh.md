---
title: Review of Iris Language Specification v0.8a
reviewer: GPT 5.6 Sol Xhigh
status: stable
---

I reviewed only `spec_v0.8a.md`; I did not inspect other spec versions, prior reviews, or implementation code.

## Findings

- [P1] Exact-rational provenance lacks propagation rules. [Line 71](spec_v0.8a.md#L71) explains how domain operations affect provenance, but not whether grouping, helper-value freezing, argument recontextualization, broadcasting, or structural operations preserve it. For length 49, `K^{1/49}` can either produce the exact offset `1` or—with provenance discarded—evaluate `float64(1/49) * 49` as `0.9999999999999999`, invoking the inexact-index policy. Define provenance as per-entry metadata and list the core constructs that preserve, select, broadcast, or discard it.

- [P1] Color’s `max`/`min` behavior with `nan` is unspecified. [Lines 1360–1376](spec_v0.8a.md#L1360) use `max(r,g,b)` and `min(r,g,b)`, but “IEEE operations” does not choose between NaN-propagating and number-preferring extrema. Consequently, an input such as `<nan 0.2 0.1>` can produce either `nan` or finite `v`/`c`, affecting mappings, sorting, and output policy. Specify the exact extrema semantics.

- [P2] Transformer length metadata is not quantified over caller-supplied divisions. [Lines 1173–1186](spec_v0.8a.md#L1173) define `input_length_divisor`, while transformers accept arbitrary atomization and blocking constrains atom counts rather than entry counts. For `<#2`, length 3 fails under default division but succeeds with two atoms spanning one and two entries. State that metadata ranges over all legal divisions—making this case divisor `1` and `assess_length(3)` indeterminate—or explicitly restrict it to default division.

- [P2] Permuter classification of an even `'` chain is contradictory. [Line 88](spec_v0.8a.md#L88) makes every even chain identity, but [lines 1203–1208](spec_v0.8a.md#L1203) can classify it as a value-changing core or domain operation. Thus `<{}''` is semantically identity but has no definite Permuter classification. State that parity normalization precedes value-changing analysis, or explicitly make written even chains invalid for permuters.

- [P3] [Line 1100](spec_v0.8a.md#L1100) references `_RNG enablement_`, but no such section exists. The intended target appears to be _Call-site keys and core RNG service_.

- [P3] The ASCII guarantee conflicts with environment syntax. [Line 15](spec_v0.8a.md#L15) says canonical source is ASCII-only, while [line 116](spec_v0.8a.md#L116) permits any nonempty, colon-free environment string, including Unicode. Restrict environment names or qualify the ASCII claim.

Overall, the division hierarchy, generalized-parenthesis projection, layout joins, and representative-read model are internally strong. The first four findings are the ones I would resolve before treating v0.8a as implementation-conformant.
