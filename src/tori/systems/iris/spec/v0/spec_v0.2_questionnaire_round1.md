---
title: Iris v0.2 Spec — Questionnaire Round 1
status: awaiting answers
---

# Iris v0.2 Spec Questionnaire — Round 1

## How to use this file

Each question is followed by an **Answer:** block. Write your answer between the `<<<` and `>>>` markers — keep the markers so I can mechanically extract your answers. Add freeform commentary anywhere; you can also strike through or rewrite my question if I asked it wrong. Sub-questions under a single heading can be answered together in one block or split — your call.

If a question's answer is "I haven't decided — propose something," just write `PROPOSE` inside the block and I'll bring back a proposal in round 2.

If a question is moot or I misunderstood, write `MOOT` and (optionally) why.

---

## 1. Postfix function application — basic syntax

The v0.2 changes say "Make functions call postfix everywhere the original prefix syntax is used." I need to nail down exactly how the surface form looks.

### 1.1 Application direction

In v0.1, function juxtaposition was right-to-left within a unit: `SQF` meant `S(Q(F(x)))`. In the new postfix world, I assume juxtaposition is left-to-right: `xFQS` means `S(Q(F(x)))`. Confirm?

Also confirm: at top of a value expression with a value seed at the far left, the seed flows rightward through postfix-applied functions. E.g. for old `{a=1,b=2,c=3}` followed by some functions, we'd now write `{a=1,b=2,c=3} F G H`.

**Answer:**

```
<<<
CONFIRM to both
>>>
```

### 1.2 How negation prefix `'` attaches to a postfix function

In v0.1, `'F` was "F with output negated" and appeared in a prefix function position. Now F is postfix. Is the syntax still `'F` (the apostrophe glued to the letter that sits in a postfix slot), so you'd write `x'F` to mean "negated-F of x"? Or does the negation move somewhere else?

**Answer:**

```
<<<
CONFIRM, but also quickly give me tradeoffs for both sides and ask me for a decision to stick with this way directly in the chat before you make more changes.
>>>
```

### 1.3 How options `:...:` attach to a postfix function

Confirm options still glue to the function letter on its right side: e.g. `xF:opt0,opt1:` means "apply `F:opt0,opt1:` to x." Or does the postfix flip place the options before the letter?

**Answer:**

```
<<<
right side
>>>
```

### 1.4 Combined: function + negation + options + scaling

Show me the canonical postfix form for: "apply `F:a,b:` with output negated, then scale the result by 3, then apply `G`." My guess: `x'F:a,b:3G` (where `3` postfix is the scaling function from §1.5/§3). Confirm or correct.

**Answer:**

```
<<<
CONFIRM, but like I said earlier ask me again in chat regarding the negation form.
>>>
```

### 1.5 Reading direction summary

In v0.1, the surprising rule was "functions right-to-left, postfix ops left-to-right within a unit." With everything postfix now, do all juxtaposed components — functions, postfix ops, scaling literals — read uniformly left-to-right? Or is there still some split?

**Answer:**

```
<<<
left to right
>>>
```

---

## 2. Number literals — constant vs scaling

The v0.2 changes say: number literals are 0-ary constants when standing alone as a term, and 1-ary scaling functions when applied postfix to a term to their left. Also: when standalone, they may NOT directly carry postfix ops.

### 2.1 Standalone `5`

What is the **shape** of `5` standing alone? A single scalar broadcastable to the current subarray? An array-of-scalars of length matching the current subarray length? Something else? (In v0.1, `5K` would have been "length-N array of 5s.")

**Answer:**

```
<<<
Single scalar. Remember the general rule, the shape kind is always the most specific shape kind interpretation possible.
>>>
```

### 2.2 `2K` (where K is now what `I` used to be — the closed linspace ramp)

Parse `2K` in v0.2: I read this as "2 is a constant, K is applied postfix" = `K(2)`. But `K` is a 0-ary function in v0.1 and (per §C.1) becomes the closed ramp in v0.2 — is K 0-ary or 1-ary in v0.2? If 0-ary, `2K` is illegal (K takes no argument); if 1-ary, what does "K of scalar 2" mean (a length-N ramp ignoring its argument)?

**Answer:**

```
<<<
In general, a 0-ary function gets implicitly converted to a 1-ary function in operation context, where it just ignores its argument.
I changed the changes notes, so `2K` will just evaluate to the same thing as `K` instead of being illegal.
>>>
```

### 2.3 Scaling syntax: `K2` vs `2K`

To express "the linspace ramp K, scaled by 2," is the v0.2 syntax `K2` (K then postfix-scale-by-2)? Confirm. And `2K` (if legal) means something different — what?

**Answer:**

```
<<<
CONFIRM to first question.
`2K` - here `K` ignores the result of `2` and just replaces `2` with itself.
>>>
```

### 2.4 Why standalone literals can't take postfix ops

Confirm my reading: `5@` would be ambiguous because is the `@` postfix-applying to scalar 5 (illegal — can't reorder a scalar), or is something else going on? The restriction is there to keep parsing clean — confirm and let me know if you want a more interesting reason recorded in the spec.

**Answer:**

```
<<<
We will not make it illegal for maximal expressivity. `5` is a single scalar in each individuation, meaning it can only possibly have one segment. Proceed as normal (`@` ends up not doing anything).
>>>
```

### 2.5 Separator `\` for adjacent numbers

The example `x^3\4` shows you need `\` to separate "rotate by 3" from "scale by 4." Confirm `\` joins units, and `^3` and `4` are separate units. Without `\`, `x^34` would parse the `34` as a single integer literal (so "rotate by 34") — right?

**Answer:**

```
<<<
CONFIRM
>>>
```

---

## 3. Coordinate extraction as a function

You wrote: "Coordinate extraction now acts like a function." In v0.1 you could write `?a` or bare `a` to extract the `a` coord of an input.

### 3.1 Surface syntax

Is coord extraction now just `a` written postfix? E.g. `vector_expr a` (with the new postfix-everything rule, this becomes "the a-coord of vector_expr"). Confirm. And presumably each coord letter is registered as a 1-ary function (per coord system in scope) in the function namespace?

**Answer:**

```
<<<
CONFIRM. But it's important to characterize coord letters not as being "registered as 1-ary functions in the function namespace". To standardize our naming I would prefer to keep functions and coord extractions separate.
>>>
```

### 3.2 Disambiguation from coord-assignment LHS

In `{a=expr_a, b=expr_b}`, the bare `a` on the LHS is an assignment target, not a function call. How does the parser distinguish? Is the rule "bare letter immediately followed by `=` inside a brace-group is an assignment target"? Are there other ambiguities (e.g. inside `[]`/`()`)?

**Answer:**

```
<<<
It is as you suggested. I can't think of any other ambiguities.
>>>
```

### 3.3 Coord extraction and coord system mappings

If I write `s_vector_expr a` and `s` is in HSV view (with letters `h`, `s`, `v`), what does `a` extract? Is it a compile error (no `a` letter registered in the active coord system)? Or does it trigger a mapping to the coord system that does have `a`?

**Answer:**

```
<<<
First, it doesn't make sense for a **vector** expression to be in HSV view, as HSV is a coord system, and vector expressions are held in a vector space context invariant of coord systems (practically speaking it acts as if things are in the base coord system).
In general, any coord from any coord system in the current vector space can be extracted from a vector term.
>>>
```

### 3.4 Negated coord extraction

To get "negative of coord a" (used in sort keys as `!'a` in v0.1): is the v0.2 form `x'a` (postfix negated function `'a`)? Or is `!'a` still a special sort-key surface form (see §6 below)?

**Answer:**

```
<<<
`!'a` is not special. It is consistent with `'a` meaning the negative of coord `a`.
>>>
```

---

## 4. The empty string as input reference (replacing `?`)

The v0.2 changes drop the `?` family. The examples `{.x=,H.x}` (where the helper's value is the empty string meaning "input") and `{+4}` (add 4 to input) suggest "empty string in a slot where a value would appear = the input value passing through."

### 4.1 Generalization

State the rule precisely. My attempt: "Wherever a value expression is expected and the slot is parsed as empty (between delimiters, before/after an operator, etc.), it denotes the current operation's input value." Refine.

**Answer:**

```
<<<
CONFIRM
>>>
```

### 4.2 Access to outer-nested inputs

In v0.1, `??`, `???` reached up the transform-brace stack. With `?` gone, is there any way to reference an outer scope's input? Or do you have to capture it explicitly via a helper value at the outer scope (e.g. `{.x=, ... .x ...}`) before entering the inner block?

**Answer:**

```
<<<
Use helper values to capture previous inputs.
>>>
```

### 4.3 Parsing pitfalls

Empty-as-input opens new ambiguities. E.g. inside a piecewise body `{expr0;5;expr1}`, can either expr slot be empty (= identity)? In v0.1 piecewise op slots could be empty (= identity); does the new "empty = input" rule unify with or replace that?

**Answer:**

```
<<<
They resolve to the same effect, so they're unified.
>>>
```

### 4.4 `{+4}` parse trace

Walk me through how `{+4}` parses. My read: inside the `{}`, the operation expression starts with `+` (binary op); the left operand is empty (= input); the right operand is `4` (literal constant). So `{+4}` = "input + 4." Confirm or correct.

**Answer:**

```
<<<
CONFIRM
>>>
```

---

## 5. Coord-assignment and coord-override in new grouping operators

You said coord assignments and coord overrides are now possible in `[]` and `()`, not just `{}`. And helper definitions are now possible in all three.

### 5.1 Why widen this?

Was the v0.1 restriction (assignment/override only in `{…}`) an artifact, or did the wider availability come up because of how operation contexts now need to express overrides postfix-style? Brief rationale, please — helps me write the spec.

**Answer:**

```
<<<
It was just an outdated artifact. No need to refer to old behavior in the new spec.
>>>
```

### 5.2 Coord assignment is a value seed (must come first?)

A coord-assignment block `{a=1, b=2}` produces a vector array out of nothing — it's an initial value. If we now allow `[a=1, b=2]`, is this also an initial value? But `[]` and `()` are typically postfix segmentation-affecting operators that take a left input. So either:

- (a) `[a=1, b=2]` standalone is also a value seed (i.e. produces an array, with the bracket's segmentation behavior applied "to the produced array"), or
- (b) `[a=1, b=2]` is only legal in a position where it's clear from context.

Which is it?

**Answer:**

```
<<<
I specified in the changes only file that "Value expressions still can only use `{}`". So these are illegal.
>>>
```

### 5.3 Coord override in `[]`/`()` vs `{}`

Likewise, `[a_=a+1]` postfix-applied to an input value vs `{a_=a+1}` postfix-applied — the difference is the segmentation behavior of `[]` vs `{}`. Confirm. (Just want to make sure there's no semantic difference in the _coord override_ itself.)

**Answer:**

```
<<<
CONFIRM
>>>
```

### 5.4 Mixing helpers + coord-assignment/override + operations

A single block like `{.x = R, a_ = a + .x, F G}` — helpers, then overrides, then a chain of operations. Is this fully legal as one block, with the comma being the helper/assignment separator (per v0.1 §8.4 precedence ladder where `,` is in there)? Are there ordering constraints?

**Answer:**

```
<<<
Oof, I guess that's not legal. Coord override doesn't mix naturally with operation. So you have to choose between coord override or operation. Actually, also think about this and directly in the chat tell me if my judgement that it doesn't make any sense to have both in the same block is correct, and have me confirm it before moving on.
>>>
```

---

## 6. `!` semantics rework

You said `!` is now closer to a binary operator. The right argument can represent any value; if it's wrapped in a postfix grouping (`{}`, `[]`, `()`), the inside is evaluated on the left argument.

### 6.1 Right argument forms

Enumerate the legal right-argument forms for `!`. My guess:

- `!a` (coord letter, evaluated as `a` applied to the left)
- `!.x` (helper value or function — what's the rule?)
- `!{expr}` (operation expression, evaluated on left)
- `![expr]` (operation expression, evaluated on left, with `[]` segmentation behavior)
- `!(expr)` (likewise with `()` behavior)
- `!1` and `!'1` (sort by present values, ascending/descending)
- `!'<anything-above>` (descending variant)

Add/remove as needed.

**Answer:**

```
<<<
These are all allowed
>>>
```

### 6.2 Binding tightness

You wrote "Syntactically, it is still a postfix expression, so it binds tightly and grouping must be used to gather the right side if needed." So `x!a+b` parses as `(x!a) + b`, not `x!(a+b)`. Confirm. And to sort by `a+b`, you'd write `x!{a+b}`. Confirm.

**Answer:**

```
<<<
CONFIRM
>>>
```

### 6.3 The "evaluated on left" rule for grouped right arguments

Restate this rule precisely. My attempt: "When `!` is followed by a grouping `{...}`, `[...]`, or `(...)`, the inside is treated as an operation expression and evaluated against the left value as its input (rather than being concatenated as a postfix on some prior value in an enclosing chain)."

Edge case: what if the grouped expression's "input" (empty-string-as-input) is referenced inside? Does it resolve to the left value of `!`?

**Answer:**

```
<<<
Yes.
>>>
```

### 6.4 Sort-key distribution

In v0.1, `!.ab'c` distributed to `!.a!b!'c`. With the rework, does the multi-letter distribution shorthand still exist? If so, only for coord letters (single chars), not for `{...}` arguments?

**Answer:**

```
<<<
It will no longer exist. Sorry I forgot to write that down in the changes only notes.
>>>
```

---

## 7. The `{}` segmentation-transparent grouping operator

You added: `{}` used postfix is a segmentation-transparent grouping operator. And empty `{}` is "a single vector value set to the default vector value."

### 7.1 Disambiguation: when is `{}` a value seed vs postfix grouping?

Three uses of `{}` now:

- Initial value: `{a=1, b=2}` or `{some value expression}` — has to start an expression (no left input).
- Postfix segmentation-transparent grouping: `x{op_expr}` — has a left input.
- Postfix piecewise: `x{op0;n1;op1}` — has a left input.

What disambiguates value-seed `{}` from postfix `{}`? Just whether there's a value to its left? Confirm. Are there any cases where it's ambiguous (e.g. at the very start of a sub-expression where a value or an operation is acceptable)?

**Answer:**

```
<<<
CONFIRM, and it should be unambiguous.
>>>
```

### 7.2 Empty `{}` as default vector

What is "the default vector value of the vector space"? E.g. in `s<>` (sRGB), is it `(0, 0, 0)`? In `ok<>`? In a domain where some coords have no default (like `h` in HSV)?

Also: does `{}` produce a single vector or an array of vectors? If array, what's its length?

**Answer:**

```
<<<
It needs to be specified by the domain what the default vector value of a vector space is. It cannot be assumed to be the same as the vector resulting from filling in the default values for any coord system of the vector space, as defaults for different coord system may be allowed to lead to conflicting default vectors.

`{}` produces a single vector, per the policy specified in the v0.1 spec that values always take their most specific possible shape kind.
>>>
```

### 7.3 Conflict between empty `{}` and empty piecewise/op

If `{}` standalone is "default vector value," then how do you write "identity postfix op with `{}`-segmentation-transparent behavior"? Just `{}` after a value would mean "ignore left, become default vector"? Or does context distinguish (left value present → postfix identity; no left value → default-vector seed)?

**Answer:**

```
<<<
Context.
>>>
```

---

## 8. Array division: subarrays & segmentation behavior of grouping ops

Re-stating my read of the new model:

- `()` on entry: previous segmentation → subarray (each segment becomes a subarray), then piecewise refines further. On exit: subarray refinement undone, but internal segmentations bubble up as the new segmentation.
- `[]` on entry: input segmentation ignored; piecewise refines subarrays. On exit: subarray refinement reverts; internal piecewise becomes segmentation.
- `{}` on entry: subarrays unchanged; piecewise refines into subarrays. On exit: subarray refinement converts to segmentation; further internal segmentation preserved.

### 8.1 Confirm restatement

Is the above an accurate restatement? Correct anything I have wrong.

**Answer:**

```
<<<
CONFIRM
>>>
```

### 8.2 `()` on entry — "turns segments into subarrays"

Just to be sure: this means each segment from the input's segmentation becomes an independent subarray. Then if `()` also has piecewise markers (now permitted in `()`), each subarray is further split into subarrays by the piecewise markers. So if input had 3 segments and `()` has 2 piecewise slots inside, we'd have 6 subarrays total? Confirm.

**Answer:**

```
<<<
CONFIRM
>>>
```

### 8.3 `[]` and `{}` — empty piecewise = no extra subarray refinement?

If `[op_expr]` has no piecewise markers (just one big op expression), then "further individuation" is a no-op — `[op_expr]` runs op_expr on the input subarray as a whole. Same for `{op_expr}`. Confirm.

**Answer:**

```
<<<
CONFIRM
>>>
```

### 8.4 The `[()]` segment-item value expression

You added: "Allow `[()]` segment-item based value expressions — apply as constant value over each segment within a subarray."

I read this as: `[(value_expr)]` evaluates `value_expr` once per segment, broadcasting the result across each segment's elements, yielding a vector array of subarray length where each segment's slice is constant. Confirm. And it's specifically _only_ for value expressions inside (not operation expressions)? What does it produce when there's only one segment?

**Answer:**

```
<<<
Yes this was quite underspecified. But your basic interpretation is correct, confirm. It's not only for value expressions, that term "value" I used is not the standardized intention. When there is only one segment it should just be a constant, obviously.

Basically what are not allowed in these blocks are expressions that refer to different values within segments, so no coord extraction or anything. But stuff like 0-ary functions all work. The linspace functions are interpreted as having num_segments different nodes in the linspace.
>>>
```

### 8.5 v0.1 ops still exist?

The v0.1 ops `#n`, `$n`, `^n`, etc. — do they still work? With the new model, what do they touch — segmentation only, subarray only, or both? (My guess: same as v0.1, they redefine segmentation within a subarray, and don't change subarray boundaries.)

**Answer:**

```
<<<
same behavior
>>>
```

### 8.6 The array-division behavior table

You want a table enumerating "all places where array division behavior needs to be made clear," prefilled with v0.1 info, to be filled out by you later.

What is the row set? My guess: every postfix op (`!`, `@`, `~`, `#n`, `$n`, `^n`, piecewise inside each grouping), every binary operator (`+`, `-`, `*`, `/`, `**`, `&`, `|`, `_`), function application, chain operators `\` and `\\`, value seeds (coord-assignment, helpers, `{}` default).

Column set? My guess: "effect on segmentation" only (since only `{}`/`[]`/`()` change subarray individuation per your simplification).

Confirm scope. Should I include or skip any specific items?

**Answer:**

```
<<<
CONFIRM. You can group value based binary operators together, as I will want them to have the same array division behavior. Note that the value based binary operators' array division semantics should be part of the function definitions, which should be supplied by the domain binding rather than being part of the language core. But you can still just put this in the main body of the spec.
>>>
```

---

## 9. Helper functions and the disappearance of `?`

Helper functions in v0.1 could reference `?`/`??`/etc. to walk the call-site's transform-brace stack. With `?` gone:

### 9.1 Helper function body input

Does a 1-ary helper function `.F.x = body` still use `body` written with `.x` referring to the formal argument, and "current input" inside `body` being whatever flows through the body's leftmost slot via the empty-input rule? Or does the function body still have a notion of "implicit input" that gets the call-site input?

**Answer:**

```
<<<
If the helper function is defined like `.x.F=body`, it defines the value as it will be after having been applied to `.x`. No implicit input.
If the helper function is defined like `.F=body`, it is a flexible definition that can either be 0-ary or take an implicit input.
>>>
```

### 9.2 0-ary helper functions

`.F = expr` (0-ary) — when called at a site, does it run `expr` against the call-site's ambient input (so empty-input refs in `expr` resolve to the call-site input), or is it strictly an inlinable closed expression?

**Answer:**

```
<<<
It uses the call-site's ambient input. Even if it were "inlinable closed expression" as you say, it would still do that.
But do keep in mind nested expressions inside `expr` will have their nested empty-input refs that would not be the same as the top level empty-input ref.
>>>
```

### 9.3 Binary helper operators

`.l .op .r = expr` — unchanged from v0.1, right? Inheriting precedence/associativity of the underlying operator symbol.

**Answer:**

```
<<<
CONFIRM
>>>
```

---

## 10. Resequencing

In v0.1 §6.7, resequencing `[i, j, k]`/`(i, j, k)` was distinguished from operation expression `[X]`/`(X)` by the presence of commas (with a trailing-comma rule for single-element reseq).

### 10.1 Does resequencing still exist?

Yes/no, and if yes, has its syntax changed? With number literals now potentially being constants vs scaling functions, `[1,2,3]` is just three constants separated by commas. Does the comma disambiguate this from a value expression too?

**Answer:**

```
<<<
unchanged
>>>
```

### 10.2 Resequencing as a value seed?

In the new world where coord-assignment in `[]` is allowed and `[]` can have piecewise content, `[]` is doing a lot of jobs. Is resequencing still distinct, or has it folded into "operation expression involving constants"?

**Answer:**

```
<<<
it's distinct
>>>
```

---

## 11. RNG: per-entry key based on whole-array index

You wrote: "Each array entry should get a different RNG key based on its own index _in the whole array_, so values generated across subarrays are different."

### 11.1 What changes from v0.1

In v0.1, the stream identity was `(rng_key, *stream_ids, index)`. What does "index in the whole array" mean exactly — the final output array's position? Or the position in the immediate enclosing array at the point of the random draw?

**Answer:**

```
<<<
the latter - in the immediate enclosing array at the point of the random draw
>>>
```

### 11.2 Interaction with subarrays from `()` / `_`

Consider `{R} _ {R}` (two `R` draws concatenated, each producing a length-N/2 subarray). v0.1 would give each `R` call its own stream identity (via call-site IDs), and within each, indices 0..N/2−1 of the stream. Does v0.2 instead share a single stream across both subarrays but offset by whole-array index, so the second `R`'s entries use indices N/2..N−1?

This is a real semantic shift and I want to be sure I'm reading it correctly.

**Answer:**

```
<<<
Wow, never thought of this. I think the two different `R`s should have different call-site ids, but be indexed by the shared whole-array index offsets.
>>>
```

### 11.3 Cross-N coherence

V0.1 §10.2 explicitly disclaimed cross-N coherence. Does the whole-array-index rule reinstate any form of coherence, or is the disclaimer still in force?

**Answer:**

```
<<<
no coherence expected
>>>
```

---

## 12. Domain binding section

You want this section completed.

### 12.1 Scope

What goes in it? Options (pick all that apply, or write your own):

- (a) Conceptual: what a domain is, what it must provide (vector spaces, coord systems, mappings, function registry), and how it's bound to the core.
- (b) Concrete API sketch: the Python protocol/types/registration interface an implementer of a domain would use.
- (c) Worked example: walk through how `ten<>` and `s<>` are defined as domain entries.
- (d) Just (a) plus a note that (b) is in the implementation, not the spec.

**Answer:**

```
<<<
(d)
>>>
```

### 12.2 Color-domain preamble

You said: "Explain in an early preamble section that examples throughout the spec use the builtin Color domain." Where exactly — right after Overview? Inside Notation conventions? A new "Examples and the Color domain" section?

**Answer:**

```
<<<
As early as it would make sense. PROPOSE (I don't really care where you put it, don't make me answer another questionnaire _just_ for this)
>>>
```

---

## 13. Terminology — rename or standardize?

You listed candidate terms in the v0.2 doc. Decide whether each is to be (R) renamed/standardized, (K) kept as is, or (D) defer to v0.3 draft and decide there.

### 13.1 Candidate dispositions

- "identifier" — [ R / K / D ]
- "number" vs "literal" — [ R / K / D ] (and if R: which term?)
- "negation" — [ R / K / D ]
- "function" — [ R / K / D ]
- value shape names ("array of …" vs "single …") — [ R / K / D ]
- "body" vs "expression" (esp. piecewise) — [ R / K / D ]
  - tentative: "body" = inside-of-grouping or RHS-of-definition. Adopt? [ Y / N ]
- "wrapper" — [ R / K / D ]
- "context" and "nesting" (surrounding / inherited / nested / child / ancestor / parent) — [ R / K / D ]
  - which words? Free-form:
- "transform" — keep as a concept after dropping transform blocks? [ Y / N ]
  - rename "operation" to "transform"? [ Y / N / D ]
- "program" vs "source" vs "code" — pick one: [ program / source / code / other: ___ ]

**Answer (mark inline above or restate here):**

```
<<<
You're supposed to help me think about this. PROPOSE.
>>>
```

### 13.2 Any new bolded terms to add?

E.g. "individuation," "segmentation," "subarray" are already in your v0.2 changes. Anything else you want canonicalized?

**Answer:**

```
<<<
that's good
>>>
```

---

## 14. Spec document structure

You want no numbered sections/listings and a different approach to references.

### 14.1 Sectioning

So sections will have **named headings only**, no `1.`, `1.1`, etc. Confirm. What about subheadings within a section — also unnumbered (`### Notation` vs `### 1.1 Notation`)? Confirm depth limit (e.g. h2, h3, h4 only).

**Answer:**

```
<<<
All unnumbered. Keep the depth limit same as it is right now.
>>>
```

### 14.2 Internal references

Options to handle "see X":

- (a) Drop all internal refs; rely on the reader's keyword search.
- (b) Use prose references by section name: "see the **Sort keys** section."
- (c) Use markdown anchor links: `[Sort keys](#sort-keys)`.
- (d) Mix: use prose for casual mentions, markdown anchors for jumpable references.

Pick (and indicate whether anchors must be hand-maintained or rendered-engine-auto):

**Answer:**

```
<<<
(a)
>>>
```

### 14.3 Listings

"Do not use numbered listings anywhere — use name only." Does this mean:

- (a) No `1.`, `2.`, `3.` ordered lists anywhere — only `-` bullets and definition-style lists, or
- (b) No numbered _listings_ (= named enumerations), but you're fine with ordered lists where order matters (e.g. step-by-step traces)?

**Answer:**

```
<<<
(b)
>>>
```

### 14.4 Tables

Tables in v0.1 were heavily used. Keep using them? Any preference change?

**Answer:**

```
<<<
keep using them
>>>
```

---

## 15. The piecewise/concat value-vs-operation gotcha

You said: "piecewise and concatenation cause different behavior depending on if used in value or operation context. Document this somewhere."

### 15.1 Where to put it

- (a) A dedicated "Pitfalls" section near the end.
- (b) Inline at the piecewise + concat sections, with a callout box.
- (c) Both — inline notes with a consolidated pitfalls reference.

**Answer:**

```
<<<
(b)
>>>
```

---

## 16. Anything I missed

What about the v0.2 changes have I not asked about that you'd like me to ask about? List any specific points where my v0.3 draft would likely go off the rails without more guidance from you.

**Answer:**

```
<<<
I forgot some points in the changes doc. I might have already mentioned them but here they are again here.

- We will no longer allow the `!abc` distributing as `!a!b!c` syntax anymore.
- Section on RNG should go in appendix as it's entirely domain specified, not part of the core language.
- The Simple vector space is supposed to be named Ten.

Another thing. I'm doubting whether going postfix for functions is a good idea. This is mainly coming from not being able to decide whether the minus `'` sign should go in front or after the function.
If it goes in front, it's kind of out of order. If it goes after, it might be ok, but it looks like a derivative symbol? That's probably a nonissue.
I also wonder how the `'`-sign placement affects filename ordering if I save the Iris source as part of a generative art filename. These are factors that are weighing on me.
The biggest gripe I had with prefix notation wasn't that the out-of-order reading was confusing in simple term construction syntax. Rather, it was the inconsistency when grouping operators are used.
For example, using prefix notation, `AB` means `A` of `B`, but `A{B}` would mean `B` of `A` due to `{}` being a postfix operator.
Help me decide on whether prefix or postfix is better in the chat.
>>>
```

---

_End of round 1._
