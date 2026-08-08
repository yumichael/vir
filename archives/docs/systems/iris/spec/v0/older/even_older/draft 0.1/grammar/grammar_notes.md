# Grammar notes

Companion to `color_array_dsl.lark`. Explains the design choices in that file, the parser strategy, and what is deliberately deferred to post-parse semantic analysis.

## Why Lark + Earley

The DSL is heavily context-sensitive:
- `{...}` can be a coord set, a helper block, a transform body, a concat segment, a grouping, or a linear-combination sort key.
- `[...]` can be a piecewise block, a sequencing list, a trivial-whole reorder, an interval literal, or a unified-op grouping.
- `(...)` can be per-segment apply, sequencing, piecewise shorthand, or an unambiguous grouping.
- `'` is a negation prefix that composes with keys, functions, literals, rotation amounts, and length slots — each with slightly different semantics.

An LALR(1) grammar would require lexer state or mode stacks to disambiguate. Lark's **Earley** parser handles ambiguous grammars natively and produces a parse forest; we walk the forest in a post-parse pass and pick the semantically correct interpretation. During development you can run with `ambiguity='explicit'` to audit every ambiguity; for production, `ambiguity='resolve'` + semantic pass suffices.

Performance is not a concern at parse time: DSL strings are small.

## How to read the grammar

Rules are grouped top-down:
1. **Top level** — `start`, `prelude`, `top_expression`.
2. **Color-level expression** — binary-operator precedence layers from `concat_level` (lowest) to `pow_level` (highest), feeding into `color_term`, then `color_unit`.
3. **Color values** — what can stand as the "value slot" of a unit: literals, zero-ary functions, colorspace wrappers, brace blocks, helper refs, transform input refs, interval literals.
4. **Brace content** — the four-way ambiguous inside of `{...}`: coord-assignments, helper+body, concat-segment, grouping.
5. **Colorspace wrapping** — `name<...>`.
6. **Postfix ops** — the reorder and generation sublanguage operators that attach to the right of a value.
7. **Coord-level expression** — parallel precedence layers to color level but with restricted atoms. Used inside coord assignments, helper assigns at coord level, and `!{...}` linear combinations.
8. **Literals and tokens** — numeric literal tokens and single-char terminals.

The Earley parser will happily produce multiple parse trees for genuine ambiguity. Labeled alternatives (`-> alt_name`) make post-parse selection easy: each ambiguous node carries the alt_name of its candidate interpretations.

## What is deferred to post-parse semantic analysis

These are intentionally not expressed in the grammar; a semantic pass enforces them:

### S1. `{...}` interpretation selection
The grammar admits four interpretations of `brace_value`. The semantic pass picks:
- **Coord set** if every top-level child is a `coord_assign`.
- **Helper block** if the first children are `helper_assign`s followed optionally by a final expression.
- **Concat segment** if the content is `expr ; length_spec` with a valid length token.
- **Grouping** otherwise.
Transform body is handled as a separate rule (`transform_body`) invoked where the brace appears in postfix position.

### S2. `postfix_op` validity per context
Not every postfix op is valid in every context:
- `sort_key_op` at coord level can only use specific forms (no broadcasting).
- `sequencing_op` changes length — forbidden in contexts that require length preservation (element-wise binary combining when siblings are computed).
- `transform_body_op` requires at least one `?` reference or coord-redef per D18.

### S3. Coord system membership
Coord assignments must use letters from exactly one registered triple in the current colorspace (per J3 answer). Semantic pass validates.

### S4. DAG order among coord assignments and helper vars
Left-to-right order must be a topological order of the dependency DAG (per D8). Semantic pass runs a cycle check.

### S5. Length divisibility constraints
Each node carries a length modulus; parent nodes take LCM. At the top, we produce `length_base` attached to the compiled function (per C15 answer and N5 proposal).

### S6. Transform input depth validity
`?`, `??`, `?N` are legal only as many levels deep as there are enclosing transforms. Semantic pass tracks depth.

### S7. Colorspace registration
The `COLORSPACE_NAME` token is any lowercase identifier. Semantic pass validates against the registered colorspace set.

### S8. Custom operator / function registration and arity classification
Letters are claimed by the registry as 0-ary or 1-ary (per L4). Prelude defs register within a scope. Semantic pass resolves.

### S9. Stable-sort and intergroup reorder semantics
The grammar only says "a sort operator happened." The semantics of stable sort, intergroup reversal, etc., are enforced by the emitter.

## Known ambiguities and how they resolve

### A1. `brace_value` four-way alternatives
See S1.

### A2. `sequencing_op` vs `trivial_bracket_op` vs `piecewise_op`
Inside `[...]`, content shape determines the interpretation:
- Commas with numeric/slice items → sequencing.
- Semicolons at the top level → piecewise.
- A single color expression with no `,` or `;` → trivial bracket (piecewise with one segment).

Earley produces all three; the semantic layer prefers in the listed order when content is unambiguous, and errors when genuinely ambiguous.

### A3. `(...)` vs `sequencing_op` vs `piecewise_op`
Same resolution rules as A2 applied to parentheses.

### A4. `interval_literal` vs `sequencing_op`
Interval literals use `::` as their separator which is not legal in sequencing. If `::` appears, only `interval_literal` matches.

### A5. `DOT` in tokens
`DOT` appears as:
- Prefix on helper vars (`.x`)
- Prefix on prelude defs (`.F`, `.+`)
- Marker in rotation (`^.5`) and boundary (`;.5;`)
- Leading-dropped-zero decimal (`.5`)

The grammar uses `DECIMAL_LITERAL` as a single token for `.5`-form decimals (priority 2 over INT at priority 1). This means `.5` is always a decimal, never `.` + `5`.

### A6. `'` chaining
`'` always binds tightly and most often composes at most once. The grammar allows a single `APOS` in each place it appears. Per C9 answer, `''S` is invalid — enforced by having `APOS?` (0 or 1), not `APOS*`.

### A7. `F:a,b;c,d:` option vs piecewise `;`
The `:...:` wrapping of options disambiguates: inside `option_content`, `;` is a row separator, not a piecewise marker. The grammar encodes this by structuring `option_content` with its own `option_row (SEMI option_row)*` rule reachable only inside `:...:`.

### A8. `VAR_LETTER` vs `LOWER_LETTER`
They share the same token pool. The grammar uses `LOWER_LETTER` for coord letters and `VAR_LETTER` for dot-var names; at the token level they are identical. This is fine because context determines meaning.

## Tokens open to extension

To allow the modular architecture (L3), these tokens should be overridable:
- `FUNC_LETTER` — which capital letters map to which arity.
- `LOWER_LETTER` — which lowercase letters are sort keys in the current colorspace.
- `COLORSPACE_NAME` — which names are registered colorspaces.

In practice the grammar accepts any letter in these classes; the semantic pass is the gatekeeper.

## Pending questions that affect the grammar

Answers to these change token literals in the grammar but not structure:

- **M1 — prelude marker:** change `"?<"` to `"%<"` if approved.
- **M2 — chain ops:** change `SLASH: "\\"` → `">"` and `DSLASH: "\\\\"` → `">>"`.
- **M3 — self-sort:** change `SELF_SORT: "1"` → `SELF_SORT: "."` (and the `sort_key` production).
- **M4 — option row sep:** change `SEMI` inside `option_content` to `|`.
- **K3 — `?N` accessor:** already encoded; `?` + digits is the indexed form, bare `?+` is the double form. If you choose K3 option B (drop double-`?`), remove `DOUBLE_QQ`.

## Parser setup sketch (Python)

```python
from lark import Lark

parser = Lark.open(
    "color_array_dsl.lark",
    start="start",
    parser="earley",
    ambiguity="resolve",   # switch to "explicit" to audit forests
    keep_all_tokens=False,
    propagate_positions=True,
)

tree = parser.parse(source.replace(" ", "").replace("\t", "").replace("\n", ""))
# then run SemanticPass(registry).visit(tree) → IR
```

## Things you might reasonably want me to change after reading

- Collapse `trivial_bracket_op` into `piecewise_op` (already a strict subset).
- Promote `per_segment_op` out of `postfix_op` and into its own grammar path — currently it just uses `pw_paren`.
- Add explicit `coord_level_expression` as a first-class entry point for cases where the semantic layer needs to parse a fragment in coord mode only.
- Split the grammar into multiple `%import`ed files once stable — one for tokens, one for reorder postfix, one for generation, one for top-level. Kept single-file for now for ease of review.
