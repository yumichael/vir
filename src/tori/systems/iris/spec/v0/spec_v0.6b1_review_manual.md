## Other notes

### Empty input

Empty input rule with binary operators needs work. Only allow empty input for binary operator when one side of the binary operator is explicitly filled and the whole result is wrapped in a grouping operator. Postfix operators's postfix argument cannot be left empty.

**Clarification**

The implicit-input rule remains available for genuinely empty grouping bodies and piecewise slots. Its use as an omitted binary operand is narrower:

- A binary operator may omit exactly one operand.
- The result of that binary operator must be the complete ordinary-expression body immediately enclosed by one grouping operator: `{…}`, `[…]`, `(…)`, or `[(…)]`.
- The other operand must be explicitly present.
- The binary expression with the omitted operand cannot be nested inside a larger expression, helper definition, coord-assignment right-hand side, piecewise body, wrap body, or postfix argument unless it is first enclosed in its own grouping.
- Consecutive binary operators do not create an implicit middle operand.
- A postfix operation's required postfix argument can never be omitted.

Consequently, `{+4}`, `{4+}`, `[+4]`, `(+4)`, and `[(+4)]` are valid. Bare `+4`, `<+4`, `{+}`, `{A++B}`, `{r_=+4}`, and `[+4;1/2;]` are invalid. The latter two can write the intended nested expression explicitly as `{r_={+4}}` and `[{+4};1/2;]`.

### Wording

Replace occurrences of “coord lookup” with "coord extraction".

### Wording again

Replace informal uses of the word “view” with an appropriate alternative ("view" suggests it's view only, which is not true).

### Function kinds

All the functions other than possibly the vector-native functions output a scalar. Additionally, the 1-ary functions are automatically overloaded (this is core behavior for any registered scalar producing 1-ary function) to accept a vector input, in which case they will broadcast and apply componentwise in the base coord system.

**Clarification**

All 0-ary producers output scalar values.

Every registered non-vector-native 1-ary function supplies scalar-to-scalar core logic. Core automatically lifts that logic over vector input by applying it independently and componentwise in the active vector space's base coord system. The lifted call is therefore vector-to-vector; it does not output a scalar.

This lifting applies to pointwise functions and aggregators. In particular, `C` on vector input produces a vector containing the count in every coord, while `P` sums each coord independently. Vector-native functions instead use their explicitly registered kind contracts: Color `N` is vector-to-vector and `M` is vector-to-scalar.

### Additional feature

Let's introduce a new postfix operator, `#!k`. It accepts a key `k` and segments each partition into runs of equal `k` atom-representative values. `k` can be anything that `!` accepts. `k`'s equality is same as sorting equality. It first resets segmentation in each partition before acting. It also throws on `nan`s in `k` same as sort.

**Clarification**

Introduce a new postfix operator, `#!k`. It accepts any scalar primary accepted as a sort key and performs the following steps independently in every partition:

1. Reset the subject segmentation to one segment spanning the partition. Atom order and atom structure are unchanged.
2. Evaluate `k` against that reset subject under the ordinary sort-key argument contract, including argument-result recontextualization.
3. Read one representative key from every atom.
4. Before changing the reset segmentation further, fail under the same unconditional rules as sort if an atom has no key representative or any representative key is `nan`.
5. Without reordering atoms, divide them into maximal contiguous runs whose adjacent representative keys are equal under the same IEEE numeric equality used for sort ties. Each run becomes one result segment.

An empty partition produces the canonical one empty segment. Positive and negative infinity are valid keys. Because key evaluation occurs after the reset, segment-sensitive constructs inside `k` observe one spanning segment per partition.
