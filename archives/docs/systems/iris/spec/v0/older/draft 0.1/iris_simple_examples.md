---
title: Iris Simple-Domain Examples (Comprehensive)
companion-to: iris_spec_concise.md, iris_spec_detailed.md
purpose: hand-traceable examples covering every Iris feature in the Simple test space
---

# Iris Simple-Domain Examples

This document gives hand-traceable examples for **every** Iris feature, set in the `simple<>` domain (§B.3 of the specs). The `simple<>` space is designed for exactly this — three coords each in `[0, 9]`, vectors displayed as 3-digit integers, mod-10 arithmetic, integer-typed function overrides — so every example here can be verified by hand.

Throughout, `arr ≡ [v0, v1, …]` lists vectors by their 3-digit display (e.g. `123` ≡ `(a=1, b=2, c=3)`). When length matters for generators, the example states the target `N` explicitly. Inputs to transformers/permuters are stated as `[…]` arrays.

Every example is presented as: **program** | **input or N** | **output** | **trace**. Traces step through the segmentation state where relevant.

> **Important reference for hand-tracing.** The Simple-domain function semantics (§B.3 of the specs) are reproduced here for convenience:
>
> | Symbol | Semantics                                     |
> | ------ | --------------------------------------------- |
> | `A`    | mirror: `x if x ≤ 5 else 10 − x`              |
> | `C`    | `len(array) mod 10` (per coord)               |
> | `D`    | double: `(2x) mod 10`                         |
> | `E`    | `(2**x) mod 10`                               |
> | `H`    | half: `x // 2`                                |
> | `I`    | integer linspace `[0, 1, 2, …, (N−1) mod 10]` |
> | `K`    | constant 1                                    |
> | `L`    | bit length of `x`                             |
> | `M`    | `(a+b+c) mod 10` (vector-native)              |
> | `P`    | per-coord sum across length, mod 10           |
> | `T:y:` | translation: `(x + y) mod 10`                 |
> | `Y`    | negate: `(10 − x) mod 10`                     |
>
> Mod-10 arithmetic applies to every binary operator coordinatewise except `_` (concatenation).

---

## Table of contents

1. [Lexical and program structure](#1-lexical-and-program-structure)
2. [Coord-assignment generation](#2-coord-assignment-generation)
3. [Piecewise generation and concatenation](#3-piecewise-generation-and-concatenation)
4. [Standard Simple-domain functions](#4-standard-simple-domain-functions)
5. [Sort keys](#5-sort-keys)
6. [Bare per-segment ops](#6-bare-per-segment-ops)
7. [Wrappers `[…]`, `(…)`, `[(…)]`](#7-wrappers)
8. [Blocking, stride, intergroup variants](#8-blocking-stride-intergroup-variants)
9. [Rotation](#9-rotation)
10. [Operation-context piecewise](#10-operation-context-piecewise)
11. [Resequencing](#11-resequencing)
12. [Chain operators `\` and `\\`](#12-chain-operators)
13. [Vector-level transforms with `?`](#13-vector-level-transforms)
14. [Coord-redefinition transforms](#14-coord-redefinition-transforms)
15. [Multi-level `?`/`??` accessors](#15-multi-level-accessors)
16. [Postfix transform composition and piecewise transforms](#16-postfix-transform-composition)
17. [Coord-system switching `abc ↔ pqr`](#17-coord-system-switching)
18. [Vector-space switching `simple ↔ antisimple ↔ septisimple`](#18-vector-space-switching)
19. [Compilation APIs](#19-compilation-apis)
20. [Permutation purity](#20-permutation-purity)
21. [Prelude](#21-prelude)
22. [Complex compositions](#22-complex-compositions)
23. [Edge cases and error cases](#23-edge-cases-and-error-cases)

---

## 1. Lexical and program structure

**Whitespace**: `simple< !a@ >` ≡ `simple<!a@>` — whitespace is stripped pre-parse.

**Negation prefix**:

| Program                                                                                                                      | Meaning                                     |
| ---------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| `simple<{a='5+1, b=0, c=0}>` at N=1                                                                                          | `a = (−5 + 1) mod 10 = 6`; vector `600`.    |
| `simple<!'a>` on `[100, 200, 300]`                                                                                           | sort descending by `a` → `[300, 200, 100]`. |
| `simple<{a='Y, b=0, c=0}>` at N=1, where `Y` returns 0-ary value 0 in promoted op-context… (see §4 for `Y` in value context) | `'Y` negates `Y`'s output.                  |

**Number literals in piecewise markers**: `[!a;.5;@]` ≡ `[!a;1/2;@]` — both are the half-length endpoint.

**The minimal valid program**: `simple<>` is **invalid** (empty body). The smallest interesting valid programs are `simple<K>` (a constant-1 generator — actually, `K` is 1-ary, so it's an operation; for a generator you'd write `simple<{a=K, b=K, c=K}>` to fill all three coords with 1).

---

## 2. Coord-assignment generation

### 2.1 Constants

| Program                   | N   | Output                 |
| ------------------------- | --- | ---------------------- |
| `simple<{a=1, b=2, c=3}>` | 4   | `[123, 123, 123, 123]` |
| `simple<{a=0, b=0, c=0}>` | 1   | `[000]`                |
| `simple<{a=9, b=9, c=9}>` | 2   | `[999, 999]`           |

### 2.2 Defaults

| Program         | N   | Output            | Why                    |
| --------------- | --- | ----------------- | ---------------------- |
| `simple<{a=5}>` | 3   | `[500, 500, 500]` | `b`, `c` default to 0. |
| `simple<{c=7}>` | 2   | `[007, 007]`      | `a`, `b` default to 0. |

### 2.3 Helpers

```
simple<{.x=I, a=.x, b=2.x, c='1.x}>      at N=4
```

`I` = `[0, 1, 2, 3]`. `.x` = `[0, 1, 2, 3]`. `a = .x = [0, 1, 2, 3]`. `b = 2.x = [0, 2, 4, 6]`. `c = '1.x = -1 * .x mod 10 = [0, 9, 8, 7]`. Output: `[000, 129, 248, 367]`.

### 2.4 Reading one coord into another

```
simple<{a=I, b=a, c=2a}>                 at N=5
```

`I` = `[0, 1, 2, 3, 4]`. `a = [0, 1, 2, 3, 4]`; `b = a = [0, 1, 2, 3, 4]`; `c = 2a = [0, 2, 4, 6, 8]`. Output: `[000, 112, 224, 336, 448]`.

The author writes assignments left-to-right matching the DAG: `a` defined before it is read in `b` and `c`.

### 2.5 Helpers feeding helpers and outputs

```
simple<{.x=I, .y=2.x, a=.x, b=.y, c=.x+.y}>    at N=4
```

`.x = [0, 1, 2, 3]`; `.y = [0, 2, 4, 6]`; `a = [0, 1, 2, 3]`; `b = [0, 2, 4, 6]`; `c = [0, 3, 6, 9]`. Output: `[000, 123, 246, 369]`.

### 2.6 Self-reference is an error

`simple<{a=a+1, b=0, c=0}>` — compile error: `a` referenced inside its own RHS.

---

## 3. Piecewise generation and concatenation

### 3.1 Two-piece concatenation, ratio regime

```
simple<{a=I;1/2}_{a=K}>                  at N=4
```

(For brevity in concat examples, `b`, `c` default to 0.) The first half is `I` over its own length 2 → `[0, 1]`; the second half is `K = [1, 1]`. Concatenation (mod 10 still): `a = [0, 1, 1, 1]`. Vectors: `[000, 100, 100, 100]`.

Note: each concat segment sees its own length when computing 0-ary functions, so `I` over half the array (length 2) is `[0, 1]`, not `[0, 1, 2, 3]`.

### 3.2 Three-piece piecewise shortcut

```
simple<{a=I;1/3;a=K;2/3;a=2K}>           at N=6
```

Cumulative endpoints: first slot ends at 2 (=N/3), second at 4 (=2N/3), third runs to 6.

- Slot 1 length 2: `I = [0, 1]`.
- Slot 2 length 2: `K = [1, 1]`.
- Slot 3 length 2: `2K = [2, 2]`.

`a = [0, 1, 1, 1, 2, 2]`. Vectors: `[000, 100, 100, 100, 200, 200]`.

### 3.3 Fixed-length regime

```
simple<{a=I;3}_{a=K;3}>                  at N=6
```

Both segments are integer length 3, summing to 6. `I = [0, 1, 2]`, `K = [1, 1, 1]`. `a = [0, 1, 2, 1, 1, 1]`. Vectors: `[000, 100, 200, 100, 100, 100]`.

### 3.4 `'`-prefixed complement

```
simple<{a=I;'2}_{a=K;2}>                 at N=8
```

First marker is `'2` = complement count = `8 − 2 = 6`. `I` over length 6 = `[0,1,2,3,4,5]`; `K` over length 2 = `[1,1]`. `a = [0,1,2,3,4,5,1,1]`.

### 3.5 Cannot mix forms at one level

`simple<{a=I;3}_{a=K;1/2}_{a=2K}>` — error: integer length `3` is fixed-length regime, ratio `1/2` is ratio regime; mixing not allowed.

### 3.6 Concat in transform context (no length needed)

In 1-ary mode:

```
simple<?_{a_=a+1}>                       on input [123]
```

Top-level concatenation in 1-ary mode: `?` is the input array (1 vector, `123`); `{a_=a+1}` redefines a → 2 → vector `223`. Concat: `[123, 223]`. Lengths inherit from input.

---

## 4. Standard Simple-domain functions

Each function is exercised in initial-value context. (All values mod 10; vectors are `(a, b, c)`.)

### 4.1 Constant and integer-linspace

| Program         | N   | `a` array                              |
| --------------- | --- | -------------------------------------- |
| `simple<{a=K}>` | 5   | `[1, 1, 1, 1, 1]`                      |
| `simple<{a=I}>` | 5   | `[0, 1, 2, 3, 4]`                      |
| `simple<{a=I}>` | 12  | `[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 1]` |

(`I` wraps mod-10 once N exceeds 10.)

### 4.2 Doubling, halving, mirror

| Program          | N   | `a` array                            |
| ---------------- | --- | ------------------------------------ |
| `simple<{a=DI}>` | 6   | `D[0,1,2,3,4,5] = [0,2,4,6,8,0]`     |
| `simple<{a=HI}>` | 6   | `H[0,1,2,3,4,5] = [0,0,1,1,2,2]`     |
| `simple<{a=AI}>` | 7   | `A[0,1,2,3,4,5,6] = [0,1,2,3,4,5,4]` |

### 4.3 Negate and translate

| Program             | N   | `a` array                                           |
| ------------------- | --- | --------------------------------------------------- |
| `simple<{a=YI}>`    | 4   | `Y[0,1,2,3] = [0,9,8,7]` (note `(10−0) mod 10 = 0`) |
| `simple<{a=T:5:I}>` | 4   | `T:5:[0,1,2,3] = [5,6,7,8]`                         |

### 4.4 Exponential

```
simple<{a=EI}>                            at N=6
```

`E[0,1,2,3,4,5] = (2^[0,1,2,3,4,5]) mod 10 = [1, 2, 4, 8, 16 mod 10, 32 mod 10] = [1, 2, 4, 8, 6, 2]`.

### 4.5 Bit length and count

| Program          | N   | Output                                                    |
| ---------------- | --- | --------------------------------------------------------- |
| `simple<{a=LI}>` | 8   | `L[0..7] = [0, 1, 2, 2, 3, 3, 3, 3]` (bit lengths)        |
| `simple<{a=CK}>` | 5   | `a = (5 mod 10) = [5,5,5,5,5]` (`C` returns array length) |

### 4.6 Sum across length (`P`)

```
simple<{a=PI}>                            at N=4
```

`I = [0,1,2,3]`. Sum = 6, mod 10 = 6. `P` broadcasts: `a = [6, 6, 6, 6]`.

### 4.7 Vector-native `M` (sum of coords)

```
simple<{a=I, b=2K, c=3K}{?M}>             at N=3
```

Initial array: `[023, 123, 223]`. `M` per vector: `(0+2+3, 1+2+3, 2+2+3) = (5, 6, 7)`. **Wait** — `M` is vector-native and returns a single coord array, but the output of the program needs to be a vector array. So `M` must be inside a coord-redef or a value expression. The above is malformed.

**Correct**:

```
simple<{a=I, b=2K, c=3K}{?{a_=M, b_=0, c_=0}}>          at N=3
```

After redef: every vector has `a_ = sum of orig a,b,c`; `b_ = c_ = 0`. So `[023→500, 123→600, 223→700]`. (Actually `M` returns a coord-shaped array — for each vector index, the scalar `a+b+c mod 10`. So `a_ = M = [5, 6, 7]`, giving final `[500, 600, 700]`.)

### 4.8 Promotion in operation context

```
simple<I>                                 at N=4 (1-ary mode)
```

This is a 1-ary mode top-level operation. `I` is a 0-ary function (component-wise). Promoted to "ignore input, return `I`-array". So if input is `[XXX, YYY, ZZZ, WWW]` (length 4), the output coord-by-coord is `[I, I, I]` for each of `a`, `b`, `c`. Wait — `I` is componentwise but produces one array; in 1-ary mode it would output `[(I_0, I_0, I_0), (I_1, I_1, I_1), …]`. So output is `[000, 111, 222, 333]` — broadcast across coords.

(In 0-ary mode, `simple<{a=I, b=I, c=I}>` is the explicit way to fill all three coords with `I`.)

---

## 5. Sort keys

### 5.1 Single coord, ascending

```
simple<!a>                                on [123, 101, 222, 212]
```

`a` values `[1, 1, 2, 2]`. Stable ascending: idx 0 (`a=1`), idx 1 (`a=1`), idx 2 (`a=2`), idx 3 (`a=2`) → no change. Output `[123, 101, 222, 212]`. Segmentation: two segments `{123, 101}, {222, 212}`.

### 5.2 Descending

```
simple<!'a>                               on [123, 101, 222, 212]
```

Stable descending by `a`: `a=2` first (idx 2, idx 3), then `a=1` (idx 0, idx 1) → `[222, 212, 123, 101]`. Segmentation: `{222, 212}, {123, 101}`.

### 5.3 Distribution

```
simple<!ab'c>                             on [212, 211, 122, 121]
```

`!ab'c` ≡ `!a!b!'c`. Stable apply of each:

- After `!a`: a values [2,2,1,1] → ascending → [122, 121, 212, 211]. Segments `{122, 121}, {212, 211}`.
- After `!b`: per segment, refine by b. Segment `{122, 121}` has b=[2,2] (tied) → `{122, 121}`; segment `{212, 211}` has b=[1,1] (tied) → `{212, 211}`. Order unchanged.
- After `!'c`: per-segment desc by c. `{122, 121}` c=[2,1] → `{122, 121}` already desc. `{212, 211}` c=[2,1] → `{212, 211}`. Order unchanged.

Final: `[122, 121, 212, 211]`. Segmentation: four singletons.

### 5.4 Helper-var sort key

Helper sort keys are useful when you want to sort by a derived value but not store it as a coord.

```
.<.X.x=.x*2> simple<!.X{a}>               not the right syntax — see below
```

For a helper variable as sort key, the helper has to be **defined inline** in a coord block, since `.x` is scoped there:

```
simple<{.x=DI, a=.x, b=K, c=K}!.x>
```

But this is at vector level, not coord level — `!.x` reads `.x` outside the coord block. Helper-var sort keys are a **vector-level** feature; the helper has to come from somewhere readable at vector level (typically a prelude helper or a redefinition inside a vector-level transform). For most needs, just put the value into a coord and sort by that coord.

### 5.5 Sort by expression `!{…}`

```
simple<!{a+b}>                            on [012, 020, 101, 110]
```

Computes `a+b` per element: `[1, 2, 1, 1]`. Stable ascending: ties first (`a+b=1`), then 2.

- Indices with `a+b=1`: 0 (`012`), 2 (`101`), 3 (`110`).
- Indices with `a+b=2`: 1 (`020`).

Output: `[012, 101, 110, 020]`. Segmentation: `{012, 101, 110}, {020}`.

### 5.6 Coord-level only sort: `!1` / `!'1`

In a coord-level context (RHS of `{a=…}`), only `!1` and `!'1` are allowed:

```
simple<{a=I!1, b=0, c=0}>                 at N=5
```

`I = [0,1,2,3,4]` → `!1` sorts by present values, ascending → still `[0,1,2,3,4]`. Output: `[000, 100, 200, 300, 400]`.

```
simple<{a=DI!'1, b=0, c=0}>               at N=6
```

`DI = D[0,1,2,3,4,5] = [0,2,4,6,8,0]`. `!'1` sorts descending → `[8, 6, 4, 2, 0, 0]`. Output: `[800, 600, 400, 200, 000, 000]`.

### 5.7 Forbidden: coord-letter sort at coord level

`simple<{a=DI!a, b=0, c=0}>` — compile error. `!a` at coord level is not allowed (the expression `DI` is itself the `a` coord, so "sort by `a`" is meaningless here). Use `!1` instead.

---

## 6. Bare per-segment ops

### 6.1 Identity (empty)

```
simple<>                                  on [101, 102]
```

No-op (1-ary). Output: `[101, 102]`. Segmentation: one whole segment.

### 6.2 Reverse

```
simple<@>                                 on [101, 102, 103]
```

`@` reverses (one segment). Output: `[103, 102, 101]`. Segmentation: one whole segment.

### 6.3 Reverse per segment

```
simple<!a@>                               on [123, 101, 222, 212]
```

`!a` segments into `{123, 101}, {222, 212}`. `@` reverses each segment: `{101, 123}, {212, 222}`. Output: `[101, 123, 212, 222]`. Segmentation preserved.

### 6.4 Random shuffle (RNG)

`simple<~:5:>` on `[1, 2, 3]` — depends on seed 5; with deterministic mock RNG `[0.1, 0.4, 0.7]` we'd get a specific permutation. Stream id `:5:` pins this stream; using `~:6:` elsewhere in the same program produces a different stream.

---

## 7. Wrappers

### 7.1 `[inner]` resets segmentation

```
simple<!a[!b]>                            on [123, 101, 222, 212]
```

`!a` segments into `{123, 101}, {222, 212}`. `[!b]` resets to one segment, sorts globally by b: `b` values `[2, 0, 2, 1]` → asc order [101 (b=0), 212 (b=1), 123 (b=2), 222 (b=2)]. Output: `[101, 212, 123, 222]`. One whole segment after.

Compare bare `!a!b`: `[101, 123, 212, 222]`, four singletons. Different output and segmentation.

### 7.2 `(inner)` per segment

```
simple<!a(!b)>                            on [123, 101, 222, 212]
```

After `!a`: segments `{123, 101}, {222, 212}`. `(!b)` runs `!b` per segment.

- Segment `{123, 101}`: b values `[2, 0]` → asc → `{101, 123}`.
- Segment `{222, 212}`: b values `[2, 1]` → asc → `{212, 222}`.

Output: `[101, 123, 212, 222]`. Same result as `!a!b` here (since `!b` distributes anyway). Segmentation: refined per segment.

### 7.3 `[(inner)]` segments as objects

```
simple<#3[(@)]>                           on [001, 002, 003, 004, 005, 006]
```

`#3` segments into blocks of 3: `{001, 002, 003}, {004, 005, 006}`. `[(@)]` reverses the segment list as a whole: `{004, 005, 006}, {001, 002, 003}`. Output: `[004, 005, 006, 001, 002, 003]`. Segmentation: same blocks, swapped position.

### 7.4 Wrapping a complex inner

```
simple<!a[#2@]>                           on [101, 202, 303, 404, 505, 606]
```

`!a` first sorts by a (already sorted): segments `{101}, {202}, {303}, {404}, {505}, {606}` (six singletons). `[…]` resets to whole. `#2` redefines: blocks of 2 → `{101, 202}, {303, 404}, {505, 606}`. `@` is applied per segment (it's bare, after `#2`): each block reversed → `{202, 101}, {404, 303}, {606, 505}` → output `[202, 101, 404, 303, 606, 505]`.

---

## 8. Blocking, stride, intergroup variants

### 8.1 `#n`

```
simple<#3>                                on [001, 002, 003, 004, 005, 006]
```

Segments into blocks of 3 (no element movement, just segmentation): `{001, 002, 003}, {004, 005, 006}`. Output: `[001, 002, 003, 004, 005, 006]`. Segmentation: two blocks.

### 8.2 `#/n`

```
simple<#/2>                               on [001, 002, 003, 004]
```

`#/2` = 2 equal blocks → blocks of 2: `{001, 002}, {003, 004}`. Same as `#2`.

### 8.3 `$n`

```
simple<$2>                                on [001, 002, 003, 004]
```

Stride 2: `[0::2] = {001, 003}` then `[1::2] = {002, 004}`. Output: `[001, 003, 002, 004]`. Segmentation: `{001, 003}, {002, 004}`.

### 8.4 `$/n`

```
simple<$/3>                               on [011, 022, 033, 044, 055, 066]
```

3 equal strides → stride n=2: `[0::2] = {011, 033, 055}`, `[1::2] = {022, 044, 066}`. Output: `[011, 033, 055, 022, 044, 066]`. Segmentation: two strides of three. (Note `$/3` is `$2`; the `/3` sets the _number_ of strides, which determines stride length.)

### 8.5 Intergroup: `#~n`

```
simple<#~2>                               on [101, 202, 303, 404]    (deterministic seed)
```

`#~2` ≡ `#2[(~)]`: block then shuffle blocks. Blocks: `{101, 202}, {303, 404}`. The two blocks are randomly reordered as objects (each block stays internally ordered). With one possible draw: blocks become `{303, 404}, {101, 202}` → `[303, 404, 101, 202]`.

### 8.6 Intergroup: `#@n`

```
simple<#@2>                               on [101, 202, 303, 404]
```

`#@2` ≡ `#2[(@)]`. Reverse block list: `{303, 404}, {101, 202}` → `[303, 404, 101, 202]`. Segmentation: two blocks (reversed).

### 8.7 Combined blocking + per-segment

```
simple<#3@>                               on [101, 202, 303, 404, 505, 606]
```

`#3` segments into blocks of 3 (`{101, 202, 303}, {404, 505, 606}`). Bare `@` per segment: each reversed → `{303, 202, 101}, {606, 505, 404}`. Output: `[303, 202, 101, 606, 505, 404]`.

---

## 9. Rotation

### 9.1 Integer rotation

```
simple<^2>                                on [101, 102, 103, 104]
```

Rotate left by 2: `[103, 104, 101, 102]`. Segmentation: one whole segment (rotation resets).

### 9.2 Right rotation via `^'`

```
simple<^'1>                               on [101, 102, 103, 104]
```

Rotate right by 1: `[104, 101, 102, 103]`.

### 9.3 Ratio rotation

```
simple<^1/2>                              on [101, 102, 103, 104]
```

`1/2 × 4 = 2`. Rotate left by 2: `[103, 104, 101, 102]`.

### 9.4 Decimal rotation

```
simple<^.25>                              on [101, 102, 103, 104]
```

`0.25 × 4 = 1`. Rotate left by 1: `[102, 103, 104, 101]`.

### 9.5 Per-segment rotation

```
simple<#2(^1)>                            on [101, 102, 103, 104]
```

`#2` segments into `{101, 102}, {103, 104}`. `(^1)` rotates each segment by 1: `{102, 101}, {104, 103}`. Output: `[102, 101, 104, 103]`. Segmentation preserved (rotation in `(…)` resets within each, but the per-segment rotation produces single-segment outputs concatenated).

### 9.6 Rotation resets segmentation

```
simple<!a^1>                              on [123, 101, 222, 212]
```

`!a` segments into `{123, 101}, {222, 212}` and stably sorts (no element move since already by `a`). `^1` rotates left by 1 over the **whole subarray** (segmentation reset): `[101, 222, 212, 123]`. Segmentation: one whole segment.

---

## 10. Operation-context piecewise

### 10.1 Two slots with one marker

```
simple<[!a;3;@]>                          on [123, 101, 222, 212, 311, 314]
```

Cumulative endpoints: `[0:3]` and `[3:6]`. First slice `[123, 101, 222]` gets `!a`: `a=[1,1,2]` ascending → `[123, 101, 222]`; segments `{123, 101}, {222}`. Second slice `[212, 311, 314]` gets `@` (one segment by piecewise reset before each slot): reversed → `[314, 311, 212]`. Output: `[123, 101, 222, 314, 311, 212]`. Segmentation: `{123, 101}, {222}, {314, 311, 212}` (concat of pieces' post-segmentations). Wait — actually, the spec says after a piecewise op, segmentation is exactly the slices defined. Let me reread.

Per the spec: "After this op, segmentation is exactly the slices defined by the markers." So segmentation is `{123, 101, 222}, {314, 311, 212}` — two top-level pieces. The internal post-segmentation of `!a` is overridden by the piecewise rule.

### 10.2 Empty slots

```
simple<[;3;@]>                            on [101, 102, 103, 104, 105, 106]
```

First slot empty → identity on `[:3]`. Second slot `@` on `[3:]` → reversed. Output: `[101, 102, 103, 106, 105, 104]`. Segmentation: two pieces.

### 10.3 Three-piece piecewise

```
simple<[!a;1/3;!b;2/3;!c]>                on input of length 6
```

Three slots: `[:2]`, `[2:4]`, `[4:6]`. Each slot is sorted by its key, independently.

### 10.4 Piecewise with operation chain inside a slot

```
simple<[!a@;3;!b]>                        on [123, 122, 121, 234, 233, 232]
```

First slot `[:3]`: apply `!a@` (sort by a then reverse-per-segment) to `[123, 122, 121]`. `!a` keeps order (all `a=1`); segment is `{123, 122, 121}`. `@` reverses → `[121, 122, 123]`. Second slot `[3:6]`: `!b` on `[234, 233, 232]`. b values `[3, 3, 3]` tied; order unchanged. Output: `[121, 122, 123, 234, 233, 232]`.

---

## 11. Resequencing

### 11.1 Integer indices

```
simple<[2,0,1,3]>                         on [101, 202, 303, 404]
```

Pick indices 2, 0, 1, 3 → `[303, 101, 202, 404]`. (`[2,0,1,3]` is unambiguous because of the comma; `[2]` alone would parse as an op-wrap, not a singleton resequence. To force singleton resequence, use `[2,]`.)

### 11.2 Singleton resequence with trailing comma

```
simple<[1,]>                              on [101, 202, 303, 404]
```

Single-element resequence at index 1 → `[202]`.

### 11.3 Negative-style indexing

```
simple<['1,'2]>                           on [101, 202, 303, 404]
```

`'1` = last (index −1 = 3); `'2` = second-to-last (index −2 = 2). Output: `[404, 303]`.

### 11.4 Fractional index

```
simple<[1/2,]>                            on [101, 202, 303, 404]
```

`1/2 × 4 = 2` (integer). Output: `[303]`.

(Fractional must resolve exactly: `[1/3,]` on length 4 errors because `4/3` is not integer.)

### 11.5 Slices

```
simple<[:2]>                              on [101, 202, 303, 404]
```

`[:2]` ≡ `[0:2]`. Output: `[101, 202]`.

```
simple<[2:]>                              on [101, 202, 303, 404]
```

Output: `[303, 404]`.

```
simple<[:'1]>                             on [101, 202, 303, 404]
```

`'1` = index `length - 1 = 3`; slice `[:3]`. Output: `[101, 202, 303]`.

### 11.6 Slice + integer mixing

```
simple<[:2,3,1]>                          on [101, 202, 303, 404]
```

`[:2]` = `[101, 202]`; then `3` = `[404]`; then `1` = `[202]`. Output: `[101, 202, 404, 202]` (note repetition).

### 11.7 Drop unreferenced

```
simple<[0,2]>                             on [101, 202, 303, 404]
```

Output: `[101, 303]`. Indices 1 and 3 are dropped.

### 11.8 Random with replacement

```
simple<[*,*,*]>                           on [101, 202, 303]   (deterministic mock RNG)
```

Three independent random draws. Each `*` is uniform on `{0, 1, 2}` with replacement — so e.g. `[202, 101, 202]` is a valid output.

### 11.9 Random without replacement

```
simple<[+,+,+]>                           on [101, 202, 303]
```

Three `+` terms together form a random permutation of `{0, 1, 2}` — e.g. `[202, 101, 303]`.

### 11.10 Mixed `*` and `+`

```
simple<[+,+,*]>                           on [101, 202, 303]
```

`+,+` together are a sample-without-replacement of size 2 from `{0,1,2}` (e.g. `{1, 0}`); `*` is independent with replacement. So output is `[202, 101, X]` where `X` is any of `{101, 202, 303}` independently.

### 11.11 Per-segment resequence

```
simple<#2(2:,:2)>                         on [101, 202, 303, 404]
```

`#2` segments into `{101, 202}, {303, 404}`. `(2:,:2)` runs the resequence per segment. Per segment of length 2, `2:` is empty; `:2` is `[0, 1]`. Each segment becomes empty + full = full. So output unchanged: `[101, 202, 303, 404]`. Hmm not interesting. Better example:

```
simple<#2(1,0)>                           on [101, 202, 303, 404]
```

`(1, 0)` per segment: each segment swaps. `{101, 202}` → `{202, 101}`; `{303, 404}` → `{404, 303}`. Output: `[202, 101, 404, 303]`.

### 11.12 Segment-list resequence

```
simple<#2[(1,0)]>                         on [101, 202, 303, 404]
```

`#2` segments. `[(1, 0)]` resequences segment list: pick segment-1 then segment-0. Output: `[303, 404, 101, 202]`.

---

## 12. Chain operators

### 12.1 `\` joins units into terms

```
simple<{a=I, b=2K, c=3K}!a\@>             at N=4
```

Wait, this is a value expression at top level (the body starts with a value unit). `\` joins units sequentially: first apply `{a=I,…}` to make the value array `[023, 123, 223, 323]`, then `!a` (sort by `a`, already ascending; segments `{023}, {123}, {223}, {323}` — singletons), then `@` (per-segment reverse — singletons, no effect). Output unchanged: `[023, 123, 223, 323]`.

Actually `\` is a chain that resets segmentation. So after `\!a`, segmentation is reset (from `\`), then `!a` segments. After `\@`, segmentation is reset again, then `@` runs as one whole segment → reverses everything. Output: `[323, 223, 123, 023]`.

### 12.2 `\\` joins unit-expressions

```
simple<!a\\@>                             on [123, 101, 222, 212]
```

`\\` first: at top level we have two unit-expressions, `!a` and `@`, sequenced. `!a` on input gives `[123, 101, 222, 212]` (no element movement, segments `{123,101},{222,212}`). `\\` resets segmentation, then `@` reverses one whole segment → `[212, 222, 101, 123]`. Output: `[212, 222, 101, 123]`.

### 12.3 Precedence: `\` tighter than `+`, `\\` looser

In the operation expression `A\B + C\D`:

- `A\B` and `C\D` are formed first (`\` is tighter than `+`).
- `+` then combines the two terms. So this means "apply `A` then `B`, apply `C` then `D`, sum the results."

In `A + B \\ C + D`:

- `A + B` and `C + D` are unit-expressions formed first (`+` tighter than `\\`).
- `\\` then sequences them: "compute `A + B`, then compute `C + D` on its result."

---

## 13. Vector-level transforms

### 13.1 Identity transform

```
simple<{a=I, b=K, c=K}{?}>                at N=3
```

`{?}` is the identity transform — returns its input unchanged. Output: `[011, 111, 211]`.

### 13.2 Trivial value-expression

```
simple<{a=I, b=K, c=K}{?+1}>              at N=3
```

`?` is the input vector array; `?+1` adds 1 to every coord (componentwise broadcast). `[011, 111, 211] + 1 = [122, 222, 322]`. Output: `[122, 222, 322]`.

### 13.3 `?` postfix-followed by reorder

```
simple<{a=I, b=K, c=K}{?@}>               at N=3
```

The transform body `?@` is "the input, reversed". `[011, 111, 211] → [211, 111, 011]`. Output: `[211, 111, 011]`.

### 13.4 Combining `?` with another value

```
simple<{a=I, b=K, c=K}{?+{a=K, b=2K, c=3K}}>     at N=3
```

`?` = `[011, 111, 211]`. The other operand is a freshly-generated `{a=K, b=2K, c=3K}` at length 3 = `[123, 123, 123]`. Sum coord-wise mod 10: `[134, 234, 334]`. Output: `[134, 234, 334]`.

---

## 14. Coord-redefinition transforms

### 14.1 Single redefinition

```
simple<{a=1, b=2, c=3}{a_=a+1}>           at N=2
```

Initial: `[123, 123]`. `{a_=a+1}`: bare `a` is input snapshot = 1 per element; `a_ = 2`. Final: `[223, 223]`.

### 14.2 Multiple redefinitions

```
simple<{a=1, b=0, c=0}{a_=a+1, b_=a+2, c_=a+3}>   at N=2
```

Bare `a` = input `a` = 1 per element. `a_=2, b_=3, c_=4`. Output: `[234, 234]`.

### 14.3 Bare-letter is input snapshot, not redef

```
simple<{a=I, b=K, c=K}{a_=a+1, b_=a+2}>   at N=3
```

Initial: `[011, 111, 211]`. Per element:

- `[0,1,1]`: bare `a`=0, `a_=1`, `b_=0+2=2`, `c` unchanged = 1 → `(1, 2, 1) = 121`.
- `[1,1,1]`: bare `a`=1, `a_=2`, `b_=1+2=3`, `c=1` → `(2, 3, 1) = 231`.
- `[2,1,1]`: bare `a`=2, `a_=3`, `b_=2+2=4`, `c=1` → `(3, 4, 1) = 341`.

Output: `[121, 231, 341]`. Note `b_` reads bare `a` (input), not `a_` (redef).

### 14.4 Reading the redefined value

```
simple<{a=I, b=K, c=K}{a_=a+1, b_=a_+2}>  at N=3
```

`b_ = a_ + 2` reads the redef `a_`:

- `[0,1,1]`: `a_=1`, `b_=1+2=3`, `c=1` → `131`.
- `[1,1,1]`: `a_=2`, `b_=2+2=4`, `c=1` → `241`.
- `[2,1,1]`: `a_=3`, `b_=3+2=5`, `c=1` → `351`.

Output: `[131, 241, 351]`.

### 14.5 Multiple `_`-suffixes (longest wins)

```
simple<{a=1, b=0, c=0}{a_=2, a__=a_+3}>   at N=1
```

`a_` = 2; `a__` = `a_ + 3` = 5. Final `a` = `a__` (longest suffix). Output: `[500]`.

### 14.6 Empty body is an error

`simple<{a=1, b=0, c=0}{}>` — error: a transform body must contain at least one bare-letter ref, `?`-bearing ref, or redefinition.

### 14.7 Per-element coord shuffle

```
simple<{a=I, b=2K, c=3K}{a_=b, b_=c, c_=a}>   at N=2
```

Initial: `[023, 123]`. Per element, swap coords cyclically: `(a, b, c) → (b, c, a)`. So `(0,2,3) → (2,3,0)` = `230`; `(1,2,3) → (2,3,1)` = `231`. Output: `[230, 231]`.

(Bare letters all refer to input snapshots; `a_`, `b_`, `c_` are independently set from the bare values.)

---

## 15. Multi-level accessors

### 15.1 Two-level access with `??`

```
simple<{a=I, b=0, c=0}{?{a_=??a+1}}>      at N=3
```

The outer `{?…}` is a vector-level transform; its body is `?{a_=??a+1}`. Inside the inner coord-redef `{a_=??a+1}`:

- `??` skips past inner coord-redef (level 1) to vector-level transform (level 2). Its `?` is the base array `[001, 100, 200]`. Wait — let me redo.

The base array is `{a=I, b=0, c=0}` at N=3 = `[000, 100, 200]`.

The vector-level transform `{?{a_=??a+1}}`: its body is `?{a_=??a+1}`, meaning "take `?` (base array) and apply the coord-redef `{a_=??a+1}`". Inside `{a_=??a+1}`:

- We're in a coord-redef block — that's transform level 1.
- The enclosing vector-level transform is level 2.
- `?` would refer to level 1's input (which is the input vector array at the redef boundary, also = the base array since that's what the vector-level transform passes in).
- `??` refers to level 2's input — which IS the base array (for this top-level program).

Both `?` and `??` evaluate to the same array here. `??a` = base `a` = `[0, 1, 2]` (the `a` coord per element). `a_ = ??a + 1 = [1, 2, 3]`. `b`, `c` unchanged = 0. Output: `[100, 200, 300]`.

### 15.2 Non-trivial `??` with intermediate redefinition

```
simple<{a=I, b=0, c=0}{?{a_=a+5}{a_=??a+2}}>     at N=3
```

Base: `[000, 100, 200]`. Two coord-redefs in sequence.

- After first `{a_=a+5}`: bare `a` is the array's `a`-coord at block entry = `[0, 1, 2]`. `a_ = [5, 6, 7]`. Result: `[500, 600, 700]`.
- Inside second `{a_=??a+2}`: now we're in the second coord-redef block. The input to this block is `[500, 600, 700]` (the previous redef's output). But `??` skips out past this coord-redef (level 1) to the vector-level transform (level 2), whose input is the base array `[000, 100, 200]`. So `??a = [0, 1, 2]` — the BASE `a`, not the previous redef's. `a_ = ??a + 2 = [2, 3, 4]`. Result: `[200, 300, 400]`.

Output: `[200, 300, 400]`.

This is the canonical "`??` jumps over the inner coord-redef" example from §7.5 of the specs.

### 15.3 Coord shape vs vector shape of `?`

Inside a vector-level transform `{?…}`, `?` is a vector array. Inside a coord-level transform `{?…}` (e.g. as a sub-expression of a coord-redef RHS), `?` is a coord array.

```
simple<{a=I, b=0, c=0}{a_={?+1}}>         at N=3
```

The transform here is the coord-redef block `{a_={?+1}}` applied as a postfix. Inside `{?+1}`: this is a coord-level transform — `?` is the coord array (the `a_`'s starting value, which is the input's `a`). `?+1` adds 1 to each coord-array element. So `a_ = a + 1 = [0,1,2]+1 = [1,2,3]`.

Output: `[100, 200, 300]`. Equivalent to the simpler `{a_=a+1}`.

### 15.4 Depth-exceeding error

`simple<{a=1, b=0, c=0}{?{a_=??a}}>` is fine (`??` jumps to the outer vector transform).

`simple<{a=1, b=0, c=0}{a_=??a}>` is an error — only one transform level exists (the coord-redef), so `??` references nothing.

---

## 16. Postfix transform composition

### 16.1 Two transforms chained

```
simple<{a=1, b=0, c=0}{a_=a+1}{a_=a+2}>   at N=2
```

Initial: `[100, 100]`.

- After `{a_=a+1}`: `[200, 200]`.
- After `{a_=a+2}`: bare `a` here is the snapshot at block entry (now 2). `a_ = 4`. → `[400, 400]`.

Output: `[400, 400]`. Composition is left-to-right.

### 16.2 Vector-level then coord-level

```
simple<{a=1, b=0, c=0}{?@}{a_=a+1}>       at N=3
```

Initial: `[100, 100, 100]`.

- `{?@}`: input reversed → `[100, 100, 100]` (same since all identical).
- `{a_=a+1}`: `[200, 200, 200]`.

Output: `[200, 200, 200]`.

More interesting with distinct elements:

```
simple<{a=I, b=0, c=0}{?@}{a_=a+1}>       at N=3
```

Initial: `[000, 100, 200]`.

- `{?@}`: reversed → `[200, 100, 000]`.
- `{a_=a+1}`: → `[300, 200, 100]`.

Output: `[300, 200, 100]`.

### 16.3 Piecewise transform

```
simple<{a=I, b=0, c=0}{{a_=a+1};1/2;{a_=a+5}}>    at N=4
```

Initial: `[000, 100, 200, 300]`.

Piecewise transform: first half `[:2]` gets `{a_=a+1}` → `[100, 200]`; second half `[2:]` gets `{a_=a+5}` → `[700, 800]`. Output: `[100, 200, 700, 800]`.

### 16.4 Empty piecewise transform slot

```
simple<{a=I, b=0, c=0}{;1/2;{a_=a+5}}>    at N=4
```

First slot empty (identity); second `{a_=a+5}` on `[2:]`. Initial `[000, 100, 200, 300]` → `[000, 100, 700, 800]`.

---

## 17. Coord-system switching

### 17.1 abc ↔ pqr

`pqr` is a view inside `simple<>`. Forward: `p=a`, `q=(a+b) mod 10`, `r=(a+b+c) mod 10`. Inverse: `a=p`, `b=(q-p) mod 10`, `c=(r-q) mod 10`.

```
simple<{a=1, b=2, c=3}{p_=p+1}>           at N=2
```

Initial in abc: `[123, 123]`.

Switch to pqr (because `p`, `q`, `r` letters are used):

- `p = a = 1`, `q = (1+2) mod 10 = 3`, `r = (1+2+3) mod 10 = 6`.
- pqr-view = `[136, 136]`.

`{p_=p+1}`: bare `p` is the pqr-view's snapshot = 1. `p_ = 2`. New pqr = `(2, 3, 6)`.

Switch back to abc (the output view):

- `a = p = 2`, `b = (q-p) mod 10 = 1`, `c = (r-q) mod 10 = 3`.
- abc = `(2, 1, 3) = 213`.

Output: `[213, 213]`.

### 17.2 Reading pqr without writing

```
simple<{a=I, b=0, c=0}{a_=p+1}>           at N=3
```

Initial abc: `[000, 100, 200]`. The transform reads `p` — switch to pqr:

- abc `(0,0,0)` → pqr `(0, 0, 0)`.
- abc `(1,0,0)` → pqr `(1, 1, 1)`.
- abc `(2,0,0)` → pqr `(2, 2, 2)`.

Bare `p` per element = `[0, 1, 2]`.

Now redef `a_ = p + 1`. But `a_` is in the abc system. Switch back: result has `a = p_orig + 1 = [1, 2, 3]` and `b`, `c` unchanged = `0`. Output: `[100, 200, 300]`.

### 17.3 Mixed letter usage = compile error

`simple<{a=1, p=0, c=0}>` — error: `a` is from abc, `p` is from pqr; cannot mix in one block.

### 17.4 Using pqr in a coord-assignment block

```
simple<{p=I, q=I, r=I}>                   at N=4
```

Initial in pqr: `p = q = r = [0, 1, 2, 3]`.

Convert to abc on output: per element, `a=p, b=(q-p) mod 10, c=(r-q) mod 10` = `(0,0,0), (1,0,0), (2,0,0), (3,0,0)`. Output: `[000, 100, 200, 300]`.

---

## 18. Vector-space switching

### 18.1 simple → antisimple

```
simple<antisimple<{a=1, b=2, c=3}>>       at N=1
```

Inside the inner `antisimple<…>` wrap, the value `{a=1,b=2,c=3}` is in antisimple's abc — `(1, 2, 3)` directly = 123 in antisimple's display.

Cross to simple at the wrap boundary: convert antisimple `(1,2,3)` to simple. Per the digit-complement rule: antisimple displays 123, complement against 999 = 876, simple shows 876.

So output (in simple's display) = `[876]`.

### 18.2 simple → antisimple → simple round trip

```
simple<antisimple<simple<{a=1, b=2, c=3}>>>           at N=1
```

Innermost: simple shows 123. Cross out to antisimple (999 - 123 = 876, antisimple shows 876). Cross out to simple again (999 - 876 = 123, simple shows 123). Output: `[123]`. Round trip is identity.

### 18.3 Operation in antisimple, output in simple

```
simple<antisimple<{a=1, b=2, c=3}{a_=a+1}>>           at N=1
```

Innermost antisimple: `(1, 2, 3)` = display 123. Apply `{a_=a+1}` in antisimple: `a_ = 2`, → `(2, 2, 3)` = antisimple display 223.

Cross to simple (outer wrap): 999 - 223 = 776. Output: `[776]`.

Compare without the antisimple wrap:

```
simple<{a=1, b=2, c=3}{a_=a+1}>                       at N=1
```

In simple directly: `(1, 2, 3)` → `(2, 2, 3)` = display 223. Output: `[223]`.

Same arithmetic, different displayed values, because the operation happens in different spaces.

### 18.4 simple ← septisimple (single conversion)

```
simple<septisimple<{a=1, b=2, c=3}>>                  at N=1
```

The innermost expression makes a vector in septisimple's `abc` — `(1, 2, 3)` = septisimple display 123.

Cross to simple at the wrap boundary using septisimple → simple (multiplier 143):

- septisimple_int = `100·1 + 10·2 + 3 = 123`.
- simple_int = `(143 · 123) mod 1000 = 17589 mod 1000 = 589`.
- simple `(a, b, c)` = digits of 589 = `(5, 8, 9)`.

Output (in simple's display): `[589]`.

### 18.5 septisimple ← simple → septisimple round trip

```
septisimple<simple<septisimple<{a=1, b=2, c=3}>>>     at N=1
```

Three nested wraps; conversion happens at every boundary.

- Innermost septisimple: display 123.
- Cross to simple: `143 × 123 mod 1000 = 589`. Simple display 589.
- Cross to septisimple: `7 × 589 mod 1000 = 4123 mod 1000 = 123`. Septisimple display 123.

Output (in septisimple): `[123]`. Round trip is identity by inverse-pair construction (the multipliers `7` and `143` are inverses mod 1000).

### 18.6 Operation in septisimple, output in simple

```
simple<septisimple<{a=1, b=2, c=3}{a_=a+1}>>          at N=1
```

Innermost septisimple: `(1, 2, 3)` = display 123. Apply `{a_=a+1}` in septisimple — bare `a` is the snapshot (`1`), so `a_ = 2` → `(2, 2, 3)` = septisimple display 223.

Cross to simple: `143 × 223 mod 1000 = 31889 mod 1000 = 889`. Simple `(a, b, c)` = `(8, 8, 9)`.

Output: `[889]`.

Compare to the antisimple analogue (§18.3): `[776]` for antisimple, `[889]` for septisimple. Same source program shape, different conversion math.

### 18.7 Generator output in septisimple

```
septisimple<{a=I, b=K, c=K}>                          compile_generator   at N=4
```

Inside septisimple's `abc`: `I = [0, 1, 2, 3]`, `b = c = 1` (from `K`). Vectors in septisimple display: `[011, 111, 211, 311]`. (No conversion to simple — the output is already in septisimple, the outermost wrap.)

Output: `[011, 111, 211, 311]`.

### 18.8 Cross-space sort: same input value, different sort positions

```
simple<septisimple<!a>>                               compile_transformer
```

On simple input `[123, 456, 789]` (i.e. simple-`(1,2,3), (4,5,6), (7,8,9)`):

Cross to septisimple at the boundary — convert each element forward:

- simple 123 → `7 × 123 = 861` → septisimple `(8, 6, 1)`.
- simple 456 → `7 × 456 = 3192 mod 1000 = 192` → septisimple `(1, 9, 2)`.
- simple 789 → `7 × 789 = 5523 mod 1000 = 523` → septisimple `(5, 2, 3)`.

In septisimple, sort by `a` ascending: a values `[8, 1, 5]` → ascending order is septisimple `(1, 9, 2), (5, 2, 3), (8, 6, 1)`.

Cross back to simple: `143 × 192 = 27456 mod 1000 = 456`; `143 × 523 = 74789 mod 1000 = 789`; `143 × 861 = 123123 mod 1000 = 123`.

Output (in simple): `[456, 789, 123]`.

Note the contrast: sorting on `!a` in simple directly would give `[123, 456, 789]` (a values `1, 4, 7` — already sorted). The sort on the septisimple-`a` reorders by the _first digit of the multiplied integer_, which is a different ordering entirely.

### 18.9 Three-way wrap: simple ← antisimple ← septisimple

```
simple<antisimple<septisimple<{a=1, b=2, c=3}>>>      at N=1
```

Conversions chain through the simple "anchor" at every boundary.

- Innermost septisimple: `(1, 2, 3)` = display 123.
- Cross to antisimple (boundary): septisimple → simple gives `143 × 123 mod 1000 = 589`; simple → antisimple gives `999 − 589 = 410`. Antisimple display 410.
- Cross to simple (outer): antisimple → simple gives `999 − 410 = 589`. Simple display 589.

Output: `[589]`. (The intermediate antisimple is a no-op net here because antisimple is its own inverse to/from simple, so the simple-display is the same as in §18.4.)

### 18.10 Round-trip arithmetic table

Sanity-check values for `× 7 mod 1000` and `× 143 mod 1000`:

| simple_int | × 7 mod 1000        | septisimple display | × 143 mod 1000                    | back to simple |
| ---------- | ------------------- | ------------------- | --------------------------------- | -------------- |
| 0          | 0                   | 000                 | 0                                 | 000            |
| 1          | 7                   | 007                 | 143 × 7 = 1001 mod 1000 = 1       | 001            |
| 100        | 700                 | 700                 | 143 × 700 = 100100 mod 1000 = 100 | 100            |
| 123        | 861                 | 861                 | 143 × 861 = 123123 mod 1000 = 123 | 123            |
| 143        | 1001 mod 1000 = 1   | 001                 | 143 × 1 = 143                     | 143            |
| 999        | 6993 mod 1000 = 993 | 993                 | 143 × 993 = 141999 mod 1000 = 999 | 999            |

Edges to know:

- `simple 0 ↔ septisimple 0` (fixed point).
- `simple 143 ↔ septisimple 001` (small image because `7 × 143 = 1001`).
- `simple 999 ↔ septisimple 993` (close to fixed point but not exactly).

---

## 19. Compilation APIs

### 19.1 Generator

```
simple<{a=I, b=K, c=K}>                   compile_generator
```

Signature: `(length, seed) → vector_array`.

`length_base` = LCM of constraints. `I` and `K` have no length constraints; `length_base = 1`. Caller can pass any `length`.

At `length=4, seed=anything`: output `[011, 111, 211, 311]`.

### 19.2 Generator with divisibility constraint

```
simple<{a=I;1/2}_{a=K;1/2}>               compile_generator
```

The `1/2` ratios require length divisible by 2. `length_base = 2`. Calling with `length=3` is a runtime error.

At `length=4`: `I` over length 2 = `[0, 1]`; `K` over length 2 = `[1, 1]`. Output: `[011, 111, 111, 111]` (with default `b=0, c=0`... wait the example needs `b`, `c` set. Let me redo: `simple<{a=I;1/2, b=K, c=K}_{a=K, b=K, c=K}>` — actually concat at value-level requires the same syntax. For brevity, assume `b=K, c=K` throughout.)

### 19.3 Transformer

```
simple<!a@>                               compile_transformer
```

Signature: `(input_array, seed) → vector_array`. `input_length_base = 1` (no input-side divisibility).

On input `[123, 101, 222, 212]`: `!a` segments by a (no element movement). `@` reverses per-segment. Output: `[101, 123, 212, 222]`.

### 19.4 Transformer with input-divisibility

```
simple<#/3@>                              compile_transformer
```

`#/3` requires input length divisible by 3. `input_length_base = 3`. Calling on length-7 input is a runtime error.

On input `[a, b, c, d, e, f]` (length 6): blocks `{a,b}, {c,d}, {e,f}`; bare `@` per block: `{b,a}, {d,c}, {f,e}` → `[b, a, d, c, f, e]`.

### 19.5 Permuter

```
simple<!b>                                compile_permuter
```

Signature: `(input_array, seed) → int_array`. Always returns a permutation index array.

On input `[123, 101, 222, 212]`: `!b` sorts by b ascending. b values `[2, 0, 2, 1]`. Sort: idx 1 (b=0), idx 3 (b=1), idx 0 (b=2), idx 2 (b=2). Returns `[1, 3, 0, 2]`. Caller does `arr[idx]` to get `[101, 212, 123, 222]`.

### 19.6 Permuter forbids coord redef

`compile_permuter("simple<{a_=a+1}>")` — compile error: coord-redef is forbidden in permutation-only mode.

### 19.7 Permuter accepts vector-space switching

`compile_permuter("simple<antisimple<!a>>")` — allowed: even though we're switching vector spaces, the `!a` op only sorts; no values change.

---

## 20. Permutation purity

### 20.1 Allowed: pure-structure ops

Allowed without a vector-space wrap:

```
~                                         compile_permuter (no wrap needed)
@
#3@
^2
$/2
```

(Not requiring a wrap because no coord values are read.)

### 20.2 Allowed: sort with wrap

```
simple<!a>                                compile_permuter
simple<!ab>                               compile_permuter
simple<!{a+b}>                            compile_permuter
```

Wrap required because `!a`, `!{a+b}` read coord values to determine the sort order.

### 20.3 Allowed: permutation-valid resequence

```
simple<[2,0,1,3]>                         compile_permuter
```

Length 4, distinct integer indices in `[0, 4)` — proven a permutation. Allowed.

```
simple<[+,+,+,+]>                         compile_permuter on length-4 input
```

Four `+` terms at length 4 form a sample-without-replacement = permutation. Allowed.

```
simple<(.5:,:.5)>                         compile_permuter on input with even length-segments
```

Each segment swaps its halves — proven a permutation per segment. Allowed.

### 20.4 Forbidden: length change

```
simple<[0,2]>                             compile_permuter on length-4 input
```

Resequence yields length 2 — not a permutation of length 4. Compile error.

### 20.5 Forbidden: random with replacement

```
simple<[*,*,*,*]>                         compile_permuter on length-4 input
```

`*` allows repeats — not provably a permutation. Compile error. (Use `+` instead.)

### 20.6 Forbidden: coord-modifying ops

```
simple<{a_=a+1}>                          compile_permuter
simple<{a=I}>                             compile_permuter
simple<?_?>                               compile_permuter
simple<D>                                 compile_permuter (1-ary value func)
```

All compile errors.

---

## 21. Prelude

### 21.1 0-ary helper function

```
.<.G = I+1> simple<{a=.G, b=K, c=K}>      at N=4
```

`.G` is a 0-ary helper that resolves to `I+1` = `[1,2,3,4]`. `a = .G = [1,2,3,4]`. Output: `[111, 211, 311, 411]`.

### 21.2 1-ary helper function

```
.<.F.x = .x+5> simple<{a=.FI, b=K, c=K}>  at N=3
```

`.F.x = .x+5` defines `.F` as a 1-ary function: input `.x`, returns `.x+5`. `.FI = I+5 = [5, 6, 7]`. Output: `[511, 611, 711]`.

### 21.3 Multiple definitions

```
.<.G = I, .F.x = .x*2> simple<{a=.G, b=.F.G, c=K}>  at N=3
```

`.G = [0, 1, 2]`. `.F.G = .G * 2 = [0, 2, 4]`. Output: `[001, 121, 241]`.

### 21.4 Custom binary operator

```
.<.l .+ .r = .l + .r + 1> simple<{a=I .+ I, b=0, c=0}>  at N=3
```

`.+` extends the `+` symbol with new semantics. `I .+ I = I + I + 1 = [0+0+1, 1+1+1, 2+2+1] = [1, 3, 5]`. Output: `[100, 300, 500]`.

(`.+` inherits `+`'s precedence and associativity.)

### 21.5 Prelude in 1-ary mode (uses `?`)

```
.<.G.x = .x + ?> simple<.GI>              compile_transformer
```

`.G.x = .x + ?`: a 1-ary helper that adds `?` (the function input) to its argument. Used as `.GI` = `I + ?`. On input array, this adds the input array element-wise to `I`.

---

## 22. Complex compositions

### 22.1 Sort then per-segment shuffle then piecewise transform

```
simple<!a(~)[{a_=a+1};1/2;{a_=a+5}]>      compile_transformer  on length-4 input
```

Suppose input `[100, 100, 200, 200]`.

- `!a`: stably segments into `{100, 100}, {200, 200}`. No movement.
- `(~)`: per-segment random shuffle. With deterministic mock RNG, both segments may return e.g. `{100, 100}, {200, 200}`.
- `[…;1/2;…]`: piecewise transform. First half (`[:2]`) gets `{a_=a+1}`: `[200, 200]`. Second half (`[2:]`) gets `{a_=a+5}`: `[700, 700]`.
- Output: `[200, 200, 700, 700]`.

### 22.2 Generator with prelude and concat

```
.<.G = I+1> simple<{a=.G;1/2}_{a=K}>      compile_generator   at N=4
```

`.G = [1, 2]` (over half-length 2). `K = [1, 1]` (over half-length 2). `a = [1, 2, 1, 1]`. Output: `[100, 200, 100, 100]` (with `b=c=0` defaults).

### 22.3 Transformer with vector-space switch in coord-redef

```
simple<antisimple<{a_=a+1}>>              compile_transformer
```

On input `[123]` (in simple). The body crosses into antisimple — convert input: simple 123 → antisimple 876. Apply `{a_=a+1}` in antisimple: `a` here is the snapshot in antisimple = 8; `a_=9`; vector becomes `(9, 7, 6)` = antisimple 976. Cross back: 999 - 976 = 23. Output: `[023]`.

### 22.4 Multiple `?` levels with reorder between

```
simple<{a=I, b=K, c=K}{?{a_=a+??a}}>      at N=3
```

Base: `[011, 111, 211]`.

Inside `{a_=a+??a}`:

- bare `a` is the input snapshot to the inner coord-redef = `[0, 1, 2]`.
- `??a` skips one transform level (the inner coord-redef) up to the vector-level transform whose input is the base = `[0, 1, 2]`.
- So `a_ = a + ??a = [0, 2, 4]`.

Output: `[011, 211, 411]`.

(Same `??a` and bare `a` because no length-changing op intervenes.)

### 22.5 Resequence then sort

```
simple<{a=I, b=K, c=K}[3,1,0,2]!a>        at N=4
```

Base: `[011, 111, 211, 311]`. Resequence `[3,1,0,2]` → `[311, 111, 011, 211]`. `!a` sorts ascending by `a`: `[0,1,1,2,3]` order → wait `a` values are `[3,1,0,2]`. Stable sort ascending: idx 2 (a=0), idx 1 (a=1), idx 3 (a=2), idx 0 (a=3) → `[011, 111, 211, 311]`.

So output: `[011, 111, 211, 311]`. (Resequence then sort restored the original order.)

### 22.6 Chain of generation + transform + reorder

```
simple<{a=I, b=K, c=K}\\{?{a_=a*2}}\\!a>  at N=4
```

`\\` chains unit-expressions.

- Base: `[011, 111, 211, 311]`.
- Apply `{?{a_=a*2}}`: doubles `a` per element → `[011, 211, 411, 611]`.
- Apply `!a`: stable sort by `a`. Values `[0, 2, 4, 6]` already sorted. Output: `[011, 211, 411, 611]`.

(After `\\` segmentation resets each time.)

### 22.7 Permuter with stride + sort + rotation

```
simple<$/2!a^1>                           compile_permuter on length-6 input
```

On input `[123, 101, 222, 212, 311, 313]`:

- `$/2`: 2 strides → `[0::2] = {123, 222, 311}`, `[1::2] = {101, 212, 313}`. Concat: `[123, 222, 311, 101, 212, 313]`. Segments: those two strides.
- `!a`: per segment, sort by `a`. Stride 1 a=`[1, 2, 3]` (sorted); stride 2 a=`[1, 2, 3]` (sorted). No movement.
- `^1`: rotation resets segmentation, rotates left by 1: `[222, 311, 101, 212, 313, 123]`.

The permuter returns the index array realizing this. Tracing original indices:

- After stride: `[0, 2, 4, 1, 3, 5]`.
- After sort (no change): `[0, 2, 4, 1, 3, 5]`.
- After rotate-left-1: `[2, 4, 1, 3, 5, 0]`.

So `idx = [2, 4, 1, 3, 5, 0]`. Verify `arr[idx] = [222, 311, 101, 212, 313, 123]` ✓.

### 22.8 Piecewise transform inside a vector-level transform

```
simple<{a=I, b=K, c=K}{?[{a_=a+1};1/2;{a_=a+5}]}>     at N=4
```

The body of the outer `{?…}` is `?[…;1/2;…]` — `?` followed by an operation-context piecewise.

Wait — `[…]` here is operation-context, but inside is `{a_=…}` which is a coord-redef block (a postfix transform). At the operation level, each slot is an operation. So this is "take `?` (the base array), apply piecewise: first half gets the transform `{a_=a+1}`, second half gets `{a_=a+5}`".

Base: `[011, 111, 211, 311]`. First two (`[:2]`) → `+1` on `a` → `[111, 211]`. Last two (`[2:]`) → `+5` on `a` → `[711, 811]`. Output: `[111, 211, 711, 811]`.

---

## 23. Edge cases and error cases

### 23.1 Empty `0-ary` mode body

`simple<>` — error: empty body is not a valid expression.

### 23.2 `?` at top level in 0-ary mode

`compile_generator("simple<?>")` — error: `?` requires a function input, but 0-ary mode has none.

### 23.3 Singleton brackets default to op-wrap

`simple<[1]>` parses as op-wrap `[1]`, not a single-element resequence. To force singleton resequence: `simple<[1,]>` (trailing comma).

### 23.4 Whitespace cannot fix ambiguity

`simple<! a>` ≡ `simple<!a>`. There is no way to use whitespace to make `! a` parse differently from `!a`.

### 23.5 Markers must be strictly increasing

`simple<[!a;1/2;!b;1/2;!c]>` — error: markers `1/2, 1/2` not strictly increasing.

### 23.6 Fractional must resolve exactly

`simple<[!a;1/3]>` on length-7 input — error: `7 × 1/3` is not an integer.

### 23.7 Mixing fixed-length and ratio in concat

`simple<{a=I;3}_{a=K;1/2}>` — error: cannot mix fixed-length (integer `3`) and ratio (`1/2`) markers in the same concat chain.

### 23.8 Coord-system mixing

`simple<{a=1, p=2, c=3}>` — error: `a, c` are abc coords; `p` is pqr; cannot mix in one assignment block.

### 23.9 Permutation-only forbids `D`

`compile_permuter("simple<D>")` — error: `D` is a 1-ary value function; not allowed in permutation-only mode.

### 23.10 Self-referential helper

`simple<{.x=.x+1, a=.x}>` — error: `.x = .x + 1` is self-referential.

### 23.11 Empty transform body

`simple<{a=1}{}>` — error: transform body empty (no bare-letter ref, no `?`, no redef).

### 23.12 Depth-exceeding `?`

`simple<{a=1, b=0, c=0}{a_=??a}>` — error: only one transform level in scope; `??` exceeds depth.

---

_End of Iris Simple-Domain Examples, v0.1._
