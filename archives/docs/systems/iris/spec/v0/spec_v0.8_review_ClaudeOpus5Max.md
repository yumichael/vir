---
title: Review of Iris Language Specification v0.8
reviewer: Claude Opus 5 Max
scope: spec_v0.8.md only (no earlier versions, no prior reviews, no implementation)
status: stable
---

# Review of Iris Language Specification v0.8

## Overall assessment

This is a strong, unusually disciplined language spec. The core/domain split is clean and actually holds up under inspection — I could not find a place where a core rule secretly depends on Color. The array-division model (partition / segment / current atom / latent atoms / entry, with restoration shapes and implicit singleton tails) is the ambitious part, and it is carried consistently through grouping, joins, resolution inference, representative reads, RNG, and the permuter provenance rules. The resolution lattice and the recontextualization rule for argument-only values are the two ideas that make the whole thing tractable, and both are stated precisely.

The worked examples are load-bearing and mostly correct. I hand-checked the OKLAB/HSV/HSL update-compatibility claims, the `(.4:.6,:.4,.6:)` partition-covering example, the `((#1))` and `((;1;@))` re-encapsulation traces, the `P_a(P_b(E))` net depth in `((((E))+F))`, and the Sten `7`/`143 mod 1000` bijection. All check out arithmetically.

The findings below are ordered by severity. The one I would fix before anything else is **A1** — it is a real hole in the grammar, not a wording problem.

---

## A. Errors and contradictions

### A1. Parenthesis-run parsing is undefined, and the composition law contradicts the `P_d` definition

_Generalized parenthesis grouping_, lines 880 and 925.

The definition says:

> For every positive depth `d`, `P_d(E)` denotes `E` surrounded by `d` pairs of parentheses.

The composition law says:

> `P_a(P_b(E)) = P_(a+b-1)(E)`

Read literally against the definition, `P_a(P_b(E))` **is** `a+b` pairs of parentheses around `E`, i.e. `P_(a+b)(E)`. So the law asserts `P_(a+b)(E) = P_(a+b-1)(E)`, which by induction collapses every depth to `P_1`. That is obviously not the intent, but it means the law and the definition cannot both be read at face value.

The real problem underneath is that **the spec never says how a contiguous run of parentheses is grouped into grouping operators.** `(((E)))` has at least four complete parses:

| Parse              | Net projection for `E` |
| ------------------ | ---------------------- |
| `P_3(E)`           | depth 3                |
| `P_1(P_2(E))`      | depth 2                |
| `P_2(P_1(E))`      | depth 2                |
| `P_1(P_1(P_1(E)))` | depth 1                |

These are semantically different — different promoted levels, different exposed atomization, different exit re-encapsulation. This is exactly the class of ambiguity the spec carefully rejects one section earlier for `[((E))]` under _Square/parenthesis ambiguity_, yet the pure-parenthesis case is never addressed.

The `((((E))+F))` example (line 928) silently assumes one particular bracketing. Under outer-`d=2` it gives `E` a net `P_3` as claimed; under outer-`d=1` containing inner-`d=1` containing `((E))` it gives `E` a net `P_2`. Both are complete parses of the same token sequence.

Note also that a naive "maximal opening run" rule does not work: in `((E)+F)` the opening run is `((` but the correct outer depth is 1. The rule has to be stated in terms of matched opening/closing runs (with backtracking, or an explicit "the depth of a grouping is the length of the closing run that matches it" formulation), and it should be stated as normatively as the `<`-capture rule in _Tokenization_.

Recommended: add a paragraph to _Generalized parenthesis grouping_ defining how a paren run binds, restate the composition law as being about **distinct** groupings (as in the `((((E))+F))` case) rather than about textually adjacent runs, and either resolve or explicitly reject the `(((E)))`-style dual parse the same way `[((E))]` is rejected.

### A2. `.FOO`, `.F1`, `.Fa` are described as illegal, but they are legal source with a different meaning

_Identifiers_, line 53.

> Multi-letter names (`.FOO`), digit suffixes (`.F1`), and mixed-case (`.Fa`) are not legal: if they were used, they would mean something else.

These two clauses contradict each other. `.FOO` tokenizes fine as helper `.F` applied, then built-ins `O`, `O`. `.F1` is `.F` followed by a scaling literal. `.Fa` is `.F` followed by coord extractor `a`. None of them are rejected; they simply are not single identifiers. Saying they are "not legal" will send an implementer looking for an error condition that should not exist.

Suggested rewrite: "Identifiers are never multi-character. A sequence like `.FOO`, `.F1`, or `.Fa` is not an identifier with a longer name — it tokenizes as `.F` followed by further application components."

### A3. The malformed-numeric-cluster rule conflicts with the `./` examples

_Number literals_, line 67.

> A malformed contiguous numeric-looking cluster is rejected as a whole rather than split into valid prefixes; this includes `1.2.3` and `1/2.5`.

Immediately after, the spec relies on the opposite behavior:

> Binary division is explicit: `1/2./3` divides a fraction by `3`, while `1./2/3` divides `1` by the fraction `2/3`. Thus `2**3/4` is `2**(3/4)`, whereas `2**3./4` is `(2**3)./4`.

`1./2/3` and `3./4` are contiguous numeric-looking clusters that are _only_ valid when split into a valid prefix (`1`, `3`) plus the operator `./`. A lexer that applies the stated rule uniformly rejects all three examples, since `1.` and `3.` are illegal decimals.

The fix is to state the ordering explicitly: the operator tokens `./` and `//` are recognized before the numeric-cluster rejection rule, so a `.` immediately followed by `/` never participates in a numeric token. Then `1.2.3` and `1/2.5` still fail, and `1./2` still splits.

### A4. Sort key: "must be a scalar primary" vs "can be any primary"

_Sort keys_, lines 725 and 727.

Line 725 says the key "must be a scalar primary"; line 727 says "A key `k` can be any primary"; line 731 then says vectors cannot be keys. The middle sentence is presumably about _syntactic_ form, but as written it reads as a relaxation of the constraint two sentences above. Suggest: "Syntactically, `k` may be any primary; semantically it must be scalar-valued (see below)."

### A5. Two different "application component" enumerations, neither complete

Line 616 (_Reading direction_):

> functions, postfix coord extractors, scaling literals, the postfix negation marker, and postfix operations with their arguments

Line 1102 (_Expression syntax_):

> functions, coord extractors, scaling literals, closed wraps, groupings, and postfix operations

The first omits closed wraps and groupings; the second omits the postfix negation marker. The term "application component" is used at lines 184, 616, 681, and 1102 but never defined. This is precisely the drift failure mode the project's own writing rules warn about: define **application component** once (in _Expression syntax_), and have _Reading direction_ refer to it by name instead of re-listing.

---

## B. Gaps and underspecification

### B1. Array-level (`+inf`) representative reads have no defined unit

_Representative reads_ (line 531) defines the representative as "its first entry in current array order" for units including the **array**. But _Array division_ (line 270) establishes that an expression's partition scope may be a **disconnected** union of partitions, and _Value shape, resolution, and uniformity_ (line 479) defines array-resolution relative to the partition scope, not the whole array.

So for `X:octaves:` / `X:,persistence:` / `F:alpha:`, all of which declare default read level `+inf` array (lines 1421–1423), it is undefined whether a nonliteral option inside a piecewise slot reads the first entry of the whole array or the first entry of that slot's partition scope. In `[X:{…}:;1/2;X:{…}:]` the two slots would read the same value under one reading and different values under the other.

Given line 479, I believe the intent is "the partition scope", and _Representative reads_ should say so.

### B2. `sampling ≤ extent` is only constrained when both are supplied

Line 590: "When both sampling and extent are supplied, `sampling ≤ extent ≤ 2`."

Nothing constrains the mixed case. If a registry entry declares default extent `1` (segment) and a call supplies sampling `2` (partition), the effective pair is `2,1` — sampling coarser than extent, which the extent machinery cannot mean anything sensible for. The constraint should be on the **effective** levels after defaults are applied, however they were obtained. The same gap exists for helper level parameters at line 1055.

### B3. Dotted helper-operator tokenization is not specified

Line 1043 allows `.op` for "a dotted reserved operator token such as `.+` or `.*`", and line 1045 excludes `./`. But the reserved symbols include `//`, `**`, and `%`, so `.//`, `.**`, and `.%` are declarable. Nothing says how `A.//B` tokenizes — `.//` (custom floored division) or `./` followed by a stray `/`. Likewise `A.**B` versus `.*` then `*B`. Maximal munch resolves both, but given how explicitly the `<`-capture munch rule is stated, this one should be stated too, especially since `./` is carved out by name.

### B4. The letter-run capture before `<` is a broader trap than the spec's one example admits

_Vector-space wrap_, line 146, warns only about the empty-name case:

> `\` may be needed before an empty-name wrap when preceding letters would otherwise be captured as a registered name: `F\<>` applies `F` and then an empty input-space wrap, whereas `F<>` names vector space `F`.

The maximal-run rule at line 176 applies identically to _named_ wraps, and the failure mode there is quieter. `F` followed by an `s<…>` wrap must be written `F\s<…>`, because `Fs<` captures `Fs`; `x a` followed by `ok<…>` must be written `x a\ok<…>`, because `aok<` captures `aok`. Neither case is illustrated.

More importantly, there is a **versioning hazard** that _Binding and versioning_ does not mention: because the parser "never shortens the run or retries a registered suffix", registering a new vector space named `Fs` (or `aok`, or any concatenation that can arise) silently changes the meaning of previously valid source rather than producing an error. For a language whose stated goal includes durable reproduction from filenames, that deserves an explicit note — and possibly a stronger rule (e.g. a domain must not register a name that is a concatenation of a function letter or coord letter with another registered name).

### B5. A dot-prefixed capital immediately before `<` is unspecified

`.X<expr>` — the `<` claims the letter run `X`, and letter-run recognition "takes precedence over tokenizing any of its letters as one-letter identifiers", which orphans the `.`. Presumably a tokenization error; the spec should say so, or say that the run cannot be claimed across a preceding `.`.

### B6. Whether a resequence may be the body of a depth-≥2 parenthesis grouping is never stated

_Resequencing_ (line 814) enumerates exactly three groupings: `[reseq]`, `(reseq)`, `[(reseq)]`. The division-effect table has the same three rows. `[…]` (line 872), `(…)` (line 876), and `[(…)]` (line 951) each say their body may contain a resequence. _Generalized parenthesis grouping_ says only "Body evaluation is ordinary evaluation at the projected division" and never mentions resequences. So `((0,1,))` is neither permitted nor forbidden. Given that `P_d` is presented as a uniform family, silence here is conspicuous — state whether depth-`d` resequencing is legal and, if so, what its division effect is (presumably: select exposed level-`1-d` atoms within each promoted partition).

### B7. Empty `[…]` and `(…)` bodies are not covered

`{}` is explicitly identity (line 868) and empty `[(…)]` is explicitly a structural round trip (line 957). Empty `[]` and `()` are derivable from the general rules but never stated, which is an odd asymmetry in a spec that otherwise covers every empty case exhaustively.

---

## C. Design consequences worth stating explicitly

These are not defects — they follow from rules the spec already gives — but each is surprising enough that a reader will hit it as a bug report rather than as a documented behavior.

### C1. Sorting is an unconditional error on any value containing an empty atom

Line 565: "a sort key may not contain an empty atom even if the corresponding subject atom is also empty." Line 729: "A recontextualized key atom cannot be empty, even if the corresponding subject atom is also empty."

Because _Argument-result recontextualization_ forces the key onto the subject's division, a subject with an empty atom always produces a key with an empty atom. So `!k` and `#!k` fail unconditionally whenever any atom is empty — and empty atoms are reachable through ordinary means: `[(…)]` over an empty segment, piecewise-created empty units, `((…))` exit with an empty body segment, and caller-supplied division. In particular `[(!a)]` fails on any input containing an empty segment.

This is a significant behavioral cliff and it appears only in two scattered sentences. It belongs in the _Sort keys_ opening and as a note on the `!k` / `#!k` rows of the division-effect table.

### C2. `P` and `P:;;0,2:` are not equivalent

Line 543: "Hard-coded levels, forwarded levels, and helper defaults count as explicit; registry defaults do not."

So writing a function's _own registry defaults_ explicitly changes its behavior: the explicit form bypasses the representative-read policy, the implicit form does not. With the default `error` policy, `P` over multi-entry atoms fails on nonuniform atoms while `P:;;0,2:` succeeds silently. The distinction is deliberate (it encodes author intent), but "spelling out the default changes semantics" is exactly the kind of rule that needs to be said out loud rather than derived from a parenthetical.

### C3. Digits cannot express `-inf` or negative sampling/extent levels

Digits is introduced as "designed for hand-traceable testing of every Iris feature" (line 1584), and all Digits fixtures follow the single-digit source convention (line 1588). But sampling/extent arguments are domain-evaluated (line 590), and Digits negation is `(10-x) mod 10`, so `1'` is `9`, not `-1`, and `1/0'` is not `-inf`. Entry-level sampling and latent-level sampling are therefore **unreachable as explicit arguments in Digits**.

Line 256 acknowledges the analogous problem for division levels and offers generalized parentheses as the workaround. That workaround genuinely covers latent levels (`((F:;;0:))` samples what was level `-1`), but it does not cover explicit entry-level sampling on a ragged array, since the required depth varies with the data. Worth either stating the limitation where sampling levels are defined, or giving Digits a domain-independent escape.

### C4. Nonliteral point indices cannot address the last atom without knowing `N`

Line 824: a dynamic point index "is always interpreted as a ratio of the current input atom count". For `q ≥ 0` the position is `offset(q, N)`, so `q = 1` yields `N`, which is out of the required `[0, N-1]`. Reaching the final atom dynamically requires `q = -1/N` (or a value that rounds to `N-1`), i.e. knowledge of `N`. Literal `1'` works in Color, but the dynamic path has no end-relative form. This is a genuine expressiveness asymmetry between literal and dynamic indices; if it is intended, say so.

### C5. `#n` is a block _size_ but `$n` is a block _count_

`#n` makes blocks of `n` atoms; `$n` makes `n` strided blocks; `#/n` and `$/n` swap the two. The symmetry is real and elegant (`#n` ↔ `$/n`, `#/n` ↔ `$n`), but a reader has to derive it from the Python slice notation. One sentence naming the convention would save everyone the derivation.

### C6. `'` means different things in source and in array notation

Line 374 defines the tagged-array notation's `'` as "postfix arithmetic negation", independent of the domain. In a Digits fixture, `4'` on the Iris source line evaluates to `6`, while `4'` in an array-notation line means `-4`. This is correctly specified and probably the right call (the notation must stay domain-agnostic), but it is a live trap for anyone writing `.iristest` fixtures by hand and deserves an explicit warning at line 374.

---

## D. Editorial

### D1. The signed-position rules are stated three times

_Ratio-to-count conversion_ defines **signed-ratio position** (line 460). Then:

- _Piecewise_ (lines 794–797) re-derives all four literal cases, two of which just restate the definition.
- _Position argument interpretation_ (line 835) restates the same four cases more concisely.
- _Rotation_ (lines 770–772) states a fourth variant, where integers reduce mod `N` rather than clamping.

Per the project's own writing rule about repeated purportedly-exhaustive lists, this should be one named concept — say **signed literal position** — defined once (nonnegative integer = absolute; negative integer = `N + n`; fraction or decimal = signed-ratio position), with piecewise and resequencing referring to it by name and rotation noting only its one deviation (modular reduction instead of range checking).

### D2. Line 656's slot list duplicates the "structural numeric argument" concept

> A literal occupying a dedicated semantic-option, postfix-argument, piecewise-marker, resequence-index, or slice-endpoint slot takes that slot's declared semantics

**Structural numeric argument** is already defined at line 448 and covers most of this set. Either fold the two together or say explicitly why the sets differ (semantic options are not structural, for instance).

### D3. The division-effect table has piecewise rows but no base grouping rows

The table at line 295 has `{…}` and four "Piecewise inside X" rows plus three resequence rows, but no rows for plain `[…]`, plain `(…)`, or plain `[(…)]`. Those are covered in the prose immediately above, so nothing is wrong — but a reader scanning the table for "what does `[…]` do to division" will not find it. Adding three base rows would make the table self-contained.

### D4. `#~n` table row understates the equivalence

Line 304 says the interblock variants form blocks, atomize, and reorder. The stated equivalence `#~n ≡ #n[(~)]` also implies the `[(…)]` exit restoration, so the resulting blocks become segments again. Worth one more clause.

### D5. The `x#I5` parsing example uses an argument that would not typecheck for a vector subject

Line 719 uses `x#I` to illustrate that `I` is the blocking argument. Blocking requires a scalar (line 762), and `I` is componentwise, so it returns a vector for a vector subject. The example works only if `x` is scalar, which is never said. A coord extractor (`x#a5`) would illustrate the same precedence point without the caveat.

### D6. No table of contents

The document is 1662 lines / ~165 KB with no numbering by deliberate choice (line 34) and no navigation aid. "No numbered sections" does not preclude a link list at the top; at this size, one would materially help. The search-by-italicized-name convention works well once you know a term exists, less well for discovery.

### D7. The _No cross-N coherence_ rationale runs long

Three paragraphs, two of which argue against proportional locking — a design that does not appear anywhere in the spec. The project's writing guidance prefers describing the current design directly over contrasting it with alternatives. The first paragraph plus the closing sentence of the third carries the whole normative content.

---

## E. Things I checked that are correct

Recording these so a future reviewer does not redo the work:

- **HSV/HSL update compatibility** (line 1382). Verified: HSV inverse reconstructs with chroma `v·s = C` and offset `v - C = m`; HSL inverse reconstructs with chroma `(1-|2l-1|)·t = C` and offset `l - C/2 = m`. Identical chroma and offset, so an `h`-only assignment agrees between the two systems. Holds outside the nominal `[0,1]` range too, except where `1-|2l-1|` is zero.
- **`(.4:.6,:.4,.6:)` is a permutation** (line 843). The three slices are `[o4,o6)`, `[0,o4)`, `[o6,N)` using the _same_ `offset` computation, so they tile `[0,N)` exactly regardless of rounding.
- **`P_a(P_b(E))` net depth in `((((E))+F))`** (line 928) — `2+2-1 = 3` is right for the intended bracketing (the bracketing itself is A1).
- **`((#1))` and `((;1;@))` re-encapsulation traces** (lines 908–920). Both correct against the exit rule at 886.
- **Sten bijection** (line 1654). `7 · 143 = 1001 ≡ 1 mod 1000`, `gcd(7,1000)=1`. Worked example correct.
- **`K`/`J`/`O` at `N=1`** (line 1434). `linspace(0,1,1)=[0]`, `linspace(0,1,1,endpoint=False)=[0]`, and the both-open form from 3 points with endpoints removed gives `[0.5]`. All correct.
- **`P_1(P_1(E)) = P_1(E)`** — checked entry and exit; the `(…)` case really is idempotent, which is what makes the `a+b-1` law consistent for `d=1`.
- **Digits exact-rational negation lift** (line 1622). `(10 - 1/2) mod 10 = 19/2`. Correct.
- **`2**3/4`vs`2**3./4`** (line 67) — the intended parses are right; only the lexing rule that produces them is missing (A3).
- **Blocking divisibility for `#/n`** — requiring `N mod n == 0` does make `k = N/n` integral and `N mod k == 0` automatically, so the single stated divisibility condition is sufficient for all four forms.

---

## Summary of recommended actions

| ID                   | Action                                                                      | Priority |
| -------------------- | --------------------------------------------------------------------------- | -------- |
| A1                   | Define how a parenthesis run binds; restate the composition law             | blocking |
| A3                   | State that `./` and `//` are lexed before numeric-cluster rejection         | high     |
| A2                   | Fix the "not legal" wording for `.FOO` / `.F1` / `.Fa`                      | high     |
| B1                   | Say which unit an `+inf` read level reads under a disconnected scope        | high     |
| B2                   | Constrain effective sampling ≤ effective extent, not just the supplied pair | high     |
| A5                   | Define **application component** once                                       | medium   |
| B3                   | Specify `.//` / `.**` tokenization                                          | medium   |
| B4                   | Generalize the `\`-before-wrap guidance; note the name-registration hazard  | medium   |
| C1                   | Surface the empty-atom sort prohibition where sorting is defined            | medium   |
| C2                   | State that explicit levels ≠ registry defaults for the read policy          | medium   |
| B6                   | Say whether depth-≥2 resequencing is legal                                  | medium   |
| A4                   | Reconcile "must be a scalar primary" with "can be any primary"              | low      |
| D1                   | Unify the signed-position rules into one named concept                      | low      |
| C3–C6, B5, B7, D2–D7 | Clarifications and editorial                                                | low      |
