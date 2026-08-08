---
title: Review of Iris Language Specification v0.6b1
reviewer: Manual
status: stable
---

## Other notes

### Empty input

Empty input rule with binary operators needs work. Only allow empty input for binary operator when one side of the binary operator is explicitly filled and the whole result is wrapped in a grouping operator. Postfix operators's postfix argument cannot be left empty.

**Clarification**

A binary operator may omit exactly one operand only when its result is immediately enclosed by `{…}`, `[…]`, `(…)`, or `[(…)]`.

### Wording

Replace occurrences of “coord lookup” with "coord extraction".

### Wording again

Replace informal uses of the word “view” with an appropriate alternative ("view" suggests it's view only, which is not true).

### Function kinds

All the functions other than possibly the vector-native functions output a scalar. Additionally, the 1-ary functions are automatically overloaded (this is core behavior for any registered scalar producing 1-ary function) to accept a vector input, in which case they will broadcast and apply componentwise in the base coord system.

**Clarification**

All 0-ary producers output scalars. Non-vector-native 1-ary functions are scalar-to-scalar and lift componentwise to vector-to-vector using the vector space's base coord system. Thus vector `C` repeats the count per coord and vector `P` sums per coord; vector-native functions keep their declared kinds.

### Additional feature

Let's introduce a new postfix operator, `#!k`. It accepts a key `k` and segments each partition into runs of equal `k` atom-representative values. `k` can be anything that `!` accepts. `k`'s equality is same as sorting equality. It first resets segmentation in each partition before acting. It also throws on `nan`s in `k` same as sort.

### `N` and `M` option domain

Extend their `p` option domain to `(0, +inf]`, with the standard mathematical meanings for finite positive `p` and `p = +inf`.
