"""Bind index operations once, keeping growth rules independent of storage.

Constructors and metric choices are captured by Numba before the growth loop.
The input-row argument lets fixed palettes and lattices retain row identity while
moving representative indexes consume coordinates. No index owns an artwork RNG.
"""

from functools import cache
from typing import Protocol, cast, final

import numpy as np

from vir.core.base.jit import from_dtype, instance_type, jitclass
from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
)
from vir.core.structures.nearest_neighbor.adaptive_buckets import get_adaptive_bucket_class
from vir.core.structures.nearest_neighbor.color_index import ColorIndexConstructor
from vir.core.structures.nearest_neighbor.guarded_color_index import (
    get_guarded_color_index_class,
    get_tree_color_index_class,
)
from vir.core.structures.nearest_neighbor.kd_tree_with_labeled_points_aabb import (
    get_kd_tree_with_labeled_points_aabb_pruning_jitclass,
)
from vir.core.structures.nearest_neighbor.live_hierarchy import get_live_hierarchy_class
from vir.core.structures.nearest_neighbor.pixel_frontier import get_pixel_frontier_class
from vir.core.structures.nearest_neighbor.rgb_lattice import get_rgb_lattice_jitclass
from vir.systems.rainbow_smoke_runtime.selection import ColorPlan

type Pixel = tuple[Integer, Integer]


class ColorLookup(Protocol):
    def __len__(self) -> int: ...
    def put(self, label: Integer, point: Vector[StandardFloat], row: Integer, /) -> None: ...
    def remove(self, label: Integer, /) -> None: ...
    def nearest(self, point: Vector[StandardFloat], row: Integer, /) -> tuple[Integer, Vector[StandardFloat]]: ...


class ColorLookupConstructor(Protocol):
    def __call__(self, colors: Matrix[StandardFloat], /) -> ColorLookup: ...


class PixelLookup(Protocol):
    def __bool__(self) -> bool: ...
    def set_priorities(self, ranks: Vector[StandardInt], nodes_by_rank: Vector[StandardInt], /) -> None: ...
    def __setitem__(self, label: Integer, coordinates: Pixel, /) -> None: ...
    def remove(self, label: Integer, /) -> None: ...
    def nearest(self, point: Pixel, /) -> tuple[Integer, object]: ...


class PixelLookupConstructor(Protocol):
    def __call__(self, height: Integer, width: Integer, /) -> PixelLookup: ...


class _PixelTree(Protocol):
    def __len__(self) -> int: ...
    def __setitem__(self, label: Integer, coordinates: Pixel, /) -> None: ...
    def remove(self, label: Integer, /) -> None: ...
    def nearest(self, point: Pixel, /) -> tuple[Integer, Vector[StandardFloat]]: ...
    def nearest_l1(self, point: Pixel, /) -> tuple[Integer, Vector[StandardFloat]]: ...
    def nearest_linf(self, point: Pixel, /) -> tuple[Integer, Vector[StandardFloat]]: ...
    def nearest_lp(self, point: Pixel, exponent: float, /) -> tuple[Integer, Vector[StandardFloat]]: ...


class _PixelTreeConstructor(Protocol):
    def __call__(self, capacity: Integer, dimensions: int, label_capacity: Integer, /) -> _PixelTree: ...


@cache
def color_lookup_class(
    plan: ColorPlan,
    metric: float,
    coordinate_type: StandardFloatType,
    count_type: StandardIntType,
) -> ColorLookupConstructor:
    """Bind a color index with the resolved integer dtype, including its fallbacks."""
    if plan.kind == 'lattice':
        Lattice = get_rgb_lattice_jitclass(count_type, coordinate_type, count_type, distance_metric=metric)
        side, jitter = plan.lattice_side, plan.jitter

        @final
        @jitclass([('index', instance_type(Lattice))])
        class LatticeLookup:
            def __init__(self, colors: Matrix[StandardFloat]) -> None:
                self.index = Lattice(colors, side, jitter)

            def __len__(self) -> int:
                return len(self.index)

            def put(self, label: Integer, _point: Vector[StandardFloat], row: Integer) -> None:
                self.index.activate(row, label)

            def remove(self, _label: Integer) -> None:
                raise ValueError('An RGB lattice lookup is insertion-only.')

            def nearest(self, _point: Vector[StandardFloat], row: Integer) -> tuple[Integer, Vector[StandardFloat]]:
                return self.index.nearest(row)

        return LatticeLookup
    Index: ColorIndexConstructor
    if plan.kind == 'grid':
        Index = get_guarded_color_index_class(
            metric,
            coordinate_type,
            count_type=count_type,
            grid_side=plan.side,
            fallback_side=plan.fallback_side,
            fallback=plan.fallback,
            phases=plan.phases,
            image_offset_budget=plan.image_offset_budget,
            local_offset_guard=plan.local_offset_guard,
            fallback_divisor=plan.scan_divisor,
            compact=plan.compact,
        )
    elif plan.kind == 'adaptive':
        Index = get_adaptive_bucket_class(metric, plan.side, coordinate_type, count_type=count_type)
    elif plan.kind == 'hierarchy':
        Index = get_live_hierarchy_class(metric, coordinate_type, count_type=count_type)
    else:
        Index = get_tree_color_index_class(
            metric,
            coordinate_type,
            fixed=plan.kind == 'fixed',
            count_type=count_type,
            maintain_tight_bounds=plan.kind != 'legacy',
        )

    @final
    @jitclass([('index', instance_type(Index))])
    class CoordinateLookup:
        def __init__(self, colors: Matrix[StandardFloat]) -> None:
            self.index = Index(colors, len(colors))

        def __len__(self) -> int:
            return len(self.index)

        def put(self, label: Integer, point: Vector[StandardFloat], row: Integer) -> None:
            self.index.put(label, point, row)

        def remove(self, label: Integer) -> None:
            self.index.remove(label)

        def nearest(self, point: Vector[StandardFloat], _row: Integer) -> tuple[Integer, Vector[StandardFloat]]:
            return self.index.nearest(point)

    return CoordinateLookup


@cache
def pixel_lookup_class(
    kind: str,
    metric: float,
    coordinate_type: StandardFloatType,
    count_type: StandardIntType,
    *,
    ranked: bool = False,
) -> PixelLookupConstructor:
    """Bind a canvas index with the resolved integer dtype."""
    if kind == 'occupancy':
        if ranked:
            return get_pixel_frontier_class(metric, count_type=count_type, ranked=True)
        return get_pixel_frontier_class(metric, count_type=count_type)
    # The original tree's generated class has no static interface. Describe just
    # the existing integer-coordinate operations at this compatibility boundary.
    Tree = cast(
        _PixelTreeConstructor,
        cast(
            object,
            get_kd_tree_with_labeled_points_aabb_pruning_jitclass(
                count_type, coordinate_type, count_type, maintain_tight_bounds=kind != 'legacy'
            ),
        ),
    )

    count_numba = from_dtype(count_type)

    @final
    @jitclass(
        [('index', instance_type(Tree))]
        + ([('ranks', count_numba[::1]), ('nodes_by_rank', count_numba[::1])] if ranked else [])
    )
    class PixelTreeLookup:
        def __init__(self, height: Integer, width: Integer) -> None:
            self.index = Tree(height * width, 2, height * width)
            if ranked:
                self.ranks: Vector[StandardInt] = np.empty(0, count_type)
                self.nodes_by_rank: Vector[StandardInt] = self.ranks

        def __bool__(self) -> bool:
            return len(self.index) > 0

        def set_priorities(self, ranks: Vector[StandardInt], nodes_by_rank: Vector[StandardInt]) -> None:
            if ranked:
                self.ranks = ranks
                self.nodes_by_rank = nodes_by_rank

        def __setitem__(self, label: Integer, point: Pixel) -> None:
            self.index[at1(self.ranks, label) if ranked else label] = point

        def remove(self, label: Integer) -> None:
            self.index.remove(at1(self.ranks, label) if ranked else label)

        def nearest(self, point: Pixel) -> tuple[Integer, Vector[StandardFloat]]:
            if metric == 2:
                label, coordinates = self.index.nearest(point)
            elif metric == 1:
                label, coordinates = self.index.nearest_l1(point)
            elif metric == np.inf:
                label, coordinates = self.index.nearest_linf(point)
            else:
                label, coordinates = self.index.nearest_lp(point, metric)
            return (at1(self.nodes_by_rank, label) if ranked else label, coordinates)

    return PixelTreeLookup
