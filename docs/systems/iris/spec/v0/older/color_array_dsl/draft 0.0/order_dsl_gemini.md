# Formally Defined Color Reordering DSL

This DSL defines operations to reorder a sequence of items (colors) based on lazy-loaded numeric keys, mathematical combinations, tie-breaking groupings, and structural array manipulations.

## 1. Syntax Fundamentals

- **Base Order:** Lowercase/Uppercase letters (e.g., `a`, `B`) map to ascending/descending sorting arrays (keys).
- **Terminal Orders:**
  - `+` : Original order (stable sort).
  - `-` : Reverse of original order.
  - `~` : Random permutation.
- **Incompleteness vs. Completeness:** A base order (like `a`) is _incomplete_ because it may contain ties. Terminal orders (`+`, `-`, `~`) are _complete_. The entire expression implicitly appends `+` at the very end of evaluation if it is still incomplete, ensuring a deterministic final state.

## 2. Order Stems

### Linear Combinations

Keys can be mathematically combined to form a single new float-based sort key.

- **Syntax:** `{ [coeff]Key1 [+-] [coeff]Key2 ... }`
- **Coefficients:** Can be integers `5`, floats `2.5`, or fractions `1/3`.
- **Example:** `{5a+1/3B}` evaluates `5.0 * a_values + 0.333 * b_values`, returning a new incomplete order key.

### Grouping (Subordering by Ties)

To break ties in an incomplete order using another order, use parentheses `()`.

- **Syntax:** `BaseOrder(SubOrder)`
- **Example:** `a(b)` sorts by `a`, and any identical values in `a` are locally sorted by `b`.

## 3. Structural Operators

Operators can only be applied to _complete_ orders. If applied to an incomplete order, the order is implicitly completed with `+` before the operation.

### Stride and Split

- **Stride (`$n`):** Interleaves the array using a step size of `n`. (e.g., `order[0::n]`, `order[1::n]`, etc.). `n` must divide the array length.
- **Split (`/n`):** Divides the array into `n` equal chunks and interleaves them. Equivalent to `$(N/n)`.

### Shuffling Modifiers

- **Inter-group (`$~n` / `/~n`):** Shuffles the macroscopic blocks/strides against each other.
- **Intra-group (`$n~` / `/n~`):** Shuffles the elements _within_ each individual block/stride.

## 4. Segment Reordering

Applies different order logic to consecutive slices of the currently ordered array.

- **Syntax:** `BaseOrder[ SubOrder0 ; Index1 ; SubOrder1 ; Index2 ; ... ; SubOrderK ]`
- **Index Evaluation:** \_ If the value is a float/fraction, it must be between `0` and `1` (e.g., `0.5`, `1/2`) and it represents a proportion of the array length (e.g., `0.5 N`).

## 5. Namespacing

Allows context-switching for the meaning of base keys (e.g., `hsv` vs `rgb`).

- **Syntax:** `namespace<OrderExpression>`
  - There is also an empty string namespace that just looks like `<OrderExpression>`.
- **Scoping:** Namespaces apply to all keys within their `< >` brackets.
- **Nested scoping:** Inner definitions override outer ones. When used inside a Segment Reorder `[]`, each delimited segment `;` must declare its own namespace if a change is desired.

---

Make the reasonable assumptions that you noted. Some additional things to note:

- I actually want to be able to have things like `a$~3~` or `a/~3~`.
- For segment reordering, the indices in the middle are either integers or a float or fraction in the exclusive range (0, 1). Runtime checks should be made to verify that segments have nonnegative length.
- Namespacing is a little complex because the namespace letters appear without a prefix the same as the primitive order keys. I want to be able to put in a namespace anywhere where nonalphabetical characters denote the start and end of a section. E.g. I want `<a{rgb<b>+hsv<c>}>`, or `<a[rgb<b>;1/3;hsv<c>]>`.
- I actually want to require namespaces to be explicitly present at the top level for all orders except empty string, `+`, `-`, and `~`. The reason is because this allows the orders to be sortable as strings properly.
- I just want to call out, in an order like `<a(b[c;1/3;d])>`, it means every tied group after sorting by `a` has `b[c;1/3;d]` applied to it. Which means the `1/3` represents one third of the length of each group, which can be different for each group.
- An order like `<$3>` is actually legal, because the empty order preceding `$` is implicitly a `+` order.
- Likewise, `<[a;10;b]>` should be allowed. It means the given order has `[a;10;b]` reorder applied to it.
- Likewise, `<a[;1/2;b]>` should be allowed. The first segment keeps the `a` order from the parent.
- While it can be helpful to think of `+` as implicitly being tacked on when the order is at a place where it's expected to be complete, in implementation it does not really matter because we should probably use stable sort by default, and when that is done the `+` tie breaker order at the end comes for free.
- The order of operation is just all left-associative, except for grouping operators, which have their "natural" grouping association.
- For maximum freedom, `<a{b}>` should be legal and taken to mean the same thing as `<ab>` or `<a(b)>`.
- It will be helpful for the code to be able to recognize when superfluous operations are added, like when we have `<a(b)>` instead of the simplified `<ab>`, or `<a[<b>;1/2;]>` instead of the simplified `<a[b;1/2;]>`, and emit warnings in those cases.
- I actually want something like `<{+a}>` i.e. leading `+`s in linear combinations, just like how that's legal in normal arithmetic.

Please comment on if my additional points make sense or possibly have mistakes. Make your best attempt to interpret it.
Can you add your reasonable assumptions and all the points I just mentioned to the markdown doc I last shared with you and give me the updated markdown doc, following similar style to the existing doc?
