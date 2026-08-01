# **10. Addendum: Derived Keys, Parameterized Keys, and Segment Shorthands**

This section documents additional syntactic extensions that expand the DSL while remaining backward compatible with the semantics defined earlier.

---

# **10.1 Derived Keys (Linear Combination Syntax)**

Linear combinations of keys are expressed using a **Derived Key constructor**.

### **Syntax**

`!{LinearExpression}`

Where `LinearExpression` consists of a sequence of signed key terms.

A term may contain:

- an optional sign (`+` or `-`)
- an optional coefficient
- a key

Multiplication is implicit via juxtaposition.

Coefficients may be integers (`2`), floats (`0.5`), or fractions (`1/3`).

### **Examples**

`<!{a+b}>`\
`<!{a+2rgb<b>}c>`\
`ok<!{a+2rgb<b>}c>`\
`<!{ok<a>+hsv<v>}>`

### **Semantics**

`!{...}` constructs a **derived numeric key**. The resulting key behaves exactly like a primitive base key and may appear anywhere a key is allowed.

Example: `<!{a+b}c>` means:

1. Sort by `a + b`
2. Break ties using `c`

### **Namespace Propagation**

Namespaces apply recursively to keys inside the linear expression unless overridden locally.

Example: `ok<!{a+2rgb<b>}>`

Conceptually expands to `!{ok<a> + 2*rgb<b>}`.

### **Restrictions**

Coefficients are only valid inside `!{}` expressions.

Nested derived keys are not permitted. For example, `!{a + !{b+c}}` is invalid.

---

# **10.2 Parameterized Keys**

Keys may optionally accept parameters using curly braces.

### **Syntax**

`Key{ParameterList}`

Example:

`<a{option=2}>`

### **Semantics**

A parameterized key represents a **variant of a base key** whose behavior is modified by named parameters.

Parameters consist of key-value assignments.

Example structure:

`key{param=value,param=value,...}`

Example:

`<a{mode=2}>`\
`<d{metric=l2}>`

Parameter interpretation is defined by the key implementation.

### **Interaction with Namespaces**

Namespaces apply to the entire parameterized key.

Example:

`ok<a{mode=2}>`

This means the key `a` within namespace `ok`, configured with parameter `mode=2`.

### **Use with Derived Keys**

Parameterized keys may appear inside derived keys.

Example:

`<!{a{mode=2}+2b}>`

### **Restrictions**

Parameter blocks must appear immediately after the key identifier.

Example (valid):

`a{mode=2}`

Example (invalid):

`a {mode=2}`

Parameter blocks always attach to the nearest preceding key identifier.

---

# **10.3 Segment Reordering Shorthands**

Segment reordering syntax can be abbreviated for common patterns.

---

## **10.3.1 Equal Segment Repetition**

### Syntax

`[Order;/n]`

### Meaning

Split the array into `n` equal contiguous segments and apply the same sub-order to each segment.

### Expansion

`[a;/4]` is equivalent to `[a;1/4;a;2/4;a;3/4;a]`.

### Example

`~[a;/4]`

This means:

1. Start with a random permutation.
2. Divide the array into four equal segments.
3. Sort each segment independently by `a`.

---

## **10.3.2 Explicit Split Lists**

Multiple segment boundaries can be specified using parentheses.

### Syntax

`[Order;(Index1,Index2,...)]`

### Expansion

`[a;(1/4,1/2)]` is equivalent to `[a;1/4;a;1/2;a]`.

### Index Rules

Indices follow the same rules defined earlier in the specification:

- Integers ≥ 0 represent absolute positions.
- Fractions or floats `0 < x < 1` represent proportions of the local segment size.

---

# **10.4 Namespace Interaction with Segment Shorthands**

Namespaces may wrap any order expression, including segment reorderings and shorthand constructs.

Example:

`ok<[a;/4]>`

This applies the `ok` namespace to all keys inside the segment operation.

Conceptually equivalent to:

`[ok<a>;1/4;ok<a>;2/4;ok<a>;3/4;ok<a>]`.

Inner namespaces may override the outer namespace locally.

Example:

`ok<[a;1/2;rgb<b>]>`.

---

# **10.5 Parsing Guarantees**

The extended syntax remains unambiguous due to the following properties:

1. `!{}` always produces a single atomic key.
2. Coefficients may appear only inside `!{}`.
3. Parameter blocks `{}` always attach to the immediately preceding key identifier.
4. Parentheses `()` in segment syntax are only interpreted as split lists within `[]`.
5. Namespace scopes follow the existing nested override rule.
6. All shorthand constructs expand to canonical syntax defined earlier in the specification.
