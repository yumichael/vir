---
title: Review of Iris Language Specification v0.8d
reviewer: Claude Opus 5 Ultracode
mode: isolated (spec only; no prior reviews or repository context consulted)
status: stable
---

# Review of Iris Language Specification v0.8d

This review was produced from `spec_v0.8d.md` alone. No earlier spec versions, prior reviews, implementation code, or conformance fixtures were consulted, so every observation below is grounded in the text as it stands. Findings are grouped by kind and each is labelled `F<n>` for reference. Line numbers are given as a convenience and refer to the reviewed file.

## Summary

The specification is in good shape. The array-division model is the hard part of this language and it is worked out to an unusual degree of care: entry spans, restoration shapes, implicit singleton tails, entry-emptiness, and the interaction of all four with sampling, grouping, and value joins are consistent everywhere I checked. I verified the worked generalized-parenthesis examples, the resequence-coverage example, the tagged-array division-stack counts, and the `hsv`/`htl` update-compatibility claim by hand; all of them are correct.

The most substantial problem I found is not a contradiction in the language but a hole in the conformance strategy the spec itself prescribes: **the entire ratio-to-count argument machinery is degenerate or unreachable in the Digits domain**, which is the domain designated for hand-traceable coverage. That is `F1`. After that, the significant items are a self-inconsistent parsing tie-break (`F2`), several genuine specification gaps around zero-unit projections, resolution rebasing, and per-specialization metadata (`F5`–`F8`), and an absent diagnostics model (`F9`).

## Strengths worth preserving

- The division model earns its complexity. The choice to make latent atomization value-carried and ragged, with an implicit infinite singleton tail, is what lets `[(…)]` and the generalized parenthesis family be described without special cases; the payoff is visible in _Atom layouts and value joins_, which reduces cleanly to dense positional combination under the default division.
- Entry-emptiness is followed through consistently. Most specifications would leave "what does a random producer do for an empty unit" implicit; the _entry-empty sampling rule_ names the four categories, assigns each a behavior, and the rest of the document refers to the named rule instead of restating it.
- _Argument-result recontextualization_ is the right abstraction and it removes a whole class of ambiguity in one paragraph. Naming it once and then citing it from sort keys, markers, options, and resequence endpoints is exactly the discipline the repository's own writing guidance asks for.
- Separating _value resolution_ (a static guarantee) from _uniformity level_ (a runtime fact) from _static value_ (compile-time knowledge) is clean, and the three-way representative-read policy built on top of it is a genuinely good design.
- The tagged array notation is a real asset. It is precise enough to serve as fixture syntax, and the entry-empty examples (`[({})]` versus `[({{}})]` versus `[({{{}}})]`) pin down exactly the distinctions that an implementation would otherwise normalize away by accident.
- The _Core / domain boundary_ section is explicit and, as far as I could check, complete and consistent with the rest of the document.

## Findings: correctness and consistency

### F1 — Ratio-based arguments are degenerate in Digits, so the conformance domain cannot exercise them

**Severity: high.** _Appendix: Digits domain_ (L1619–1665), interacting with _Ratio-to-count conversion_ (L473–486), _Rotation_ (L801–807), _Piecewise_ (L823–829), and _Position argument interpretation_ (L862–874).

Digits is introduced as "designed for hand-traceable testing of every Iris feature" (L1623), and the _single-digit source convention_ (L1627) restricts every number literal in a Digits fixture's source to one integer digit. Meanwhile, the Digits value contract (L1625) restricts every non-`nan` runtime coordinate to an exact integer in `[0, 9]`. Those two restrictions together collapse every ratio-interpreted argument:

- **Dynamic rotation.** A nonliteral rotation amount is "likewise interpreted through `offset`, regardless of whether its runtime value happens to be integral" (L803). With `q` an integer in `[0, 9]`, `offset(q, N) = q × N`, which is `0 mod N`. Every dynamic rotation in Digits is a no-op.
- **Dynamic point indices.** These "must produce a finite ratio `q` in `[0,1)`" (L853). The only reachable Digits value satisfying that is `0`, so a dynamic point index in Digits can only ever select atom `0` or fail its contract.
- **Dynamic slice endpoints.** These use the clamped-ratio position (L854, L870), which maps `q <= 0` to `0` and `q >= 1` to `N`. Digits values give only `0` or `N`.
- **Nonliteral piecewise markers.** These are "always interpreted by the same signed-ratio rule" (L827) and then clamped to `[0, partition_atom_count]`, again yielding only `0` or `N`.
- **Literal ratio arguments** — fractions and decimals as rotation amounts, markers, indices, and endpoints — are excluded from Digits outright by the single-digit convention, which assigns "every other valid or malformed numeric spelling" to Color.

The consequence is that `offset`, the signed-ratio position, the clamped-ratio position, the tie-at-`N` rejection for dynamic point indices, and every observable effect of `inexact_index_policy` (its ties-to-even rounding is only reachable through a nonintegral product) have **no nondegenerate coverage in the hand-traceable domain**. All of it lands in Color, where operands are `float64`, the vector spaces involve transfer curves and cube roots, and hand-verification of a rounding tie is exactly the thing Digits exists to avoid.

The spec already acknowledges two narrower versions of this problem — negative and entry-level division levels (L1631) and numeric spellings (L1627) — so the structural issue is recognized but not followed to its conclusion.

Options, roughly in order of how much I would recommend them:

1. Relax the Digits contract to admit a small set of exact non-integer values in ratio-interpreted argument slots only (for instance, permit the fraction literals `a/b` with single-digit `a` and `b` in structural slots while keeping the single-digit rule for value-producing literals). This is the smallest change that restores coverage, and it also fixes `F4` below.
2. Add a third conformance domain whose value set is the exact dyadic rationals in `[0, 1]`, used solely for ratio-conversion fixtures.
3. Keep Digits as-is and state explicitly, in the Digits appendix, that ratio conversion is out of Digits scope and enumerate the Color fixtures that must cover it — the same treatment L1631 already gives to negative levels.

Whichever is chosen, the claim at L1623 that Digits supports testing "every Iris feature" should be softened, since it is already false for negative division levels and randomness as well as for ratios.

### F2 — The square/parenthesis tie-break is self-inconsistent

**Severity: high.** _Square/parenthesis ambiguity_ (L969–975).

The same ambiguity class is resolved two different ways depending on depth. At depth one, "recognition of the atomizing `[(…)]` operator takes precedence over parsing an ordinary square grouping whose sole body is one parenthesis grouping", so `[(E)]` is atomizing and `[{(E)}]` is the escape hatch for the other reading. At depth two and above, the identical structural situation — ordinary `[…]` around `P_d(E)` versus atomizing `[(…)]` around `P_(d-1)(E)` — is instead rejected outright, so `[((E))]` and `[(((E)))]` are syntax errors.

The stated rationale for the rejection is that the form "has two complete parses". But `[(E)]` also has two complete parses, and `[((E)F)]` is explicitly called out at L971 as having two complete parses and being tie-broken rather than rejected. So the rationale does not distinguish the cases; only the depth does.

Extending the depth-one rule uniformly is well-defined and costs nothing: `[((E))]` would be atomizing around `(E)`, `[(((E)))]` atomizing around `((E))`, and `[{((E))}]` would remain the escape for ordinary square grouping around `((E))` — exactly parallel to `[{(E)}]` at depth one. The existing sentence at L975 about braces selecting conflicting layers would then read as one rule rather than two.

If the rejection is deliberate — for instance because the author judges deep parenthesis runs inside square brackets to be unreadable regardless of which parse wins — then say so, because the current text presents a rationale that its own neighbouring paragraph refutes.

### F3 — "Identifiers are exactly one letter" contradicts the exception stated two paragraphs earlier

**Severity: low.** _Identifiers_ (L46, L53).

L46 reads "Except vector-space names, every identifier is exactly one letter." L53 then reads, unqualified, "Identifiers are exactly one letter." The second sentence is doing real work — it is what makes `.FOO` tokenize as `.F` followed by application components — but as written it contradicts L46 and, read literally, would forbid the multi-letter registered names that _Vector-space wrap_ depends on. Restate it as a scoping claim, e.g. "Outside wrap-name position, every identifier is exactly one letter."

Relatedly, L48 says a lowercase letter "names a **coord** (within a coord system) or a sort key". There is no sort-key namespace in Iris: `!k` takes any primary, and a lowercase letter appearing there is a coord extractor like any other. The clause invites readers to look for a sort-key identifier class that does not exist; I would drop it.

### F4 — The Digits exact-rational lift of postfix negation is unreachable in Digits

**Severity: medium.** _Appendix: Digits domain_ (L1663), interacting with _Number literals_ (L73) and the single-digit source convention (L1627).

The Digits postfix-negation binding declares an exact-rational lift and illustrates it with `1/2'` supplying exact `19/2` to an argument contract. But a direct structural fraction requires a fraction literal in a structural slot, and the single-digit source convention forbids any Digits fixture source from containing `1/2`. Meanwhile the Color lift is `a/b` to `-a/b`, which is exactly what naive `value_dtype` negation of the evaluated fraction would also produce for representable cases, so Color cannot distinguish the lift from its absence in most fixtures either.

The result is that the exact-rational lift — a nontrivial piece of machinery spanning L73–79, the `offset` step-1 special case at L476, and the signed-literal position at L486 — has no domain in which it is both nontrivial and testable. This is the same root cause as `F1` and would be fixed by the same relaxation. At minimum, the illustration at L1663 should note that the form shown cannot appear in a conformance fixture, since as written it reads like a fixture example.

### F5 — Depth-`d` promotion of zero units is unspecified

**Severity: medium.** _Generalized parenthesis grouping_ (L921–925), _Entry-empty division units_ (L587).

L587 covers the case where an individual entry-empty atom "has no promoted descendants below a missing latent level", and notes that other branches in the same partition scope still evaluate normally. It does not cover the case where a grouping promotes **zero units in total** — for example `((…))` applied to a partition with no current atoms, which the spec elsewhere calls atomless.

In that situation the body's partition scope is the empty union. Three things go unanswered:

- Does the body evaluate at all? _Partition scope_ (L290) defines it as a union of partitions but never contemplates an empty one.
- Are RNG draws performed? The entry-empty sampling rule governs units within a scope, not an absent scope, so the natural answer ("no draws") is not actually derivable from the text.
- Are runtime diagnostics that the body would raise — an out-of-range dynamic index, a `nan` sort key — suppressed? The skip rule at L589 is written for a representative read over an entry-empty unit, not for a body with no units.

I would add a sentence to _Generalized parenthesis grouping_ stating that promoting zero units yields an empty body partition scope, that body value evaluation and RNG draws are skipped, that source invalid independently of runtime structure remains invalid, and that exit restores the original unit unchanged — mirroring the wording already used at L589.

### F6 — `[…]` entry rebasing is not covered by the resolution rules

**Severity: medium.** _Resolution inference_ (L551, L557).

The resolution table's last row covers `[…]`, `[(…)]`, and generalized parentheses together, and defers to "as described after this table". The text that follows, however, describes entry behavior only for `[(…)]` and generalized parentheses: "Entry into either `[(…)]` or generalized parentheses performs no representative collapse. It projects structure and rebases incoming resolution onto the body division."

`[…]` also changes division on entry — it forgets segmentation and gives each partition one spanning segment — so a segment-resolved input must be rebased on entry (in general down to atom resolution, since the new single segment draws from several old uniform units). The general rebasing rule at L528 does produce the right answer, but the reader is sent to a paragraph that does not mention `[…]`, and the omission reads as intentional. Either extend that sentence to name `[…]`, or state that entry rebasing is governed solely by the general rule at L528 and drop the per-grouping enumeration.

### F7 — `input_length_divisor` is unspecified when specializations disagree

**Severity: low-medium.** _`compile_transformer`_ (L1219–1226), _`compile_permuter`_ (L1255–1258), _Length summary_ (L1276).

`assess_length` explicitly quantifies over specializations: "For a result with multiple accepted input-space specializations, the same claims must hold for all of them; a mixed result is `indeterminate`." No corresponding rule is given for `input_length_divisor`, which is a single integer on a compilation result that may hold several specializations.

In practice divisibility constraints come from static block and stride arguments, which are space-independent, so the divisors will normally agree — but "normally" is not a specification. State whether the reported value is the LCM over accepted specializations, the GCD, or required to be identical. Given that the metadata is a promise to the caller ("It therefore divides the dense length of every execution that can satisfy all length and division-cardinality constraints"), the sound choice is the GCD of the per-specialization divisors, and it is worth saying so explicitly since LCM is the more obvious guess and is wrong here.

### F8 — Output vector space is described but not exposed as metadata

**Severity: low.** _`compile_generator`_ (L1204), _`compile_transformer`_ (L1217, L1223–1226).

The rules for determining the output space are complete: the innermost open wrap wins, an empty-name innermost wrap means `same_as_input`, a named one means that fixed space. But neither compilation result's metadata list includes it. A caller that wants to know statically what space a compiled program emits — which is precisely the kind of thing the filename-encoding goal in the _Overview_ implies — has no exposed way to ask.

Add `output_vector_space` to the generator metadata (always a registered name) and to the transformer metadata (a registered name or the sentinel `same_as_input`). This is additive and costs nothing.

### F9 — There is no diagnostics model

**Severity: medium.** Pervasive; concentrated in _NaN values and output policy_, _Inexact-index policy_, _Representative-read policy_, and _Argument contracts_.

Three separate global policies each have a `warn` mode, and the document repeatedly distinguishes compile-time errors, compile-time warnings, runtime errors, and runtime warnings. Nowhere does it say what any of those are at the API surface: which Python exception types, which `warnings` categories, whether a compile-time warning is emitted once per compilation or once per offending construct, whether runtime warnings under `warn` fire once per execution or once per offending unit, and whether diagnostics carry source positions.

That last question matters more than it looks. Whitespace is stripped before parsing (L40), so an implementation that discards positions during lexing cannot later point at source. If diagnostics are expected to carry positions, the spec should say so before an implementation makes that choice irreversibly.

The behavioral policies themselves are well specified; it is only their observable surface that is missing. A short _Diagnostics_ section — even one that fixes only the exception hierarchy, the warning category, and the once-per-execution versus once-per-unit question — would make conformance testing of the `warn` modes possible. As written, two conforming implementations could differ in whether a `warn`-mode program emits one warning or ten thousand.

### F10 — No normative grammar, and the disambiguation order is never stated as a whole

**Severity: medium.** Pervasive; see _Lexical structure_, _Tokenization_, _Square/parenthesis ambiguity_, _Generalized parenthesis grouping_, _Expression syntax_.

The syntax is defined entirely in prose plus a precedence ladder. That mostly works, but at least five disambiguation rules interact and are stated in five different places:

- longest-operator-match, with operator recognition beating numeric-looking text (L67);
- whole-cluster rejection of malformed numeric text rather than splitting into valid prefixes (L69);
- greedy, case-sensitive capture of the maximal letter run to the left of `<`, never retried or shortened (L190);
- `[(…)]` recognition beating ordinary `[…]` around `(…)` at depth one, and the depth-two-or-greater rejection (L969–975);
- maximal-`d` selection for a run of `(` subject to the body being syntactically complete and accepted at that position (L919).

Nothing tells the reader in what order these apply, and at least one pair genuinely interacts: L919's depth selection is defined in terms of "a syntactically complete body **accepted at that position**", which means paren-depth selection depends on the enclosing context's argument contracts, which in turn depend on tokenization. An implementer has to reconstruct that dependency graph unaided.

I would add an appendix with (a) a token table, (b) an EBNF or PEG for the expression grammar, and (c) an explicit ordered statement of the disambiguation pipeline. For a language whose whole design premise is that single characters are load-bearing, a normative grammar is worth more than in most specifications, and it would let the prose sections stop carrying parsing details.

### F11 — `.iristest` is referenced but never defined

**Severity: low.** _Appendix: Digits domain_ (L1627).

"The convention applies only to a case's Iris source line, not to the surrounding `.iristest` syntax." This is the only mention of `.iristest` in the document. Either define the fixture format (even a paragraph), or cite where it is defined, or reword to avoid naming an artifact the spec does not describe.

### F12 — Compact Digits entries and the whitespace exception

**Severity: low.** _Tagged array and array structure notation_ (L384, L400).

The whitespace rule says "adjacent number-literal tokens must be whitespace-separated so that they remain distinct tokens". The compact three-character Digits entry form is not a number literal, and the rule as written does not reach it. So `ten(abc): 123456` has no stated interpretation: two entries by fixed-width segmentation, an error, or a six-coordinate malformation.

Since the compact form is exactly three characters, fixed-width parsing is well-defined — but the printer is specified to emit whitespace-separated entries anyway, so requiring separation on input is the simpler rule. Extend the exception to cover compact entries explicitly, whichever way it is resolved.

### F13 — Random-draw derivation is stated in the Color appendix but reads like a core guarantee

**Severity: low-medium.** _Ordinary random 0-ary functions_ (L1479), against _Call-site keys and core RNG service_ (L1309–1311).

The Color appendix says random 0-ary producers draw "from the call site's RNG key and the complete-array index of that unit's representative entry". That is a substantive constraint on implementations — it makes `R` position-dependent, so `R` before and after a reorder differ, and it makes `R` independent of evaluation order and parallelism in a specific way. But core says the RNG algorithm, seeding, hashing, and distribution conversion are implementation-defined, and gives `~` no analogous derivation rule.

Two consequences. First, two implementations could agree on `R` and disagree on `~` while both conform, which is a strange place for the line to fall given that both are covered by the same reproducibility guarantee at L1315. Second, "complete-array index" is ambiguous about **when**: the current dense position at the point the producer is evaluated, presumably, rather than the position in the original input. Say which.

I would either lift the key-plus-index derivation into _Core and domain random behavior_ as the general rule for per-unit draws, or explicitly note in the Color appendix that this derivation is a Color-domain commitment and not a core requirement.

### F14 — Behavior for an unregistered capital letter is not stated

**Severity: low.** _Identifiers_ (L49), _Domain binding_.

L1660 states that unbound reserved binary-operator symbols "produce a compile-time error if used". No parallel statement exists for capital letters that the active domain's function registry does not define. Color happens to register all twenty-six, so the case only arises in Digits (which registers twelve) and in future domains, which is exactly why it should be written down. Add one sentence: an unregistered capital is a compile-time error, as is a helper-function reference to an undefined `.X`.

### F15 — A complete source consisting of a closed wrap is invalid, and readers will miss it

**Severity: low.** _Program structure_ (L110–120).

The program shape `[ :environment: ] open-root-wrap` implies that `s<K>` — a perfectly natural-looking thing to write — is not a valid program, because the root wrap's closing `>` must be omitted. Likewise the minimal permuter is `<`, not `<>`. This follows from the grammar but it is surprising enough, and the failure mode confusing enough, that it deserves an explicit sentence in _Program structure_ rather than being left as an inference.

### F16 — `classify_source`'s "Permuter implies Transformer" depends on an unstated fact

**Severity: low.** _`classify_source`_ (L1264).

The implication is correct, but it holds only because a permuter's output values are input entry values and therefore cannot be statically proven all-`nan`, so the transformer-only NaN-output policy can never reject a valid permuter. That reasoning is not in the text, and the NaN-output policy is explicitly described as applying to `compile_generator` and `compile_transformer` but not `compile_permuter` (L1303), which is precisely the asymmetry that would make a reader doubt the implication. One clause of justification would close it.

## Findings: design concerns

These are not defects. They are places where the design is internally consistent but, in my judgement, carries more risk than it needs to.

### F17 — Literal versus nonliteral changes an argument's meaning in three places

_Rotation_ (L803–805), _Piecewise_ (L825–827), _Position argument interpretation_ (L864–870).

In all three constructs, whether an argument is written as an integer literal or as anything else changes it from an absolute count to a ratio of a unit count. `^4` rotates by four atoms; `^{4}` rotates by `4N` atoms, which is `0 mod N`. `[expr;3;expr]` splits at atom three; `[expr;{3};expr]` splits at `3N` clamped to `N`. And the sign convention diverges too: a negative literal slice endpoint is end-relative via the signed-literal position, while a negative dynamic endpoint clamps to `0` via the clamped-ratio position.

The spec is aware of this and marks it deliberate ("Rotation deliberately differs from signed-literal positions"; "Dynamic slice endpoints are therefore start-relative rather than end-relative"). My concern is that the distinction is carried by a property — literalness — that is invisible at the point of use and that a refactor destroys silently. Extracting `^4` into a helper value changes the program's meaning with no diagnostic. There is no spelling for "rotate by a runtime-computed number of atoms" other than dividing by an atom count first, and the spec never shows that idiom; the reader has to invent `^{.n./C}` unaided. In a domain that does not bind `./` — Digits, for instance — it cannot be expressed at all.

Worth considering: a syntactic mark that carries the count-versus-ratio distinction independently of literalness, so that the choice survives extraction into a helper and so that both readings are available for both static and dynamic arguments. If the current design is kept, at least add the `C`-division idiom as a worked example, and note that domains not binding a division operator cannot express dynamic absolute counts.

### F18 — Spelling a registry default explicitly changes validation

_Representative reads_ (L573–577).

"Hard-coded levels, forwarded levels, and helper defaults count as explicit; registry defaults do not." So `P` and `P:;;0,2:` compute identically but differ in whether the representative-read policy validates the induced subject reads. The spec calls this out as a consequence and gives the example, so it is not a trap for anyone who reads that paragraph — but it overloads "did you type the level" as a safety opt-out, which is a lot of meaning to hang on a numeric no-op.

A separate marker for "I have thought about this collapse, do not check it" would decouple the two concerns and would also let an author suppress checking without pinning a level they would rather leave at the registry default. If the coupling is kept, the paragraph would benefit from a sentence of rationale, since the design reads as accidental until explained.

### F19 — The division-effect table duplicates the per-operation prose

_Division effect of operations_ (L315–341) versus _Operations_ (L741–891) and _Grouping operators_ (L893–996).

Every row of the table restates behavior that is also specified in prose elsewhere. I checked the pairs and they currently agree — `!k`, `#!k`, `@`, `~`, the blocking and striding family, `^`, the four groupings, and the resequence forms all match their prose counterparts. But this is exactly the "purportedly exhaustive lists at each use" pattern that the repository's own writing guidance warns will drift, and there are twenty-two rows to keep in sync.

I would mark one of the two normative and the other explicitly a summary. Given that the table is the more useful artifact for an implementer, my suggestion is to make the table normative for segmentation and division effects and let the prose sections stop restating them.

### F20 — "atomless" is defined with a qualifier it never carries in use

_Array division_ (L278) versus L323, L585, L593, L773, L795.

The definition reads "A partition or segment is **atomless** at a given projected level when it contains zero current atoms at that level." The term "projected level" appears nowhere else in the document and is not defined. Every subsequent use is the bare phrase "atomless partition", with no level named, in contexts where the intended level is plainly the current atomization.

Define it as zero current atoms, full stop, and drop "projected level" — or, if the qualifier is meant to matter inside generalized parenthesis bodies, define "projected level" where the term is introduced and use it consistently thereafter.

## Findings: editorial

### F21 — Frontmatter says `status: stable`; the closing line says `draft`

L4 versus L1705 (`_End of Iris Specification, v0.8d draft._`). Pick one. Given the frontmatter is the machine-readable field, I would fix the closing line.

### F22 — The filename-encoding goal in the Overview is confusingly worded

L15: "One goal of Iris is to encode generated arrays as human-readable filenames." Read literally this says arrays become filenames, which is not what the rest of the sentence (about a Unicode display mapping for source) implies. It is presumably the _program_ — the source that generates the array — that is encoded as a filename. Reword.

### F23 — The `#` and `$` slash forms invert which quantity is the argument

_Blocking and striding_ (L788–795). `#n` takes a block size and `#/n` takes a block count; `$n` takes a block count and `$/n` takes a block size. That duality is coherent and probably intentional, but it is left for the reader to derive from the `atoms[0::n]` definition, and getting it backwards is easy. One sentence naming the duality — the slash form supplies whichever of size and count the bare form does not — would pay for itself.

While there: "In all forms, the partition's atom count must be divisible by `n`" is correct for all four forms, but for the slash forms the operative constraint is on the derived `k`. It happens to reduce to the same condition; saying so explicitly would save readers the derivation.

### F24 — sRGB branch thresholds are the rounded IEC values

_Linear RGB color space_ (L1425–1439). `12.92 × 0.0031308 = 0.040449936`, not `0.04045`, so the decode and encode thresholds are not exact images of each other and the two branches are continuous only to roughly `2e-7`. This is inherited from the standard and is fine — _Coord system mapping determination_ already permits inexact round trips — but since the mappings are described as deterministic and will be pinned by fixtures, a note warning against asserting exact round trips for values near the joint would prevent a brittle test.

### F25 — Two sections named for coord systems

_Vector spaces and coord systems_ (L126) contains a subsection _Coord systems_ (L214), and L223 refers to "_Coord systems_" meaning the subsection. Since the document's stated navigation strategy is "search for the italicized name", a name that matches both a parent heading fragment and a child heading is mildly hostile to it. Renaming the subsection — _Coord assignment boundaries_, say, since that is what it actually specifies — would resolve it.

### F26 — Terminology for runtime-determined arguments varies

The document calls the same concept "nonliteral" (L747, L795, L803, L872), "dynamic" (L853, L854, L868, L870), and "runtime-evaluated" (L468). All three clearly mean the same thing, and _Argument contracts_ is the natural place to name it once. Given the document's own guidance about defining a concept once and referring to it by name, picking one term is worth a pass.

## Verification notes

For the record, these claims in the spec were checked by hand and are correct:

- The `((@))`, `((#1))`, `((;1;@))`, and `((2,1,0))` worked examples (L927–961) all produce the stated results under the entry, body, and exit rules as written.
- The depth-composition formula at L963 (`a + b - 1`) is correct for `b >= 2` by direct substitution into the level-promotion rule, and correct for `b = 1` given entry segmentation of one segment per promoted partition — which is exactly the caveat the following sentences make.
- The parse of `((((E))+F))` at L919 and L965 is right: trailing close-parens cap `d` at two, giving an outer `P_2` whose body contains `P_2(E)`, hence net depth three for `E`.
- The division-stack example at L405 does contain two partitions, three segments, and five current atoms as claimed.
- The `(.4:.6,:.4,.6:)` example at L876 is a permutation: the three slices partition `[0, N)` exactly, because both occurrences of `.4` and both of `.6` round identically.
- The `h`-only update-compatibility claim at L1419 holds: retaining `(s,v)` and retaining `(t,l)` both fix chroma `M - m` and offset `m`, so both produce the same base RGB.
- The OKLAB matrices, the sRGB transfer functions, and the HSV/HSL forward and inverse formulas match their standard definitions.
- Color registers all twenty-six capitals; Digits registers twelve, consistent with its own summary paragraph at L1665.
