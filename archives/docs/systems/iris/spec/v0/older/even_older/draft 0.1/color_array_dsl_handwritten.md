# Color array generation and ordering DSL

I want to implement a DSL for generating a numpy array of colors represented as arrays of float.
There are three major components to the color language.

1. One is the array reordering component. This is a standalone sublanguage purely for reordering an array of opaque items.
2. There is also a language for generating a new array of colors and also transforming an existing array.
3. Finally, the language supports switching between colorspaces so that the same symbols can mean different things under different colorspaces.

The language has layers, consisting of language fundamentals, built-in constructs, and domain constructs. Domain constructs define data specific operations on the array and can be easily swapped out for alternate definitions or extended. In contrast, built-in constructs have more fixed meaning, although they should still be easily reconfigured due to the desired modularity of the entire program. The language fundamentals build the very foundations of the language and will probably be difficult to change. It may be hard to separate language fundamental concepts from built-in constructs entirely.

There are some parts of the language that I want to only tentatively define because I am not sure how well they will interact with possible future extensions. I will note that down when I mention them.

Whitespace is not allowed in this language. Usually the user will write the DSL with whitespace but when the DSL string is fed to a compiler the whitespace will be stripped. Any whitespace written in DSL examples are for visual aid purpose only.

## Reordering language

### Order stem

#### Keys

Lowercase alphabetical characters denote a certain predefined ordering on the colors. What order each key defines on the items in the array is the only domain construct in the array reordering language - the rest all are language built-in.

Lowercase letters define a key and we order in increasing order on that key. If we prefix a lowercase letter with `'`, we get that same key but ordered in the reverse way. In fact `'` is a very tightly binding unary negation marker, so `'a` means order by negative `a`, ascending.

`!` begins a sort key operation. `!` applies to each consecutive lowercase letter or `'`-prefixed lowercase letter after it automatically, so `!ab'c` is the same as `!a!b!'c`.

We also have special orders {empty string}, `@`, and `~`. {empty string}, i.e. if the basic order key is missing, means the original order, `@` means the opposite of original order, and `~` means to randomly permute. These don't need to be prefixed by `!`.

Sorting by keys is meant to be stable, i.e. in the case of tied elements the preexisting order is kept.

Let's have an example.
Let's say the values of our colors is just 1 dimension consisting of numbers between 0 and 999 inclusive.
Let `a`, `b`, `c` denote ascending orders on the hundreds, tens, and ones digit places, respectively.
Then the string `!ab` means to first sort the input array by the hundreds place, then sort each segment of ties by the tens place, and stably keep the original order among remaining ties.
So [539, 299, 029, 295, 033, 011, 999] becomes [011, 029, 033, 299, 295, 539, 999]. Note in particular that 299 comes before 295 because they tie by the `ab` order so they comes in the original order.
If we attach `~` at the end instead, we would have all the other numbers ordered the same way but 299 and 295 could be swapped.

#### Linear combinations

We can have linear combinations of order keys.

For example, `!{5a+1/3b}` is a valid order. The `{...}` construct needs to be prefixed by the `!` immediately to its left.

In the expression defining the linear combination, multiplication is represented using juxtaposition without a symbol, and the numbers can be integer, decimal float, or a fraction like `m/n`. The `/` in a fraction literal binds as tightly as the `.` in a decimal.

All sort keys are float, so integer coefficients should be converted to float.

What is explained so far is actually only a subset of the syntax available for defining a dimension's value. We will expand on this syntax in the color generation section. The entirety of the value definition syntax defined later can be used inside `!{...}` to define a dimension on which to sort on.

### Grouping and associativity

#### Associativity

All operators we see in the reordering DSL associate left to right. Some operators are parameterized, and their parameters go to the right, so attaching the parameters to the operators associates tighter and breaks the left to right order, but then once the operators are fully parameterized they all associate left to right.

#### Grouping

At at any point we have an ordering, there is a record of

1. The extent of the array being ordered, which is a subarray.
2. A segmentation of the subarray into groups.

Reading left to right, before we read the order string, the input order as given is considered to have the entire subarray being ordered as one segment.

If we are applying the order string to the entire array, the subarray being ordered is the entire array. As we apply order stem keys, the segmentation of the subarray into groups is done by considering all items that have tied keys for each key so far as one group. Later we will also see operators that change the segmentation of the subarray.

We can have a different way of applying the reorderings using `()`. For example, for `!a(!bc)`, we proceed as follows.

- First order by `a`. Segments are groups of items where the `a` key is the same.
- Then for `(!bc)`, we will apply the `bc` to each segment of the existing order before this part, on the left side. For each segment defined by `a`, consider that segment as the entire subarray being reordered. Then order each subarray by `b`, then order those tied by `b` by `c`.

Note that for order stems, all the attachment operator is associative, and `()` does not change the meaning of applying a reorder key. I.e. `!abc` = `(!a)(!b)(!c)` = `((!a)(!b))(!c)` = `(!a)((!b)(!c))`. However, we will see later that `()` has meaning when wrapping more complex reordering operations.

### Operators

Operators, once fully parameterized, apply a reorder on the order to the left of it.

#### Blocking

`#n` where `n` is replaced by a positive integer > 1 is an operator. This operator ignores the segments on the existing order, and redefines the segments to be blocks of `n` items. This is only supported for `n` dividing the subarray being sorted length.

`#/n` is also an operator. This means the same thing as `#m` where m\*n = subarray length.

#### Stride

`$n` where `n` is replaced by a positive integer > 1 is an operator.
Using Python slice notation (not part of my DSL!), it means at first we take `order[0::n]`, then concatenate by `order[1::n]`, then `order[2::n]`, until we get through all the elements.
The recorded segments after performing this operation are each `order[i::n]`.
This is only supported for `n` dividing the count of the elements being ordered.

`$/n` is also an operator. This means the same thing as `$m` where m\*n = subarray length.

#### Special segments reordering

For `#n`, `#/n`, `$n`, `$/n`, we can have intergroup reordering.

`#~n`, `#~/n`, `$~n`, `$~/n` define intergroup shuffling.
This means that in the resulting order, the segment groups are shuffled (but the order within each group remains the same).

`#@n`, `#@/n`, `$@n`, `$@/n` define intergroup reversing.
This means that in the resulting order, the segment groups order is reversed (but the order within each group remains the same).

Note that intragroup reordering can be naturally defined by appending the intragroup order after these operators. E.g. `#~/3~` means segment into 3 blocks and shuffle both the blocks and within each block.

We can use `[(...)]` to enclose a definition for reordering segments. Note that for segments, order stem keys do not have an obvious meaning, since the items we are reordering are themselves subarrays. However, `~` and `@` still make sense, so we have for example `#~2` = `#2[(~)]`

#### Resequencing

We have a notation for creating a new sequence out of the existing subarray.

First, we look at the syntax for forming a new sequence out of a sequence of items. We call it **resequencing**. Here is a resequence on the items being sampled: `3,1,2,0`. It means put the fourth item first, then the second item, then the third item, then the first item. Items can be repeated, e.g. `1,1`. And we can also support taking random items, like `*,*,*` means take three random items with replacement and `+,+,+` means take three random items without replacement. And we can also have slicing notation (with Python semantics), e.g. `:5,2:3` means `0,1,2,3,4,2`. Slicing notation can use decimals or fractions, in which case the endpoints are calculated to be the ratio times the number of items in the original sequence, which must come out to an integer index. Negative indices can also be used in the same way as in Python, and even works for decimal or fraction indices.

We need to wrap the resequencing syntax in one of three types of delimiters.

- `[...]` means to apply resequencing to individual elements on the entire subarray this operation acts on
- `(...)` means to apply resequencing on each individual segment in the subarray this operation acts on, with each item being the elements of the subarray
- `[(...)]` means to apply resequencing on the entire subarray, but the items being resequenced are segments themselves.

Note that the resequencing operation may alter the length of the input subarray. This blurs the line between reordering and generation. In a strictly reordering context, only resequencing operations known to produce a permutation of the input subarray are allowed, e.g. `[(@)]`, `(1/2:,:1/2)`, etc.

#### Piecewise segmentation operator

We can use this syntax `outerorder[innerorder0;n1;innerorder1;n2;...;nk;innerorderk]` to reorder a given order outerorder by reordering using the innerorders on newly defined consecutive segments of the outerorder. Note outerorder and innerorders are only placeholder text, they cannot be used literally as part of my DSL.

For example, take `!a[!b;5;!'b]`. This means to start with order `a`, then reorder the slice `[:5]` by `b`, and reorder the slice `[5:]` by `'b`.

The numbers indicating the segment places can also be floats expressed using decimal notation or ratios of the form `m/n` as long as they represent values strictly in (0, 1). For now these rational numbers when multiplied by the entire subarray length must be a whole integer. And if using decimal notation, the leading `0` before the `.` must be omitted.

Having any suborder in a segment slot is optional, so orders like `[!a;10;!b]` and `!a[;10;!b]` make sense. The first example illustrative for when e.g. we want to do `!a[!b;1/2;!c]` vs `!a([!b;1/2;!c])`, which are not the same. More on this later.

After this operator the recorded segments are exactly the segments defined inside the `[]`. So note that the `[(...)]` syntax works with this operator, e.g. `!a[!b;1/3;!c][(@)]` makes sense, meaning to move the first one third of the subarray after the last two thirds.

**Tentative**

I have ideas for these syntax shortcuts:

- `!a[!b;/3]`, which is the same as `!a[!b;1/3;!b;2/3;!b]`, or even `!a#/3!b`.
- `!a[!b;(1/4,1/2)]`, which is the same as `!a[!b;1/4;!b;1/2;!b]`.
  But do not want to commit to them because they might overcomplicate the language without much benefit, and it's not clear to me the segmentation information should come after the suborder or before.

#### Rotation

`^n` where `n` is an integer means to rotate `n` places to the left over the entire subarray, ignoring segmentation.

`^m/n` where `m` and `n` are integers and `m/n` defines a fraction in the range (0, 1) means to rotate left by m/n\*(subarray length) places over the entire subarray.

Also we can have `^.f` where `.f` is a decimal in the range (0, 1) with the leading 0 removed, meaning the same thing as if the decimal were a ratio.

We can add `'` after the `^` in front of the number to mean rotating to the right.

### Grouping and associativity, revisited

With the operators `#`, `$`, `^`, and `[]`, the reordering is done on the entire subarray passed to it, without regard to the segmentation of the existing subarray. As mentioned before, we can instead make these operators act separately on each segment of the subarray passed from before by using `()`. For example, `a(#/2~)` means to order by `a`, then apply `#/2~` individually to each tied `a` segment.

With the other reordering operators `@`, `~`, and `!...`, the operator is applied separately to each segment. We can also use a trivial `[]` to apply a suborder to the entire subarray being passed in. We have `!a[!b]` being valid. Note that this has the exact same meaning as `!ba`, since sorting by `b` stably after `a` is the same as sorting by `a` then sorting tied groups by `b`. Also note we can do `!ab[@]`, which means `!'a'b@` or `@[!'a'b]`.

Note that `order[seg0;n;seg1]` is different from `order([seg0;n;seg1])`. We actually allow for the second to be simplified as `order(seg0;n;seg1)`.

## Color generation and transformation

The syntax that allows us to create new arrays of colors is tightly integrated into the language. Many of the constructs have standard and obvious meaning, so they won't be expanded on in detail. For see the full feature set, see the section below on the language constructs library.

There are two representation levels afforded by `{}`. One is the coordinate level, which works to independently define separate coordinate arrays of the color array being defined inside the `{}`. The other is the color level where each item being worked with at the level represent color arrays (i.e. arrays of vectors).

The array transformation and combination operations syntax is mostly shared between the coordinate level and the color level. We will introduce elements of the syntax, then describe how they are combined, then add on coordinate level and color level specific syntaxes.

### Shared array generation syntaxes

#### Number literals

Number literals come in the form of integers, decimals, and fracions. They are denoted like `45`, `3.44`, or `1/2`. Parsing them into these forms takes the highest precedence. They represent a constant array consisting all of their corresponding floating point value. To avoid ambiguity with another syntax, a number ending in a `.` is not allowed. If the number is a decimal in the range (0, 1), dropping the leading 0 in front of the `.` is encouraged but not enforced.

Number literals can also be prefixed by `'` to denote the negative of that literal. `'` binds tightly as part of the literal, so much so that you should not even think of it as an operator but as part of the number literal syntax.

#### Functions

A single capital letter denotes a function. For example, `Z` is a 0-ary function that denotes filling the entire array in with values independently taken from the standard normal distribution. Functions may be either fixed 0-aray or 1-ary. They bind tightly and their application requires no parentheses, although parentheses can be used to change the order of operations of operators as necessary. As an example, `SZ` means take the componentwise sine of an array of random numbers sampled from the standard normal distribution.

Number literals are actually a special case in that they can act as both 0-ary functions and 1-ary functions. When acting as a 1-ary function they denote scaling. So `1/2SZ+1/2` denotes `SZ` but the output is shifted to be in the [0, 1] range.

Functions can be prefixed by `'` to mean that function but the output is negated.

Functions can have optional options, which looks like this: `F:op00,op01;op10,op11:`. The option values form a matrix, with minor indices being separated by `,` and major indices separated by `;`, all surrounded by `:...:`. The option values can only be literal numeral values for now. To specify only the second row of options, we do this: `F:;op10,op11:`.

#### Intervals

`[a::b]`, `[a::b)`, `(a::b]`, `(a::b)` denote values taken from linearly spaced intervals between `a` to `b`, increasingly if `a` < `b` or decreasingly if `a` > `b`. The open-closedness of the intervals have these semantics:

- For `[a::b]`, the endpoints are included, so the result is the same as the NumPy `np.linspace(a, b)` when `a` < `b`.
- For `[a::b)`, the open endpoint is not included, so the result is the same as the Numpy `np.linspace(a, b, endpoint=False)` when `a` < `b`.
- For `(a::b]`, it's similar to `[c::d)` but it's the left endpoint that's open.
- For `(a::b)`, it is as if we are defining an array with two more elements using the `[a::b]` semantics and then removing the two endpoints to make an array of the desired number of elements.

Note. This syntax won't actually be supported. But their definition here will be important. We will define some 0-ary functions using them and use those functions in the DSL instead.

#### Postfix operations

You can actually apply all the reordering operations exactly as before to array creation terms. First function applications are applied, and then postfix operations are applied.

#### Postfix transform

There is a new postfix operator available for array/color creation called a transformation operator. It looks like this: `input{transformexpression}`. The input can be either a unified operation unit or a unified value unit (see below section on unified value and operation syntax). The transform expression works like a lambda expression. It reads exactly like a unified value expression, except it must contain the symbol `?` which means the array value passed into it to be transformed.

Actually we can also have `??`, `???`, and so on to refer to above levels of transform input values. For example, in `original{?something{??finally}}`, the `??` in the inner transform actually refers to the value passed in by `original`, i.e. the same as the `?` at the `something` level transform. Note that if e.g. `?` and `??` represent arrays of different length, e.g. because in the middle there was a sequencing operation or array joining operation, then they are not allowed to be combined unless they are also operated to become the same length again.

There is a special syntax to define piecewise transform. It mirrors the piecewise segmentation syntax from the reorder DSL subset. It looks similar: `input{trans0;n1;trans1;n2;...;nk;transk}` and means pretty much as you would expect. Just remember you need to still use the `?` based expression syntax inside each segment.

#### Binary value based operators

Binary value based operators are symbols that join the arrays to the left and right of the operator and create a new array. They follow operator precedence as listed in the language library later. As a group they bind more loosely than the previous operations. What characterizes these operators as value based is that if these binary operators operate on operations themselves (see section on unified value and operation syntax below), these binary operators get applied on the value results of the operations on the two sides to glue the two operations together into one operation.

Here are the built-in binary value based operators: `**`, `*`, `/`, `//`, `%`, `+`, `-`, `&`, `|`.

There is special binary value based operator, the array concatenation `_`, which has the lowest precedence of the binary value based operators. We will talk about this after clarifying the unified syntax first.

#### Unified value and operation syntax (important!)

There is a unified way to iteratively and recursively define operations that combine prefix and postfix syntax. We'll call this syntax **unified** to distinguish it from the reordering only postfix operations.

First, we decide if the context is value based or operation based.

**Operation based unified syntax**

Let's start with operation based. A unified operation **unit** has this structure: `functions operators`. Don't include the space, it's just for visual demonstration here. `functions` is a sequence of upper case letters or numeral literals representing 1-ary functions applied left to right. Either `functions` or `operators` can be missing. The operators can be any chain of postfix operations. The postfix operations can include groupings inside of which can contain an arbitrary unified operation expression. Note that a 0-ary function here will change meaning to become a 1-ary function that maps to its usual 0-ary value.

Unified operation units can be joined by `\`. So `unit0 \ unit1` means apply `unit0` first, then apply `unit1` to the result. Just a unit or units joined by `\` are called **terms**.

Finally, unified operation terms can be joined by binary operators. `term0 binary-op term1` means apply `term0` to the input, apply `term1` to the input, and combine the results using `binaryop`. The order of operations of binary operators can be change by grouping using `[...]`, and the `[...]`'s content can be any expression. When combined by binary operators, these are called unified operation **unit expressions**.

We can chain unified operation unit expressions using the low precedence `\\` operator, which when used like this, `unitexpression0 \\ unitexpression1` means define the operation that first applies `unitexpression0` as an operation then apply `unitexpression1` as an operation. 1 or more chained together unit expressions form **expressions**.

Finally, we can form a postfix operator again by enclosing an expression with `[...]`, which can then optionally be prefixed by functions to act as a unified operation unit. Actually, this is a subset of the `[expr0;n0;expr1;...;nk;exprk]` syntax, which works for `(...)` as well. The expressions inside can now be arbitrary unified operation expressions instead of just reorder operations.

Note that we still keep track of the segmenting of the array being held onto at every step. `\` and `\\` both reset the segmentation so that the whole input being operated on becomes the only segment.

**Value based unified syntax**

A unified value **unit** has this structure: `functions value operators`. `value` is new here, and can denote either a 0-ary function or another layer of unified value expression wrapped in `{...}`.

A unified value **term** is like a unified operation term except the first unit must be a value unit instead of an operation unit.

A unified value **unit expression** is binary operator combined unified value terms. Unlike unified operation terms, the grouping here must use `{...}` instead of `[...]`.

A unified value **expression** is like a unified operation expression except the first slot in the `\\` joined chain must be a unit expression. A unified value expression is actually what specifies the output of the DSL.

#### Array concatenation

Concatenating arrays gets special treatment in the unified value context in order to provide opportunity to specify the respective lengths the newly created array values take. As a consequence we have the rule that when concatenating in a value based context, and not in a transform context, the left and right arguments must be enclosed in `{...}`, and the syntax inside the brackets must look like `{valueexpr;length}`. Concatenated, it looks like e.g. this with 3 segments: `{valueexpr0;1/3}_{valueexpr1;1/3}_{valueexpr2;1/3}`. The length component is a decimal or fraction denoting the ratio of the target length that the segment should take. This ratio times the target length must come out to be an integer. The length component can also be specified by an integer, or `'`-prefixed integer for the complement length.

### Coordinates and colors creation

The most basic component of creating colors looks like this: `{h=2J,s=R,v=S100J}`. It defines an array of colors coordinatewise. The length of the array can be deduced by the context, ultimately stemming from the top level expected length of output.

#### Coordinate sets

In creating an array of colors from scratch, we will need to choose a coordinate system in the current colorspace to specify the coordinates of. Let's consider the RGB colorspace, within which we can use two coordinate systems, `rgb` and `hsv`. We need to choose one of these coordinate systems and then assign each coordinate an expression expressing the values of that coordinate over the array. Using the example above, we let the `h` coordinate take on values from the array defined by `2J`. The coordinates used shall always be a single lowercase letter.

#### Coordinate references in expressions

At the coordinate level, the original coordinate value is fixed. Because operations occur at the individual array level here, there is no "local" coordinate values to consider, so the syntax makes sense. Note that here, sorting by a coordinate doesn't make sense, but sorting the present values makes sense. Sorting the present values can be represented as `!1` to sort by ascending or `!'1` for sort by descending.

At the color level, operations can be chained, so there is a notion of the local array value for a coordinate. If using sort by, the coordinate used to sort will be the local value. In other words, e.g. in `colors\\first\second!a`, the `a` coordinate sorted on is the `a` coordinate at the point after the `first` and `second` operations were already applied to `colors`. ~~And actually the coordinate itself can be used as a color value by broadcasting to the other coordinates in the default coordinate space in the colorspace (see later).~~ Scratch that, no broadcasting a single coordinate to the other coordinates.

#### Variable definitions and output coordinates

We can define helper variables representing arrays to compute the coordinates we want. This is the syntax: `{.x=R,h=2J,s=.x,v=S100.x}`. Helper variables must take the form `.a` where `a` is any lowercase letter. The order of array definitions occurs in order from left to right. The `.` variables are remembered only with the current `{}` scope. The `.` variables and output do not collide in names, so e.g. `a` and `.a` can refer to different values.

Note that variables, including the output coordinates, cannot be redefined. So `{.x=R,.x=2.x,s=.x}` is not allowed.

Helper variables can also be defined at the color level. Like this: `{.x={h=0.5},.x+0.5}`. Here the `.x` variable represents a color array.

#### Transform coordinate redefinition

In defining a transform at the color level, it's possible to drill down to the coordinate level to redefine just select coordinates. To do this, we use this syntax: `colorarray{h_=valueexpression}`. The `_` is like visually saying "extend" the definition to a new one. Actually this supports multiple redefinitions within one transform block too. `{h_=valueexpression0,h__=something with h_}`. We take the coordinate definition with the longest `_` postfix as the final redefined coordinate.

## Colorspace

### Colorspace

To organize the letters defining the keys and allow the same letter to mean different keys, we use a syntax called **colorspace**.

A colorspace can have multiple coordinate spaces. The default coordinate space is where colors are considered as vectors. This is chosen where linear operations make sense. A colorspace can have have different coordinate systems, some of which can be nonlinear, like the default colorspace has RGB and HSV coordinates, and the ok colorspace has OKLAB and OKLCH, but the base space is the one where operations like + and linear scaling on the colors make sense.

A colorspace grouping is written as `colorspace<expr>`. `colorspace` can be any alphabetical string and `expr` is a unified value or operation expression.
The default colorspace can be written as `<expr>`.

Colorspaces provide a grouping that can be applied to substitute any unified value or operation term. This can only be done at the color level, as at the coordinate level we are handling just a single array of dimensionless values, so colorspace switching is meaningless.

When we go into a particular colorspace context, all colors will be considered as vectors inside that colorspace, and operations on them will reflect that. Also the coordinates reflect that colorspace's coordinates.

Colorspaces should be provided as part of the order keys specification to code module.

The top level specification must be wrapped in an explicit colorspace.

### Prelude

We can prepend a prelude definition using `?<...>`.

In prelude, we can define functions. The syntax between coordinate level and color level definitions has shared parts, so definitions that make sense for both levels can be used for both levels. The syntax is comma separated list of e.g. `.F=operationexpr` or `.F?=valueexpr`.

We can also define custom binary operators. They will be `.` prepended versions of the operator, and will have same precedence and associativity. The are defined in the same comma joined list as functions, and look like e.g. `.l.+.r=valueexpr`, where `valueexpr` is a value expression written in terms of the argument variables `.l` and `.r`.

## Language constructs library

This section summarizes the keys and symbols available to use in the DSL not explained already before. Some may be built-in language features already introduced earlier that are mentioned here again for completeness within their respective sections.

### Colorspaces

The data in this section are domain constructs.

#### Default colorspace

The default colorspace, `<>`, refers to the standard RGB colorspace with each dimension typically in the range [0, 1]. Within its colorspace includes standard simple coordinate transforms of the RGB space like HSV and HSL. The saturation in HSV and HSL are different, so we use the letter `t` to represent the saturation in HSL.

Coordinates:

- `r` = red - default 0
- `g` = green - default 0
- `b` = blue - default 0
- `h` = hue - no default
- `s` = saturation (as part of HSV) - default 0
- `v` = value - default 0
- `t` = saturation (as part of HSL) - default 0
- `l` = lightness - default 0
- `c` = chroma - default 0

These coordinates all have standard definitions. `rgb`, `hsv`, `htl` form complete coordinate systems.

#### OK colorspace

The OK colorspace, `ok<>`, refers to the OKLAB colorspace. Within its colorspace includes the OKLCH color coordinate system. The coordinate systems are `lab` and `lch`, which also have standard definitions. We can use the colour-science library to transform between the default coordinate systems and the OK coordinate systems. Similarly, all coordinates here have default 0 except for `h` which has no default.

### Array creation

These are mostly built-in features of the language used in defining an array inside a creation unit. The functions may be thought of as domain constructs.

#### 0-arity functions

Linear space shortcuts:

- `I` = `[0::1]`
- `J` = `[0::1)`
- `O` = `(0::1)`

IID random number generators listed below. Each takes an optional nonnegative integer `id` option, which helps identify the instance of the generator in order to get consistent results even if the DSL string is cosmetically changed.

- `R:id:` = iid. uniform on [0, 1)
- `U:id:` = iid. uniform on (-1, 1) (use rejection sampling on [0, 1) then scale and translate)
- `Z:id:` = iid standard normal distribution
- `B:id;p:` = iid Bernoulli distribution with probably `p` of success
  - `p` is 0.5 by default

#### 1-arity functions

Waveforms:

- `S` = sine but with period 1
- `Q:duty:` = square wave with period 1 and amplitude 1
  - transitions from -1 to 1 at 0
  - its value is 1 at 0 and remains 1 until dropping to -1 at value of `duty`
  - with `duty` = 0.5, the function is almost odd, with the only nonconforming values being at the discontinuities, which take on the value of the interval to the right
  - optional `duty` parameter with default value 0.5 means fraction of period where value is 1
- `W:rise:` = sawtooth wave with period 1 and amplitude 1
  - value of 0 at 0 with rising slope so that it is an odd function
  - `rise` represents the length within a period that the function rises
  - `rise` is 0.5 by default
  - for `rise` being 0 or 1, the values at the discontinuities is 0

Noises:

- `X:id;octaves,persistence:` = simplex noise, possibly combined to form fBm noise - implementation not specified
- `F:alpha:` = FFT / spectral noise - implementation not specified

Shaping functions:

- `A` = absolute value
- `E` = `exp(x)`
- `L` = `log(x)`
- `G` = "gate", i.e. returns 1 if input is >= 0 else 0
- `T:a:` = translation by adding `a`
  - `a` is required
- `Y` = negate the input
- `V` = 1 minus the input
- `H` = half, i.e. x => 0.5x+0.5, i.e. maps [-1, 1] to [0, 1]
- `D` = double, i.e. x => 2x-1, i.e. maps [0, 1] to [-1, 1]
- `K` = constant 1 function

Nonlocal functions:

- `C` = count, i.e. array length
- `P` = sum of elements of array

Vector functions:

- `N:p:` = normalized vector under `p`-norm
  - `p` is 2 by default
- `M:p:` = magnitude of vector under `p`-norm
  - `p` is 2 by default

#### Binary value based operators

Binary value based operators are all applied elementwise except for array concatenation. They act on unified terms. In order of highest precedence to lowest:

- Exponentiation - right associative
  - `**` = left raised to the power of right, done as floating point power
- Multiplicative operations - left associative
  - `*` = multiplication
  - `/` = division
  - `//` = floor division, meaning the result is an integer (still of float type)
  - `%` = remainder (Python semantics)
- Additive operations - left associative
  - `+` = left plus right
  - `-` = left minus right
- Minimum - left associative
  - `&` = minimum of left and right
- Maximum - left associative
  - `|` = maximum of left and right
- Array joining - left associative
  - `_` = array concatenation
