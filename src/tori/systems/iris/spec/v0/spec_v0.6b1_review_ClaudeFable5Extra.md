# Iris spec v0.6b1 — deep review findings

## Prompt

> Review this DSL spec `src/tori/systems/iris/spec/v0/spec_v0.6b1.md` and only this file. Really dig into the details. Try to break the language through edge cases. Also pick apart the writing. Only briefly comment on the style side though; what I really want picked apart is any lacking of logical coherence or precision. Also audit the specialized terminology invented in the spec; will alternatives suit their places better? Keep in mind these terms will likely be written into the implementation code, which could make them very hard to change after.

> No need to pick apart the design choices of the language. They are pretty much all already thought through and intentional. Some things other AIs are known to have complained about but I don't care about: the hard to parse syntax, used up capital letters namespace, lack of formal grammar. The RNG is underspecified because it's not important to have random effects be reproducible at this stage of the language, so don't care about that. Having full examples is out of scope for this spec; ideally it should read well with only small examples.

> Finally, also think hard about any possible addition features that would work well with the language.

## Context

Review of `src/tori/systems/iris/spec/v0/spec_v0.6b1.md` (only this file), per request: break the language via edge cases, audit logical coherence/precision, audit invented terminology (code-permanence lens), briefly note style, and propose compatible features. Design choices, syntax difficulty, letter namespace, RNG underspecification, and lack of full examples are explicitly out of scope.

Overall: the spec is unusually rigorous for a draft. Several hard things are done well — the resolution (static) vs uniformity (runtime) split, empty-unit semantics (skipped reads, canonical empty segment, preserved explicit empties), the permuter's provenance-bijection definition with the values-equality demoted to "testing aid", the complement-vs-`(1−q)` rounding warning, and the hsv tie-case determinism claim (I verified all three tie cases numerically; also verified the `W` `r=1` discontinuity value 0 is forced by oddness, so no contradiction with the `0<r<1` formula; the Sten `7·143 ≡ 1 mod 1000` inverse; and that `$/n` is exactly the inverse of `$n`). Findings below are ordered by severity within each section.

## A. Coherence / precision findings

### A1. Transformer/permuter input division: adopted or reset? (biggest hole)

The Overview says array values "flow as inputs" carrying division; `compile_transformer` says "The input is a tagged vector-array object." But nothing states whether the compiled program **adopts the caller's division** or **resets to the initial division** (one partition, one segment, one atom per entry). Both readings are coherent:

- Adoption: bare `@`/`~`/`!k` act per caller segment; a permuter can never cross caller partitions; program composition is structural. `input_length_base` stays a _necessary_ condition (sum of per-partition divisibility still forces global divisibility) but is even weaker than under reset.
- Reset: matches the "initial division for a newly introduced value" wording and makes the metadata story simplest, but discards the "self-contained values flow between programs" philosophy and makes the permuter's returned division useless for round-tripping.

This is observable behavior (e.g. `<@` on a pre-segmented input differs under the two readings) and must be normative. The generator's virtual input is presumably "newly introduced" → initial division; say that too.

### A2. Updater version visibility after block exit

Identifiers: suffixed names are legal as "references to completed updater versions" — scope unstated. Updater section grants reads only "by later right-hand sides". So in `x{r_=K}{g_=r_}`, is the second block's `r_` (a) invalid (versions die at block exit), or (b) resolved through lineage to the first block's completed frame? The `{r_=K,g_=.v r F r_}` example shows version lookup _does_ traverse lineage within a block (and stops at ordinary vector layers), so a reader can plausibly construct reading (b). State explicitly that completed versions are readable only from later RHSs of the same block (including nested expressions), and do not survive the block's exit / are not carried by the result layer.

### A3. "Value-changing constructs" (permuter) is an undefined class

The permuter pass "rejects value-changing constructs on the candidate output path", but "value-changing" is never defined. Is plain `I` (identity function) value-changing? `T:0:`? A scaling literal `1`? The workable rule is syntactic, not semantic — e.g. "any registered function application, scaling or value literal, binary operator, or coord assignment on the output path, regardless of runtime effect" — but the spec must enumerate it, else implementations diverge on semantically-identity cases. Related vagueness in the same section: "independently within every relevant partition" and "crosses a forbidden partition boundary" — _relevant_ and _forbidden_ are never defined. (Since operations can never move entries across partitions anyway, it seems the condition is simply: bijection within each partition of the final output division — if so, say that and drop "forbidden".)

### A4. Fraction-literal tokenization needs a priority rule

"`/` between two adjacent digit sequences binds at literal-parse precedence" underdetermines:

- `1/2/3` — fraction `1/2` then binary `/3`, or `1/(2/3)`? Needs leftmost/maximal-munch rule.
- `2.5/3` — decimal `2.5` then binary `/`, or digits `5/3` claimed as a fraction leaving illegal `2.`? Tokenizer order matters; unstated.
- `1/2.5` — fraction `1/2` then scaling literal `.5`? Then the "two adjacent number literals cannot juxtapose" rule (stated for `x^34`-style digit runs) seems to contradict allowing `1/2` followed by `.5`. Which is it?
- `#5/2` — is the block argument the fraction `5/2` (→ nonintegral → error) or `(x#5)/2`? By literal-parse precedence it's the fraction, but "In these forms, `n` may be a positive integer literal or a scalar primary" leaves it unclear whether a _fraction literal_ (a primary, but not an integer literal) is even admissible in the slot, and if admissible whether the integral-value validation applies to it. Also `3'/4` (binary division — needs `/` bound in the domain) vs `3/4'` (literal −0.75) is a derivable but nasty asymmetry worth an example.

### A5. Dynamic slice endpoints: numeric interpretation never stated

"Dynamic point index: … always interpreted as a ratio of the current input atom count" — but for slice _endpoints_, the spec only says nonliteral endpoints are evaluated/recontextualized/representative-read. Ratio-of-count interpretation (then clamp) is presumably intended; state it. (The related worry — what "partition-read" means for `(reseq)` — actually resolves cleanly: `(…)` promotes segments to partitions on entry, so partition-read _is_ per-original-segment. A parenthetical would help readers reach that.)

### A6. Piecewise marker clamping scope and order

"Every resolved boundary is then clamped to `[0, partition_atom_count]`" sits in the paragraph about _nonliteral_ markers. Does clamping apply to literal integer markers (`[a;100;b]` on 6 atoms) and to complement literals gone negative (`6'` on 4 atoms)? And is the nondecreasing check applied before or after clamping ("final resolved boundaries" implies after — make it explicit)? Also: literal ratio markers are restricted to (0,1) and _ratio complements_ (`.7'`) are absent from the marker literal list while integer complements are allowed — if the exclusion is intentional, state it, since resequence slots do accept ratio complements.

### A7. Postfix negation `'` numeric semantics never defined

`'` is core grammar, but the spec never says what negation _computes_: presumably IEEE `-x` per entry, componentwise in the active base coord system for vectors (mirroring scaling's componentwise rule). Nowhere stated. In the Test domain this matters: is `'` core IEEE negation (leaving `[0,9]`) or something a domain could bind (like Ten's `Y` = mod-10 negate)? The core/domain boundary lists the marker as core grammar but not its arithmetic.

### A8. `!k'` — special syntax or derived behavior?

"`'` flips to descending: `!k'` sorts descending" reads as a special rule, but by composition `k'` is just a negated key, and (I checked: stability, ties incl. ±0.0, ±inf, and the nan-error all coincide) ascending-by-negated-key is _extensionally identical_ to descending-by-key. Say which it is — ideally "this is not special syntax; a negated key yields descending order" — so implementers don't special-case `'`-counting and diverge on e.g. `!k''`.

### A9. `[*]`, `[+]`, `[-]`, `[/]` — expression readings are legal and surprising

The disambiguation note covers `[1]` vs `[1,]` but not the operator symbols: by the empty-input rule (`{+4}` legitimizes empty operands), `[*]` is input·input (square), `[+]` is input+input, `[-]` is zero, `[/]` is x/x (ones with nan at 0) — while `[*,]`/`[+,]` are random resequences. All apparently legal. Confirm intended and extend the disambiguation note; these are the likeliest real-world typo traps in the whole grammar.

### A10. NaN-output compile-time "prove" vs empty outputs

"If the compiler can prove that the final base-coordinate output contains nan" — for `s<` (empty body), the output provably contains nan for every length ≥ 1 but not for length 0. As written, the universal proof fails and `error` shouldn't reject at compile time — probably not the intent. Quantify: "prove that every nonempty output contains nan" (or per-invocation phrasing).

### A11. Smaller precision gaps (each needs a sentence, not a redesign)

- **Derived readable coords**: "any derived readable coord registered by the domain" should be "registered _for the active vector space_" — otherwise `c` (registered on `s`) reads as extractable inside `lin<>`.
- **Vector-space "arity"**: uses _arity_ for vector dimension while the same spec uses _arity_ for function arity (0-ary/1-ary). Rename to _dimension_.
- **`(…)` entry**: state that promoted partitions get one spanning segment (derivable from "every partition has at least one segment", but say it).
- **Helper defs before a resequence body**: "helper definitions before either kind of body" (expression / coord-assignment) excludes resequence bodies only by omission. State allowed or not.
- **Precedence ladder parentheticals**: "`&` (elementwise minimum)… `|` (elementwise maximum)" states _domain_ semantics in a core section; core only reserves the symbols. Qualify or drop.
- **`%` and `//` sign conventions**: "floating remainder" is ambiguous between Python/numpy floored-mod and C fmod for negative operands. One word ("floored, Python convention") fixes it.
- **Intergroup variants and RNG identity**: `~:;1:` exists, but can `#~n` / `$~n` carry an identity row? Unstated.
- **Empty open-wrap body**: is `s<` (nothing after) / `<` (identity transformer) legal source? Closed wraps explicitly allow empty bodies; open wraps don't say.
- **Coord-assignment RHS kind**: "coord-level expression evaluating to a 1-D coord array" — define as scalar-valued; explicitly reject vector-valued RHS.
- **`^1/0`**: infinite ratios are excluded as nonfinite, but the exact-fraction path (`N*m/n`) with `n=0` never produces a float infinity — state the rejection in value terms ("theoretical value must be finite").
- **Environment string laxity**: "any nonempty string not containing `:`" admits `<`, `>`, `'`, digits, whitespace-adjacent oddities. If deliberate, fine; if not, restrict.
- **Provability variance**: several rules hinge on "if the compiler can prove …". Proof strength is implementation-dependent, so identical source may compile under one implementation and be rejected by another. Say diagnostics/compile-time rejection may vary by implementation while runtime semantics may not (or define a minimum obligatory analysis).
- **Overview sentence misparse**: "A domain comprises vector spaces, each of which has one or more coord systems, registries of function and binary-operator bindings, a scaling binding, and a pipeline segmentation profile" — attaches the registries to _each space_ on a natural parse; the registry is per-domain ("shared by `s<>`, `lin<>`, `ok<>`"). Repunctuate.
- **Overview "vector-space identity"** vs "vector-space tag" everywhere else — pick "tag".
- **Wrap example list mixes domains**: `ten<expr>` listed alongside `s`/`lin`/`ok` implies coexistence in one environment; an environment binds one domain. Add "in an environment whose domain registers them".

## B. Edge-case traps that are specified but deserve cross-notes

These are derivable and (I believe) intentional; each earned its coherence by careful reading across 2–3 sections, so a one-line cross-reference would pay off:

- Nonliteral numeric arguments are **ratios** for rotation, resequence indices/endpoints, and markers, but **exact integer counts** for `#`/`$`. Same surface syntax, opposite interpretation.
- `1 / 2` (whitespace stripped) is the fraction literal, never binary division — division of two literals is unwritable except via grouping (`{1}/{2}`); value-identical in Color but different segmentation effect.
- Default-level aggregators inside `[(…)]` (`x P` on multi-entry atoms) are governed by the representative-read policy (registry default ≠ caller-written override), so under default `error` they fail on nonuniform atoms; writing `P:;;1:` bypasses. Coherent and elegant — but worth an example, since `P` and `P:;;1:` differ only in diagnostics.
- Sorting inside `[(…)]` fails unconditionally if any carried atom is empty (empty key atom, twice stated) — so `[( !a )]` is unusable on inputs with empty segments while `@`/`~` are fine.
- `x R h` extracts `h` of `x` (coord lookup on a scalar traverses lineage through the ignored `R`), i.e. `R` is silently dead. Legal, follows from lineage rules, reads like a bug.

## C. Terminology audit (code-permanence lens)

Terms that will collide once they're identifiers in a numpy-based implementation:

- **`division`** — highest-risk term. It collides with arithmetic division inside the _same spec_ ("divisibility constraints", the `/` operator, `numpy.divide`) and will name a core runtime object (`array.division`). Candidates: **`strata`/`stratification`** (matches the level structure exactly, unclaimed), `structure` (too generic in code). If renamed, `division unit` → `stratum`? Weigh against the cost — it's the most-used term in the spec — but v0.6 is the last cheap moment.
- **`resolution` / "resolved"** — triple collision: (a) "array-resolved" (uniformity guarantee) vs "the resolved `n`" / "resolved boundaries" (computed index values) in the same sections; (b) image resolution, in an art toolkit. Either rename the uniformity concept to **`grain`** ("atom-grained" reads well; pairs nicely with runtime "uniformity level") or keep `resolution` and systematically reword index resolution to "computed"/"evaluated". One of the two must move.
- **`entry`** — means both the finest division unit and appears in "entry wrap", "entry point", "on entry (into a wrap/grouping)". `entry_count` vs `entry_wrap` in code will be confusable. Cheapest fix: rename the unit to **`element`** ("element-resolved", "one atom per element"); alternatively rename the wrap ("root wrap").
- **`shape`** (= kind + resolution) — collides fatally with numpy `.shape`. It's used rarely; rename ("static profile") or drop the collective noun and always say "kind and resolution".
- **`length_base`** — "base" collides with _base coord system_. Since valid lengths are its multiples, **`length_divisor`** (or `length_unit`) is more accurate and collision-free.
- **"chain operators" vs "pipeline operators"** — both used for `\`/`\\` (section title says chain; the domain profile and division table say pipeline). Pick one; the profile name (`pipeline segmentation profile`) will be a registry key in code.
- **"intergroup variants"** (`#~n` etc.) — "group" is otherwise reserved for grouping operators; these reorder _blocks_. Rename **"interblock"**.
- **Carried-structure synonym sprawl** — "latent atom structure", "carried restoration shape", "carried restoration layout", "restoration structure", "positional restoration shape", "carried structure" all denote (apparently) one concept. In code this splinters into several field names. Standardize on one (suggest **carried structure** for the data, and if the shape-for-congruence view needs its own word, define it once as **restoration shape** and use only those two).
- **"empty input"** — ambiguous with a zero-length input array in a spec dense with "empty partition/segment/unit/name". The concept is already called "implicit input" elsewhere; rename the rule to **implicit-input reference**.
- **`arity`** (vector spaces) → **`dimension`** (see A11).
- **`determine_function`** — it classifies source, returning a set; `classify`/`classify_source` says what it does. Minor.
- **"rows"** (option syntax) — evokes 2D tables; "fields" or "sections" would be truer, but this one is livable.

Terms that are good and worth keeping exactly as-is: _atom_ (genuinely the indivisible move-unit — the multi-entry case strengthens rather than breaks the metaphor), _subject_, _wrap_ (open/closed/entry), _output-tail_, _resequence_, _helper value/function_, _constructor/updater_, _representative read/collapse_, _layout-neutral/congruent_, _value join_, _provenance_, _specialization_, _partition scope_, _lineage/predecessor_, and the enum names `preserve_subject`/`preserve_input`/`preserve_running`/`reset` — these are precise and will serve well as code identifiers.

## D. Style (brief, as requested)

- "the final division step must be an exact quotient in the case of a particular compile-time setting" — name the setting (`error`); "will be used to deduce the index" → "computes".
- "Resequencing is not allowed nakedly" → "directly"; "although the inexact-index policy is still nonetheless applied" — drop one of still/nonetheless; "its valuation tracks division state continuously" — "valuation" appears once, unexplained.
- `#/n` described as "the same as `#` followed by the partition's atom count divided by `n`" reads as an operator sequence; "equivalent to `#k` with `k = atom_count/n`" is unambiguous.
- Grouping division effects are stated three times (prose list, big table, per-operator sections) with slightly different wording each time — drift risk; consider making the table normative and the prose explicitly informative.
- "Semantic hints like `…`" bullet in Notation is cryptic.
- The resolution-inference row "Piecewise body — finest of partition-resolution and all slot resolutions in the temporary child-partition division" is correct only because the column header scopes it to the temporary division ("before required rebasing") — I misread it on first pass as final-division partitions, which would be wrong (`[0;1/2;1]` is segment-, not partition-uniform after exit). A one-line example would immunize it.
- The Notation and bolding/italics conventions are well-executed and pay off throughout.

## E. Feature ideas that fit the language

Ordered by how much leverage they get from machinery already in the spec:

1. **Input-division adoption control** (pairs with A1). Whichever default A1 picks, offer the other: a compile option or entry-wrap modifier meaning "adopt the caller's division" vs "reset". With adoption, permuter/transformer outputs (which already carry division) compose structurally — segment-aware pipelines of compiled programs with zero new syntax inside the language.
2. **Length-validity metadata beyond the LCM.** Integer markers and point indices induce minimums and congruences (`N ≡ r mod m` after ratio splits) that a single LCM can't express, and the spec already concedes "nested runtime constraints are checked where they apply". Expose `f.length_valid(n) -> bool` (and maybe `next_valid_length`) computed from the same static analysis. Cheap, honest, and very useful for the filename-encoding workflow.
3. **Grouped option expressions.** Semantic options are delimiter-free (`:`, `,`, `;` excluded), which silently excludes resequences, piecewise, multi-option nested calls. Allow a brace-matched `{…}` in an option slot to lift the restriction: `F:{expr,with,commas}:`. Purely lexical; no semantic change.
4. **Registered helper preludes.** Helpers are powerful but single-letter and per-source. Let an environment (or a compile-API parameter) inject named helper definitions at the top scope — reusable `.X` libraries without touching the identifier design or the source-is-self-contained story (the environment prefix already pins what a name means).
5. **Permuter algebra at the API level.** A permuter returns `(int_array, division)`; inversion is argsort and composition is index composition. `f.inverse()` / `compose(f, g)` cost almost nothing and suit a reordering-centric language.
6. **Alternate coord systems as vector spaces (domain-level pattern, zero core change).** Registering e.g. `hsv` as a full vector space with mappings would let componentwise functions act on hsv coords directly via `hsv<…>` — the wrap machinery already does all the work. Worth a spec note that this is a supported domain pattern rather than a new feature.
7. **`explain(source)` static-report API.** The language has an unusually strong static story (kind, resolution, division effects, length constraints, accepted specializations). Surfacing it per-construct would make the hard-to-parse syntax far more workable in practice and doubles as conformance tooling.
8. **Canonical-form utilities.** "A single canonical form exists per piece of source" is already normative; formalize `canonical(source)` (whitespace-stripped) as _the_ identity for hashing/filenames, alongside the Unicode display mapping hook the Overview promises.
9. Smaller: optional slice step in resequences (`a:b:s` — subsumes some `$` composites); domain-level mean/min/max aggregators (note `{P}/{C}` already composes to mean — a nice spec example); a `length_min` field folded into item 2.

## Next steps (if findings are accepted)

This was a review task; the deliverable is the findings above. If desired as a follow-up: apply the accepted A/C items as a spec edit pass (bump to v0.6b2), keeping D and B cross-notes optional. No code changes involved.
