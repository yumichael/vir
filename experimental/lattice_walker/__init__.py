"""Global orbit analysis and generative visuals for Gaussian and Eisenstein prime walkers.

Quick start in a notebook::

    import lattice_walker as lw

    field = lw.solve_lattice(radius=250, lattice="gaussian", turn0=1, turn1=1)
    print(field.summary())

    w = lw.winding_field(field, weight="inv_period")
    img = lw.colorize_signed(w, cmap="cmr.iceburn")
"""

from .fields import (
    diff_fields as diff_fields,
)
from .fields import (
    diff_orbit_changed as diff_orbit_changed,
)
from .fields import (
    enclosing_centroid_vectors as enclosing_centroid_vectors,
)
from .fields import (
    enclosing_owner_ids as enclosing_owner_ids,
)
from .fields import (
    enclosure_field as enclosure_field,
)
from .fields import (
    mosaic_field as mosaic_field,
)
from .fields import (
    prime_mask_field as prime_mask_field,
)
from .fields import (
    square_curl_field as square_curl_field,
)
from .fields import (
    square_distinct_cycles as square_distinct_cycles,
)
from .fields import (
    square_perimeter_field as square_perimeter_field,
)
from .fields import (
    vertex_centroid_vectors as vertex_centroid_vectors,
)
from .fields import (
    vertex_cycle_count as vertex_cycle_count,
)
from .fields import (
    vertex_distinct_orbits as vertex_distinct_orbits,
)
from .fields import (
    vertex_escape_steps as vertex_escape_steps,
)
from .fields import (
    vertex_exit_angle as vertex_exit_angle,
)
from .fields import (
    vertex_field as vertex_field,
)
from .fields import (
    winding_field as winding_field,
)
from .metrics import (
    ORBIT_METRICS as ORBIT_METRICS,
)
from .metrics import (
    band_mask as band_mask,
)
from .metrics import (
    combine_metrics as combine_metrics,
)
from .metrics import (
    compose_transforms as compose_transforms,
)
from .metrics import (
    cycle_filter_band as cycle_filter_band,
)
from .metrics import (
    log_weight as log_weight,
)
from .metrics import (
    modulo_transform as modulo_transform,
)
from .metrics import (
    normalize_asinh as normalize_asinh,
)
from .metrics import (
    normalize_linear as normalize_linear,
)
from .metrics import (
    normalize_log as normalize_log,
)
from .metrics import (
    normalize_power as normalize_power,
)
from .metrics import (
    normalize_quantile as normalize_quantile,
)
from .metrics import (
    normalize_rank as normalize_rank,
)
from .metrics import (
    normalize_signed_quantile as normalize_signed_quantile,
)
from .metrics import (
    normalize_symlog as normalize_symlog,
)
from .metrics import (
    orbit_hash_metric as orbit_hash_metric,
)
from .metrics import (
    power_weight as power_weight,
)
from .metrics import (
    resolve_orbit_metric as resolve_orbit_metric,
)
from .metrics import (
    sawtooth_wrap as sawtooth_wrap,
)
from .metrics import (
    sigmoid_contrast as sigmoid_contrast,
)
from .metrics import (
    smooth_band as smooth_band,
)
from .metrics import (
    smoothstep as smoothstep,
)
from .metrics import (
    wrap_cyclic as wrap_cyclic,
)
from .primes import (
    PRIME_INERT as PRIME_INERT,
)
from .primes import (
    PRIME_NONE as PRIME_NONE,
)
from .primes import (
    PRIME_RAMIFIED as PRIME_RAMIFIED,
)
from .primes import (
    PRIME_SPLIT as PRIME_SPLIT,
)
from .primes import (
    build_prime_grid as build_prime_grid,
)
from .primes import (
    is_prime_u64 as is_prime_u64,
)
from .render import (
    blend_layers as blend_layers,
)
from .render import (
    colorize_scalar as colorize_scalar,
)
from .render import (
    colorize_signed as colorize_signed,
)
from .render import (
    contact_sheet as contact_sheet,
)
from .render import (
    plot_orbit_diagnostics as plot_orbit_diagnostics,
)
from .render import (
    rasterize_eisenstein_triangles as rasterize_eisenstein_triangles,
)
from .render import (
    rasterize_eisenstein_vertices as rasterize_eisenstein_vertices,
)
from .render import (
    render_bandpass_rgb as render_bandpass_rgb,
)
from .render import (
    render_duotone as render_duotone,
)
from .render import (
    render_escape_basin as render_escape_basin,
)
from .render import (
    render_subpixel_tiles as render_subpixel_tiles,
)
from .render import (
    render_vector_field as render_vector_field,
)
from .render import (
    save_image as save_image,
)
from .solver import (
    LatticeField as LatticeField,
)
from .solver import (
    OrbitStats as OrbitStats,
)
from .solver import (
    solve_lattice as solve_lattice,
)
from .solver import (
    trace_walk as trace_walk,
)
