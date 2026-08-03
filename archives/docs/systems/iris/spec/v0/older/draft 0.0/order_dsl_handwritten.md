# Order DSL

I want to implement a DSL for reordering a given numpy array of colors.
I want to make the implementation modular so I can define any keys on which to order the colors.
We can do that by keeping the original colors array with possibly diffent color key dimensions but instead just reordering the indices.

## Order Stem

### Order Keys

#### Basic Order Keys

First, lowercase and uppercase alphabetical characters denote a certain predefined ordering on the colors.
To modularize the code I want the coler ordering module to be able to support arbitrary specifications of characters to ordering logic.
We also have special orders `+`, `-`, and `~`. `+` means the original order, `-` means the opposite of original order, and `~` means to randomly permute.

Let's have an example.
Let's say the values of our colors is just 1 dimension consisting of numbers between 0 and 999 inclusive.
Let `a`, `b`, `c` denote ascending orders on the hundreds, tens, and ones digit places, respectively.
Let `A`, `B`, `C` denote the descending orders.
Then the string `ab+` means to first sort the input array by the hundreds place, then sort each segment of ties by the tens place, and stably keep the original order among remaining ties.
So [539, 299, 029, 295, 033, 011, 999] becomes [011, 029, 033, 299, 295, 539, 999]. Note in particular that 299 comes before 295 because they tie by the `ab` order so they comes in the original order.
If the `+` were `~` instead, we would have all the other numbers ordered the same way but 299 and 295 could be swapped.

#### Linear Combinations

We can have linear combinations of order keys.
For example, `{5a+1/3B}` is a valid order.
In the expression defining the linear combination, multiplication is represented using juxtaposition without a symbol, and the numbers can be integer, float, or a fraction like `m/n`.
All sort keys are float, so integer coefficients should be converted to float.
The `{}` surrounding the linear combination is mandatory to remove parsing ambiguity.

#### Complete Orders

Note that the `a`, `b`, etc. do not fully define an order on the colors without ties.
An order string like `ab` that has ties is called incomplete.
`+`, `-`, and `~` are complete orders.
Complete orders cannot be subordered by more keys.
If an order is incomplete, `+` is assumed at the end and so the order is still well defined and allowed, even though syntactically it's considered incomplete.

## Operators

We can apply operators to any complete order.

### Stride and Split

#### Stride

After a complete order is specified, we can derive a new order from the existing order.
`$n` where n is replaced by a positive integer > 1 is such an operator.
Using Python slice notation, it means at first we take order[0::n], then concatenate by order[1::n], then order [2::n], until we get through all the elements.
This is only supported for n dividing the count of the elements being ordered.

#### Split

There is also an operator `/n`.
This is basically equal to `$(N/n)` where N is the count of the elements being ordered.
It means to equally split the elements into n groups in order, take the first elements of the groups in order, then take the second, and so on until we get all the elements.

#### Shuffling

For both `$` and `/`, we can have intergroup shuffling and intragroup shuffling.

`$~n` defines intergroup shuffling.
This means that in the resulting order, the groups of strided slices are shuffled.
For `/~n` it means that the groups of interblock strides are shuffled.

`$n~` defines intragroup shuffling.
This means that the order within each group of strided slice is shuffled.
For `/n~` it means that the order within each group of interblock strides is shuffled.

The order remains complete after all stride and split operators.

## Reorder

We can apply a reorder operator on any complete order.

#### Reorder

We can use this syntax `a[innerorder0;n1;innerorder1;n2;...;nk;innerorderk]` to reorder a given order `a` by reordering using the innerorders on consecutive segments of the original order.
For example, take `a[b;5;B]`. This means to start with order `a`, then reorder a[:5] by `b`, and reorder a[5:] by `B`.

The numbers indicating the segment places can also be floats or ratios of the form `m/n`.
In this case, the integer number denoting when the next segment starts will be round(ratio).

After a reorder the order is considered complete.

`+` is optional, so orders like `[a;10;b]` and `a[;10;b]` make sense.

## Grouping Suborder

#### Grouping

Let's revisit the order stem concept.
All the ways we can define an order we have seen so far provide a strategy to order a given array.
Therefore it should be sense to use these strategies to order the tied groups of an incomplete order.
We can do that using `()`.

For example, `a(b/3)` means to order each group of elements tied in `a` by `b/3`.

## Namespace

#### Namespace

To organize the letters defining the keys and allow the same letter to mean different keys, we use a syntax called namespacing.
A namespaced order is written as `namespace<order>`. `namespace` can be any alphabetical string and `order` is an order.
The default namespace can be written as `<order>`.

The namespaces can be wrapped. But this must be done carefully to avoid confusion.

First, we can always have a inner namespace be defined immediately inside a grouping operator like `()` or `[]`.
So like this: `namespace0<order0[namespace1<order10;k1;order11>]>`. Note that the `;` syntax goes inside the namespace brackets `<>` but is still expanded at the `[]` level.

Second, we can also have inner namespaces be defined between `;`s inside `[]`, but then each section of `;something;` must have their own namespace explicitly written.
I.e. this is fine: `namespace0<order0[namespace10<order10>;k1;namespace11<order11>]>`, but this is not: `namespace0<order0[namespace10<order10>;k1;order11]>`

Namespaces should be provided as part of the order keys specification to code module.

The top level order must be wrapped in a namespace, unless the order is just empty string (which means `+`), `+`, `-`, or `~`.

## Tidbits

#### Order Key Conversions

Since there may be many order keys, they may not all be precalculated. So some keys may need to be lazily fetched.
Also, keys come in groups, because colorspace conversion happen in groups. So some keys may be calculated for free if related keys are calculated.
