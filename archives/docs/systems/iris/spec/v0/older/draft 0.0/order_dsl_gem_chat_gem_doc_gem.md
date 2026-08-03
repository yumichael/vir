# **Formally Defined Color Reordering DSL**

This domain-specific language (DSL) defines operations to reorder a sequence of items (colors) based on lazy-loaded numeric keys, mathematical combinations, tie-breaking groupings, structural array manipulations, and explicit namespacing.

The DSL evaluates to a permutation of indices (a 1D array of integers). All sorting operations are **stable** unless randomness is explicitly requested.

## **1. Syntax Fundamentals**

### **1.1 Base Keys**

Lowercase and uppercase alphabetical characters (e.g., `a`, `B`) map to lazy-loaded numeric keys.

- **Lowercase (a-z)**: Represents an **ascending** sort based on the underlying key.
- **Uppercase (A-Z)**: Represents a **descending** sort based on the underlying key.

A base key by itself is an **incomplete order** because its values may contain ties.

### **1.2 Terminal Orders**

Special characters dictate complete, deterministic arrangements that do not rely on numeric keys.

- `+` : Original order (stable identity permutation).
- `-` : Reverse of the original order.
- `~` : Random permutation.

These are **complete orders** because they leave no ties unresolved.

Some numeric keys may also be specified as complete.

### **1.3 Incomplete vs. Complete Orders**

- **Incomplete Order:** An order that may contain unresolved ties (e.g., `a`, `ab`, `{2a+b}`).
- **Complete Order:** An order that defines an absolute, total permutation with no ties (e.g., `+`, `~`, a given complete key, or the result of a Stride operator or Segment reordering).

**Completion Rule (Implicit `+`):** Whenever an operation requires a complete order (such as a structural operator or the final return value of the DSL) but is given an incomplete order, the DSL **implicitly appends `+`**.

- _Example:_ If the user requests `<a$2>`, the incomplete order `a` is implicitly completed to `a+` (stable sort by `a`) before the stride `$2` is applied.

**Complete Orders cannot be subordered**, but can be be followed by operators or segment reorderings..

### **1.4 Limitations**

Whitespaces are not allowed. Whitespaces in examples here are for help with reading the string only.

## **2. Namespacing**

Namespaces dictate the context/dictionary from which base keys are fetched (e.g., `hsv` vs `rgb`).

### **2.1 Syntax**

`namespace<OrderExpression>`

- `namespace` is an alphabetic string `[a-zA-Z]*` (can be empty).
- `< >` delimit the namespace block.
- Namespaces may appear anywhere an `OrderExpression` is allowed.
- **Nested Scoping:** Inner namespaces override outer namespaces for the expression enclosed within them.

**Examples:**

- `<a{rgb<b>+hsv<c>}>` : Sorts by `a` (default namespace), breaks ties with a linear combo of `b` (from `rgb`) and `c` (from `hsv`).
- `<a[rgb<b>; 1/3; hsv<c>]>` : Sorts by `a`, splits into segments, orders the first segment by `b` (from `rgb`), and the second by `c` (from `hsv`).

### **2.2 Top-Level Requirement**

All nontrivial orders **must** be wrapped in a top-level namespace (even if the namespace identifier is an empty string, denoting the default namespace).

- **Valid Nontrivial:** `<>`, `<a>`, `<a(b)>`, `rgb<a$3>`
- **Invalid Nontrivial:** `a`, `a(b)`, `a$3`
- **Exception:** The empty string (meaning `+`), or the standalone terminals `+`, `-`, and `~` are allowed without namespace brackets.

## **3. Order Stems**

Order stems define sorting logic before macroscopic structural operators are applied. All stems are evaluated left-to-right.

### **3.1 Primitive Sequences (Concatenation)**

Concatenating keys evaluates them in sequence to break ties.

- **Syntax:** `abC`
- **Meaning:** Sort by `a` (ascending). Break any ties using `b` (ascending). Break any remaining ties using `C` (descending).
- Primitive sequences are incomplete orders unless the last symbol is complete.
- Complete keys cannot be followed by more keys or grouped suborderings. This is because they have no tied groups and therefore it is pointless to get a tiebreaker on them. They can only be followed by reordering operators, which uses the existing order to define a completely new order.

### **3.2 Linear Combinations**

Keys can be arithmetically combined to produce a single new float-based numeric key.

- **Syntax:** `{ [sign] [coeff]Key [+|- ...] }`
- **Coefficients:** May be integers (`5`), floats (`2.5`), or fractions (`1/3`).
- **Rules:** Leading `+` or `-` is allowed. Unary `+` is permitted. Multiplication is implicit via juxtaposition.
- **Examples:** `{5a + 1/3B}`, `{+a - 2b}`

Linear combinations produce a single numeric key. They act exactly like a primitive base key and are assumed to be incomplete.

- _Equivalence Example:_ `<a{b}>` is semantically equivalent to `<ab>`.

### **3.3 Grouping (Tie Refinement)**

To break ties using an isolated sub-expression, use parentheses.

- **Syntax:** `BaseOrder(SubOrder)`
- **Meaning:** Sort by `BaseOrder`. Identify all contiguous groups of tied elements. For _each_ tied group independently, apply `SubOrder` to just those elements.
- **Examples:** `<a(b[c;1/3;d])>` evaluates `a`. For every tie group in `a`, it takes that specific group, sort the group by `b`, splits it at the 1/3 mark of its local size, sorts the first third by `c` and the rest by `d`.

## **4. Segment Reordering**

Applies different order expressions to consecutive, non-overlapping contiguous slices of the currently ordered array. The resulting order is considered complete.

### **4.1 Syntax**

`BaseOrder[ SubOrder1 ; Index1 ; SubOrder2 ; Index2 ; ... ; SubOrderK ]`

- **Alternation:** The brackets contain alternating Orders and Indices. The final item must be an Order, which governs the sequence from the last Index to the end of the array.
- **Missing SubOrders:** `SubOrders` can be omitted.
  - `<a[;1/2;b]>`: The first segment inherits the sorted state of the `BaseOrder` (`a`) without applying any sub-sort. The second segment applies `b`.
- **Missing Base Orders:** `<[a;10;b]>` implies the `BaseOrder` is `+`. It takes the array in its current state, sub-sorts the first 10 elements by `a`, and the rest by `b`.

### **4.2 Index Values & Rounding**

Indices dictate the splitting points and must evaluate in a strictly increasing manner.

- **Integer (>= 0)**: Treated as an absolute array length from the start of the current scope.
- **Proportion (0 < x < 1)**: A float or fraction strictly between 0 and 1 exclusive. Represents a percentage of the _current segment length_ (or group size, if nested in ties).
- **Rounding:** Proportions are multiplied by the local array length and rounded to the nearest integer using standard Half-to-Even rounding (e.g., Python's `round()`).

## **5. Structural Operators**

Structural operators structurally manipulate the array. They require a complete order to make sense. If the preceding expression is incomplete, it is implicitly completed with `+` before the operator executes. The resulting order after a structural operator is performed is considered complete.

### **5.1 Stride**

Interleaves the array based on a step size.

- **Syntax:** `$ [~] n [~]`
- `n` must be a positive integer > 1 that perfectly divides the array length.
- **Modifiers:** \* Leading `~` (`$~n`): Shuffles the macroscopic stride groups (Inter-group).
  - Trailing `~` (`$n~`): Shuffles elements _within_ each stride group (Intra-group).
  - Both (`$~n~`): Applies both shuffles.

### **5.2 Split**

Divides the array into contiguous blocks and interleaves them.

- **Syntax:** `/ [~] n [~]`
- Splits the array into `n` equal contiguous blocks. Equivalent to a stride with step size `N/n`.
- `n` must perfectly divide the array length.
- Leading/trailing `~` logic applies identically to Stride.

### **5.3 Operator Chaining & Empty Bases**

- Operators chain left-to-right. `<a$2/3>` means stride by 2, then take the resulting order and split by 3.
- If a structural operator appears with no preceding order (e.g., `<$3>`), the base order is implicitly `+`.

## **6. Operator Precedence & Associativity**

When parsing the DSL, operations at the same level bind simply left to right, i.e. everything is left-associative. Grouping operators allow things inside the group to be done first.

**Disambiguation Example:**

`<a[b;0.5;c]$2>`

Because everything is left-associative, this evaluates as `( a[b;0.5;c] ) $2`. The segmenting is applied, implicitly completed by `+`, and the resulting complete order is then strided by 2.

## **7. Randomness Scoping**

The `~` operator produces a random permutation.

- **Global:** `<~>` scrambles the entire array.
- **Local:** When used inside Grouping or Segment Reordering (e.g., `<a(~)>` or `<a[~;0.5;b]>`), the randomness strictly applies _only_ to the elements within that specific sub-slice or tied group.
- Implementations should allow an external random seed for reproducibility.

## **8. Canonical Simplifications**

An implementation should recognize and optionally warn users of semantically valid but non-minimal constructs:

- `<a(b)> -> ≡ <ab>` _(Unless `b` contains complex nested structural operations, a simple tie-break is just a primitive sequence)_
- `<a{b}> -> ≡ <ab>` _(Linear combo of a single key is just the key)_
- `<a[<b>;1/2;]> -> ≡ <a[b;1/2;]>` _(Inner namespaces matching the outer namespace are redundant)_

## **9. Evaluation Model Summary**

To evaluate a valid DSL string:

1. **Parse** the expression into an Abstract Syntax Tree (AST) using the precedence rules.
2. **Traverse** the AST bottom-up:
   - Fetch base keys lazily from their respective _Namespaces_.
   - Compute _Linear Combinations_.
   - Resolve _Primitive Sequences_ and _Groupings_ to establish sorting boundaries.
   - Apply _Segment Reorders_ across determined slices.
3. **Implicitly Complete** any node that requires a complete order to proceed (e.g., before passing to a Structural Operator).
4. **Apply Structural Operators** left-to-right on the completed permutation array.
5. **Return** the final 1D integer index permutation.
