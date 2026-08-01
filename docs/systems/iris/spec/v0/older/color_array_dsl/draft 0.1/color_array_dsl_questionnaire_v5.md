AI prompt that generated this questionnaire:

> I have filled out the v4 questionnaire. I didn't raise a lot of new points. I still want a v5 questionnaire, but it should be shorter, and more targeted, asking only burning desires you have. And try to make the questions not open ended.
>
> Some extra notes that should hopefully be easy.
>
> - Note that in the 1-ary API, since the array length is given, the array length calculation is forward facing instead of backward from a target.
> - I also want an API that's like the 1-ary API but it checks at compile time that all operations only permute the input array. The compiled function should return the permuted indices as an array.

Sent to Claude Opus 4.7.

# Color array DSL — clarification questionnaire v5

Targeted round. Short. Closed-ended. Two themes:

- **AA–AE**: lock in the v4 corrections you made (so the addendum can be updated authoritatively).
- **BA–BC**: the new things you raised — forward-facing length in 1-ary mode, the new permutation-only API, plus a few small spec gaps that block writing the formal language definition.

Companion artifact: `color_array_dsl_addendum.md` — will be updated after this round.

---

## Section AA — Lock-in of v4 corrections

### AA1. `??` skips out, not back-left

You corrected U3/V3: `??` does **not** look leftward at a previous sibling `{…}`. Instead it skips **outward** to the next enclosing transform `{…}` block. So in a flat sibling chain `{…}{…}{…}` at the same nesting level, no number of `?`s can refer across siblings — only `?` (the immediate enclosing transform's input) is meaningful. To get a depth-2 reference, the inner transform must be **lexically nested** inside another transform.

Your example: `simple<{a=1,b=0,c=0}{{a_=a+1}{a_=??a+2}}>`.

My reading of this example:

- The outermost `{a=1,b=0,c=0}` is the initial value block (generates the base array).
- The next `{…}` is the **outer transform**, whose body is `{a_=a+1}{a_=??a+2}` — a sequencing of two inner transforms applied to the outer transform's input.
- Inside the outer transform, `{a_=a+1}` is the first inner transform; bare `a` = the outer transform's input snapshot.
- `{a_=??a+2}` is the second inner transform; `??` skips out to the **outer** transform's input (depth 2 from this inner transform's perspective).

**Burning question (AA1):** is the outer `{…}{…}{…}` form (transform body = several `{…}` siblings concatenated by juxtaposition, applied in sequence) a real construct in the DSL?

- [ ] A. Yes — a transform body's "operation" can itself be a sequence of transform-value `{…}` siblings, applied in order to the input. In the example, the outer `{…}` houses two such inner transforms.
- [ ] B. No — that's not what the example means. The actual nesting is: \***\*\_\_\_\*\*** (write).
- [x] C. Other / clarify: \***\*\_\_\_\*\***

**Your understanding:**

My bad, I forgot one thing, that a vector level transform has to have a value expression inside. So `simple<{a=1,b=0,c=0}{?{a_=a+1}{a_=??a+2}}>` is the correct way to do it.

I guess what I didn't mention clearly is that there are several varieties of `{...}` transforms, even when not considering the initial value definition usage of `{...}`. There is the vector level `{...}`, which needs to have a value expression involving `?` inside. There's the coordinate assignment `{a_=...}`, which does not need to explicitly use `?`, and then there is the coordinate level `{...}` transform which can be used as part of a coordinate level operation expression, e.g. inside the `...` part of `{a_=...}`. My mental model for how using multiple `?`s to reference outer values work is that they only reference inputs to wrapping braces going up, as long as those wrapping braces define transforms, not initial value or initial value grouping. Also, confusingly, `?` can possibly either refer to a vector or a coordinate array depending on where it appears.

This is probably a mouthful to grasp. I guess you can follow up on this in another questionnaire if you are not clear.

### AA2. `??` is invalid when there's no enclosing transform

Corollary of AA1: in 0-ary API mode, `??` at the top level of a generator is a compile error (no enclosing transform to skip out of, just the generation expression). Same for `??` inside an initial-value block at top level.

- [x] A. Yes — `??` requires at least two enclosing transforms; using it where insufficient depth exists is a compile error.
- [ ] B. Other: \***\*\_\_\_\*\***

**Your understanding:**

### AA3. `$n` direction (correction from U7)

You corrected my U7: for `$n`, `n` is the stride **stepping interval**, and the resulting blocks are `order[0::n], order[1::n], …, order[n-1::n]`. So `$/2` on length 6 has `n = 6/2 = 3`, blocks are every-3rd: `{0,3}, {1,4}, {2,5}` (using indices). For input `[101, 102, 103, 104, 105, 106]`:

- Blocks before reverse: `{101, 104}`, `{102, 105}`, `{103, 106}`.
- `$@/2` reverses block order: `{103, 106}, {102, 105}, {101, 104}` → `[103, 106, 102, 105, 101, 104]`.

(My v4 trace had n=2 instead of n=3 — I confused `$n` with `#n`.)

- [x] A. Yes — `$n` is "step by n" (every n-th into successive blocks); `#n` is "block size n" (consecutive runs).
- [ ] B. Other: \***\*\_\_\_\*\***

**Your understanding:**

### AA4. Self-reference at coord level (lock-in from W1)

Lock-in of your W1 answer:

- In `{a = expr}` (initial value), `expr` cannot reference `a` or `!a` or `!{… a …}` — coord-level self-reference is forbidden in initial value context.
- In `{a_ = expr}` (transform redefinition), `expr` may reference `a` (input snapshot) and `!a` (sort current values by input `a`); `a_` cannot self-reference.
- A redefined coord may be referenced in subsequent definitions in the same block via its `_`-suffixed form (e.g. `b_ = a_ + 1` reads the redefined a).
- Helper vars `.x` follow the same rule: no self-reference, but may be referenced after definition.

- [x] A. Yes, accurate.
- [ ] B. Adjust: \***\*\_\_\_\*\***

**Your understanding:**

### AA5. Piecewise-as-concat shortcut grammar (lock-in from W4)

Lock-in of your W4 answer: piecewise syntax is also allowed in initial value context, with the following equivalence:

- `{1;1/2;2}` ≡ `{1;1/2}_{2;1/2}`.
- `{1;1/3;2;1/3;3}` ≡ `{1;1/3}_{2;1/3}_{3;1/3}` (the trailing slot's length defaults to "remainder," i.e. `1 - sum(prior)`).
- Mixing piecewise shortcut and `_` concat at the same level is forbidden (must use one or the other).

The same pattern in **operation context** (within `[…]`) was already legal per the handwritten doc as `[op0;n;op1]`; this just extends the same syntax to value context.

**Burning question (AA5):** is the trailing-slot "remainder" rule correct, or must every slot specify its length explicitly?

- [ ] A. Trailing slot's length is the remainder; explicit lengths are required for all non-trailing slots.
- [ ] B. Every slot must specify its length, including the trailing one (i.e. `{1;1/2;2;1/2}`).
- [x] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

Ah, I guess I wasn't clear. The piecewise syntax, whether within `[...]` or `{...}`, mark entire prefix lengths, not just the length of each individual segments. But otherwise yes, the last piecewise segment is implied to take the rest of the length.

### AA6. `(perm)` length mismatch (lock-in from W7)

Lock-in: `(perm)` per-segment is allowed even when segment lengths vary. The semantic pass:

- **Compile-time reject** if any segment's length is statically known and is `≤ max_index_in_perm` (i.e. there exists a known-too-short segment).
- **Runtime reject** if at runtime any segment is too short (index out of bounds).
- Segments **longer** than the perm's arity: the perm applies to the first k elements (where k = perm arity); the remaining elements stay in their current relative order? Or is it an error?

**Burning question (AA6):** for a segment longer than the perm's arity, what happens?

- [ ] A. Error (compile if known, runtime otherwise) — perm arity must match segment length exactly.
- [ ] B. Apply perm to first k elements, leave remainder in current order.
- [ ] C. Apply perm cyclically (if segment length is a multiple of arity).
- [x] D. Other: \***\*\_\_\_\*\***

**Your understanding:**

It's not so much a `perm` as it is a `resequence`. Whatever you see inside the sequencing syntax is a new way to form an array out of the existing elements. If it so happens to be a permutation, ok, and if it's not, that's valid semantics too (but may not be allowed in permutation only context). B is the closest answer here; the fix is that the remainder of the order, which I understand as those items not indexed inside the `resequence`, are simply dropped.

Also, you shouldn't need to additionally write this down anywhere because it's already in the original handwritten notes, but remember that the sequencing syntax also allows for fractional indices and slices using `:`. You never mentioned them, so I was worried. But their usage is still explained in the handwritten notes.

I'm trying to tell you it's really simple, think of this syntax as a resequencing syntax, not as a permutation syntax. If it's `(resequence)`, you resequence the segments separately and then concatenate them. I edited the handwritten notes to change the term from "subsequencing" to "resequencing" for clarity, you can refer to that section (and only that section as the other sections are not updated) for clarity.

---

## Section AB — Re-clarification of W5 (proportional spread)

In v4 you said: "I don't understand what you mean here. Clarify."

Restating cleanly: SplitMix64 with `(seed, stream_id, position)` makes the i-th draw deterministic given those three. For a generator with parameter "spread" or random sample sites, two callers may want different distributions of the random output:

- **Position-locked**: draw `i` always uses stream position `i`. So for N=10 vs N=100, the first 10 draws are identical between the two calls.
- **Proportionally-locked**: draw `i` (out of N) uses stream position `floor(i × C / N)` for some constant C. So the random pattern looks "the same shape" at any N — useful for "spread N points across [0,1] with reproducible jitter."
- **Per-call independent**: each call uses its own substream; no relationship across N.

Your v3 wording "i-th draw is not the same for different lengths" suggests **proportionally-locked** semantics. AA wording in v4 §7.2 says "5th draw is also from position 5 (same position, different result due to the stream generator)" which sounds **position-locked**.

These are contradictory. Which is intended?

- [ ] A. **Proportionally-locked**: i-th of N draws from position roughly `i × C / N`. Pattern shape is N-stable.
- [ ] B. **Position-locked**: i-th of N draws from position i. Pattern shape changes with N.
- [x] C. **Per-call independent**: no cross-N coherence.
- [ ] D. Other: \***\*\_\_\_\*\***

**Your understanding:**

The proportionally locked idea is nice in intention, but it cannot be actualized, because the RNG is generating random samples per index, it makes no difference if the same proportioned indices get the same draw, since with the length changing you will add more elements which will surround the values at indices that are proportionally the same with noise.

---

## Section BA — 1-ary API: forward-facing length

You said: "in the 1-ary API, since the array length is given, the array length calculation is forward facing instead of backward from a target."

My reading:

- **0-ary API**: caller passes a target length `N`; emitter computes `length_base = LCM(divisibility constraints)` and rejects at runtime if `N % length_base != 0`. Length is propagated **backward** from the target through reorders, blockings, etc.
- **1-ary API**: caller passes input array of length `N` (already given); emitter still computes divisibility constraints, but they're checked **forward** against the input length.

### BA1. Forward-facing check is at runtime per-call, not at compile time

My understanding:

- The 1-ary compiled function still exposes a `length_base` (or equivalent constraint) as metadata.
- On each call, the input array's length is checked against `length_base`; mismatch raises a runtime error.
- Operations that change length (e.g. concat with `'`-prefixed integer slot, fixed-length piecewise) are still allowed in 1-ary mode and just transform the length forward.

- [ ] A. Yes — `length_base` is exposed; check is per-call.
- [x] B. No — input length determines `length_base` (only operations divisibility-constraining on the input matter; growth/shrink doesn't constrain caller).
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

### BA2. Length-changing ops in 1-ary mode

Operations that change the array length (concat with new fixed lengths, sequencing with a perm of different arity than input) are:

- [x] A. Allowed — the function's output length need not equal input length; metadata records the function from input length to output length.
- [ ] B. Forbidden — 1-ary functions must preserve length (output length = input length, always).
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

---

## Section BB — New: permutation-only API

> I also want an API that's like the 1-ary API but it checks at compile time that all operations only permute the input array. The compiled function should return the permuted indices as an array.

### BB1. API name and signature

Proposed: `compile_permuter(dsl_string)` produces a function with signature `(input_length: int, seed: int) → int_array`, where the returned int array `idx` of length `input_length` has the property that for any input array `arr`, the equivalent 1-ary call would produce `arr[idx]`.

(Note: the input array itself is _not_ needed — only its length — because operations are guaranteed value-independent permutations. RNG-driven `~` is included via `seed`.)

- [ ] A. Yes — name `compile_permuter`, signature `(input_length, seed) → int_array`.
- [ ] B. Different name preferred: \***\*\_\_\_\*\*** Signature: \***\*\_\_\_\*\***
- [ ] C. Signature should also accept `input_array` and return `(idx, permuted_array)`: \***\*\_\_\_\*\***

**Your understanding:**

No. The compiled function signature has to include the input array because the DSL can sort based on the input array’s coordinate values.

### BB2. What operations are allowed?

The compile-time permutation check would accept:

- All reorder ops: `!a`, `!{…}`, `@`, `~`, `#n`, `#/n`, `$n`, `$/n`, `^k`, intergroup variants.
- Sequencing `[perm]`, `(perm)`, `[(perm)]` — but only if the perm's image is a permutation of `[0..N-1]` (no length change, no repeats).
- Piecewise `[op0;n;op1;…]` where each `op_i` is permutation-valid.
- Chain operators `\`, `\\`.
- Wrappers `[inner]`, `(inner)` where `inner` is permutation-valid.

**Forbidden** (compile error):

- Any coord-level block `{a=…}` or `{a_=…}` (changes vector values).
- Concatenation `_` at top level (changes length).
- 1-ary value functions (`D`, `H`, `T:n:`, etc.).
- Colorspace switch `colorspace<…>` (no value transformation in this mode).
- Length-changing sequencing (e.g. `[1,3]` of length 2 against an input of length 4).

- [ ] A. Yes — that's the right partition.
- [x] B. Adjust: \***\*\_\_\_\*\***

**Your understanding:**

Everything is correct except vector space changing should be allowed because different vector spaces may have the same name for different coordinates and we would need to switch vector space to disambiguate between them.

### BB3. RNG-driven `~` in permutation-only mode

`~` is a permutation by definition (random shuffle), so it's allowed in permutation-only mode. The returned index array is seed-dependent.

- [x] A. Yes — `~` is allowed; index array varies by seed.
- [ ] B. `~` should be forbidden in permutation-only mode (deterministic indices only).
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

### BB4. Top-level wrap requirement

In 0-ary and 1-ary modes, the program must be wrapped in a vector space spec (`simple<…>`, `<…>`, etc.) per addendum §4.3.

In permutation-only mode, since no vector values are produced or read, the wrap is:

- [ ] A. Still required (for parser/DSL uniformity).
- [ ] B. Optional (since coords are never read or written, the wrap is meaningless).
- [x] C. Required only if any operation reads coord values (e.g. `!a` does — needs the space; `~` does not — could be wrap-free).

**Your understanding:**

---

## Section BC — Spec doc: small remaining gaps

A few small things blocking the writing of the formal specification doc.

### BC1. Whitespace between juxtaposed identifiers

Per §0.3, all whitespace is stripped before parsing. So `.H 5` ≡ `.H5`. Question: does the lexer reject ambiguous-after-stripping tokens, or is the stripping unconditional?

Example: in `simple<{a = T:3: I, b=0, c=0}>`, after stripping: `simple<{a=T:3:I,b=0,c=0}>`. The token `T:3:I` parses as `T:3:` (function with option) followed by `I`. No ambiguity.

But consider the prelude `=<.G = {I;1/2}_{1;1/2}>`. After stripping: `=<.G={I;1/2}_{1;1/2}>`. Fine.

**Burning question:** are there any situations where whitespace stripping creates a parse ambiguity that requires the user to insert a separator? (E.g. between a number literal and an immediately following lowercase letter that starts a coord-key?)

- [x] A. No — the grammar is unambiguous after whitespace stripping in all valid programs. (If user writes ambiguous tokens, they get a syntax error and must rewrite.)
- [ ] B. Yes — there are cases where a separator is required: \***\*\_\_\_\*\***
- [ ] C. The lexer requires whitespace as a token separator in some specific positions: \***\*\_\_\_\*\***

**Your understanding:**

The grammar is not intended to have any ambiguities. You must think through this and determine if I have made a mistake in including an ambiguity.

### BC2. `=<…>` and `<…>` — must they be at the very top level?

The prelude `=<…>` is at the **start** of a program; the vector-space wrap `simple<…>` is the **non-prelude** of the program. Can either appear nested inside the other or inside expressions?

- Prelude inside prelude: `=<.X = {=<.Y=2>.Y+1}>` — almost certainly nonsense.
- Vector-space wrap inside vector-space wrap: e.g. `simple<… ok<…> …>` (nesting `ok<…>` inside `simple<…>`). This was already touched on by W3.

- [ ] A. Both `=<…>` and the program's outermost vector-space wrap appear exactly once and only at the top level.
- [x] B. Vector-space wraps may nest (per §2.12 / §4.4 boundary conversion); preludes may not.
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

### BC3. Identifier alphabet for prelude functions

Lock-in: prelude function names are `.X` where `X` is exactly one capital letter (A–Z). Multi-letter names (`.FOO`), digit suffixes (`.F1`), and lowercase-or-mixed (`.foo`, `.Fa`) are all forbidden.

Helper var names (`.x`) are exactly one **lowercase** letter (a–z).

- [x] A. Yes — exactly one letter, capital for functions, lowercase for vars.
- [ ] B. Adjust: \***\*\_\_\_\*\***

**Your understanding:**

### BC4. Builtins shadowing

If a prelude defines `.D` and the registry already has built-in `D`, can the user use both in the same program? `D` (built-in) and `.D` (user) are distinguishable by the dot prefix, so:

- [x] A. Yes — both coexist; `.D` is the user version, `D` is the built-in. No shadowing.
- [ ] B. The prelude can override built-ins by name (`.F = …` shadowing `F` in the same scope).
- [ ] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

---

## Section BD — Acknowledgments

### BD1. DSL name confirmed

Per v4: **Iris**.

- [x] A. Confirmed; use "Iris" throughout the addendum and forthcoming spec doc.
- [ ] B. Reconsidering: \***\*\_\_\_\*\***

**Your understanding:**

### BD2. Next deliverable

After this v5 is answered, the natural next artifact is a single self-contained **Iris language specification** Markdown file that supersedes the handwritten doc + addendum + questionnaire trail.

- [ ] A. Proceed to write the spec doc once v5 is answered.
- [ ] B. Implementation first (parser + simple-domain interpreter), spec doc last.
- [x] C. Other: \***\*\_\_\_\*\***

**Your understanding:**

Another questionnaire, but only if you need it. Otherwise tell me you're done.

---

# User notes

Sorry, I forgot to mention, I thought through some changes on two matters:

1. Rotations should reset segmentation.
2. Do not allow sorting by explicit coordinates inside coordinate level expression.

_End of questionnaire v5._
