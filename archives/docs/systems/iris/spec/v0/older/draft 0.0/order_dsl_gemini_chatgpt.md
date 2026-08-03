# Formally Defined Color Reordering DSL

This DSL defines operations to reorder a sequence of items (colors) based on lazy-loaded numeric keys, mathematical combinations, tie-breaking groupings, structural array manipulations, and explicit namespacing.

The DSL evaluates to a permutation of indices. All sorting is stable unless randomness is explicitly requested.

---

# 1. Syntax Fundamentals

## 1.1 Base Keys

Lowercase and uppercase letters (e.g., `a`, `B`) map to ascending/descending numeric keys.

- Lowercase → ascending
- Uppercase → descending
- Keys may contain ties.

A base key by itself is an **incomplete order**.

---

## 1.2 Terminal Orders

- `+` : Original order (stable identity permutation)
- `-` : Reverse original order
- `~` : Random permutation

These are **complete orders**.

---

## 1.3 Incomplete vs Complete

An order is **incomplete** if it may contain ties.

An order is **complete** if it defines a total permutation.

Completion rules:

- Structural operators require a complete order.
- If an incomplete order appears where a complete order is required,
  it is implicitly treated as if `+` were appended.
- In implementation, this typically requires only stable sorting.

---

# 2. Namespacing

Namespaces change the interpretation of base keys.

## 2.1 Syntax

```
namespace<OrderExpression>
```

- `namespace` is an alphabetic string.
- `< >` delimit a namespace block.
- Namespaces may appear anywhere an OrderExpression is allowed.
- Inner namespaces override outer namespaces.

Examples:

```
< a >
< a{rgb<b>+hsv<c>} >
< a[rgb<b>;1/3;hsv<c>] >
```

## 2.2 Top-Level Requirement

All nontrivial orders must be wrapped in a top-level namespace:

Valid:

```
<>
<+>
<->
<~>
<a>
```

Invalid:

```
a
a(b)
a$3
```

Exception:
Empty string, `+`, `-`, and `~` are allowed without namespace.

---

# 3. Order Stems

Order stems define sorting logic before structural operators are applied.

All operators are left-associative unless otherwise noted.

---

## 3.1 Primitive Sequences

```
abC
```

Means:

- Sort by `a`
- Break ties by `b`
- Break remaining ties by `C`

Primitive sequences are incomplete.

---

## 3.2 Linear Combinations

Keys can be combined arithmetically to produce a new single key.

### Syntax

```
{ [sign] [coeff]Key [+|- ...] }
```

- Coefficients may be integers (`5`), floats (`2.5`), or fractions (`1/3`).
- Leading `+` or `-` is allowed.
- Unary `+` is permitted.
- Example:

```
{5a + 1/3B}
{+a - 2b}
```

Linear combinations produce a single numeric key and are **incomplete**.

They behave exactly like a primitive key.

Examples:

```
<a{b}>  ≡  <ab>  ≡  <a(b)>
```

---

## 3.3 Grouping (Tie Refinement)

To break ties using another order:

```
BaseOrder(SubOrder)
```

Meaning:

- Sort by BaseOrder.
- For each tied group, apply SubOrder within that group.

SubOrder may be any OrderExpression.

Example:

```
<a(b)>
<a(b[c;1/3;d])>
```

In `<a(b[c;1/3;d])>`:

- After sorting by `a`,
- Each tie group independently applies `b[c;1/3;d]`,
- Where `1/3` is evaluated relative to the size of that group.

Grouping binds naturally and overrides left-associativity.

---

# 4. Structural Operators

Structural operators require a complete order.
If applied to an incomplete order, completion is implicit.

All structural operators are left-associative.

---

## 4.1 Stride

```
$ [~] n [~]
```

- `n` must divide the array length.
- Leading `~` → shuffle stride groups (inter-group).
- Trailing `~` → shuffle within each group (intra-group).
- Both may be present:

```
a$~3~
```

---

## 4.2 Split

```
/ [~] n [~]
```

- Splits array into `n` equal contiguous blocks.
- Equivalent to stride with step size `N/n`.
- `n` must divide array length.
- Leading and trailing `~` allowed:

```
a/~3~
```

---

## 4.3 Empty Base Order

If a structural operator appears with no preceding order:

```
<$3>
```

The base order is implicitly `+`.

---

# 5. Segment Reordering

Applies different orders to consecutive segments of the current permutation.

## 5.1 Syntax

```
BaseOrder[ SubOrder1 ; Index1 ; SubOrder2 ; Index2 ; ... ]
```

Rules:

- Segments alternate: Order ; Index ; Order ; Index ; ...
- The final segment continues to end.
- Indices must be strictly increasing after evaluation.
- Runtime checks must verify all segment lengths are nonnegative.

## 5.2 Index Values

Index may be:

- Integer ≥ 0
- Float or fraction strictly in (0, 1)

If in (0,1):

- It represents a proportion of current segment length.
- Rounded using standard rounding rules.

Example:

```
<a[b;0.5;c]>
```

If inside grouping, proportions apply to group size.

---

## 5.3 Missing Segment Orders

Allowed forms:

```
<a[;1/2;b]>
```

Meaning:

- First segment keeps parent order.
- Second segment applies `b`.

Also:

```
<[a;10;b]>
```

Base order is implicitly `+`.

---

# 6. Operator Precedence

From highest to lowest:

1. Primitive keys
2. `{}` linear combinations
3. Grouping `()`
4. Namespace `< >`
5. Segment reorder `[]`
6. Stride / Split
7. Implicit completion

All operators are left-associative except grouping.

Example:

```
<a$2/3>
```

Means:

```
((a)$2)/3
```

---

# 7. Randomness

`~` produces a random permutation.

When used inside grouping or structural operators:

- Randomness applies only within that scope.
- RNG must be externally controlled for reproducibility.

---

# 8. Canonical Simplifications (Optional Warnings)

Implementations may warn when superfluous constructs are used:

```
<a(b)>          → equivalent to <ab>
<a{b}>          → equivalent to <ab>
<a[<b>;1/2;]>   → equivalent to <a[b;1/2;]>
```

These are semantically valid but not minimal.

---

# 9. Evaluation Model

1. Parse namespaced expression.
2. Evaluate order stem.
3. Implicitly complete if required.
4. Apply structural operators left-to-right.
5. Apply segment reorders.
6. Return permutation.

All sorts are stable by default.

---

# 10. Valid Special Forms

All of the following are valid:

```
<>
<+>
<~>
<$3>
<[a;10;b]>
<a[;1/2;b]>
<a$~3~>
<a/~3~>
<{+a}>
<a{b}>
```

---

# End of Specification
