---
title: Iris Brain Dump (Reference for Future AI Agents)
companion-to: iris_spec_concise.md, iris_spec_detailed.md, iris_simple_examples.md
purpose: capture context, history, rationale, and pointers that don't fit cleanly in the specs
---

# Iris Brain Dump

This document is a catch-all of context that doesn't belong in the language spec but that any AI agent (or human) joining the Iris project should have. It complements:

- [iris_spec_concise.md](iris_spec_concise.md) — terse, normative spec.
- [iris_spec_detailed.md](iris_spec_detailed.md) — same content with rationale and worked examples.
- [iris_simple_examples.md](iris_simple_examples.md) — comprehensive Simple-domain worked examples.

If you need to understand Iris and only have time to read one, read the **concise spec**. If you need to implement features, read the **detailed spec** and **Simple examples**. This brain dump is for "what's the broader picture, why are things the way they are, and what do I need to be careful about."

---

## 1. The project at a glance

**What:** Iris is a small DSL for generating, transforming, and reordering arrays of vectors. Vectors live in named **vector spaces** (each with one or more **coord systems**), so the same DSL can target color spaces (default RGB, OKLAB), test spaces (Simple, Antisimple), or any other vector space registered with the runtime.

**Why a DSL:** The end goal is a fast, composable way to specify how to *generate* and *reorder* arrays of colors for art / smoke renderings — operations like "linspace `a`, random `b`, sort by `a` descending and shuffle within ties, then concatenate two halves." Doing this in raw Python or NumPy is verbose and slow; a DSL emits numba-compatible code, which is fast and self-documenting.

**Three compilation targets:**

- **Generator** — `(length, seed) → vector_array`. Synthesize from scratch.
- **Transformer** — `(input_array, seed) → vector_array`. Modify an input.
- **Permuter** — `(input_array, seed) → int_array`. Statically guaranteed to realize a permutation; returns the permutation index array, useful when the caller wants to apply the same reordering to multiple parallel arrays.

---

## 2. Project history (v1 → v6 questionnaires)

The language design happened by iterative clarification rounds, recorded in `color_array_dsl_questionnaire_v1.md` through `color_array_dsl_questionnaire_v6.md`. Each round resolved a batch of ambiguities raised by the previous draft.

Roughly:

- **v1 (questions A–I)** established the basic shape: lexical, sort-key syntax, structural reorder ops, the `[…]`/`(…)`/`[(…)]` distinction.
- **v2 (J–N)** clarified piecewise endpoints, intergroup variants, helper variables, prelude function definitions, default coord behavior.
- **v3 (O–S)** addressed transformations: `?`/`??` accessors, coord-redefinition transforms (`a_`, `a__`), bare-letter snapshot semantics, value-vs-operation contexts.
- **v4 (T–Z)** introduced the 1-ary API, RNG stream identity, segmentation state model, and the brace taxonomy.
- **v5 (AA–BD)** locked rotation segmentation reset, cumulative-prefix-endpoint piecewise (was per-segment-length), permutation-only API (`compile_permuter`), per-call RNG independence (no cross-N coherence), and forbade coord-letter sort keys at coord level.
- **v6 (CA–CE)** finalized: brace taxonomy as four varieties (plus a fifth grouping non-variety), grammar disambiguation rules (singleton brackets parse as op-wrap; resequence singletons require trailing comma; `/` between digits is literal-fraction).

The handwritten doc + addendum + questionnaires v1–v6 are superseded by the two spec documents. The questionnaires are still valuable as historical record of why each rule exists.

---

## 3. Implementation roadmap (phased)

The intent is to bring up Iris in nine phases, each verifiable before moving to the next. Phases 1–7 stay inside the Simple test space (deterministic, hand-traceable), so testing is simply "compute by hand, compare to compiler output."

1. **Parser bring-up** — implement an Earley grammar (Lark) that accepts every example in [iris_simple_examples.md](iris_simple_examples.md). No semantics yet.
2. **Reorder sublanguage** — `!a`, `@`, `~`, `#n`, `$n`, `^`, `[inner]`, `(inner)`, piecewise. Output IR; emit numba code; verify on Simple inputs.
3. **Generation sublanguage** — coord-level and vector-level arithmetic, deterministic functions (`I`, `K`, `D`, `H`, `A`, `Y`, `T:n:`, …). `I` linspace.
4. **Transforms** — `?`, `??`, coord-redefinition `{a_=…}`, postfix transform composition.
5. **Prelude** — custom function and operator definitions; DAG resolution; `?` references in prelude bodies (1-ary mode).
6. **Vector-space switching** — bring up Antisimple as the second mock space; test conversion at boundaries.
7. **RNG** — replace deterministic-sequence test RNG with real SplitMix64; verify seed reproducibility.
8. **Default RGB domain** — real sRGB ingest, HSV/HSL derivations.
9. **OK domain** — OKLAB / OKLCH conversions, in our own numba kernels (not colour-science).

After each phase, hand-traced examples confirm correctness. Failing tests are the path to next-phase fixes.

---

## 4. Architecture

### 4.1 Compilation pipeline

```
DSL string
   ↓ Lark Earley parse → parse tree
   ↓ semantic pass → IR (with permutation purity / divisibility / DAG ordering checks)
   ↓ codegen → numba-compatible Python source
   ↓ numba JIT → compiled function
```

- **Earley** is chosen because the grammar is naturally context-sensitive (value-vs-operation flavor, brace taxonomy, transform input shape). Earley accepts a more permissive surface and lets the semantic pass disambiguate after the fact, which keeps the grammar small.
- **Semantic pass** does the heavy lifting: assigns each `{…}` to one of the four varieties (or grouping), classifies expressions as value vs operation context, walks the `?`/`??` count, propagates lengths, checks DAG ordering inside coord blocks, enforces permutation purity for `compile_permuter`, decides RNG stream identities.
- **IR** is roughly an SSA form over array-typed nodes with explicit length and segmentation metadata.
- **Codegen** emits a single numba `@njit` function. Stream IDs become integer constants baked into the source. Conversions between coord systems are inlined at boundaries; caching avoids redundant round-trips.

### 4.2 Why numba

Numba compiles Python-with-types to LLVM IR. For Iris, this means the emitted code looks like ordinary NumPy/loops but runs at near-C speed. Avoid features numba doesn't support: dict comprehensions, recursive class methods, certain object types. All Iris-emitted code should fit inside numba's `@njit` subset.

### 4.3 RNG

Primitive: SplitMix64 — counter-based, deterministic in `(seed, stream_id, index)`. Indexable by integer position, so parallelism is trivial.

Each random-using construct gets a stream identity:

- If the construct has a `:id:` option (`R:id:`, `~:id:`), the literal id pins the stream.
- Otherwise the emitter assigns a stable syntactic hash of the call site. Cosmetic edits don't change the stream.

**No cross-N coherence.** Two calls of the same compiled function with different array lengths produce independent random patterns. There is *no* attempt to make the i-th draw at N=10 match anything specific at N=100, and *no* proportional-position rule. The reasoning: proportional locking would not be observable as "the same shape" because changing N adds elements at intermediate positions whose neighbors will be different draws regardless of whether some specific indices happen to align — so the rule wouldn't produce a useful guarantee, and the simpler "every length is its own world" model is more honest.

### 4.4 Caching strategy for coord-system conversions

A vector array carries metadata about which coord system it was last computed in. When the program reads a coord letter belonging to a different system, the runtime triggers a conversion — but caches the result, so subsequent reads at the same level use the cached form.

Two practical points:

- **Conversions are not exact** (floating-point precision). So caching is essential to get reproducibility — without it, going `abc → pqr → abc` could drift.
- **Vector-space wraps trigger conversions**; coord-system view changes within a wrap also trigger conversions. The emitter tracks the currently-active coord system across the IR and inserts conversions only at boundary changes.

---

## 5. Naming choices and their reasons

- **`.<…>` for prelude** — earlier drafts had `?<…>` (handwritten) and `=<…>` (post-v5). The current `.<…>` matches the dot-prefix convention used by every prelude identifier (`.F`, `.x`, `.+`).
- **`htl` instead of `hsl`** — HSV's `s` and HSL's `s` are different quantities. We need both letters available simultaneously inside the default colorspace, so HSL's saturation got renamed `t` and the system reordered to `htl` to match.
- **`'` prefix for negation** — works on number literals, coord/sort-key letters, and functions. Three different-looking situations, one consistent operator. Avoids the `-`-as-prefix-vs-binop ambiguity that plagues many languages.
- **`@`, `~`, `^`, `#`, `$`, `_` for bare ops and reorder structure** — chosen for visual distinctiveness and tight binding, intentionally avoiding letters (which are reserved for coords/functions/helpers).
- **`?` as the transform input** — single character, mnemonic ("the unknown"), levels via repetition (`??`, `???`). The handwritten doc originally used `?<…>` for prelude; that conflict was resolved by repurposing the prelude marker.
- **`a_`, `a__` for redefined coords** — `_` reads as "extended"; longest suffix wins. Bare letters never refer to redefined values, only to input snapshots, which makes the bare-letter form unambiguous.

---

## 6. Things that have been considered and rejected

- **Cross-N RNG coherence.** Considered making `R` produce "the same pattern at any N" via proportional indexing. Rejected because the property is not observable (see §4.3 above).
- **Per-segment-length piecewise** — early drafts had piecewise markers `[op0;n1;op1;…]` interpret each `n_i` as a per-segment length. Switched to cumulative prefix endpoints in v5 because it composes more naturally with `'`-complement markers and avoids the awkward "what is the last slot's length?" question.
- **Whitespace as a disambiguator.** Briefly considered allowing whitespace to break ties between adjacent tokens. Rejected — whitespace is purely cosmetic, and any form that needs whitespace to be unambiguous must be rewritten with explicit grouping.
- **The `(10 − b − c) mod 10` pqr formula.** Original handwritten proposal. It's 2-to-1 over `[0, 9]^3` (kernel contains `(5, 5, 5)` shift), so it cannot serve as an invertible coord system. Replaced with the cumulative-sum form (`p = a, q = (a+b) mod 10, r = (a+b+c) mod 10`), which is a bijection.
- **"Ambiguity by design"** in the v3/v4 grammar text. The v6 questionnaire audited concrete ambiguity candidates and resolved each with an explicit rule (§11 of the specs). The grammar is now intended to be unambiguous after whitespace stripping.
- **Tentative piecewise shortcuts** — `[!b;/3]` (sort each third) and `[!b;(1/4,1/2)]` (sort with anchored markers). Deferred to v0.2; not in v0.1. The fear is that they overcomplicate the language for marginal benefit.
- **`pqr<…>` as a vector-space wrap.** Considered. Rejected: `pqr` is a coord-system view *inside* `simple<>`, not a separate vector space. Switching to `pqr` happens implicitly via reading/writing `p`, `q`, `r` as coord letters.
- **Antisimple as `(9-a, 9-b, 9-c)` per-coord.** Brought up in spec drafting; analysis showed this coincides with the digit-complement `999 - abc` formula for the only relevant test domain (integer coords in `[0, 9]`). Kept the per-coord description for simplicity; the integer-display interpretation is also correct for the integer regime.

---

## 7. Open / deferred design questions (v0.2 candidates)

- **Saturation constraints.** Some coord-value combinations are out-of-gamut for a given vector space (e.g. impossible RGB values produced by overshoot in OKLAB). Error handling not yet defined — should we clamp, error at runtime, or trust the user?
- **Custom function base-dependence.** Users can define functions in prelude; the registry currently lets each built-in be base-dependent (vector-native) or componentwise. Should user-defined functions get the same toggle?
- **Piecewise shortcuts** — `[!b;/3]`, `[!b;(1/4,1/2)]`. Deferred per §6 above.
- **Per-segment generation** in coord blocks — patterns like `h_=h#/3({I;1/2;DI})` (sort one-third by something, generate the rest). Under review; might be expressible already via piecewise transforms.
- **Whether `_` should appear at top level of operation expressions.** Currently allowed in 1-ary mode; possibly should be tightened.
- **Operation-context piecewise nested inside coord-redef.** Edge case behavior to verify.

These are not blockers for v0.1.

---

## 8. Subtle things to be careful about

### 8.1 Bare letters at coord level vs vector level

- **Vector level**: `a` as a sort key reads the vector's `a` coord *at the moment the sort runs* (i.e., respects any previous coord redef in the chain).
- **Coord level (inside `{a=…}` or `{a_=…}`)**: bare `a` means the **input snapshot at block entry**, never a redefined value. This is what makes the bare-letter form unambiguous.

If you find yourself wanting "the redefined `a`" inside a coord block, write `a_`. If you want "the freshly-computed `a` after some inline reorder," structure it as multiple coord-redef blocks.

### 8.2 `?` and `??` count *only enclosing transforms*

This rule is the single most error-prone piece of `?`/`??` semantics:

- Initial-value coord-assignment blocks (`{a=…, b=…, …}`) are **not** transforms; `?` skips past them.
- Value-grouping braces (`{expr}` for grouping inside a piecewise or sub-expression) are **not** transforms; `?` skips past them too.
- Vector-level transforms (`{?…}`) and coord-redefinition blocks (`{a_=…}`) and coord-level transforms (`{?…}` inside coord context) **are** transforms; `?` counts them.

The Trace in §15.2 of the Simple examples is the canonical worked example.

### 8.3 The four `{…}` varieties decided by context

A `{…}` is interpreted based on what's inside and where it sits:

- `{a=…, b=…}` (lowercase letter `=` value) — coord-assignment block.
- `{a_=…, b_=…}` (lowercase letter with `_` `=` value) — coord-redefinition transform.
- `{?…}` — vector- or coord-level transform (depending on the surrounding context expecting a vector or coord).
- `{value-expr}` — value grouping (no `=`, no `?`).

Plus the value-piecewise case: `{v0;n1;v1;…}` — value-form piecewise (also a value grouping per the taxonomy, just with semicolons inside).

### 8.4 `\` is tighter than binary value-based operators; `\\` is looser

This is the precedence subtlety that's easy to get wrong. The hierarchy is **unit → term → unit-expression → expression**, with `\` joining units into terms (tight), binary operators combining terms into unit-expressions, and `\\` joining unit-expressions into expressions (loose). So in `A \ B + C \ D`, the terms `A\B` and `C\D` are formed first, then `+` combines them. In `A + B \\ C + D`, the unit-expressions `A+B` and `C+D` are formed first, then `\\` sequences them.

### 8.5 Within a unit, function juxtaposition is right-to-left, postfix ops are left-to-right

`SQF` ≡ `S(Q(F(?)))` (rightmost function applies first). Postfix ops `... !a@~` apply leftmost-first. This is the only place in Iris where adjacent constructs evaluate in opposite directions.

### 8.6 Length propagation differs by API

- **0-ary (generator)**: backward LCM. `length_base` is computed from divisibility constraints propagated backward from the target. Caller's `length` must be a multiple.
- **1-ary (transformer/permuter)**: forward. Input length is the start; operations propagate. Divisibility constraints only come from ops that read divided segments of the input (`#/3` requires input divisible by 3).

### 8.7 `compile_permuter` requires the input array, not just length

Sort-key reorder ops (`!a`) read coord values from the input to determine the permutation. So even though the output is just an int array, the input array itself must be passed at call time.

### 8.8 Singleton brackets are op-wraps by default

`[1]` and `(1)` parse as op-wraps, not single-element resequences. To force a singleton resequence, use a trailing comma: `[1,]`, `(1,)`. Multi-element resequences `[1,2]`, `(1,2)` are unambiguous because of the comma.

### 8.9 `/` between digit sequences is a literal fraction

`1/2` is the literal `0.5` (literal-parse precedence, tighter than any binary operator). With at least one non-digit operand (`1/I`, `(1)/(2)`), `/` is binary division.

### 8.10 Whitespace is purely cosmetic

`!a@` and `!a @` and `! a @` are all the same program. Programs that would only be unambiguous with whitespace must be rewritten with explicit grouping.

---

## 9. Testing approach

The Simple test space (§B.3 of the specs) is the workhorse for testing. It is designed to be hand-traceable:

- Three coords each in `[0, 9]`.
- Vectors display as 3-digit integers `[000, 999]`.
- All arithmetic is mod-10 (wraps).
- Function semantics overridden to be small-integer-valued (e.g. `D` doubles mod 10, `H` integer-divides by 2, `A` mirrors at 5).

Two RNG modes for testing:

- **Production RNG** — SplitMix64 keyed on `(seed, stream_id, index)`. Deterministic given the seed.
- **Deterministic-sequence RNG** — for the Simple space only, the user supplies a list of float values, and each call to `R`, `U`, `Z`, `B` draws the next value in order. This permits *exact* tracing of stochastic operations.

The Simple space pairs with **antisimple** (a digit-complement of simple) to test vector-space conversion. (The antisimple transformation is per-coord-equivalent to `(9-a, 9-b, 9-c)` for integer values in `[0, 9]`, which is the only relevant testing regime.)

For more interesting vector-space conversion testing — where the per-coord shortcut doesn't work — see [§11 below](#11-proposal-a-mixing-vector-space-for-conversion-testing).

---

## 10. File layout

Inside [src/color_array_dsl/draft 0.1/](src/color_array_dsl/draft 0.1/):

- `color_array_dsl_handwritten.md` — the original handwritten draft. Superseded but historically interesting.
- `color_array_dsl_addendum.md` — accumulated deltas through v5+. Superseded by the spec docs.
- `color_array_dsl_questionnaire_v1.md` … `v6.md` — the historical clarification record.
- `iris_spec.md` — the v0.1 spec from the post-v6 incremental edits. Superseded by the concise/detailed editions but retained for the user's reference.
- `iris_spec_concise.md` — terse, normative v0.1 spec.
- `iris_spec_detailed.md` — same content with rationale and worked examples.
- `iris_simple_examples.md` — comprehensive Simple-domain examples.
- `iris_braindump.md` — this file.

Implementation code (parser, semantic pass, codegen) does not yet exist — phases 1–9 of the roadmap. When it does, it'll live alongside this directory or in a sibling `iris/` package.

---

## 11. The mixing vector space: `septisimple<>`

**Antisimple** is too simple as a vector-space conversion target — its transformation is per-coord (each output coord depends only on the corresponding input coord), so it doesn't really exercise the conversion machinery's ability to mix coords across positions.

To exercise conversion fully, the test family includes **`septisimple<>`**, whose forward/inverse maps genuinely entangle the three coordinates: converting any one output coord requires reading every input coord.

### Definition

- Same coord-system structure as `simple<>`: base `abc` (each coord in `[0, 9]`), alternative view `pqr` (cumulative-sum), display as 3-digit integer.
- Same mod-10 arithmetic and same overridden function table (§B.3 of the specs).
- Conversion to/from `simple<>` uses the integer-display interpretation:

  **Forward (`simple → septisimple`)**:
  1. `simple_int = 100·a_simple + 10·b_simple + c_simple` (in `[0, 999]`).
  2. `septisimple_int = (7 · simple_int) mod 1000`.
  3. `(a_septisimple, b_septisimple, c_septisimple)` = the hundreds, tens, ones digits of `septisimple_int`.

  **Inverse (`septisimple → simple`)**: same shape with multiplier `143` (since `7 · 143 = 1001 ≡ 1 mod 1000`):
  1. `septisimple_int = 100·a_septisimple + 10·b_septisimple + c_septisimple`.
  2. `simple_int = (143 · septisimple_int) mod 1000`.
  3. `(a_simple, b_simple, c_simple)` = digits of `simple_int`.

### Why this works for testing

- **Bijection on `[0, 9]^3`** — `7` and `1000` are coprime, so multiplication mod 1000 is invertible. Round-trip is exact for integer values.
- **Single-pass per vector** — the conversion is one integer multiply, one mod, three digit-extractions. Easy for the runtime to implement and easy to verify by hand.
- **Genuinely mixes coords** — every output digit depends on every input digit. Worked example: simple `(1, 2, 3) = 123`; `7 · 123 = 861`; septisimple `(8, 6, 1)`. Inversely: `143 · 861 = 123123 mod 1000 = 123`.
- **Different from `pqr`** (the simple-internal coord view), so it tests vector-space switching specifically rather than coord-system switching.

### Worked-example table

| simple | simple_int | × 7 mod 1000 | septisimple display | × 143 mod 1000 | back to simple |
| ------ | ---------- | ------------ | ------------------- | --------------- | -------------- |
| 000    | 0          | 0            | 000                 | 0               | 000            |
| 001    | 1          | 7            | 007                 | 143 · 7 = 1001 mod 1000 = 1 | 001 |
| 010    | 10         | 70           | 070                 | 143 · 70 = 10010 mod 1000 = 10 | 010 |
| 100    | 100        | 700          | 700                 | 143 · 700 = 100100 mod 1000 = 100 | 100 |
| 123    | 123        | 861          | 861                 | 143 · 861 = 123123 mod 1000 = 123 | 123 |
| 143    | 143        | 1001 mod 1000 = 1 | 001            | 143 · 1 = 143   | 143            |
| 999    | 999        | 6993 mod 1000 = 993 | 993          | 143 · 993 = 141999 mod 1000 = 999 | 999 |

Round-trip holds for every integer in `[0, 999]`.

### Potential follow-up: companion mixing space

If a *pair* of mixing spaces is wanted (analogous to how antisimple companions simple), one option is **`untwist<>`** or similar: same structure, multiplier `3` (and inverse `667`, since `3 · 667 = 2001 ≡ 1 mod 1000`). Different mixing pattern, useful for testing chains of vector-space conversions.

A third option is *non-multiplicative* mixing — e.g. reinterpreting the integer in base 11 instead of base 10. This gives non-trivial digit dependencies, but complicates hand-tracing; not pursued for now.

### Naming history

The space was first proposed under the working name `twist<>` (during the brain-dump draft). The user picked **`septisimple<>`** — the "septi-" prefix signals the seven-multiplier and parallels the existing `simple<>` / `antisimple<>` naming family. All three test spaces (`simple<>`, `antisimple<>`, `septisimple<>`) share the same coord-system structure and overridden functions; they differ only in their conversion to/from each other.

---

_End of Iris Brain Dump, v0.1._
