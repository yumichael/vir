"""Select the researched exact-index portfolio before compiling a growth loop.

Allrgb rules depend only on known palette geometry and public parameters. General
palette rules consolidate the frozen R1-R7 refinements and subsequent migration
recommendations. Thresholds predict cost; work guards protect the initial grid,
not the total runtime of arbitrary nearest-neighbor problems.
"""

from dataclasses import dataclass, replace
from math import inf, isfinite
from typing import Literal

import numpy as np

from vir.core.base.numeric_types import Matrix, StandardFloat, StandardFloatType
from vir.core.structures.nearest_neighbor.capacity import HIERARCHY_CAPACITY
from vir.core.structures.nearest_neighbor.rgb_lattice import supports_rgb_lattice
from vir.systems.rainbow_smoke_runtime.features import PaletteFeatures, exact_grid_work, palette_features

ALGORITHM_NAMES = (
    'grow_by_best_neighbor_from_ordered_colors',
    'grow_by_best_neighborhood_representative_from_ordered_colors',
    'grow_by_closest_pixel_to_best_from_ordered_colors',
)
# Versions are local to each growth algorithm, and can evolve independently.
CURRENT_ALGORITHMS = dict.fromkeys(ALGORITHM_NAMES, 1)
SUPPORTED_ALGORITHMS = dict.fromkeys(ALGORITHM_NAMES, (0, 1))


@dataclass(frozen=True)
class ColorPlan:
    kind: Literal['legacy', 'grid', 'adaptive', 'hierarchy', 'tight', 'fixed', 'lattice']
    side: int = 0
    fallback: Literal['adaptive', 'hierarchy', 'tight', 'fixed'] = 'adaptive'
    fallback_side: int = 128
    phases: int = 0
    image_offset_budget: int = 0
    local_offset_guard: bool = True
    scan_divisor: int = 64
    compact: bool = False
    lattice_side: int = 0
    jitter: float = 0.0


@dataclass(frozen=True)
class ImplementationPlan:
    version: int
    color: ColorPlan
    pixel: Literal['legacy', 'occupancy', 'tight'] | None
    reason: str


def resolve_algorithm_version(name: str, requested: int | None) -> int:
    if name not in CURRENT_ALGORITHMS:
        raise ValueError(f'Unknown Rainbow Smoke algorithm: {name}')
    if requested is None:
        return CURRENT_ALGORITHMS[name]
    if type(requested) is not int or requested not in SUPPORTED_ALGORITHMS[name]:
        raise ValueError(
            f'Unsupported legacy_algorithm={requested!r} for {name}; supported versions: {SUPPORTED_ALGORITHMS[name]}'
        )
    return requested


def validate_optimized_capacity(size: int) -> None:
    """Reserve enough int32 node addresses for every candidate and fallback."""
    if size > HIERARCHY_CAPACITY:
        raise ValueError(
            f'Palette exceeds the optimized indexes\' int32 node capacity ({HIERARCHY_CAPACITY} points); larger optimized indexes are not implemented.'
        )


def _base_palette_choice(algorithm: int, metric: float, oklab: bool, f: PaletteFeatures) -> tuple[ColorPlan, str]:
    adaptive = ColorPlan('adaptive', side=256 if oklab and f.size >= 4096**2 else 128)
    duplicates = f.duplicate_fraction > 0.01
    extreme = f.extent < 1e-12 or f.extent > 1e150
    if duplicates or extreme:
        if algorithm != 1:
            return ColorPlan('fixed'), 'Repeated coordinates or extreme absolute range.'
        return (
            adaptive if metric == 2 and not extreme else ColorPlan('hierarchy')
        ), 'Repeated moving representatives or extreme range.'
    if metric != 2:
        if algorithm != 1:
            return ColorPlan('fixed'), 'General metric over fixed palette rows.'
        return ColorPlan(
            'hierarchy' if f.line or f.order_correlation >= 0.9 else 'tight'
        ), 'General metric with moving representatives.'
    if algorithm == 2:
        return ColorPlan('fixed'), 'General fixed palette.'
    if algorithm == 1:
        return (
            ColorPlan('tight') if f.grid32_max_mass > 0.05 and f.local_ratio > 0.01 else adaptive
        ), 'Moving representative geometry.'
    if f.grid32_max_mass > 0.05 and f.local_ratio > 0.01:
        if f.order_correlation >= 0.9 or f.midpoint_ratio < 0.3:
            return ColorPlan('fixed'), 'Concentrated monotone or alternating palette.'
        return (adaptive if f.midpoint_ratio > 0.85 else ColorPlan('tight')), 'Locally three-dimensional concentration.'
    if f.line or (
        f.has_local_sample and f.local_ratio < 0.01 and (f.grid32_max_mass > 0.02 or f.midpoint_ratio > 0.58)
    ):
        return adaptive, 'Thin local geometry with concentration or coherent order.'
    return ColorPlan(
        'grid', side=(128 if oklab else 64) * (2 if f.size >= 4096**2 else 1)
    ), 'Broad or dispersed boundary palette.'


def _palette_choice(
    algorithm: int, metric: float, oklab: bool, representative: str, f: PaletteFeatures, side: int
) -> tuple[ColorPlan, str]:
    plan, reason = _base_palette_choice(algorithm, metric, oklab, f)
    full = f.size >= 4096**2
    adaptive = ColorPlan('adaptive', side=256 if full and oklab else 128)
    duplicates = f.duplicate_fraction
    adjacent_repeats = f.median_jump == 0
    if metric != 2:
        # The live hierarchy currently has specialized L1/L2/Linf kernels only.
        if metric not in (1, inf) and plan.kind == 'hierarchy':
            plan = ColorPlan('tight')
        return plan, reason
    if f.extent < 1e-150 or f.extent > 1e150:
        return ColorPlan('hierarchy' if algorithm == 1 else 'fixed'), 'Computed-distance degeneracy.'
    if f.extent < 1e-9:
        if algorithm == 2 or duplicates > 0.01 or adjacent_repeats:
            return ColorPlan(
                'hierarchy' if algorithm == 1 else 'fixed'
            ), 'Narrow absolute range with repeats or fixed membership.'
        return ColorPlan('tight'), 'Distinct coordinates below useful bucket scale.'
    if algorithm == 1:
        if (
            representative == 'arithmetic_mean'
            and duplicates <= 0.01
            and f.grid32_max_mass < 0.02
            and f.eigen_ratio > 0.01
            and f.order_correlation < 0.1
            and 0.45 < f.midpoint_ratio < 0.9
        ):
            plan, reason = (
                ColorPlan('grid', side=128 if oklab else 64),
                'Broad means with weak global order correlation.',
            )
    elif algorithm == 0:
        if adjacent_repeats and duplicates < 0.01:
            plan, reason = adaptive, 'Adjacent exact repeats absent from the support sample.'
        elif duplicates > 0.01:
            if duplicates <= 0.2 and f.grid32_max_mass <= 0.2 and f.unique_ratio > 0.01:
                plan, reason = (
                    ColorPlan('grid', side=(128 if oklab else 64) * (2 if full else 1)),
                    'Broad boundary palette with modest duplicate mass.',
                )
                if full and oklab and f.minimum_phase_duplicates >= 0.04:
                    plan, reason = adaptive, 'Duplicate mass throughout the ordered boundary palette.'
            else:
                plan, reason = adaptive, 'Substantial repeats in an eroding boundary.'
        elif (
            f.grid32_max_mass > 0.05 and f.local_ratio > 0.01 and f.order_correlation < 0.9 and f.midpoint_ratio >= 0.3
        ):
            plan, reason = (
                (ColorPlan('tight') if f.grid32_max_mass > 0.95 else adaptive),
                'Locally three-dimensional concentration.',
            )
        # Retain guarded trials of distinct, coherent Oklab grids, as in R3.
    else:
        work = f.exact_grid_work if f.exact_grid_work is not None else f.estimated_grid_work
        if work <= 64:
            plan, reason = ColorPlan('grid', side=side), 'Manageable own-bucket work at this image size.'
        elif duplicates > 0 or adjacent_repeats:
            fixed = duplicates >= 0.8 or (adjacent_repeats and duplicates < 0.01)
            plan, reason = (
                (ColorPlan('fixed') if fixed else adaptive),
                'Costly buckets with computed-coordinate repeats.',
            )
        else:
            plan, reason = ColorPlan('fixed'), 'Costly buckets with distinct coordinates.'
        compact_side = 0
        if f.unique_ratio > 0.01:
            if f.regular_axes or (
                f.largest_exact_mass < 0.01 and (duplicates >= 0.5 or f.adjacent_exact_fraction >= 0.25)
            ):
                compact_side = 256
            elif (duplicates > 0.01 and f.largest_exact_mass <= 0.2) or (
                plan.kind == 'grid' and 0.001 < duplicates <= 0.01
            ):
                compact_side = 512
        if compact_side:
            return ColorPlan(
                'grid', side=compact_side, fallback='fixed', compact=True
            ), 'Broad repeated support; compact exact duplicates and migrate to a protected fixed tree.'
        if plan.kind == 'adaptive' and 0 < duplicates <= 0.01:
            plan, reason = ColorPlan('fixed'), 'Sparse repeats in costly buckets do not justify adaptive promotion.'
    if plan.kind == 'grid':
        plan = replace(
            plan,
            fallback_side=adaptive.side,
            scan_divisor=16 if algorithm < 2 else 64,
            image_offset_budget=512 if algorithm < 2 else 0,
        )
        reason += ' Query-work guards allow one migration to adaptive buckets.'
    return plan, reason


def select_implementation(
    *,
    algorithm_name: str,
    requested_version: int | None,
    colors: Matrix[StandardFloat],
    colorspace: str,
    allrgb: bool,
    color_jitter: float,
    color_metric: float,
    representative: str,
    pixel_metric: float,
    canvas_shape: tuple[int, int],
    starts_count: int,
    square_grid: bool = True,
) -> ImplementationPlan:
    """Select from prepared coordinates; omit order strings entirely from this API."""
    version = resolve_algorithm_version(algorithm_name, requested_version)
    if version == 0:
        return ImplementationPlan(
            0,
            ColorPlan('legacy'),
            'legacy' if ALGORITHM_NAMES.index(algorithm_name) == 2 else None,
            'Explicit original growth implementation.',
        )
    algorithm = ALGORITHM_NAMES.index(algorithm_name)
    if colorspace not in ('rgb', 'oklab') or colors.ndim != 2 or colors.shape[1] != 3 or not len(colors):
        raise ValueError('Optimized color lookup requires RGB or Oklab coordinates with shape (N, 3).')
    if not isfinite(color_jitter) or color_jitter < 0 or not color_metric >= 1 or not pixel_metric >= 1:
        raise ValueError('Jitter must be finite and nonnegative; distance exponents must be at least one.')
    coordinate_type: StandardFloatType
    if colors.dtype == np.float32:
        coordinate_type = np.float32
    elif colors.dtype == np.float64:
        coordinate_type = np.float64
    else:
        raise TypeError('Optimized color lookup supports float32 and float64.')
    validate_optimized_capacity(len(colors))
    oklab = colorspace == 'oklab'
    pixel: Literal['occupancy', 'tight'] | None = (
        'occupancy'
        if square_grid and max(canvas_shape) <= 4096 and min(canvas_shape) > 0 and pixel_metric in (1, 2, 3, inf)
        else 'tight'
    )
    if algorithm != 2:
        pixel = None
    if allrgb and color_metric in (1, 2, inf):
        if algorithm < 2:
            tight = (
                algorithm == 1
                and oklab
                and color_metric == inf
                and representative in ('coordinate_minimum', 'coordinate_maximum', 'coordinate_median', 'random_member')
            )
            plan = ColorPlan(
                'grid',
                side=128 if oklab else 64,
                fallback='tight' if tight else 'adaptive',
                fallback_side=256 if oklab else 128,
                phases=4,
                image_offset_budget=128,
                local_offset_guard=False,
                scan_divisor=16,
            )
            reason = 'Allrgb classic query templates with cumulative work protection.'
        else:
            palette_side = next((s for s in (2, 4, 8, 16, 32, 64, 128, 256) if s**3 == len(colors)), 0)
            if not oklab and supports_rgb_lattice(
                palette_side=palette_side,
                coordinate_type=coordinate_type,
                distance_metric=color_metric,
                jitter=color_jitter,
            ):
                plan = ColorPlan('lattice', lattice_side=palette_side, jitter=color_jitter)
                reason = 'Exact RGB shell ordering with dtype-aware jitter bounds and expanding search.'
            elif color_metric == 2:
                plan = ColorPlan('grid', side=512 if oklab else 256, fallback_side=256 if oklab else 128)
                reason = 'Guarded insertion-only grid outside eligible RGB lattice geometry.'
            else:
                plan = ColorPlan(
                    'grid', side=512, fallback='fixed', phases=4, image_offset_budget=128, local_offset_guard=False
                )
                reason = 'Metric query templates with protected fixed-palette fallback.'
        return ImplementationPlan(version, plan, pixel, reason)
    if allrgb and algorithm == 0:
        return ImplementationPlan(
            version, ColorPlan('tight'), pixel, 'General-Lp allrgb boundary growth favors tight bounds.'
        )
    side = 256 if not oklab and len(colors) < 4096**2 else 512
    features = palette_features(colors, side)
    if (
        algorithm == 2
        and color_metric == 2
        and 1e-9 <= features.extent <= 1e150
        and features.estimated_grid_work <= 256
    ):
        features = replace(features, exact_grid_work=exact_grid_work(colors, side, starts_count))
    plan, reason = _palette_choice(algorithm, color_metric, oklab, representative, features, side)
    return ImplementationPlan(version, plan, pixel, reason)
