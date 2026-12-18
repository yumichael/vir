# Mathematical notes

## Scalar phase and local comparisons

Let a lattice point have normalized coordinates $(x, y)$, let $z = x + iy$, and let $r$ be its distance from the selected center. The initial phase is the fractional part of a frequency-scaled field plus a phase offset. The current field choices are $\log r$, a softened log with squared radius replaced by $r^2 + \varepsilon^2$, $\mathrm{Re}(z^3)$, $\mathrm{Re}(z^4)$, $r^2$, and $\log r + \arg(z)/(2\pi)$. The log singularity is guarded numerically. By default, CPU initialization evaluates the initial phase in double precision. Disabling double-precision base switches initialization to a single-precision GPU shader.

For phases $a$ and $b$ in $[0, 1]$, define the normalized circular difference as

$$
d(a, b) = 2\min\left(|a-b|, 1-|a-b|\right).
$$

The explorer samples a finite stencil at an integer offset, computes these differences, and combines them by minimum, maximum, mean, product, or range. The product is the product of normalized differences. A gain and optional modular wrapping are applied, and the result is clamped to $[0, 1]$. A value of exactly one remains available for display and is equivalent to zero for subsequent circular comparisons.

## Recursive construction

Write $T(s)$ for the local comparison and combination operator at lattice offset $s$, including the chosen boundary handling. Starting from $F_0$, the recursive field satisfies

$$
F_{k+1} = T(s_k)[F_k].
$$

Offsets may follow a geometric progression or an explicit sequence. The browser implementation uses WebGL 2 ping-pong textures with floating-point or packed storage. The initial scalar field and intermediate levels can be displayed separately.

The recurrence is not the Grid Trees growth algorithm. Grid Trees uses phase differences to rank a changing frontier and generates a spanning tree and visitation order. Recursive interference applies a synchronous local transformation across the lattice. Both share a connection to circular phase differences.

## Local resonance hypotheses

For a radial field $f = A\log r$, the gradient away from the origin is $A$ times the radial unit vector divided by $r$. The Hessian has radial and tangential eigenvalues $-A/r^2$ and $A/r^2$, and third derivatives have order $A/r^3$. A Taylor expansion around a lattice point therefore suggests studying approximate affine or quadratic phases on a local patch, including rational relationships between the coefficients and lattice sampling. The higher derivatives constrain how far any local approximation can remain coherent.

A useful research question is whether rational resonances and their coherence lengths explain the observed crystalline motifs, and whether they predict which parameters distribute visually interesting structures across scales. This is a conjectural direction; the current artwork does not establish a resonance theory.

## Asymmetric fields

A possible extension is a weighted sum of logarithmic sources,

$$
f(z) = \sum_j a_j \log|z-z_j|.
$$

Another is a generic mixture of harmonic polynomials,

$$
f(z) = \mathrm{Re}(az^3 + bz^4 + cz^5),
$$

with complex coefficients. Both provide more control over composition and can avoid the global symmetry of a single radial source.

Complex dynamics provides a structured way to place sources. For a nonconstant polynomial $P$ and $n$ iterations, $\log|P^{\circ n}(z)|$, where $P^{\circ n}$ denotes repeated composition, is the sum of logarithms of distances to the roots of the iterated polynomial, counting multiplicity, plus the logarithm of the magnitude of its leading coefficient. Rational maps extend this to weighted zero and pole contributions. Shallow iterations and appropriate numerical handling are needed to avoid overflow and singularities. These are proposed fields, not current explorer options.

## Color observables

The scalar palette maps the displayed scalar directly. Stencil-component color uses the individual normalized distances from the preceding level rather than only their combined value. Hue represents component imbalance; chroma represents its magnitude; mean distance is the default lightness input.

History coloring accumulates per-pixel mean, variance, maximum, and normalized position of the first maximum over recursion levels 1 through the displayed level (or the base field alone when displaying level zero). Hue depends on the maximum's position and chroma on variability. Structure-tensor coloring estimates central differences of the displayed scalar, averages their outer products over a weighted neighborhood, and uses the doubled orientation angle and anisotropy for hue and chroma. The multidimensional modes convert Oklab to sRGB with chroma reduction to stay in gamut.

Future work should treat the observables and color mappings as independently selectable components. In particular, color observables need not be fed back into the recurrence.
