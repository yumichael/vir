AI prompt that generated this questionnaire:

> Ok, I filled the questionnaire. You know the drill, let's do another round. We need to generate enough examples using the Simple domain to cover all aspects of the non-random based behavior in the DSL.

> Keep the addendum updated. Another one of your goals for each iteration is to keep the addendum in a state such that another AI agent can freshly look at just my original handwritten spec along with the addendum and come to the same understanding of the DSL specification and implementation plan as you do.

> In editing the addendum, separate the sections purely specifying the DSL and standard color domain definitions, vs the implementation approach including the Simple domain definitions.

> Also please be aware there may be typos or mistakes in my responses, so be sure to think hard about consistency and raise any concerns.

> If it could help you think, you can also update the grammar files. Since I didn't read them, you can completely revamp them if you want.

> Also another small ask, help come up with name for this DSL. Maybe an acronym, maybe not.

Sent to Claude Opus 4.7.

# Color array DSL — clarification questionnaire v4

This round:

- Confirms the refined segmentation model (rule #3: `!a` **refines** by subdividing, not replacing).
- Tests all non-RNG aspects of the DSL using the **Simple domain** with concrete hand-traced examples.
- Introduces and validates the new 0-ary/1-ary **compilation API** distinction.
- Tests the new `?`, `??`, `??a` transform accessor syntax.
- Tests the new `=<...>` prelude marker.
- Raises concerns where consistency or clarity is unclear.

Companion artifact: `color_array_dsl_addendum.md` — updated with all v3 feedback and v4 changes.

---

## Section T — Segmentation refinement semantics (critical fix from v3)

### T1. Segmentation rule #3: `!a` refines by subdividing existing segments

Your clarification: "`!a` **refines** segmentation by subdividing each existing segment into ties under `a`, not replacing the entire segmentation."

**Concrete trace with Simple domain:**

Input: `[123, 101, 222, 212]` (length 4).

- Initial segmentation: one whole segment `{123, 101, 222, 212}`.
- `!a`: subdivide by a-ties. a-values: [1, 1, 2, 2].
  - Segment `{123, 101}` (a=1) stays as one sub-segment.
  - Segment `{222, 212}` (a=2) stays as one sub-segment.
  - Result: `[123, 101, 222, 212]` (order may not change if already sorted). Segmentation after: `{123, 101}`, `{222, 212}`.
- `!b` (applied to the above segmentation): refine each a-segment by b-ties.
  - Segment `{123, 101}`: b-values [2, 0]. Ascending sort: `[101, 123]`. Refined to `{101}`, `{123}`.
  - Segment `{222, 212}`: b-values [2, 1]. Ascending sort: `[212, 222]`. Refined to `{212}`, `{222}`.
  - Result: `[101, 123, 212, 222]`. Segmentation after: `{101}`, `{123}`, `{212}`, `{222}` (four singletons).

Confirm this "refine-by-subdividing" semantics matches your intent:

- [x] A. Yes — `!a` then `!b` subdivides the a-segment by b-ties.
- [ ] B. Partial — adjust rule for:
- [ ] C. No — segmentation should work differently:

**Your understanding:**

### T2. Contrast: `!a[!b]` vs `!a!b`

Using the same input `[123, 101, 222, 212]` as T1.

- `!a!b`:
  - `!a` → `[123, 101, 222, 212]`, segments `{123, 101}` (a=1), `{222, 212}` (a=2).
  - `!b` per segment refines by b within each a-segment:
    - `{123, 101}` b=[2, 0] → `[101, 123]`.
    - `{222, 212}` b=[2, 1] → `[212, 222]`.
  - Final values: `[101, 123, 212, 222]`. Segments: `{101}`, `{123}`, `{212}`, `{222}` (4 singletons).

- `!a[!b]`:
  - `!a` → `[123, 101, 222, 212]`, segments as above.
  - `[!b]` resets to whole-array as one segment, then sorts globally by b. b-values [2, 0, 2, 1] → `[101, 212, 123, 222]`. Output is one whole segment.
  - Final values: `[101, 212, 123, 222]`. Segments: `{101, 212, 123, 222}` (one segment).

So `!a!b` and `!a[!b]` differ in both **values** and **segmentation**. The role of `!a` is preserved by `!b` (which refines within a-segments) but discarded by `[!b]` (which resets to one segment and sorts globally by b).

Confirm:

- [x] A. Yes — both values and segmentation differ as shown.
- [ ] B. Other.

**Your understanding:**

### T3. Rotation with segment wrapping

**DSL (1-ary API):** `simple<!a^1>`, applied to input `[100, 322, 211, 322]` (length 4).

- `!a`: a-values [1, 3, 2, 3]. Stable sort asc: `[100, 211, 322, 322]`. Segments: `{100}` (a=1), `{211}` (a=2), `{322, 322}` (a=3).
- `^1`: rotate left by 1 → `[211, 322, 322, 100]`.

Per §1.7 #7, rotation preserves segments but a segment spanning the rotation boundary is split into a suffix (at start) and prefix (at end). Here no segment spans the boundary (the a=3 pair stays together at positions 1-2, and the a=1 singleton wraps to position 3). Resulting segmentation: `{211}`, `{322, 322}`, `{100}`.

Confirm:

- [x] A. Yes.
- [ ] B. Other.

**Your understanding:**

---

## Section U — Simple domain worked examples

Assume all examples use `simple<>` vector space (coords `a`, `b`, `c`; mod-10 arithmetic; N=6 target length).

### U1. Basic generation with coord-level operations

**DSL (0-ary API):** `=<.G = {I;1/2}_{1;1/2}> simple<{a=.G,b=2,c=3}>`

Prelude defines `.G` as the concatenation of `I` (integer linspace `[0, N-1] mod 10`) and the literal `1`, each taking half the length. (Both `I` and `1` are 0-ary values in this initial-value context.)

For N=6: `I = [0, 1, 2, 3, 4, 5]`.

`.G = {I;1/2} _ {1;1/2}`:

- First segment: `I` for length 3 → `[0, 1, 2]`.
- Second segment: `1` for length 3 → `[1, 1, 1]`.
- Concatenated: `[0, 1, 2, 1, 1, 1]`.

Main DSL:

- `a = .G = [0, 1, 2, 1, 1, 1]`.
- `b = 2 = [2, 2, 2, 2, 2, 2]` (constant value broadcast).
- `c = 3 = [3, 3, 3, 3, 3, 3]`.

Final colors: `[023, 123, 223, 123, 123, 123]`.

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U2. Transform with coordinate redefinition (preferred bare-letter form)

**DSL:** `simple<{a=1,b=2,c=3}{a_=a+1,b_=b}>`

Generate base: `a=1, b=2, c=3` → `[123, 123, 123, 123, 123, 123]` (length 6).

Transform `{a_=a+1, b_=b}` — bare `a`, `b` denote the input snapshot at block entry (per addendum §2.11):

- `a` (input snapshot) = 1.
- `a_` = `(1+1) mod 10` = 2.
- `b_` = `b` = 2 (unchanged).
- `c` is not redefined, so it remains 3.

Result: `[223, 223, 223, 223, 223, 223]`.

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U3. Nested transforms with depth-2 accessor `??`

**DSL:** `simple<{a=1,b=0,c=0}{a_=a+1}{a_=??a+2}>`

(Bare `a` at depth 1 = input snapshot. `??a` is required for depth 2 because bare letters only see depth-1.)

- Base generation: `[100, 100, 100, 100, 100, 100]`.
- First transform `{a_=a+1}`: `a` (input to T1) = 1 → `a_ = 2` → `[200, 200, 200, 200, 200, 200]`.
- Second transform `{a_=??a+2}`: `??a` refers to depth-2 input (the base generation's `a` = 1). So `a_ = 1+2 = 3` → `[300, 300, 300, 300, 300, 300]`.

Confirm:

- [ ] A. Correct.
- [x] B. Other.

**Your understanding:**

Actually `??` and more question marks should step out of the current `{...}` transform block to the next enclosing `{...}` transform block, not look left for a previous `{...}` block. So the `??` here would go a up a level outside the entire DSL string, which would be the input string had this snippet been a 1-ary API input, but it cannot be because it's an initial value expression so `??` should not be allowed in this way here.

An example that would work with `??`: `simple<{a=1,b=0,c=0}{{a_=a+1}{a_=??a+2}}>`

### U4. Piecewise reorder with segmentation state

**DSL (1-ary API):** `simple<!a[!b;2;!'b]>`, applied to input `[100, 200, 110, 210]` (length 4).

- `!a`: a-values [1, 2, 1, 2]. Sort asc: `[100, 110, 200, 210]`. Segments: `{100, 110}` (a=1), `{200, 210}` (a=2).
- `[!b;2;!'b]`: piecewise slicing at index 2.
  - Slice `[:2]` = `[100, 110]`, sort asc by b: b=[0,1] → `[100, 110]` (order unchanged).
  - Slice `[2:]` = `[200, 210]`, sort desc by b: b=[0,1] → `[210, 200]` (reversed).
  - Result: `[100, 110, 210, 200]`.
  - Segmentation after piecewise: `{100, 110}`, `{210, 200}` (the two slices).

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U5. Sequencing at reorder level

**DSL (1-ary API):** `simple<[1, 3, 0, 2]>`, applied to input `[111, 222, 333, 444]` (indices 0, 1, 2, 3).

`[1, 3, 0, 2]` is a sequencing operation that permutes the array: take elements at indices 1, 3, 0, 2 → `[222, 444, 111, 333]`.

Segmentation after `[...]`: one whole segment (per rule: `[perm]` resets to one segment).

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U6. Per-segment sequencing with `(perm)`

**DSL (1-ary API):** `simple<!a(1, 0)>`, applied to input `[111, 122, 211, 222]`.

- `!a`: a-values [1, 1, 2, 2]. Stable sort: `[111, 122, 211, 222]`. Segments: `{111, 122}` (a=1), `{211, 222}` (a=2).
- `(1, 0)`: per-segment length-2 permutation (swap):
  - `{111, 122}` → `{122, 111}`.
  - `{211, 222}` → `{222, 211}`.
- Result: `[122, 111, 222, 211]`. Segmentation unchanged: `{122, 111}`, `{222, 211}`.

(See W7 for what should happen if a segment's length doesn't match the permutation's arity.)

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U7. Stride with intergroup reversal

**DSL (1-ary API):** `simple<$@/2>`, applied to input `[101, 102, 103, 104, 105, 106]` (length 6).

`$/2` means blocks of size 6/2 = 3. Without reversal:

- `[101, 102, 103, 104, 105, 106]`
- Take every 2nd: `[101, 103, 105]`, then `[102, 104, 106]` → `[101, 103, 105, 102, 104, 106]`.

`$@/2` reverses the block order:

- Blocks: `{101, 103, 105}`, `{102, 104, 106}`.
- Reversed: `{102, 104, 106}`, `{101, 103, 105}` → `[102, 104, 106, 101, 103, 105]`.

Confirm:

- [ ] A. Correct.
- [x] B. Other.

**Your understanding:**

This is easy to make a mistake on even though the handwritten doc unambiguously documents what happens here. Recall from the handwritten doc on `$n`:

> Using Python slice notation (not part of my DSL!), it means at first we take `order[0::n]`, then concatenate by `order[1::n]`, then `order[2::n]`, until we get through all the elements.

Here we have `/2`, so the `n` is 3. Which means we take every 3rd. You mistakenly have the transpose order.

The correct blocks before reversing is `{101, 104}, {102, 105}, {103, 106}`, then after reversing it's `{103, 106}, {102, 105}, {101, 104}`.

Leave a comment in the chat output letting me know if this original interpretation is confusing.

### U8. Blocking with refinement

**DSL (1-ary API):** `simple<!a#/2!b>`, applied to input `[111, 211, 121, 221, 112, 212]` (length 6).

- `!a`: a-values [1, 2, 1, 2, 1, 2]. Sort asc: `[111, 121, 112, 211, 221, 212]`. Segments by a: `{111, 121, 112}` (a=1), `{211, 221, 212}` (a=2).
- `#/2`: block size 6/2 = 3. Redefine segmentation to blocks: `{111, 121, 112}`, `{211, 221, 212}` (coincidentally the same as a-segments!).
- `!b`: refine each block by b-ties.
  - Block 1: b=[1,2,1]. Ascending sort: `[111, 112, 121]`. Refined to `{111, 112}`, `{121}`.
  - Block 2: b=[1,2,1]. Ascending sort: `[211, 212, 221]`. Refined to `{211, 212}`, `{221}`.
  - Final result: `[111, 112, 121, 211, 212, 221]`.
  - Segmentation: `{111, 112}`, `{121}`, `{211, 212}`, `{221}` (four segments).

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U9. Concat with ratio lengths and length-base divisibility

**DSL (0-ary API):** `simple<{a={1;1/2}_{2;1/4}_{3;1/4}, b=0, c=0}>`

All-ratio regime, denominators {2, 4, 4}. LCM = 4, so `length_base = 4` and the caller must pass `N` as a multiple of 4. With N=8:

- Segment 1: value `1` × 8·(1/2) = 4 → `[1, 1, 1, 1]`.
- Segment 2: value `2` × 8·(1/4) = 2 → `[2, 2]`.
- Segment 3: value `3` × 8·(1/4) = 2 → `[3, 3]`.
- Concatenated `a`: `[1, 1, 1, 1, 2, 2, 3, 3]`.

Final colors: `[100, 100, 100, 100, 200, 200, 300, 300]`.

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U10. Prelude custom function in generation

**DSL (0-ary API):** `=<.T = {2;1/2}_{3;1/2}> simple<{a=.T, b=0, c=0}>` (length_base = 2)

Prelude `.T` is a 0-ary value definition: concat of two halves, the first emitting constant `2`, the second emitting constant `3`. No `?` is used; this is initial value context.

For N=8:

- `.T` segment 1: value `2` × 4 → `[2, 2, 2, 2]`.
- `.T` segment 2: value `3` × 4 → `[3, 3, 3, 3]`.
- `.T` = `[2, 2, 2, 2, 3, 3, 3, 3]`.

Main DSL: `a = .T`, `b = 0`, `c = 0`.

Final colors: `[200, 200, 200, 200, 300, 300, 300, 300]`.

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U11. Helper var `.x` at coord level

**DSL (0-ary API):** `simple<{.x = I, a = .x, b = D.x, c = T:1: .x}>` (N=5)

- `I = [0, 1, 2, 3, 4]` (integer linspace mod 10).
- `.x = I = [0, 1, 2, 3, 4]`.
- `a = .x = [0, 1, 2, 3, 4]`.
- `b = D.x = (2*x) mod 10 = [0, 2, 4, 6, 8]`.
- `c = T:1: .x = (x+1) mod 10 = [1, 2, 3, 4, 5]`.

Final colors: `[001, 122, 243, 364, 485]`.

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U12. Negation prefix `'` on functions and keys

**DSL (1-ary API):** `simple<!'a>`, applied to input `[100, 300, 200, 500, 400]`.

`!'a` sorts descending by `a`. a-values: 1, 3, 2, 5, 4. Descending: 5, 4, 3, 2, 1. Result: `[500, 400, 300, 200, 100]`.

Then within `simple`, consider also `simple<{a = 'I, b=0, c=0}>` (N=5):

- `I = [0, 1, 2, 3, 4]`. `'I` is `I` with all values negated. In simple domain mod-10: `'0 = 0, '1 = 9, '2 = 8, '3 = 7, '4 = 6` → `a = [0, 9, 8, 7, 6]`. (Per simple-domain function table, `Y(x) = (10-x) mod 10`. Is `'I` the same as `YI`?)

Confirm:

- [x] A. `!'a` correct; `'I` produces `[0, 9, 8, 7, 6]` (same as `YI`).
- [ ] B. Other / clarify the relationship between `'` and `Y`.

**Your understanding:**

### U13. Function with options `:…:`

**DSL (0-ary API):** `simple<{a = T:3: I, b=0, c=0}>` (N=5)

`T:3:` is the simple-domain `T` function with parameter `y = 3`. `T:3:.x = (x+3) mod 10`.

- `I = [0, 1, 2, 3, 4]`.
- `a = T:3: I = [3, 4, 5, 6, 7]`.

Final colors: `[300, 400, 500, 600, 700]`.

Confirm:

- [x] A. Correct.
- [ ] B. Other.

**Your understanding:**

### U14. Chain operator `\\` resetting segmentation

**DSL (1-ary API):** `simple<!a \\ @>`, applied to `[100, 300, 200, 100]` (length 4).

- `!a`: a-values [1, 3, 2, 1]. Sort asc: `[100, 100, 200, 300]`. Segments: `{100, 100}` (a=1), `{200}`, `{300}`.
- `\\`: resets segmentation to one whole segment.
- `@`: reverse the whole array → `[300, 200, 100, 100]`. One whole segment.

Compare to `simple<!a @>` (no `\\`): bare `@` would apply per-segment, reversing each tie group in place → `[100, 100, 200, 300]` (unchanged since the only multi-element group is identical).

Confirm:

- [x] A. Correct: `\\` resets segmentation, then `@` reverses whole array.
- [ ] B. Other.

**Your understanding:**

### U15. Bare-letter snapshot semantics (input frozen at entry)

**DSL (1-ary API):** `simple<{a_=a+1, b_=a+2, c_=a+3}>`, applied to input `[100, 200, 300]`.

All three RHS expressions reference bare `a`, which per addendum §2.11 is the **input snapshot**, not the just-redefined `a_`. So even though `a_` is being computed in the same block, `b_` and `c_` see the input value of `a`, not `a_`.

Per-element trace (input a values `[1, 2, 3]`):

- Element 0: `a=1` → `a_=2`, `b_=3`, `c_=4` → `234`.
- Element 1: `a=2` → `a_=3`, `b_=4`, `c_=5` → `345`.
- Element 2: `a=3` → `a_=4`, `b_=5`, `c_=6` → `456`.

Result: `[234, 345, 456]`.

Contrast: if bare `a` had instead picked up the redefined `a_`, then `b_=a+2` would be `(a+1)+2=a+3` instead of `a+2`. The result would have been `[245, 356, 467]`. The **correct** result is `[234, 345, 456]`.

Confirm:

- [x] A. Correct: bare `a` = input snapshot, regardless of `a_` redefinition.
- [ ] B. Other.

**Your understanding:**

---

## Section V — New syntax features (0-ary vs 1-ary API, new prelude marker, new `?` syntax)

### V1. Prelude marker change: `=<...>` instead of `?<...>`

The user's clarification: prelude is now `=<definitions>` because `?` is reserved for transform input depth accessors.

**DSL (0-ary API):** `=<.H.x = H.x> simple<{a=.H 5, b=0, c=0}>` (N=6)

(Note: function names are restricted to a single capital letter, so we name the prelude function `.H`. Confusingly the body re-uses the built-in `H` (half) — they are distinguishable because `.H` is dot-prefixed.)

Prelude `.H.x = H.x`: a 1-ary function that just delegates to the built-in `H` (half: `x // 2`).

Main DSL: `a = .H 5` — RHS is value context; `5` is a 0-ary constant (broadcast to length N). `.H` is a 1-ary function applied to that value. Each entry: `H(5) = 5 // 2 = 2`.

- `a = [2, 2, 2, 2, 2, 2]`.
- `b = 0 = [0, 0, 0, 0, 0, 0]`.
- `c = 0 = [0, 0, 0, 0, 0, 0]`.

Final colors: `[200, 200, 200, 200, 200, 200]`.

Confirm the `=<...>` syntax is clear:

- [x] A. Yes.
- [ ] B. Other / confusing.

**Your understanding:**

### V2. Transform accessor: bare `a` vs `?a` (preferred form)

Per the bare-letter rule (addendum §2.11), inside a transform body `{a_=…}` the bare letter `a` is the input snapshot — equivalent to `?a` and preferred.

**DSL (preferred form):** `simple<{a=1,b=0,c=0}{a_=a+1}>`
**DSL (verbose, equivalent):** `simple<{a=1,b=0,c=0}{a_=?a+1}>`

Both produce the same result. Base: `[100, 100, 100, 100, 100, 100]`. Transform: `a_ = 1+1 = 2`. Result: `[200, 200, 200, 200, 200, 200]`.

Confirm:

- [x] A. Yes, bare `a` ≡ `?a` and is preferred at coord level.
- [ ] B. Other.

**Your understanding:**

### V3. Depth-2 accessor with coord: `??a`

**DSL:** `simple<{a=1,b=0,c=0}{a_=a+1}{a_=??a+2}>`

(Depth-1 references use bare `a`; depth-2 must use `??a` since bare letters only see depth-1.)

- Base: `[100, ...]`.
- First transform: `a_ = a + 1 = 2`.
- Second transform: `??a` refers to the base (depth-2 input), so depth-2 a = 1. `a_ = 1+2 = 3`.

Result: `[300, ...]`.

Confirm `??a` works as described:

- [ ] A. Yes.
- [x] B. Other.

**Your understanding:**

This is exactly the same example as U3.

### V4. 0-ary API: generation from scratch

**DSL:** `simple<{a=I,b=0,c=0}>` (0-ary API, no `?` at top level)

Compiled with 0-ary API `compile_generator(dsl)`:

- Signature: `(length: int, seed: int) → vector_array`.
- Call: `gen(6, seed=0)` → `[000, 100, 200, 300, 400, 500]` (using simple `I = [0,1,2,3,4,5]`).

Confirm the 0-ary API is clear:

- [x] A. Yes.
- [ ] B. Other.

**Your understanding:**

### V5. 1-ary API: transformation of input

**DSL (1-ary API):** `simple<{a_=a+1,b_=b,c_=c}>`, applied to input `[123, 234, 345, 456, 567, 678]`.

The DSL string at top level is an **operation expression** (per addendum §5.4). Here it is a single transform-value `{…}` applied to the implicit input. Compiled with 1-ary API `compile_transformer(dsl)`:

- Signature: `(input_array: vector_array, seed: int) → vector_array`.
- Call result: only `a` is incremented; `b` and `c` are unchanged. Per-element trace:
  - 123 (a=1, b=2, c=3) → 223
  - 234 (a=2, b=3, c=4) → 334
  - 345 → 445
  - 456 → 556
  - 567 → 667
  - 678 → 778
- Final: `[223, 334, 445, 556, 667, 778]`.

Confirm:

- [x] A. Clear.
- [ ] B. Other / confusing.

**Your understanding:**

### V6. 1-ary API with explicit piecewise at top level

**DSL (1-ary API):** `simple<[{a_=a+1};3;{a_=a}]>`, applied to input `[111, 222, 333, 444, 555, 666]` (N=6).

Piecewise `[…;3;…]` at top level in 1-ary mode:

- Slice `[:3]`: apply transform `{a_=a+1}` → `[211, 322, 433]`.
- Slice `[3:]`: apply transform `{a_=a}` (identity on a) → `[444, 555, 666]`.
- Result: `[211, 322, 433, 444, 555, 666]`.

Confirm this top-level piecewise is allowed in 1-ary mode:

- [x] A. Yes, allowed.
- [ ] B. No, forbidden (implicit wrapping in `[...]` prohibits nesting).

**Your understanding:**

---

## Section W — Concerns and consistency checks

### W1. Potential ambiguity: `!a` at coordinate level vs `!1` at coordinate level

At coordinate level, two similar-looking operations:

- `a = !a` (inside `{…}`) — this would reorder the coordinate array `a` by its own values (self-sort).
- `a = !1` — this also sorts `a` by itself (the "1" denotes "self").

Are these equivalent, or is `!a` forbidden in initial value context (since it refers to an output being defined)?

Concern: can a coordinate array reference itself during definition? The handwritten doc (L-269) says variables can't be redefined; does this extend to self-reference?

**Answer:**

If it's `{a=...}`, the `...` cannot reference `!a`. If it's `{a_=...}`, we can use `!a`, which means sort the possibly transformed current values by the original `a` values. This is different from `!1`, which just mean sort the current values.

In general, self-reference is clearly understood to be not allowed if you think of the coordinate context as freezing all definitions of input coordinates, and only allowing one time definitions of new coordinates that are appended with `_` or more `_`s combined.

### W2. Length propagation in piecewise concat

In `{a={1;1/3}_{2;1/3}_{3;1/3}, …}`, the LCM of denominators is 3. So the compiled function's `length_base = 3`, and the caller must pass `N ∈ {3, 6, 9, 12, …}`.

But what if one concat segment uses a fixed integer (e.g. `{1;5}_{2;ratio}…`)? The user said all-fixed or all-ratio, not mixed. In all-fixed mode, `length_base` is the sum of fixed lengths. In all-ratio mode, `length_base` is the LCM of denominators.

Is this correct, or does `length_base` need further refinement (e.g. for cases where ratios resolve to an integer multiple)?

**Answer:**

In fixed mode, `length_base` cannot be understood as the same concept because it implies the array has to be `length_base`, rather than a multiple of `length_base`. What we can do for fixed length mode is to say the length has to be known to add up to the whole length, by enforcing using complement lengths using `'`.

I didn't think very hard about using fixed length mode. It could be helpful if you come with a more concrete example for me to explore. But this is low priority as I'm ambivalent about even supporting fixed length mode in concatenation.

### W3. Coordinate system membership across transforms

If a transform starts in RGB and switches to OKLCH mid-way, then accesses RGB again, are the coordinate names (r, g, b) re-interpreted as OKLCH components (which don't exist)? Or does the system throw an error?

Example: `simple<{a=1, b=0, c=0}{a_=a} pqr<{p_=p+1}> {a_=a}>`

Is the final `{a_=a}` valid (referring back to the `a` coord of the base color in `simple` space), or is there a context error because the active space is `pqr`?

**Answer:**

I never defined `pqr` as a valid vector space name. The wrapping in `pqr<...>` is unnecessary because the `simple` vector space already has the `pqr` coordinate system. Removing the `pqr` here, it makes sense. You just transform into `pqr` space, set the `p` coordinate, then transform back to set the `a` trivially.

### W4. Segmentation state in piecewise value definitions

Does piecewise syntax apply to **value expressions** in initial value context, not just operation expressions?

Example: `a = {1;1/2} _ {2;1/2}` (concat at value level).

Under the refined segmentation rules (§1.7), segmentation is a reorder concept. At value level, what does segmentation mean? Is there no segmentation (one implicit segment)? Or does piecewise at value level create a "staged" output?

**Answer:**

Let's also allow piecewise syntax in initial value context. So `a={1;1/2;2}` = `a={1;1/2}_{2;1/2}`. To avoid confusion you can't mix piecewise syntax with concatenation at the same level.

### W5. RNG proportional spread: stream variance with length

Your clarification: "i-th draw is not the same for different lengths." But how should the test suite verify this? If we call the same generator with N=10 and N=100, the 5th draw is at different stream positions, so it will be different. That's expected.

But should the **relative** distribution be the same (e.g., the 5th draw is always in the "middle 10%" of the stream, regardless of N)? Or is there no requirement for proportional coherence?

**Answer:**

I don't understand what you mean here. Clarify.

### W7. Per-segment permutation length must match segment length

In U6 (original), `(1, 0)` is length 2 but per-segment application landed on length-1 singletons. This appears to be a malformed program. Should the semantic pass:

(A) Reject any `(perm)` whose length doesn't match every segment's length statically?
(B) Allow at compile time, error at runtime if a segment has wrong length?
(C) Something else (e.g., infer that length-1 segments accept the trivial perm, and broadcast `(1,0)` only to segments of length ≥ 2)?

**Answer:**

We do allow `(resequence)` even if `resequence` doesn't match every segment's length. But we should reject at runtime if a resequence specification references an index too large for a segment, and also reject at compile if segment lengths are known ahead of time (e.g. by blocking).

### W6. Bare letters in transform bodies — RESOLVED

Per user clarification: in a coord-level block, the bare letters' values are snapshotted at block entry. Inside a transform body `{a_=…, b_=…}`:

- Bare `a` (no underscore) means input-a, frozen at entry — equivalent to `?a`.
- Bare `a` is the **preferred** form; `?a` is permitted but verbose.
- `a_` is the redefined a (per DAG rules).
- Bare letters never pick up redefined `_`-suffixed values; they always refer to the input snapshot.

So `{a_=?a, b_=a+1}` is equivalent to `{a_=a, b_=a+1}` ≡ `{a_=?a, b_=?a+1}`. All three give: a* = input_a, b* = input_a + 1.

(Recorded in addendum §2.9 and §2.11. No further answer needed.)

---

## Section X — DSL naming

Please suggest a name for the DSL. The handwritten doc refers to it as "color array generation and ordering DSL" but that's unwieldy.

Some criteria:

- Short enough for communication (acronym preferred, but not required).
- Memorable.
- Evocative of the domain (colors / vectors / arrays / ordering / transformation).
- Not already a common term.

Suggested names for feedback:

- **IRIS** (Indexing, Reordering, Interpolation System) — short, sounds like the eye/rainbow connection, related to color.
- **PRISM** (Pixel Reordering & Interpolation Segmentation Model) — longer, but descriptive.
- **VORTEX** (Vector Ordering & Reorder Transformation Expression) — emphasizes vectors, transformation, expressiveness.
- **SPLICE** (Specification for Pixel Linear Expression & Coordinate Interpolation) — a bit forced.
- **RECODE** (Reorder and Coordinate DEfinition) — clear acronym but less poetic.
- **RADIAL** (? — can't find a good fit).

Your preference or alternative suggestion:

**Answer:**

Iris.

---

## Section Y — Grammar updates and handwritten doc review

### Y1. Grammar notes (§6 of the grammar_notes.md)

The grammar notes file refers to `?N` accessor syntax, which is now deprecated in favor of repeating `?`. Should we update the grammar and notes, or is that out of scope for this iteration?

**Answer:**

The grammar at this stage is throwaway, don't bother with it. My handwritten notes are for me to edit only.

### Y2. Handwritten doc inconsistencies with new features

The handwritten doc predates the 0-ary/1-ary API distinction, the `=<...>` prelude marker, and the refined segmentation rules. Should we:
(A) Leave the handwritten doc as-is (historical artifact) and let the addendum be the source of truth?
(B) Update the handwritten doc in-place (edits at key lines)?
(C) Create a separate "DSL language definition" document that supersedes the handwritten doc?

**Answer:**

Handwritten doc is only updated by me. I will want a separate DSL language definition that supersedes previous documents, but wait for my more specific instructions on how to write it.

---

## Section Z — Meta: questionnaire process

### Z1. Questionnaire fatigue?

This is the 4th round of detailed clarification questionnaires. Is this cadence productive, or would it be better to start implementation and discover issues through code?

**Answer:**

I think I'm done updating language syntax and semantics. But we need to document more.

### Z2. Next steps after v4

Once you've reviewed this questionnaire, should we:
(A) Move to implementation (phase 1: parser bring-up with the updated grammar)?
(B) Do another clarification round (v5) focusing on specific remaining gaps?
(C) Create a formal specification document (e.g., a single Markdown file that reads like a language spec)?
(D) Something else?

**Answer:**

(B) and hopefully that's the last one, because I did leave some items open. But almost everything should be clear now, so the v5 questionnaire should be a lot shorter.

---

_End of questionnaire v4._
