---
title: Review of Iris Language Specification v0.8a
reviewer: Claude Opus 5 Max
status: stable
---

# Review of Iris Language Specification v0.8a

Read in isolation: only `spec_v0.8a.md`, without reference to earlier spec versions or prior reviews.

## Overall

The document is in good shape. The hard parts — the unbounded division-level hierarchy, restoration shapes with implicit singleton tails, resolution inference with rebasing, argument-result recontextualization, the generalized parenthesis projection and its re-encapsulation on exit — are specified precisely and, where I checked them against the worked examples, correctly. Every worked example I traced (the `((@))` / `((#1))` / `((;1;@))` / `((2,1,0))` sequence at lines 901–935, the division stack at 388–393, the `(.4:.6,:.4,.6:)` permutation at 850, the `((((E))+F))` depth analysis at 937, the HSV hue tie cases at 1370) checks out. The OKLAB matrices and sRGB transfer constants are the standard values.

The findings below are mostly local defects and completeness gaps, not design problems.

## Defects

### 1. Broken cross-reference: `_RNG enablement_` (line 1100)

`- The ordered call-site ID path used to form RNG keys (see _RNG enablement_).`

No section by that name exists. The RNG headings are `RNG`, `Call-site keys and core RNG service`, `Reproducibility across executions`, and `Core and domain random behavior`. The intended target is _Call-site keys and core RNG service_. This is the only broken italic cross-reference; the other 20 all resolve.

### 2. The square/parenthesis ambiguity rule does not cover depth 1 (lines 941–949)

The rule at 943 rejects only the case where the square grouping's sole complete body is a **depth-two-or-greater** parenthesis grouping. But the same dual parse exists at depth one, and the spec never states the tie-break:

- `[(E)]` parses as `[…]` around `P_1(E)`, or as `[(…)]` around `E`. Both are complete.
- `[((E)F)]` parses as `[…]` around `P_1((E)F)`, or as `[(…)]` around `(E)F`. Both are complete.

Line 945 calls `[((E)F)]` "the unambiguous atomizing form," which is not accurate under the stated rule — it is ambiguous, and is only resolved if some rule says the atomizing operator wins at depth one. Line 949 ("`[(…)]` is a distinct grouping operator, not a literal `[…]` surrounding `(…)`") is the closest thing to that rule, but it reads as a statement about the operator's identity rather than a parse-resolution rule, and it sits in a different subsection.

Fix: state the depth-one tie-break explicitly in _Square/parenthesis ambiguity_ (atomizing `[(…)]` wins; write `[{(E)}]` for ordinary square around `(E)`), and drop "unambiguous" from the `[((E)F)]` description.

### 3. The piecewise coord-assignment example cannot compile under default settings (line 1086)

> Coord-assignment bodies can also occupy slots: `[.x=R,h=.xH;1/2;r=K]` assigns coords separately in two sections.

Both slots are **constructor** coord assignments, so unassigned coords are `nan` (line 1004). Slot 0 sets only `h`, leaving `s` and `v` as `nan`; the `hsv → rgb` inverse at 1374 takes the non-achromatic path when `s` is `nan` and yields all-`nan` base coords. Slot 1 sets only `r`, leaving `g` and `b` as `nan`. So every output entry has `nan` base coords, and under the default NaN-output policy `error` (line 235) this fails — at compile time if the implementation proves it per line 243, at runtime otherwise.

The neighbouring example at 795 (`[r=1,g=0,b=0;1/2;K]`) is fine because slot 0 fills all of `rgb`. Suggest reworking 1086 the same way, e.g. `[.x=R,h=.x,s=1,v=1;1/2;r=K,g=K,b=K]`.

### 4. The leading-zero convention misstates its own scope (line 75)

> In any context where only values with absolute value in `(0, 1)` are admissible (piecewise markers, ratio rotations) … `.5` reads more cleanly than `0.5` when only fractional values can occur.

Piecewise markers are not such a context. Line 801 gives literal markers a signed-literal position, and the example at 813 (`[!a;3;@]`) uses the integer marker `3`. Rotation likewise accepts integer literals (line 779); "ratio rotations" narrows correctly, but "piecewise markers" does not.

Fix: restate the convention as being about the value written rather than the context — "when writing a value whose absolute value lies in `(0, 1)`, dropping the leading `0` is encouraged" — and drop the parenthetical list, which is the part that can drift.

### 5. Drifted list in _Sort keys_ (line 736)

> When it is a grouped expression (`{…}`, `[…]`, or any parenthesis depth), an implicit-input reference inside the grouping resolves to that subject.

This omits `[(…)]`, which line 1110 includes in the primary forms and which line 734 therefore admits as a sort key. This is the exact failure mode CLAUDE.md warns about: a purportedly exhaustive list re-spelled at a use site and drifting from the definition. See item 12 below for the systematic fix.

### 6. Dead clause on empty sort-key atoms (lines 738 and 574)

Line 734 requires every current subject atom to be nonempty. Recontextualization (line 738) makes the key adopt the subject's division, so a key atom is empty exactly when the corresponding subject atom is. The trailing clause at 738 —

> A recontextualized key atom cannot be empty, even if the corresponding subject atom is also empty.

— and its twin at 574 ("a sort key may not contain an empty atom even if the corresponding subject atom is also empty") therefore describe a case that the nonempty-atom precondition already excludes, while implying that empty subject atoms reach sorting. Either drop the "even if …" qualifiers, or, if empty subject atoms really are reachable here, reconcile with line 734.

### 7. Digits `nan` claim contradicted (line 1604)

> Vectors are stored internally as 3-tuples of floats. In all specified tests, however, the values per coordinate are integers in `[0, 9]` …

Line 1582 specifies Digits "for exact integer coord values in `[0,9]` **and for `nan`**"; line 1586 says the fixture convention keeps every **non-`nan`** entry an exact integer; line 1588 defines `nan` propagation throughout and the `?` spelling. And every Digits _generator_ test necessarily starts from the all-`nan` virtual input (line 992). Line 1604 reads as leftover text from before `nan` was admitted. Suggest "every non-`nan` coordinate is an integer in `[0, 9]`, so each such vector is unambiguously displayed as a 3-digit integer".

### 8. Overview attaches operation registries to vector spaces (line 11)

> A domain comprises **vector spaces**, each of which has one or more **coord systems** and registries of operations behavior data.

Grammatically the registries hang off "each of which" — i.e. each vector space. But line 1297 gives the domain a single function registry, and line 1402 says explicitly that one registry is shared by `s<>`, `lin<>`, and `ok<>`. Reword so the coord systems are per-space and the operation registries are per-domain.

### 9. Undefined term in the core/domain boundary (line 1310)

> Grammar (lexical structure, identifiers, number literals, the postfix negation marker, scaling-literal recognition, and the empty-input rule).

"empty-input rule" appears nowhere else. The construct is the **implicit-input reference** (line 976). Same paragraph: "compatible value joins" (1311) should be the section name _Atom layouts and value joins_.

### 10. Canonical printing of Digits compact entries is unspecified (lines 381 vs. 383/1588)

Line 381 says standard structured-array output prints every float coordinate with `str(float_value)`. Line 383 introduces the compact `abc` form (`123`) as a Digits _input_ affordance, and 1588 says compact entries "write each `nan` coordinate as `?`" — describing writing, not reading. Line 434 describes the canonical printer's marker behavior but says nothing about entry form.

Taken literally, a Digits array prints as `<1.0 2.0 3.0>`, which would make the whole compact notation write-only and the fixtures unreadable. State whether the canonical printer uses the compact form when the environment supplies one (and what it does for a coordinate outside the compact form's range).

## Gaps

### 11. Open wraps are missing from the expression-syntax productions (lines 1108–1117)

Line 1111 defines an application component as "a value literal, helper-value reference, function, coord extractor, scaling literal, closed wrap, grouping, or postfix operation" — closed wrap only. Line 1112 defines a unit term as a juxtaposed sequence of application components, and 1113 a term as `\`-joined unit terms. Under those productions, `s<K\ok<N` (the example at line 172) has no derivation: `ok<N` is an open wrap appearing as the final component of a `\` chain.

The permission is stated in prose at 167 ("in sequential application or chaining, only the final component can begin another open wrap") and 1117 acknowledges the form exists, but the grammar section never gives it a production. Add one — e.g. a term or unit term may have an open wrap as its final component, with the body extending to end of source — so the productions and the output-tail rules agree.

### 12. The division-effect table is incomplete (lines 299–324)

The table presents itself as the normative summary of division effects but omits:

- **value literal** — division-preserving per line 669. Its omission is conspicuous given that line 319 lists "Scaling literal; coord extractor".
- **postfix negation `'`** — division- and resolution-preserving per line 88; note the resolution table at 517 _does_ list negation, so the two tables are asymmetric.
- **vector-space wrap entry/exit and coord-system mapping** — nothing anywhere states that these preserve division. Line 517 gives resolution; division is left to inference.

### 13. `signed-literal position` has no case for a non-integral integer literal (line 467)

> An integer-literal primary producing the exact integer `n` gives `n` when `n >= 0` and `N+n` when `n < 0`. A fraction- or decimal-literal primary producing `q` uses the signed-ratio position for `(q, N)`.

The classification is by _source form_ (line 90), but the value comes from domain evaluation. Neither Color nor Digits can make an integer literal evaluate to a non-integer, but nothing in the core forbids a domain whose postfix-negation binding does. Add the fallback (presumably: fall through to the signed-ratio position, or reject).

### 14. Blank slots in the third row (line 599)

The blank-slot-uses-default convention is stated for the semantic row (601, and the example at 614), and 599 says "Omitted arguments are replaced by those registry defaults." It is not stated whether a blank sampling slot with an explicit extent — `P:;;,1:` — is the way to default sampling while supplying extent. One clarifying clause would settle it.

## Structural / maintenance

These are applications of the CLAUDE.md rule about naming a concept once rather than re-spelling exhaustive lists.

### 15. The grouping-operator set is enumerated six times, in two spellings

Lines 280, 720, 869, 978, 1110, 1312 each re-spell the set, and 736 (item 5) has already drifted. Two notations are in play: `{…}` / `[…]` / `[(…)]` (280, 978, 1110) and `{}` / `[]` / `[()]` (720, 869, 1312). Suggest bolding **grouping operator** once — the natural home is the head of _Grouping operators_ or line 280 — and referring to it by name at the other five sites.

### 16. The inexact-index policy's scope list duplicates a single point of application (line 1248)

> … controlling proportional rotation amounts, piecewise markers, resequence point indices, and resequence slice endpoints …

The policy in fact applies at exactly one place: step 2 of `offset(q, N)` (line 460). Every listed case reaches it through the count-relative offset (rotation 781, markers 803, point indices 829, slice endpoints 830), and the integer-literal cases that bypass it are already carved out at 467 and 781. The enumeration adds nothing and can drift as contracts are added. Replace with a reference to _Ratio-to-count conversion_, keeping the second sentence (what the policy does _not_ govern) as-is, since that one is genuinely additional information.

### 17. Reserved binary-operator symbols listed twice (lines 1119, 1299)

Line 1119 names the set ("Reserved built-in symbols are …"); line 1299 repeats it verbatim. Bold the term at 1119 and refer to it at 1299.

## Nits

- **Quote style.** Curly quotes appear at lines 264 (`“Span”`) and 931 (`“undo on exit”`); every other quoted phrase in the document uses straight quotes (32, 211, 688, 690, 699, 722). Normalize.
- **Shadowed `b` in the OKLAB pseudocode** (1543–1553, 1559–1569). In the forward block, `b` is linear blue on line 1543 and OKLAB `b` on line 1553; the inverse reverses the roles. Reads correctly only because every read precedes the corresponding write. Renaming the linear triple (`r_lin`, `g_lin`, `b_lin`) would remove the hazard.
- **Examples do not state their active vector space.** Line 17 makes Color the default, but `[!a;3;@]` (813) and `!{a}'` (734) use `a`, which in Color exists only in `ok<>`. Either name the space in these examples or say that abstract coord letters in examples are placeholders.
- **Color overloads coord letters with vector-space names.** `s` is both the HSV saturation coord and the `s<>` space name; `l` is both HSL/OKLAB lightness and the first letter of `lin<>`. The tokenization rule at 178 handles it (`xs<…>` claims `xs` as a space name and fails; `x s\s<…>` or `{xs}s<…>` is required), but the boundary examples at 148 use only function letters. The Sten appendix gets an explicit non-collision note at 1654; Color deserves the converse note.
- **`~`'s call-site ID is called an "option"** (758) though it occupies the ID row, not the semantic row. Line 607 gets the framing right ("place identities in their second row"); 758 could match it.
- **The empty string listed as a bare per-segment op** (756). It is the implicit-input reference, not an operation with a segmentation effect; listing it alongside `@` and `~` reads oddly, even though the point being made (identity is per-segment-neutral) is fair.

## Coverage observation

Both specified domains declare identical segmentation profiles (Color 1404, Digits 1619): `preserve_subject` for every function, `reset` for every binary operator, `preserve_running` for `\`, `reset` for `\\`. So the core-side alternatives — `reset` for a function (326) and `preserve_input` for a binary operator, including its congruence precondition (346) — are specified but unreachable in any conformance fixture. Worth knowing when judging what the fixture suite actually exercises; if these paths matter, one of the two domains needs an operation that takes the other branch.
