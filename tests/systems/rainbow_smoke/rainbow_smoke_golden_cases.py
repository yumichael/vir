"""Named public routes; deliberate interactions avoid a redundant Cartesian product."""

from dataclasses import dataclass, field

import numpy as np

from vir.core.structures.grid.grid_helper import neighborhoods


@dataclass(frozen=True)
class RainbowSmokeCase:
    name: str
    parameters: dict[str, object] = field(default_factory=dict)
    palette: str | None = None


def component_starts(name: str, shape: tuple[int, int]) -> list[tuple[int, int]]:
    """Seed every component, including isolated vertices in long-step neighborhoods."""
    unseen = {(r, c) for r in range(shape[0]) for c in range(shape[1])}
    starts: list[tuple[int, int]] = []
    while unseen:
        start = min(unseen)
        starts.append(start)
        unseen.remove(start)
        stack = [start]
        while stack:
            r, c = stack.pop()
            for dr, dc in neighborhoods[name]:
                point = r + dr, c + dc
                if point in unseen:
                    unseen.remove(point)
                    stack.append(point)
    return starts


def cases() -> list[RainbowSmokeCase]:
    result: list[RainbowSmokeCase] = []
    for algorithm in range(3):
        for q in (0, 1):
            for metric in (1.0, 2.0, 1.5, np.inf):
                result.append(RainbowSmokeCase(f'a{algorithm}_q{q}_metric_{metric}', dict(a=algorithm, q=q, cd=metric)))
        for integer in (np.int32, np.int64):
            for floating in (np.float32, np.float64):
                result.append(
                    RainbowSmokeCase(
                        f'a{algorithm}_{integer.__name__}_{floating.__name__}',
                        dict(a=algorithm, int=integer, float=floating),
                    )
                )
        for name in neighborhoods:
            result.append(
                RainbowSmokeCase(
                    f'a{algorithm}_graph_{name}', dict(a=algorithm, g=name, ss=component_starts(name, (8, 8)), sn=None)
                )
            )
        for name in ('constant', 'repeated', 'gray', 'line', 'clustered', 'sparse', 'cube_corners'):
            result.append(
                RainbowSmokeCase(
                    f'a{algorithm}_palette_{name}',
                    dict(a=algorithm, c='supplied_palette', q=algorithm % 2, cj=0.0),
                    name,
                )
            )
        result.append(RainbowSmokeCase(f'a{algorithm}_iris_scaffold', dict(a=algorithm, c='*', o='*', cj=0.0)))
        result.append(RainbowSmokeCase(f'a{algorithm}_all_starts', dict(a=algorithm, sn=64)))
        result.append(
            RainbowSmokeCase(
                f'a{algorithm}_adjacent_starts', dict(a=algorithm, ss=[(2, 2), (2, 3), (3, 3)], sn=None, cj=0.0)
            )
        )
        result.append(RainbowSmokeCase(f'a{algorithm}_rectangle', dict(a=algorithm, z=(16, 32), sn=24, g='t')))
        result.append(RainbowSmokeCase(f'a{algorithm}_thin_row', dict(a=algorithm, z=(1, 8), sn=1, g='f')))
        result.append(RainbowSmokeCase(f'a{algorithm}_thin_column', dict(a=algorithm, z=(8, 1), sn=1, g='f')))
        for priority in ('earliest', 'latest', 'random'):
            result.append(
                RainbowSmokeCase(
                    f'a{algorithm}_priority_{priority}',
                    dict(a=algorithm, go=priority, c='supplied_palette', q=0, cj=0.0, o='~'),
                    'repeated',
                )
            )
    for choice in (-np.inf, -1.5, 0.0, 1.5, np.inf):
        result.append(RainbowSmokeCase(f'a0_frontier_{choice}', dict(a=0, fcp=choice, q=0, cj=0.0)))
    for representative in ('a', 'md', 'mn', 'mx', 'mr', 'x'):
        for q in (0, 1):
            result.append(
                RainbowSmokeCase(f'a1_representative_{representative}_q{q}', dict(a=1, nra=representative, q=q, cj=0.0))
            )
    for metric in (1.0, 2.0, 3.0, 1.5, np.inf):
        result.append(RainbowSmokeCase(f'a2_pixel_{metric}', dict(a=2, pd=metric, q=0)))
    for floating in (np.float32, np.float64):
        for shape in ((2, 4), (16, 32), (64, 64)):
            result.append(
                RainbowSmokeCase(
                    f'lattice_{shape[0]}x{shape[1]}_{floating.__name__}',
                    dict(a=2, q=0, z=shape, sn=1, g='f', float=floating, cj=0.0),
                )
            )
        for jitter in (0.0, 1e-9, 1.2e-6, 0.01):
            result.append(
                RainbowSmokeCase(f'a2_jitter_{jitter}_{floating.__name__}', dict(a=2, q=0, cj=jitter, float=floating))
            )
    for prefix, keys in (('_', 'rgbhsvctl'), ('ok_', 'labch')):
        for key in keys + keys.upper():
            order = prefix + ('`' if key.isupper() else '') + key + '~'
            result.append(
                RainbowSmokeCase(
                    f'order_{prefix}{key.lower()}_{"descending" if key.isupper() else "ascending"}',
                    dict(a=0, o=order, h=45),
                )
            )
    for name, order in (
        ('none', None),
        ('shuffle', '~'),
        ('rgb', '_rgb'),
        ('hsv', '_hsv'),
        ('ctl', '_ctl'),
        ('oklab', 'ok_lab'),
        ('oklch', 'ok_lch'),
    ):
        result.append(RainbowSmokeCase(f'order_{name}_multi', dict(a=1, o=order, h=0.125)))
    for segments in ('t', 'r', 'b', 'l', 'T', 'R', 'B', 'L', 'trbl', '~trbl', 'ttrrbbll'):
        result.append(
            RainbowSmokeCase(
                f'border_{segments.lower().replace("~", "shuffled_")}_{"reversed" if segments.isupper() else "forward"}',
                dict(a=2, s='b_' + segments, sn=None),
            )
        )
    # Parse all eight corner names, both orientations, and both secondary-key paths.
    for order in ('sf_rk;0', 'sf_gy;1', 'sf~_bc;0', 'sf~_mw;1'):
        result.append(
            RainbowSmokeCase(
                'hilbert_' + order.replace('~', 'shuffle').replace(';', '_'),
                dict(a=2, c='supplied_palette', o=order, cj=0.0),
                'repeated',
            )
        )
    # The preceding corner pairs vary R/G; also exercise an edge along B and
    # the native allrgb integer palette through the full Hilbert preparation.
    result.append(RainbowSmokeCase('hilbert_blue_axis_allrgb', dict(a=2, o='sf_kb;0')))
    return result


CASES = cases()
