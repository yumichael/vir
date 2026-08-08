# Order DSL — Human-Friendly and Unambiguous Specification

This document defines a domain-specific language (DSL) for producing a permutation of indices that reorders a NumPy array of colors.

The DSL **never modifies the array itself**. It only computes a permutation of indices.

The system is modular:

- Order keys are externally defined.
- Sorting is stable unless randomness is explicitly requested.
- All operators ultimately produce a complete permutation.

---

# 1. Core Concepts

## 1.1 Primitive Order Keys

Lowercase and uppercase letters represent predefined ordering keys.

Each key:

- Maps the array to a float value per element.
- Defines a sorting direction:
  - Lowercase → ascending
  - Uppercase → descending

The mapping from character to key logic is defined externally.

Example:

- `a` → ascending hundreds digit
- `A` → descending hundreds digit

The DSL does not define what a key means — only how keys combine.

---

## 1.2 Incomplete Orders

A sequence of primitive keys forms an _incomplete order_.

Example:

```
ab
```

Meaning:

1. Sort by `a`
2. Break ties by `b`
3. Preserve original order for remaining ties

Incomplete orders do not fully determine a total ordering.

If the current group of order keys ends incomplete, it is implicitly completed by `+`.

So:

```
ab
```

is equivalent to:

```
ab+
```

---

## 1.3 Complete Orders

A complete order produces a full permutation with no unresolved ties.

The following are complete orders:

| Symbol | Meaning                |
| ------ | ---------------------- |
| `+`    | Original order         |
| `-`    | Reverse original order |
| `~`    | Random permutation     |

Rules:

- Complete orders cannot be followed by additional primitive keys.
- Any operator applied to a complete order produces another complete order.

---

# 2. Linear Combination of Keys

Syntax:

```
(<expression>)
```

Where `<expression>` consists of terms of the form:

```
coefficient key
```

- Multiplication is implicit (juxtaposition).
- Coefficients may be:
  - Integer
  - Float
  - Fraction `m/n`
- All coefficients are converted to float.

Example:

```
(5a+1/3B)
```

Meaning:

- Compute 5 × key(a) + (1/3) × key(B)
- Sort by the resulting float

Rules:

- Parentheses are mandatory.
- Linear combinations always produce a complete order.
- A linear combination may contain only primitive keys (not full orders).

---

# 3. Group Tie Refinement

Syntax:

```
incomplete_order(suborder)
```

Meaning:

1. Apply `incomplete_order`.
2. For each group of tied elements,
3. Apply `suborder` within that group.

Example:

```
a(b/3)
```

Interpretation:

- First sort by `a`.
- Within tied `a` groups, apply `b/3`.

Rules:

- This syntax only applies when the outer order is incomplete.
- `suborder` must itself be a valid order.
- The result is always a complete order.

### Disambiguation Rule

Parentheses denote a linear combination if they contain:

- Arithmetic operators (`+`, `-`, `/`)
- Explicit coefficients

Otherwise, parentheses denote grouping for tie refinement.

Thus:

```
(5a+1/3B)     → linear combination
a(b/3)       → grouping
```

---

# 4. Postfix Operators

Postfix operators apply to a **complete order**.

They transform the resulting permutation.

Operators apply left-to-right.

---

## 4.1 Stride Operator

Syntax:

```
$n
```

Where `n` is an integer > 1.

Meaning:
If `order` produces a permutation `P`, then:

```
P = P[0::n] + P[1::n] + ... + P[n-1::n]
```

Constraint:

- The total element count must be divisible by `n`.

### Variants

- `$~n` → Shuffle stride groups
- `$n~` → Shuffle within each stride group

The result remains a complete order.

---

## 4.2 Split Operator

Syntax:

```
/n
```

Meaning:
Split elements into `n` contiguous groups of equal size.
Then interleave them:

Take first element of each group,
Then second element of each group,
Continue until all elements are used.

Equivalent to:

```
$(N/n)
```

where `N` is total element count.

Constraint:

- `N` must be divisible by `n`.

### Variants

- `/~n` → Shuffle groups
- `/n~` → Shuffle within groups

The result remains complete.

---

# 5. Segment Reordering

Syntax:

```
base_order[order0;pos1;order1;pos2;...;orderK]
```

Meaning:

1. Apply `base_order` to produce permutation `P`.
2. Divide `P` into segments:
   - First segment: `P[0:pos1]`
   - Second: `P[pos1:pos2]`
   - ...
   - Final: remaining elements
3. Apply `order_i` to each segment separately.

Rules:

- Number of inner orders must equal number of segments.
- Positions must be strictly increasing.
  - While the stated numbers must be strictly increasing,
    if they are noninteger, when they are converted to integer indices
    they may not be strictly increasing and result in some segments with 0 length, which is fine.
- Positions may be:
  - Integer
  - Float
  - Fraction `m/n`
- Non-integers are rounded.

After segment reordering, the order is complete.

Examples:

```
a[b;5;B]
```

---

# 6. Namespaces

Syntax:

```
namespace<order>
```

Purpose:
Allows the same letter to mean different keys under different namespaces.

Rules:

1. The top-level order must be namespaced,
   unless the entire order is:

   - empty
   - `+`
   - `-`
   - `~`

2. Namespaces may be nested inside:

   - `()`
   - `[]`

3. Inside `[]`, each inner segment can declare its own namespace.
   Namespcaes undeclared will inherit the namespace in the level containing it.

Example:

```
ns0<order0[ns1<order1>;5;ns2<order2>]>
```

```
ns0<order0[ns1<order1>;5;order2]>
```

---

# 7. Order Completion Rules

An order is considered complete if it:

- Ends in `+`, `-`, or `~`
- Is a linear combination
- Uses grouping refinement
- Has had stride/split applied
- Has had segment reorder applied

If the full expression ends incomplete, append `+`.

---

# 8. Execution Model

The DSL evaluates to:

```
Permutation: ndarray of indices
```

Evaluation should:

- Use stable sorting unless randomness is requested
- Never recompute keys unnecessarily
- Support lazy evaluation of key computations
- Allow grouped computation for shared color space conversions

---

# 9. Randomness

All random operations (`~`, `$~`, `/~`) must:

- Use an explicit RNG
- Be reproducible if seeded

---

# 10. Error Conditions

The following must raise errors:

- Using primitive keys after a complete order
- Stride or split where divisibility fails
- Mismatched segment counts in `[]`
- Missing namespace in required contexts
- Invalid linear combination syntax

---

# Summary

This DSL defines a structured, composable system for:

- Hierarchical sorting
- Weighted key combinations
- Group-level refinement
- Post-sort permutation transforms
- Segment-specific reordering
- Namespaced key resolution

All expressions evaluate to a complete permutation of indices.
