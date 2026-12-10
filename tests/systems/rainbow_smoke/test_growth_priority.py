"""Compare growth priorities to exhaustive color and spatial searches."""

import numpy as np
import pytest

from vir.core.base.numeric_types import Matrix, Vector, at2
from vir.core.structures.grid import create_connected_2d_grid
from vir.systems.rainbow_smoke import rainbow_smoke, rainbow_smoke_specs
from vir.systems.rainbow_smoke.rainbow_smoke import rainbow_smoke_internal_factory
from vir.systems.rainbow_smoke_runtime.selection import ALGORITHM_NAMES, ColorPlan, ImplementationPlan


def reference_growth(
    algorithm: int,
    priority: str,
    neighbors: list[list[int]],
    colors: Matrix[np.float64],
    starts: Vector[np.int32],
    width: int,
    rng: np.random.Generator,
    priority_rng: np.random.Generator,
) -> dict[int, int]:
    painted: dict[int, int] = {}
    discovered: dict[int, int] = {}
    random_order: dict[int, int] = {}
    if priority == 'random':
        nodes = np.arange(len(colors), dtype=np.int64)
        priority_rng.shuffle(nodes)
        random_order = {int(node): rank for rank, node in enumerate(nodes)}

    def rank(node: int, order: dict[int, int]) -> int:
        match priority:
            case 'node':
                return node
            case 'random':
                return random_order[node]
            case 'latest':
                return -order[node]
            case _:
                return order[node]

    def place(node: int) -> None:
        painted[node] = len(painted)
        if priority not in ('earliest', 'latest') or algorithm == 0:
            return
        new = [n for n in neighbors[node] if n not in painted and n not in discovered]
        for i in reversed(range(1, len(new))):
            j = int(priority_rng.integers(i + 1))
            new[i], new[j] = new[j], new[i]
        for n in new:
            discovered[n] = len(discovered)

    for node in starts:
        place(int(node))

    while len(painted) < len(colors):
        incoming = len(painted)
        frontier = [n for n in range(len(colors)) if n not in painted and any(p in painted for p in neighbors[n])]

        def painted_key(node: int, row: int = incoming) -> tuple[float, int]:
            distance = sum(abs(at2(colors, painted[node], axis) - at2(colors, row, axis)) for axis in range(3))
            return float(distance), rank(node, painted)

        def representative_key(node: int, row: int = incoming) -> tuple[float, int]:
            rows = [painted[p] for p in neighbors[node] if p in painted]
            distance = sum(abs(min(at2(colors, p, axis) for p in rows) - at2(colors, row, axis)) for axis in range(3))
            return float(distance), rank(node, discovered)

        if algorithm == 0:
            boundary = [p for p in painted if any(n not in painted for n in neighbors[p])]
            best = min(boundary, key=painted_key)
            candidates = [n for n in neighbors[best] if n not in painted]
            place(candidates[int(rng.integers(len(candidates)))])
        elif algorithm == 1:
            place(min(frontier, key=representative_key))
        else:
            y, x = divmod(min(painted, key=painted_key), width)

            def pixel_key(node: int, query_y: int = y, query_x: int = x) -> tuple[int, int]:
                r, c = divmod(node, width)
                return (r - query_y) ** 2 + (c - query_x) ** 2, rank(node, discovered)

            place(min(frontier, key=pixel_key))
    return painted


@pytest.mark.parametrize('algorithm', [0, 1, 2])
@pytest.mark.parametrize('priority', ['node', 'earliest', 'latest', 'random'])
def test_growth_priority_matches_exhaustive_search(algorithm: int, priority: str) -> None:
    shape = (8, 8)
    canvas = create_connected_2d_grid(shape, 'eight')
    colors = np.random.default_rng(11).integers(0, 3, size=(64, 3)).astype(np.float64)
    starts = np.array([55, 44, 45, 9], np.int32)
    neighbors = [[int(n) for n in canvas.graph.get_neighbors(node)] for node in range(len(colors))]
    reference_rng, reference_priority_rng = np.random.default_rng(22), np.random.default_rng(33)
    expected = reference_growth(
        algorithm, priority, neighbors, colors, starts, shape[1], reference_rng, reference_priority_rng
    )

    for version in (0, 1):
        color_plan = ColorPlan('legacy') if version == 0 else ColorPlan('adaptive', side=8)
        pixel_plan = ('legacy' if version == 0 else 'occupancy') if algorithm == 2 else None
        grow = rainbow_smoke_internal_factory(
            int_type=np.int32,
            float_type=np.float64,
            algorithm_name=ALGORITHM_NAMES[algorithm],
            color_distance_metric=1.0,
            frontier_choice_power=0.0,
            neighborhood_representative_algorithm='coordinate_minimum',
            pixel_distance_metric=2.0,
            implementation_plan=ImplementationPlan(version, color_plan, pixel_plan, 'exhaustive test'),
            growth_priority=priority,
        )
        paint = np.full(len(colors), -1, np.int32)
        rng, priority_rng = np.random.default_rng(22), np.random.default_rng(33)
        grow(rng=rng, canvas=canvas, paint=paint, starts=starts, colors=colors, priority_rng=priority_rng)
        np.testing.assert_array_equal(paint, [expected[node] for node in range(len(colors))])
        assert rng.bit_generator.state == reference_rng.bit_generator.state
        assert priority_rng.bit_generator.state == reference_priority_rng.bit_generator.state


def test_public_priority_default_seed_and_preparation() -> None:
    options = dict(a=2, z=(8, 8), q=0, o='~', sn=4)
    default = rainbow_smoke(x=19, **options)
    earliest = rainbow_smoke(x=19, go=0, **options)
    np.testing.assert_array_equal(default['paint'], earliest['paint'])
    assert rainbow_smoke_specs.resolve(x=19, **options)['growth_priority'] == 'earliest'
    fixed_random = rainbow_smoke(x=19, growth_priority='random', **options)
    repeat = rainbow_smoke(x=19, go=2, **options)
    other_seed = rainbow_smoke(x=77, go=2, **options)
    np.testing.assert_array_equal(fixed_random['paint'], repeat['paint'])
    assert not np.array_equal(repeat['paint'], other_seed['paint'])
    assert not np.array_equal(default['paint'], repeat['paint'])
    for result in (earliest, fixed_random, rainbow_smoke(x=19, go=-1, **options), rainbow_smoke(x=19, go=1, **options)):
        np.testing.assert_array_equal(
            result['image'].reshape(-1, 3)[np.argsort(result['paint'])],
            default['image'].reshape(-1, 3)[np.argsort(default['paint'])],
        )
        np.testing.assert_array_equal(np.argsort(result['paint'])[:4], np.argsort(default['paint'])[:4])
