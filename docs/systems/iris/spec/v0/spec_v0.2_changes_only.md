---
title: Iris Language Specification - addendum to v0.1
version: 0.2
status: stable
---

# Iris Language Specification - addendum to v0.1

## Language features

- Make functions call postfix everywhere the original prefix syntax is used.
  - Negation and options syntax don't change, i.e. it would still look like `'F:0:`.
  - Even number literals for scaling are applied postfix.
  - Coordinate extraction now acts like a function.
  - Value expressions and operation expressions mostly collapse in their differences: value expressions merely have a value seed at the far left.
    - This makes the transform syntax no longer useful.
    - But we will still use the postfix `{}` construct, only this time inside it will be operation expression, not value expression.
      - It is distinguished from postfix `[]` and postfix `()` by transparently letting the same segmentation state inside and leaving the segmentation state as is on exit.
        - It also supports piecewise syntax: the piecewise markers further refine the input segmentation on entry.
    - In cases like `x^34`, if it is meant that `x` rotates by 3 and then scales by 4, `\` is needed to separate the number literals like `x^3\4`.
- No longer support the `?` family of constructs.
- Expand usage of `[]` and `()` and reconfigure `{}`:
  - Make coord assignments and coord overrides possible in `[]` and `()`, not just `{}`.
  - Make helper definitions possible in both `[]` and `()`, not just `{}`.
  - Make `!` also able to take in `[]` wrapped and `()` wrapped expressions.
  - Make piecewise syntax directly possible in `()`.
  - Value expressions still can only use `{}`. Value expressions cannot act in a postfix context anymore.
  - `{}` additionally acts as a segmentation-transparent postfix grouping operator now.
  - When operations don't care about segmentation, it's not clear which to pick. Fast rule: use `{}` by default, unless you care about the segmentation behavior.
- `!` semantics:
  - `!` acts closer to a binary operator since the right argument can represent any value.
    - Syntactically, it is still a postfix expression, so it binds tightly and grouping must be used to gather the right side if needed.
  - Another main differentiator between it and a binary operator is that if the right argument is an expression contained in a postfix grouping operator, that operation expression is meant to be evaluated on the value of the left argument, instead of distributed out to a previous value.
  - We will no longer allow the `!abc`-distributing-as-`!a!b!c` syntax anymore.
- Array-subarray-segmentation (**array division**) model overhaul.
  - The intended semantics remain the same, but we change the technical wording.
  - There are three levels of breaking arrays into parts: the whole, subarrays, then segments.
  - The way an array breaks into subarrays is called the **individuation**.
  - The way each subarray breaks into segmentations is called **segmentation**.
  - Operations are run independently over subarrays. Operation behaviors on segments vary.
  - Value shapes are described at the individuation level, since operations are separately done at that level. This means that places taking in single scalar values can take in a different scalar value for each subarray.
  - `()` refines individuation:
    - On entry, it turns segments into subarrays. It also further individuates the subarrays according to the piecewise syntax inside.
    - On exit, it undoes, all the subarray refinement, but keeps the refinements down to the segmentation level defined inside as segmentation.
  - `[]` forgets the segmentation:
    - On entry, it ignores input segmentation, and further individuates the subarrays according to the piecewise syntax inside.
    - On exit, it undoes the subarray refinement but keeps that piecewise defined refinement as segmentation instead.
  - `{}` lets array division state pass through:
    - On entry, it further individuates the subarrays according to the piecewise syntax inside.
    - On exit, it converts the subarray refinement to segmentation keeps all further segmentation inside.
  - Concatenation using `_` joins separately defined subarrays.
  - This new way of stating the array division makes it easier to be explicit about how we refer to array values.
  - In writing a new version of the spec, care must be taken to translate appropriate uses of "array" in the previous spec to "subarray".
- RNG mechanics:
  - Each array entry should get a different RNG key based on its own index _in the whole array_, so values generated across subarrays are different.
- Section on RNG should go in appendix as it's entirely domain specified, not part of the core language.
- Complete the "Domain binding" section in the v0.1 spec.
  - Explain in an early preamble section that examples throughout the spec use the builtin Color domain
- Allow `[()]` segment-item based value and operation expressions - apply as using only one value or operation over each segment within a subarray.
- There is a slight gotcha: piecewise and concatenation cause different behavior depending on if used in value or operation context. Document this somewhere.
- What do binary ops do to array division? Good question. The v0.1 spec has many of the array division behavior for operations unspecified. Systematically make a table of all places where array division behavior needs to be made clear. Prefill it out with what is already in the v0.1 spec. Since only the grouping operators change the array division at the subarray individuation, we can simplify this table by only listing behavior on segmentation. The spec author will fill out the table by hand later.
- `{}` defines a single vector value set to the default vector value of the vector space.
- Number literal revamp:
  - Number literals (possibly negated) now have dual roles as 0-ary constants and as 1-ary scaling functions.
  - If it is used without being applied to anything to its immediate left, it is a constant referring to the value represented by the number, whether the context is value or operation.
  - If it is applied in a postfix manner to a term to its left, it acts as a 1-ary scaling function.
- To aid the number literal revamp, we have the following changes to the Color domain function registry:
  - What used to be `K` will now not be assigned to any letter.
  - What used to be `I` will now be assigned to the letter `K`.
  - `I` will be assigned as the identity function.
    - This allows us to specify scalar scaling again, e.g. via `{something}[I5]`.
- Empty string implicitly refers to the input value to the operation, when the parsing is clear.
  - e.g. in `something{.x=,H.x}`, `.x` is a named reference to the value calculated just as the `{}` block is entered.
  - e.g. `{+4}` is a operation that adds 4 to the input.

## Spec document writing

- Look at the existing bolded terms defined in the spec. These are standardized words with set meaning within the Iris language definition. Consider whether some other words can be standardized to more efficiently communicate the language features.
  - Other terms/concepts to consider:
    - "identifier"
    - "number"/"literal"
    - "negation"
    - "function"
    - value shapes: "array of" vs "single"
    - "body" or "expression"
      - especially relating to piecewise syntax
      - tentative: "body" can refer to the body within a grouping expression, or a definition body (the right-hand side of a definition).
    - "wrapper"
    - "context" and "nesting"
      - "surrounding" context? "inherited" context? "nested" context?
      - "child" context? "ancestor" context? "parent" context?
    - "transform" is still useful as a concept even though transform blocks are no longer.
      - Maybe replace the term "operation ..." with "transform ..."? Possibly not though. Consider this.
    - an Iris "program" or "source" or "code"?
- Using numbered sections and listings has made it really hard to move parts around. In the next spec, do not use numbered listings anywhere - use name only.
- Also, having coded section references (with §) is hard to track and maintain. I imagine it will remain hard to track and maintain even without numbered sections. Think of a way to handle this. We can possibly go without these section references, and instead allow the user to understand the spec by just searching for keywords.
