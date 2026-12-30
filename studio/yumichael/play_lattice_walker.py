# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
#   kernelspec:
#     display_name: vir (3.15)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Lattice Walker — Global Multi-Walk Visual Playground
#
# Interactive workbench for combining all walks and cycles of the Gaussian ($\mathbb{Z}[i]$) and Eisenstein ($\mathbb{Z}[\omega]$) prime walkers into global raster visuals.
#
# The core solver runs **once** per viewport (`lw.solve_lattice(...)`), decomposing every directed edge into pure closed cycles and escaping walks. Every visual below reuses that solved `LatticeField` in milliseconds so you can rapidly plug in custom orbit weights, reducers, tone curves, palettes, and layer blends.

# %%
# %load_ext autoreload
# %autoreload 3

# %%
from vir.studio import *
import lattice_walker as lw

# %%
output_root = Path('~/gdrive/archive/art/vir output/lattice_walker').expanduser()

# %% [markdown]
# ## 0. Solve the Gaussian Prime Walker Once
#
# Start with a modest radius (`radius=250` -> `501 x 501` lattice points, `500 x 500` unit squares) for fast interactive exploration, then bump to `radius=600` or `1000` for high-resolution exports.

# %%
field = lw.solve_lattice(radius=250, center=(0, 0), lattice='gaussian', turn0=1, turn1=1)
print(field.summary())

# %%
lw.plot_orbit_diagnostics(field)
plt.show()

# %% [markdown]
# ## 1. Dual-Square Signed Winding Fields ("Topographic Loops")
#
# Every unit square $(a + \tfrac{1}{2}, b + \tfrac{1}{2})$ has an exact signed winding number $W(q) = \sum_C \alpha_C w_C(q)$ computed in $O(WH)$ via scanline prefix sum. Try swapping `weight` (any name in `lw.ORBIT_METRICS`, a combinator like `lw.power_weight`, or your own `lambda stats: ...`) and `transform`.

# %%
winding_panels = [
    (
        'Unweighted winding (ones)',
        lw.colorize_signed(
            lw.winding_field(field, weight='ones'), cmap='cmr.iceburn', transform=lw.normalize_symlog(linthresh=1.0)
        ),
    ),
    (
        'Weighted by 1 / period',
        lw.colorize_signed(
            lw.winding_field(field, weight='inv_period'),
            cmap='cmr.redshift',
            transform=lw.normalize_symlog(linthresh=0.05),
        ),
    ),
    (
        'Weighted by 1 / sqrt(area)',
        lw.colorize_signed(
            lw.winding_field(field, weight='inv_sqrt_area'),
            cmap='cmr.wildfire',
            transform=lw.normalize_signed_quantile(q=0.99),
        ),
    ),
    (
        'Weighted by log(period)',
        lw.colorize_signed(
            lw.winding_field(field, weight='log_period'),
            cmap='cmr.iceburn',
            transform=lw.normalize_signed_quantile(q=0.99),
        ),
    ),
    (
        'Weighted by compactness',
        lw.colorize_signed(
            lw.winding_field(field, weight='compactness'),
            cmap='cmr.prinsenvlag',
            transform=lw.normalize_signed_quantile(q=0.99),
        ),
    ),
    (
        'Custom wave weight: sin(log P) / sqrt(P)',
        lw.colorize_signed(
            lw.winding_field(
                field, weight=lambda s: np.sin(2.5 * np.log1p(s.period)) / np.sqrt(np.maximum(s.period, 1))
            ),
            cmap='cmr.fusion',
            transform=lw.normalize_signed_quantile(q=0.99),
        ),
    ),
]
lw.contact_sheet(winding_panels, cols=3, suptitle='Dual-Square Signed Winding Fields')
plt.show()

# %% [markdown]
# ## 2. XOR / Modulo Parity Tapestry & Enclosure Nesting Depth
#
# Non-linear dual-square reductions: XOR/mod-$k$ winding interference and unsigned nesting depth $\sum_C |w_C(q)|$.

# %%
enclosure_panels = [
    (
        'XOR parity (winding mod 2)',
        lw.colorize_scalar(lw.enclosure_field(field, mode='xor'), cmap='gray', transform=lw.normalize_linear),
    ),
    (
        'Modulo-3 parity (winding mod 3)',
        lw.colorize_scalar(
            lw.enclosure_field(field, mode='mod', mod_k=3), cmap='cmr.ember', transform=lw.normalize_linear
        ),
    ),
    (
        'Nesting depth sum |w| (log)',
        lw.colorize_scalar(lw.enclosure_field(field, mode='sum_abs'), cmap='cmr.torch', transform=lw.normalize_log),
    ),
    (
        'Distinct enclosing cycles (rank)',
        lw.colorize_scalar(lw.enclosure_field(field, mode='count'), cmap='cmr.ocean', transform=lw.normalize_rank),
    ),
    (
        'Weighted |w| / period (sawtooth contours)',
        lw.colorize_scalar(
            lw.enclosure_field(field, weight='inv_period', mode='sum_abs'),
            cmap='cmr.copper',
            transform=lw.compose_transforms(lw.normalize_log(gain=12.0), lw.sawtooth_wrap(cycles=5.0)),
        ),
    ),
    (
        'Compactness-weighted enclosure',
        lw.colorize_scalar(
            lw.enclosure_field(field, weight='compactness', mode='weighted_count'),
            cmap='cmr.flamingo',
            transform=lw.normalize_quantile,
        ),
    ),
]
lw.contact_sheet(enclosure_panels, cols=3, suptitle='Parity Tapestries & Enclosure Depth')
plt.show()

# %% [markdown]
# ## 3. Stained-Glass Cycle Mosaics (Innermost / Outermost Owner)
#
# Assign every square to a single enclosing cycle minimizing or maximizing any orbit property (`select`), then paint that pane with any other orbit property (`value`).

# %%
mosaic_panels = [
    (
        'Innermost (min period) -> log(period)',
        lw.colorize_scalar(
            lw.mosaic_field(field, select='period', select_mode='min', value='log_period'),
            cmap='cmr.amber',
            transform=lw.normalize_quantile,
        ),
    ),
    (
        'Innermost (min area) -> orbit hash',
        lw.colorize_scalar(
            lw.mosaic_field(field, select='area', select_mode='min', value=lw.orbit_hash_metric(seed=42)),
            cmap='cmr.infinity',
            transform=lw.normalize_linear,
        ),
    ),
    (
        'Innermost -> compactness',
        lw.colorize_scalar(
            lw.mosaic_field(field, select='period', select_mode='min', value='compactness'),
            cmap='cmr.arctic',
            transform=lw.normalize_quantile,
        ),
    ),
    (
        'Outermost (max period) -> orbit hash',
        lw.colorize_scalar(
            lw.mosaic_field(field, select='period', select_mode='max', value=lw.orbit_hash_metric(seed=7)),
            cmap='cmr.seasons',
            transform=lw.normalize_linear,
        ),
    ),
    (
        'Most compact enclosing -> prime density',
        lw.colorize_scalar(
            lw.mosaic_field(field, select='compactness', select_mode='max', value='prime_density'),
            cmap='cmr.sunburst',
            transform=lw.normalize_quantile,
        ),
    ),
    (
        'Innermost signed by winding orientation',
        lw.colorize_signed(
            lw.mosaic_field(field, select='period', select_mode='min', value='log_period', signed_by_winding=True),
            cmap='cmr.iceburn',
            transform=lw.normalize_signed_quantile(q=0.99),
        ),
    ),
]
lw.contact_sheet(mosaic_panels, cols=3, suptitle='Stained-Glass Enclosing Cycle Mosaics')
plt.show()

# %% [markdown]
# ## 4. Square Perimeters, Discrete Curl & Dual-Universe Shimmer
#
# Every Gaussian unit square touches 2 edges from **Universe A** (even-$b$ horizontal, odd-$a$ vertical) and 2 edges from **Universe B** (odd-$b$ horizontal, even-$a$ vertical).

# %%
univ_a = lw.square_perimeter_field(field, metric='log_period', reduce='max', edge_set='universe_a')
univ_b = lw.square_perimeter_field(field, metric='log_period', reduce='max', edge_set='universe_b')

perimeter_panels = [
    (
        'Distinct cycles bordering square (0..8)',
        lw.colorize_scalar(
            lw.square_distinct_cycles(field), cmap='cmr.cosmic', transform=lw.normalize_linear(lo=0, hi=8)
        ),
    ),
    (
        'Discrete curl (CCW - CW, weight=log P)',
        lw.colorize_signed(
            lw.square_curl_field(field, weight='log_period'),
            cmap='cmr.viola',
            transform=lw.normalize_signed_quantile(q=0.98),
        ),
    ),
    (
        'Universe A vs Universe B duotone (screen)',
        lw.render_duotone(univ_a, univ_b, blend='screen', transform=lw.normalize_quantile),
    ),
]
lw.contact_sheet(perimeter_panels, cols=3, suptitle='Square Perimeters & Dual-Universe Weave')
plt.show()

# %% [markdown]
# ## 5. Lattice-Point Orbit Anatomy (4-Direction Aggregations)
#
# Each pixel is a Gaussian integer $z = a + bi$ holding 4 outgoing directed orbits. Notice the woven parity grain where odd-parity sites belong to a single universe and even-parity sites are crossroads of both.

# %%
vertex_panels = [
    (
        'Trapped cycle count k(z) in {0..4}',
        lw.colorize_scalar(lw.vertex_cycle_count(field), cmap='cmr.emerald', transform=lw.normalize_linear(lo=0, hi=4)),
    ),
    (
        'Distinct orbits visiting z (1..4)',
        lw.colorize_scalar(
            lw.vertex_distinct_orbits(field, cycles_only=False),
            cmap='cmr.lilac',
            transform=lw.normalize_linear(lo=1, hi=4),
        ),
    ),
    (
        'min log(period) — local sigil filigree',
        lw.colorize_scalar(
            lw.vertex_field(field, metric='log_period', reduce='min'), cmap='cmr.ember', transform=lw.normalize_quantile
        ),
    ),
    (
        'max log(period) — sprawling super-loops',
        lw.colorize_scalar(
            lw.vertex_field(field, metric='log_period', reduce='max'),
            cmap='cmr.freeze',
            transform=lw.normalize_quantile,
        ),
    ),
    (
        'geom_mean(period) — smooth blend',
        lw.colorize_scalar(
            lw.vertex_field(field, metric='period', reduce='geom_mean'), cmap='cmr.chroma', transform=lw.normalize_log
        ),
    ),
    (
        'mean(prime_density) — knot vs corridor',
        lw.colorize_scalar(
            lw.vertex_field(field, metric='prime_density', reduce='mean'),
            cmap='cmr.tropical',
            transform=lw.normalize_quantile,
        ),
    ),
]
lw.contact_sheet(vertex_panels, cols=3, suptitle='Lattice-Point 4-Direction Orbit Anatomy')
plt.show()

# %% [markdown]
# ## 6. Nebulabrot / Multi-Scale Bandpass RGB
#
# Split cycles into spectral bands (short / medium / long periods, or any other metric) and blend them across RGB channels.

# %%
nebulabrot_panels = [
    (
        'Square enclosure — auto quantile bands',
        lw.render_bandpass_rgb(field, domain='square', mode='enclosure', transform=lw.normalize_log),
    ),
    (
        'Square |winding| — explicit period bands',
        lw.render_bandpass_rgb(
            field,
            domain='square',
            mode='winding',
            bands=[(0, 30), (30, 300), (300, np.inf)],
            weight='inv_sqrt_area',
            transform=lw.normalize_quantile,
        ),
    ),
    (
        'Vertex occupancy — period bands',
        lw.render_bandpass_rgb(
            field,
            domain='vertex',
            bands=[(0, 40), (40, 400), (400, np.inf)],
            weight='log_period',
            transform=lw.normalize_quantile,
        ),
    ),
]
lw.contact_sheet(nebulabrot_panels, cols=3, suptitle='Nebulabrot Multi-Scale Bandpass RGB')
plt.show()

# %% [markdown]
# ## 7. Escape-Basin & Chaotic-Scattering Coloring (Mandelbrot / Newton Style)
#
# Combine cyclic interiors with escaping exterior walks colored by exit angle, escape steps, or prime bounces.

# %%
basin_panels = [
    (
        'Cycles (amber) + Exit angle (HSV)',
        lw.render_escape_basin(field, escape_mode='exit_angle', cycle_cmap='cmr.amber'),
    ),
    (
        'Cycles (ember) + Steps to escape (ocean)',
        lw.render_escape_basin(field, escape_mode='steps', cycle_cmap='cmr.ember', escape_cmap='cmr.ocean'),
    ),
    (
        'Cycles (copper) + Prime bounces (twilight)',
        lw.render_escape_basin(field, escape_mode='bounces', cycle_cmap='cmr.copper', escape_cmap='twilight'),
    ),
]
lw.contact_sheet(basin_panels, cols=3, suptitle='Escape-Basin & Chaotic-Scattering Maps')
plt.show()

# %% [markdown]
# ## 8. Centroid Vector Fields & 3D Beveled / Embossed Tiles
#
# Compute $\vec{v}(q) = \bar{z}_C - q$ pointing from every cell toward its enclosing cycle's centroid, then render with domain coloring or Blinn-Phong 3D tile lighting—and composite it over a mosaic!

# %%
vx, vy, valid = lw.enclosing_centroid_vectors(field, select='period', select_mode='min')
mosaic_base = lw.colorize_scalar(
    lw.mosaic_field(field, select='period', select_mode='min', value=lw.orbit_hash_metric(seed=19)),
    cmap='cmr.seasons',
    transform=lw.normalize_linear,
)
winding_base = lw.colorize_signed(
    lw.winding_field(field, weight='inv_sqrt_area'),
    cmap='cmr.iceburn',
    transform=lw.normalize_signed_quantile(q=0.99),
)
emboss = lw.render_vector_field(vx, vy, valid, style='emboss', relief=2.0)

vector_panels = [
    ('Centroid domain coloring (HSV)', lw.render_vector_field(vx, vy, valid, style='domain')),
    (
        '3D beveled stained-glass tiles',
        lw.render_vector_field(vx, vy, valid, style='lit_tiles', base_rgb=mosaic_base, relief=2.2),
    ),
    ('Winding field + 3D emboss overlay', lw.blend_layers(winding_base, emboss, mode='overlay', alpha=0.65)),
]
lw.contact_sheet(vector_panels, cols=3, suptitle='Centroid Vector Fields & 3D Relief')
plt.show()

# %% [markdown]
# ## 9. Sub-Pixel Braided Tiles (Zoomed Micro-Structure)
#
# Split every unit square into 4 directional triangles (N, E, S, W) or every lattice point into a $2 \times 2$ directional quad. Best appreciated on a tighter zoom around the origin!

# %%
core = lw.solve_lattice(radius=60, center=(0, 0), lattice='gaussian', turn0=1, turn1=1, pad=120)

tile_panels = [
    (
        '4-triangle squares (log period)',
        lw.render_subpixel_tiles(core, metric='log_period', style='triangles', tile_px=8, cmap='cmr.tropical'),
    ),
    (
        '4-triangle squares (orbit hash)',
        lw.render_subpixel_tiles(
            core,
            metric=lw.orbit_hash_metric(seed=5),
            style='triangles',
            tile_px=8,
            cmap='cmr.infinity',
            transform=lw.normalize_linear,
        ),
    ),
    (
        '2x2 directional quads (log period)',
        lw.render_subpixel_tiles(core, metric='log_period', style='quads', tile_px=6, cmap='cmr.ember'),
    ),
]
lw.contact_sheet(tile_panels, cols=3, suptitle='Sub-Pixel Braided Tiles (r=60 core)')
plt.show()

# %% [markdown]
# ## 10. Ramified-Portal Perturbation & Far-From-Origin Windows
#
# * **Left/Center:** Compare `turn0 = +1` (the 4 ramified primes $\pm 1 \pm i$ act as portals between Universe A and Universe B) against `turn0 = 0` (portals closed; the two universes decouple completely!).
# * **Right:** Jump far from the origin (`center=(10^6, 10^6)` or `(10^9, 10^9)`), where prime density thins out logarithmically and loops turn into bold Mondrian-like rectangles.

# %%
field_closed = lw.solve_lattice(radius=250, center=(0, 0), lattice='gaussian', turn0=0, turn1=1)
portal_diff = lw.diff_orbit_changed(field, field_closed)
winding_diff = lw.diff_fields(
    lw.winding_field(field, weight='ones'), lw.winding_field(field_closed, weight='ones'), mode='sub'
)

field_far = lw.solve_lattice(radius=200, center=(1_000_000, 1_000_000), lattice='gaussian', turn0=1, turn1=1, pad=180)
print(field_far.summary())

twist_panels = [
    (
        'Portal shockwave: orbits changed (turn0=+1 vs 0)',
        lw.colorize_scalar(portal_diff, cmap='cmr.torch', transform=lw.normalize_linear(lo=0, hi=4), mask_zero=True),
    ),
    (
        'Winding difference (turn0=+1 minus turn0=0)',
        lw.colorize_signed(winding_diff, cmap='cmr.iceburn', transform=lw.normalize_symlog(linthresh=0.5)),
    ),
    (
        'Far-from-origin (1e6, 1e6) stained glass',
        lw.colorize_scalar(
            lw.mosaic_field(field_far, select='period', select_mode='min', value=lw.orbit_hash_metric(seed=3)),
            cmap='cmr.gothic',
            transform=lw.normalize_linear,
        ),
    ),
]
lw.contact_sheet(twist_panels, cols=3, suptitle='Ramified Portals & Far-From-Origin Regime')
plt.show()

# %% [markdown]
# ## 11. Eisenstein Lattice ($\mathbb{Z}[\omega]$) — Dual Triangles & Voronoi Hexagons
#
# Compare $+60^\circ$ (`turn1 = 1`, smooth organic loops) vs. $+120^\circ$ (`turn1 = 2`, spiky triangular/star loops) on the same Eisenstein prime field, rendered with distortion-free equilateral triangles and Voronoi hexagons.

# %%
eis_60 = lw.solve_lattice(radius=120, center=(0, 0), lattice='eisenstein', turn0=1, turn1=1, pad=90)
eis_120 = lw.solve_lattice(radius=120, center=(0, 0), lattice='eisenstein', turn0=1, turn1=2, pad=90)
print(eis_60.summary())
print(eis_120.summary())

up60, dn60 = lw.winding_field(eis_60, weight='inv_sqrt_area')
up120, dn120 = lw.winding_field(eis_120, weight='inv_sqrt_area')
eis_v60 = lw.rasterize_eisenstein_vertices(lw.vertex_field(eis_60, metric='log_period', reduce='mean'), scale=4)

eis_panels = [
    (
        'Eisenstein +60° dual-triangle winding',
        lw.colorize_signed(
            lw.rasterize_eisenstein_triangles(up60, dn60, scale=4),
            cmap='cmr.iceburn',
            transform=lw.normalize_signed_quantile(q=0.99),
        ),
    ),
    (
        'Eisenstein +120° dual-triangle winding',
        lw.colorize_signed(
            lw.rasterize_eisenstein_triangles(up120, dn120, scale=4),
            cmap='cmr.redshift',
            transform=lw.normalize_signed_quantile(q=0.99),
        ),
    ),
    (
        'Eisenstein +60° Voronoi hex vertices',
        lw.colorize_scalar(eis_v60, cmap='cmr.ember', transform=lw.normalize_quantile),
    ),
    (
        'Eisenstein +60° Nebulabrot RGB (triangles)',
        lw.render_bandpass_rgb(eis_60, domain='square', mode='enclosure', eisenstein_scale=4),
    ),
]
lw.contact_sheet(eis_panels, cols=2, panel_size=5.4, suptitle='Eisenstein Prime Walker (+60° vs +120°)')
plt.show()

# %% [markdown]
# ## 12. Mix & Match Custom Math Playground & High-Res Export
#
# Use this cell as a scratchpad to invent new recipes by plugging custom lambdas into `weight`, `reduce`, `transform`, and `blend_layers`, then optionally save a high-res lossless PNG.

# %%
# Example custom recipe: combine a smooth bandpass winding map, a rank-equalized
# compactness mosaic, and 3D centroid emboss lighting.
custom_weight = lw.combine_metrics(
    lw.smooth_band('log_period', center=4.2, width=1.6),
    lw.power_weight('compactness', power=0.75),
    op='mul',
)
custom_transform = lw.compose_transforms(
    lw.normalize_symlog(linthresh=0.15),
    lw.sawtooth_wrap(cycles=3.0),
    lw.sigmoid_contrast(gain=4.0, center=0.5),
)

base = lw.colorize_scalar(lw.winding_field(field, weight=custom_weight), cmap='cmr.copper', transform=custom_transform)
relief = lw.render_vector_field(vx, vy, valid, style='emboss', relief=1.8, ambient=0.35)
xor_tex = lw.colorize_scalar(lw.enclosure_field(field, mode='xor'), cmap='gray', transform=lw.normalize_linear)

art = lw.blend_layers(lw.blend_layers(base, relief, mode='overlay', alpha=0.55), xor_tex, mode='soft_light', alpha=0.22)
view(art, figsize=(10, 10))
plt.show()

# %%
# Uncomment to export a lossless PNG:
# lw.save_image(art, output_root / 'gaussian_custom_r250.png')
