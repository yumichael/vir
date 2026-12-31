# Mathematical notes

## Scalar phase

Let a lattice point have normalized coordinates $(x,y)$ relative to the selected center, and let $z=x+iy$. Write $r=|z|$. The initial phase with frequency $A$ and phase offset $\theta$ is

$$
F_0(x,y)=\mathrm{fract}(Af(x,y)+\theta).
$$

The radial and harmonic choices include $\log r$, $\tfrac12\log(r^2+\varepsilon^2)$, $\mathrm{Re}(z^3)$, $\mathrm{Re}(z^4)$, $r^2$, and logarithmic, linear, and quadratic radial terms with $\arg(z)/(2\pi)$ added. A split saddle combines an anisotropic quadratic with a cubic perturbation. Logarithmic singularities are guarded numerically.

The unequal dipole, three-source constellation, and five-source archipelago are fixed weighted sums of logarithmic sources,

$$
f(z)=\sum_j a_j\log|z-z_j|.
$$

The three- and five-source positions are noncollinear, and the weights are unequal. The twin-vortex field adds angle terms of opposite signs to two weighted logarithmic sources. The mixed harmonic field has the form

$$
f(z)=\mathrm{Re}(az^3+bz^4+cz^5)
$$

with fixed complex coefficients. The iterated-map field is $\log|P^{\circ 3}(z)|$ for $P(z)=z^2-0.37+0.58i$. For a nonconstant polynomial, the log magnitude of its iterate is the sum of log distances to its roots, counting multiplicity, plus a constant. The rational zero/pole field is $\log|z^2-0.21+0.37i|-0.79\log|z-0.49+0.31i|$, giving zero and pole contributions with unequal weights. The log gradient magnitude field uses the log magnitude of the derivative of a mixed harmonic polynomial. The wave fields use either a fixed sum of five nonparallel sinusoids or nested sinusoidal phases.

An optional coordinate transform precedes evaluation of $f$: rotation, stretch or shear, then a selected nonlinear warp (one of five sinusoidal or radial transforms). These change the mathematical field, not the camera. The presets specify all coefficients and wave directions in the implementation; no formula input is required.

By default, CPU initialization evaluates the phase in double precision before upload. Disabling double-precision base switches to a single-precision GPU shader.

## Local comparisons

For phases $a,b\in[0,1]$, the default normalized circular distance is

$$
d(a,b)=2\min(|a-b|,1-|a-b|).
$$

Other comparison metrics are linear absolute difference $|a-b|$, normalized chord distance $\sin(\pi d/2)$, squared circular distance $d^2$, and cosine distance $(1-\cos(\pi d))/2$. Other than the linear metric, 0 and 1 are equivalent as phase values.

Each stencil produces two, three, or four comparisons at integer displacements whose maximum coordinate magnitude is the selected offset. Opposite stencils compare paired points across the center; center stencils compare the center with its neighbors; the triangle compares its three edges; the ring compares successive axial neighbors. Diagonal, eight-way, and skew stencils use different directions within the same displacement bound.

If the comparison values are $d_1,\dots,d_m$, the combiner produces a scalar $q\in[0,1]$. The choices are minimum, maximum, arithmetic mean, product of normalized comparisons, range, root mean square, median, one minus range (agreement), and the fraction of comparisons at or below a selected threshold.

## Recursive construction

Each pass has its own integer offset, stencil, combiner, and gain, given by the chosen schedules and cycling operator presets. The offset schedules include geometric progressions, scaled Fibonacci and prime sequences, constant and ascending offsets, alternating and breathing sequences, and reverse geometric order. A real-valued base offset scales the chosen schedule. Explicit offsets override those schedules. Each resulting offset is rounded independently and bounded to between 1 and four times the selected resolution.

Let $q_k(p)$ be the combined comparisons of $F_k$ at point $p$ using the pass's stencil and offset. The response curve $R$ can be the identity, inversion, triangular fold, smoothstep, raised cosine, or central window. Optional feedback blends the response with the same point of the previous level:

$$
u_k(p)=(1-\beta)R(q_k(p))+\beta F_k(p),
$$

where the previous-level blend $\beta\in[0,1]$ is continuously adjustable. The scheduled gain is then applied. With modular wrapping enabled, values greater than 1 are reduced modulo 1; the result is clamped to $[0,1]$. A value of exactly 1 remains available for display and is equivalent to 0 in subsequent circular comparisons.

### Interacting channels

Coupled mode evaluates a second phase field $G_0$ with a selected companion family and fixed center and phase shifts. Both channels use the same pass plan, metric, response, and feedback. Write $D$ for the selected comparison metric and $\alpha$ for coupling strength.

For mutual resonance, $u_k(p)$ is blended with $D(F_k(p),G_k(p))$. Crossed neighbors replaces the companion sample by $G_k(p+s_ke_x)$, where $s_k$ is the pass offset and $e_x$ is the horizontal unit vector. The companion update reverses the displacement. The interaction gate instead multiplies the response by $1-\alpha+\alpha D(F_k(p),G_k(p))$. Both channels update synchronously from the preceding pair; gain, wrapping, and clamping follow the coupling.

WebGL 2 ping-pong textures implement these passes in floating-point or packed 24-bit scalar storage. The base and intermediate levels can be displayed separately. Coupled mode uses an additional pair of scalar textures.

## Viewport sampling and zoom

Let $N$ be the selected image resolution, $Z$ the zoom factor, and $h=2/N$ the cell spacing at unit zoom. The base field is evaluated at viewport points with spacing $h/Z$. For each recursion level, let $v$ be an integer stencil vector, including rounding of the triangular and skew stencil vectors.

In fixed-in-image mode, the recurrence samples at the spatial displacement $hv$, independent of $Z$. In viewport cell indices, this displacement is $Zv$. In fixed-in-pixels mode, the recurrence samples at displacement $hv/Z$, or $v$ viewport cells. The tensor coloring's neighborhood and central-difference spacing follow the same convention. Thus, for fixed resolution and other field parameters, fixed-in-image mode with Extend field samples a single scalar field at different zoom levels, while fixed-in-pixels mode changes the recurrence's spatial displacement.

Fixed-in-image recomputation uses powers of two to preserve integer offsets exactly; fixed-in-pixels recomputation has no such integer-grid constraint. Numerical precision and texture limits still apply.

## Boundary conditions

Extend field is the default boundary condition. It evaluates the recurrence beyond the rendered image using an extended working lattice with integer margin

$$
M=b\sum_{k=0}^{L-1}s_k,
$$

where $L$ is the displayed level and $b$ is $Z$ for recomputed zoom with fixed-in-image offsets, or 1 for fixed-in-pixels offsets or pixel inspection. Tensor coloring requires an additional $b(r+1)$ cells, where $r$ is the tensor neighborhood spacing. Each pass, including crossed-neighbor coupling, has maximum per-axis dependency $bs_k$ cells; the finite working-lattice boundaries cannot influence the displayed viewport.

Reflect, Wrap, and Clamp use the finite rendered lattice without a margin. Outside samples are obtained by reflection, periodic wrapping, or clamping to the nearest edge, respectively, at every recursion level and for tensor coloring. In recomputed zoom, the finite lattice is the current viewport; changing its bounds can change values affected by these boundary rules even with fixed-in-image offsets. Pixel inspection instead displays nearest samples of an existing rendered image with any of the four boundary options, without recomputing the field.

## Integer-multiple export

An export multiplier $m$ keeps the reference image resolution $N$, phase field, viewport, and pass plan fixed while sampling the same field on an output lattice of side length $mN$. A reference stencil displacement $bv$ in viewport cell indices becomes $mbv$ in output cell indices, with the vector $v$ rounded on the reference lattice before any scaling. Tensor and crossed-neighbor displacements use the same scale. The output uses centered samples of the original viewport, so odd multipliers include the original sample centers exactly.

For finite boundary conditions, the continuous-coordinate extension uses the original viewport edges as the wrap period and reflection planes. Clamp bounds are the first and last reference pixel centers. For even export multipliers those centers lie between output samples, so Clamp uses a computational grid with half the output cell spacing and selects the requested output samples without interpolation.

Each tile evaluates a sufficiently padded local chart of the global boundary extension. For Wrap, translating a dependency through the original period preserves its value. For Reflect, each pass reverses a stencil displacement along reflected axes so the canonical stencil orientation is retained, including for asymmetric comparisons and crossed-neighbor coupling. For Clamp, each pass centers its lookups at the clamped reference-domain position. Dependencies are therefore resolved according to the reference domain, never at the edges of individual tiles. The tile margin includes the scaled recurrence reach, any tensor reach, and the additional reference half-cell reach for Clamp. A tile is cropped only after the local color observable has been computed.

Connected-component coloring is defined on the reference lattice graph and is exported only at its original resolution. The local observables admit integer-multiple resampling of the underlying field without redefining the recurrence.

## Color observables

The scalar palette maps the displayed scalar directly. Stencil-component color uses the individual comparison components from the preceding level rather than their combined value. Hue represents component imbalance, chroma its magnitude, and mean comparison is the default lightness input.

History coloring accumulates per-pixel mean, variance, maximum, and normalized position of the first maximum over recursion levels 1 through the displayed level (or the base field alone when displaying level zero). Hue depends on the maximum's position and chroma on variability. Structure-tensor coloring estimates central differences of the displayed scalar, averages their outer products over a weighted neighborhood, and uses twice the orientation angle and anisotropy for hue and chroma.

Cross-level change uses the sign and magnitude of the difference between the two most recent levels as hue and chroma. Barycentric stencil coloring maps component $j$ to a unit vector at angle $2\pi j/m$ and sums them with comparison magnitudes as weights; its normalized length is the chroma input and its angle is the hue. Balanced components approach neutral. Coupled-phase coloring uses the companion's phase as hue, the normalized circular difference between channels as chroma, and the primary phase as default lightness. The multidimensional modes convert Oklab to sRGB with chroma reduction to stay in gamut.

Close-bond density uses a weighted combination of the fraction of stencil comparisons at or below a threshold and one minus their mean. Contour bands quantize the tone- and gamma-mapped scalar and darken the band boundaries. For a normalized color observable $t$, the tone curve $T$ is applied first, optionally complemented as $1-T(t)$, and then raised to the selected gamma. Palette reversal samples the palette at one minus its resulting input, after any contour quantization. The two inversions can cancel for continuous palette coloring at unit gamma but generally differ. Multidimensional coloring uses the tone-mapped value for Oklab lightness without reversing hue. Tone mapping, gamma, and color mapping do not affect the recurrence.

### Connected components

The graph coloring forms an undirected finite graph of the $N^2$ visible samples of the displayed scalar field. Edges connect horizontally and vertically adjacent points (and diagonally adjacent points in eight-neighbor mode) if their normalized circular distance is at most the selected threshold. The metric is circular distance regardless of the recurrence's comparison setting. The graph does not connect opposite image edges or include the recurrence's halo.

The scalar is read back in packed 24-bit form. A union-find pass labels connected components using path compression and union by size. A component of size $m$ has normalized log size $\log(m)/\log(N^2)$. The display uses a deterministic hue derived from the representative index or a palette of log size, with scalar shading for detail. Components depend on the finite viewport, sample spacing, and threshold. The mode therefore does not promise zoom-invariant component identity, even when fixed-in-image scalar values are invariant.

## Relation to Grid Trees

The recurrence is not the Grid Trees growth algorithm. Grid Trees uses phase differences to rank a changing frontier and generates a spanning tree and visitation order. Recursive interference applies a synchronous local transformation across the lattice, while its graph analysis labels connected components of a fixed threshold graph. All share a connection to circular phase differences.

## Local resonance hypotheses

For a radial field $f=A\log r$, the gradient away from the origin is $A$ times the radial unit vector divided by $r$. The Hessian has radial and tangential eigenvalues $-A/r^2$ and $A/r^2$, and third derivatives have order $A/r^3$. A Taylor expansion around a lattice point therefore suggests studying approximate affine or quadratic phases on a local patch, including rational relationships between the coefficients and lattice sampling. The higher derivatives constrain how far any local approximation can remain coherent.

A useful research question is whether rational resonances and their coherence lengths explain the observed crystalline motifs, and whether they predict which parameters distribute visually interesting structures across scales. This is a conjectural direction; the current artwork does not establish a resonance theory.
