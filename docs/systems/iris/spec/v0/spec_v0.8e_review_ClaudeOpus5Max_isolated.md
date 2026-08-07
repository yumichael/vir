# Review of Iris Language Specification v0.8e

Reviewer: Claude Opus 5. This review was produced in isolation: the only file read was `spec_v0.8e.md`. No earlier spec version, prior review, test fixture, or implementation source informed it, so every claim below is derived from the v0.8e text alone. Where a finding depends on a fact outside the document, that is stated.

## Overall assessment

The specification is in strong shape. The hard parts — the unbounded division-level hierarchy with implicit singleton tails, the generalized parenthesis family and its exit re-encapsulation, resolution rebasing, and the separation of representative reads from resolution inference — are internally consistent under the checks I ran, and the worked examples I traced all reproduce. The core/domain boundary is drawn cleanly and the two appendix domains are complementary in a deliberate way, with `Digits` explicitly enumerating what it cannot reach.

The findings below are residual. Six are substantive (one is a leftover from an incomplete edit, one is a soundness gap in a stated bound, one is a probably-vacuous piece of API metadata, three are genuine gaps or errors that a conformance implementer would have to guess at). The rest are wording and tightening.

## Substantive findings

### F1. `Dense values` at _Expression syntax_ is an undefined leftover term

Line 1187 reads "Dense values and surviving atom layouts are combined according to _Atom layouts and value joins_." The word `dense` occurs exactly once in the whole document and is defined nowhere; the referenced section instead speaks of layout-neutral and non-layout-neutral values. This looks like a survivor of a removed concept, and it violates the project rule that a superseded framing should be removed rather than left in place.

Suggested fix: "Values and surviving atom layouts are combined according to _Atom layouts and value joins_."

### F2. The direct-structural-fraction bound does not secure the property it claims

_Number literals_ requires that, after the exact-rational lift and reduction to lowest terms, "the numerator and denominator must each be representable by `count_dtype`, and so must their product, so that count-relative conversion can be carried out in exact integer arithmetic."

The quantity that _Ratio-to-count conversion_ actually forms is not `a × b`. Step 1 says the exact rational product is `a × N / b`, "formed from those integers", where `N` is a division-unit count bounded only by `count_dtype`. Bounding `a × b` therefore says nothing about the intermediate `a × N`.

Concrete counterexample with the default `count_dtype = int64`: the fraction `3/4` gives `a = 3`, `b = 4`, `a × b = 12`, all comfortably representable, so the literal is accepted at compile time. Applied to a partition of `N = 8 × 10^18` atoms — itself representable — the exact product `a × N = 2.4 × 10^19` overflows `int64`, while the final result `6 × 10^18` passes step 3. An implementation that reads "exact integer arithmetic" as `count_dtype` arithmetic overflows on an input the spec accepted; an implementation that uses unbounded integers is fine but was never told to.

Note that a gcd-first reduction (`g = gcd(N, b)`, then `a × (N/g) / (b/g)`) does not rescue the stated bound either: its intermediate is bounded by roughly `offset × b`, not by `a × b`.

Suggested fix: pick one and say it. Either (a) state that the exact path is evaluated in unbounded-precision integers, in which case the `a × b` clause should be dropped or re-motivated on other grounds; or (b) specify the reduction algorithm and add the corresponding runtime representability requirement on its actual intermediate alongside step 3's requirement on the result.

### F3. `input_length_divisor` appears to be unconditionally `1`, and its two explanations conflict

_`compile_transformer`_ says the value "records only divisibility constraints on length that hold independently of the caller's attached division", and then that "A constraint on partition, segment, current-atom, or latent-atom counts does not contribute merely because its numeric argument is static". The `<#2` example makes this concrete: `#2` does not establish a divisor of 2, because a length-3 input can carry two atoms of entry counts 1 and 2.

Two paragraphs later, the spec says "The constraints that establish it come from statically known block and stride arguments". But block and stride arguments constrain the atom count, which is exactly the category the earlier paragraph excludes.

Scanning core for a construct that could establish a division-independent length constraint: blocking and striding constrain atom counts; resequence entry-count preservation is per-partition and depends on atoms' entry spans; piecewise marker ordering is in atom coordinates; `[(…)]` derives atoms from caller-supplied segments; generalized parentheses descend into caller-supplied latent structure. Every path bottoms out in caller-controlled division. As written, `input_length_divisor` therefore looks provably `1` for every transformer and permuter, which also makes the _Length summary_ row "division-independent length LCM" vacuous for those two APIs.

This may be intended — `assess_length` covers the real work, and the metadata may exist for API symmetry with the generator. But the text currently reads as though the value is sometimes interesting, and the justification paragraph contradicts the rule paragraph.

Suggested fix: either give one example of a source that establishes a divisor greater than `1` (which would also show which constraint category qualifies), or state plainly that only the generator's `length_divisor` can exceed `1` and rewrite the last paragraph of _`compile_transformer`_ accordingly. If the answer is the latter, the specialization-agreement argument in that paragraph becomes unnecessary and can go.

### F4. The omitted-binary-operand rule does not cover helper-definition or option right-hand sides

_Implicit-input reference_ permits omitting one operand "only when its result is immediately enclosed by a grouping operator, a vector-space wrap (closed or open, including the root wrap), or a piecewise slot". The trailing clause — "helper definitions preceding the expression do not break this immediacy" — addresses `{.x=K,+4}`, where the main expression is the enclosed thing. It does not say what happens inside a definition's own right-hand side.

So `{.x=+4}` has no stated status. The same question arises for a coord-assignment right-hand side (`{a_=+4}`, which independently fails the scalar-kind requirement but not on this rule) and for a delimiter-free semantic-option expression (`T:+4:`). The natural reading of "immediately enclosed" is that `=` intervenes and the form is invalid, requiring `{.x={+4}}` — but a reader can equally argue that the definition body is lexically inside the grouping.

This matters because _Implicit-input reference_ elsewhere treats helper right-hand sides as genuinely having an ambient input: the constructor section says "Helper-value definitions preceding a constructor in the same compound expression are checked at their definition sites under the constructor's unavailable-input rule", which presupposes that they normally do have one.

Suggested fix: add definition and assignment right-hand sides and option expressions to the enumeration, explicitly as permitted or as excluded.

### F5. The single-element resequence rule is stated only for point-index terms

_Resequencing_ says "A single-element resequence requires a trailing comma: `[1,]`, `[*,]`, or `[+,]`. Multi-element resequences are unambiguous." All three examples are point indices, where the disambiguation is real: `[1]` is an expression grouping around a value literal and `[*]`/`[+]` would be binary operators with both operands omitted.

A single slice term has no such competing parse — `0:3`, `:2`, and `:` cannot derive as expressions, since `:` is not an expression operator. So `[0:3]`, `[:2]`, and `[:]` should be unambiguous resequences, but the rule as written demands `[0:3,]`. The `(.4:.6,:.4,.6:)` example is multi-element and does not settle it.

Suggested fix: scope the rule to point-index terms — e.g. "A resequence whose sole term is a point index requires a trailing comma" — and state whether the trailing comma is additionally permitted there (`[0:3,]` valid or not).

### F6. Two examples in _Closed and open wraps_ use a coord letter that the surrounding space does not register

Line 190: "An open wrap in `s<a+ok<b` is invalid because the `ok` result would be recombined by `+`; one in `s<[a;1/2;ok<b]` is invalid because it would return through the closing grouping."

Per the notation convention in _Overview_, unmarked letters carry Color-domain meaning, and the active space at both occurrences of the leading `a` is `s`. The Color standard space registers `rgb`, `hsv`, and `htl` plus derived `c`; there is no `a` coord. Both examples are therefore invalid for an extra, unintended reason, which blunts the point each is making. (`ok<b` is fine — `b` is an OKLAB base coord.)

Suggested fix: `s<r+ok<b` and `s<[r;1/2;ok<b]`.

## Underspecification and wording

### G1. The recommended runtime-rotation idiom is not exact under `inexact_index_policy = error`

_Rotation_ recommends `x^{.k./C}` "to rotate by a runtime-computed number of atoms rather than a ratio". The argument is a nonliteral primary, so it takes the ordinary `value_dtype` path: `fl(k/N)` is formed, then multiplied by `N`. That product is generally not exactly integral, so under the `error` setting the idiom fails at runtime rather than rotating by `.k`. Under the default `allow` it works, because ties-to-even recovers `k` for practical magnitudes.

The spec is careful about exactly this distinction in _Number literals_ ("`^1/49` can use exact `1/49`, whereas `^{1/49}` and rotation by a helper whose value is `1/49` use the floating result"), so the omission here reads as an oversight rather than a decision. One clause at the idiom would close it.

Relatedly, _Inexact-index policy_ never cross-references the rounding admitted in _Numerical dtypes_. With a wide `count_dtype` and a narrow `value_dtype`, the `value_dtype` product can be exactly integral simply because float spacing there exceeds 1, so `error` silently accepts a rounded index. _Numerical dtypes_ is honest about this; the policy section should point at it, since `error` otherwise reads as a guarantee of exactness.

### G2. The call-site ID contract's stated rationale is stronger than the contract

_Surface syntax_ requires an explicit ID to be "exactly representable by `value_dtype`, so that distinct written IDs stay distinct". Float exactness does not deliver that conclusion, because the value is produced by ordinary domain evaluation first: in Digits, `4'` and `6` are distinct written IDs that both evaluate to `6`. The requirement is still worth having; the justification should be narrowed to what it actually buys (no two IDs collide through float rounding).

### G3. RNG key derivation is silent on multiple draws at one call site

_Core and domain random behavior_ explains how distinct division units get distinct keys, suggesting derivation from the unit's starting entry index. It does not address multiple independent draws at a single call site within one unit: `[*,*,+,+]` carries one call-site ID and makes four draws in the same partition, and the suggested derivation does not distinguish them. Independence is declared in _Resequencing_ and the algorithm is implementation-defined, so nothing is unsound — but the derivation paragraph would be more useful if it said term position also participates.

### G4. Helper binary operators are less specified than the other two helper forms

_Helper syntax_ gives the form `.l.op.r=expr` and the precedence-inheritance rule, but never says what the body's implicit-input reference resolves to. By analogy with _Input lineage_ ("Both operands of a binary operator receive the same incoming input") it should be that shared incoming input, but this is inference. The section also never says whether a helper operator may declare semantic-option or level rows; the declaration forms suggest not, and _Expression syntax_ shows only `A.+B` at call sites, but an explicit "helper binary operators declare no option or level rows" would settle it.

### G5. `=` right-hand-side termination needs a nesting qualifier

_Operator precedence_ says a definition or assignment right-hand side "ends at the next `,` or `;`, or at the closing delimiter of the enclosing construct." Read literally, `{.x=y[0,1,]}` terminates at the resequence's first comma. The intended reading is clearly "the next `,` or `;` at the same nesting depth"; adding those five words removes the misreading.

### G6. `atomless` implies `entry-empty`, and the spec would benefit from saying so

_Array division_ says "Atomlessness is distinct from entry-emptiness", which reads as two-way independence. One direction is real (an entry-empty unit may contain explicit entry-empty atoms), but the other is not: since "Children subdivide their parent's entry span in order", a unit with entries must have at least one atom, so atomless implies entry-empty. Several rules turn on this — the atomless cases in _Blocking and striding_, the `[(…)]` exit rule, and the default-division statement for empty arrays — and stating the implication once would let those read as consequences rather than as separate stipulations.

### G7. The aggregator's entry-empty case is described in the wrong currency

_Entry-empty division units_ and _Arity and input replacement_ both say a sum-like aggregator "receives from an entry-empty sampling unit the sum of no entries, which is `0`". But an aggregator consumes one representative per non-entry-empty unit, not entries, so "the sum of no entries" mixes levels. The Color table's phrasing — "with entry-empty units contributing `0`" — is exact; the other two occurrences should match it.

### G8. The piecewise body's alternation is shown but not stated as a rule

_Piecewise_ gives the schema `expr_0 ; n_1 ; expr_1 ; … ; n_k ; expr_k`, from which it follows that a body has an even number of `;` and cannot end with a marker. Neither consequence is stated, so `[a;b;c;d]` has no explicit disposition. A one-sentence rule ("a piecewise body has an odd number of components; even positions are slots and odd positions are markers") would make the invalid forms directly checkable.

### G9. _Overview_ overstates what flowing values carry

_Overview_ says the values that flow "as inputs, intermediates, and outputs are self-contained values carrying a vector space tag, per-entry base-coordinate data, and array division data." Intermediates are frequently scalar, and _Expression syntax_ says "a scalar result has no vector-space tag". The sentence is describing vector arrays specifically; a qualifier would keep it accurate as an overview of all intermediates.

### G10. Two small wording items

_Constructor coord assignment_ says "Every exact constructor target may appear only once." The word `exact` earns its keep in the updater section, where it distinguishes `a_` from `a__`; in the constructor case, where all targets are bare, it reads as an unexplained qualification.

_Values, resolution, uniformity, and reads_ opens "The term **value** means an ordered array of either a **vector** or a **scalar**." The array is of vectors or of scalars, not of "a vector or a scalar".

### G11. One redundant branch in `W`

The Color `W` endpoint table lists `W(x) = 0 if r=0 and t=0` alongside `sign(t)*(1-2*abs(t)) if r=0 and t!=0`. With `sign(0) = 0` the second formula already yields `0` at `t = 0`, so the first case is redundant. Keep it only if `sign(0)` is deliberately left undefined; otherwise it can be folded in.

## What I checked and found sound

Recording this so the findings above can be read as the residue of a full pass rather than a sample.

Structural and semantic traces:

- Every worked generalized-parenthesis example reproduces: `((@))`, `((#1))`, the `((;1;@))` piecewise, and the `((2,1,0))` resequence all yield the printed results under the entry, body, and exit rules as written, including the deliberately non-congruent `((#1))` outcome.
- The depth-selection rule resolves its own examples correctly: `(((E)))` as `P_3`, `((E)+F)` as an outer `P_1`, and `((((E))+F))` as an outer `P_2` containing `P_2(E)`.
- The square/parenthesis case analysis is complete and consistent. `[(E)]` and `[((E)F)]` have two complete parses and are tie-broken to atomizing; `[((E))]` and deeper have two complete parses and are rejected; `[((E))F]`, `[((E))+F]`, and `[((A))+((B))]` admit only the ordinary-square parse because the atomizing form cannot balance; the brace escapes behave as claimed.
- The level-composition claim in _Generalized parenthesis grouping_ checks out arithmetically: a depth-`b` grouping on a depth-`a` body exposes outer level `2-a-b`, which is what direct depth `a+b-1` exposes, and the stated caveat about an intervening segmentation change is the right caveat.
- Blocking and striding are self-consistent: `#n` and `$/n` produce blocks of `n`, `#/n` and `$n` produce `n` blocks, and the single divisibility requirement covers all four forms and both derived `k` values.
- The interblock equivalences `#~n ≡ #n[(~)]` and `#@n ≡ #n[(@)]` produce the described behavior under the `[(…)]` entry and exit rules.
- `[!a]` and `(!a)` correctly differ in whether sort's tie segments survive, which is a good implicit test of the two exit rules.
- Rotation's helper examples are right: `{.R=^4,x.R}` rotates by four because the literal survives expansion, and `{.x=4,x^.x}` rotates by zero because `offset(4, N) = 4N ≡ 0 (mod N)`.
- The tagged-array examples are consistent: the two-partition/three-segment/five-atom stack parses as described, and the entry-empty ladder `[({})]` through `[({{{}}})]` is pairwise distinct under the implicit-tail rule.
- The option-row rules are consistent across their three statements: a zero-character row supplies no slots, `n` commas supply `n+1` slots, and the `I:;;0:` versus `T:;;0:` contrast follows from the "no corresponding slot takes the declared default" rule rather than contradicting it.
- The three policies' compile-time/runtime split, the explicit-sampling bypass (`P` versus `P:;;0,2:`), and the interaction between resolution and representative-read level are mutually consistent.
- Permuter implies Transformer as claimed, and the NaN-output caveat holds because the compile-time proof is scoped to nonempty outputs.
- Digits' self-imposed limits are accurate. In particular, the claim that Digits cannot spell `-inf` survives checking: `1/0'` under the `(10-x) mod 10` binding gives `nan`, not `-inf`.

Domain formulas (checked against standard published definitions, which is the one place this review draws on outside knowledge):

- The OKLAB forward and inverse matrices and the `cbrt`/cube steps match the standard constants to all printed digits.
- The sRGB transfer function thresholds, coefficients, and the stated negative-value extension are correct and mutually inverse on the linear branch.
- The HSV and HSL forward and inverse formulas, the sector construction, and the achromatic bypasses are correct.
- The `h`-update-compatibility claim between `hsv` and `htl` verifies: both inverses reconstruct the same chroma and the same additive offset `m`, so an `h`-only assignment agrees across the two systems.
- `W` is continuous at `abs(t) = r/2` (both branches give `1`), and the `r=1, t=-1/2` endpoint value of `0` is the correct limit of the `r<1` falling branch rather than the `2t` value.
- `K`, `J`, and `O` agree with their `numpy` characterizations at `N=0`, `N=1`, and general `N`.
- The Sten multiplier pair and the worked round trip are correct, and `gcd(7, 1000) = 1` supports the bijection claim.

Mechanical checks over the file:

- All Markdown tables are column-aligned in the Prettier style; no trailing whitespace; no hard-wrapped paragraphs.
- No `TODO`/`TBD`/`FIXME` markers; the postfix-negation symbol is never called a "prime"; `dense` is the only orphaned term (F1).

## Suggested edit order

F1 and F6 are one-line corrections. F3 and F5 need a decision but not new machinery. F2 and F4 need a small normative addition. Everything in the G list can ride along with whichever of those touches the same section.
