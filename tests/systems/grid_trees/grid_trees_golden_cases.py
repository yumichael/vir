"""Coverage inventory for the currently supported Grid Trees option families."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import cast

import numpy as np

from tests.golden_support import mapping
from tests.systems.rainbow_smoke.rainbow_smoke_golden_cases import component_starts
from vir.core.structures.grid.grid_helper import neighborhoods
from vir.systems.grid_trees import tree_maker_new_high_float as maker


@dataclass(frozen=True)
class GridTreesCase:
    name: str
    parameters: Mapping[str, object] = field(default_factory=dict[str, object])
    covers: tuple[str, ...] = ()


def cases() -> list[GridTreesCase]:
    result: list[GridTreesCase] = []
    for starts in (1, 3):
        for tree in (False, True):
            for rank in (0, -1, 2, -2, 999, -999, 0.25, 0.75):
                result.append(
                    GridTreesCase(
                        f'kernel_starts{starts}_tree{tree}_rank{rank}',
                        dict(starts_count=starts, generate_tree=tree, select_priority=rank),
                        (
                            'special' if starts == 1 else 'general',
                            'tree' if tree else 'search',
                            'heap' if rank in (0, -1) else 'treap',
                        ),
                    )
                )
    for metric in (1.0, 2.0, 3.0, np.inf, 'knight', 'radial', 'circular'):
        result.append(GridTreesCase(f'metric_{metric}', dict(p=metric), ('distance',)))
    for search in ('similarity', 'value'):
        for history in (0, 1, 4, np.inf):
            initials = (
                (None,)
                if (search == 'similarity' and history <= 1) or (search == 'value' and history == 0)
                else ('average', 'zero')
            )
            for initial in initials:
                result.append(
                    GridTreesCase(
                        f'history_{search}_{history}_{initial}',
                        dict(search_by=search, previous_count=history, initial_behavior=initial),
                        ('history', search),
                    )
                )
        for noise in ('cloudy', 'cloudy0', 'cloudy1', 'cloudy2', 'cloudy3'):
            result.append(
                GridTreesCase(
                    f'noise_{search}_{noise}',
                    {noise: 0.25, 'search_by': search, 'invert_distance_diffs': True, 'force_grow': 0.001},
                    ('noise', search, 'negative_priority'),
                )
            )
    for force in (-0.25, 0.25):
        result.append(GridTreesCase(f'force_{force}', dict(force_grow=force), ('growth_bias',)))
    for search in ('similarity', 'value'):
        for metric in ('radial', 'circular'):
            result.append(
                GridTreesCase(
                    f'angular_history_{metric}_{search}',
                    dict(
                        p=metric,
                        search_by=search,
                        previous_count=3,
                        initial_behavior='zero',
                        invert_distance_diffs=True,
                        force_grow=0.1,
                    ),
                    ('angular_wrap', 'history', search),
                )
            )
    # Fractional origins avoid poles of inverse functions. A nonzero pre-add takes
    # the general-radius calculation; zero takes the optimized squared-radius path.
    for metric, prefix in (('radial', 'spiral'), ('circular', 'scaling')):
        for function in mapping(cast(object, maker.spiral_functions)):
            for preadd in (0.0, 0.375):
                result.append(
                    GridTreesCase(
                        f'{prefix}_{function}_preadd{preadd}',
                        dict(p=metric, starts_count=None, origins=[(-0.25, -0.75)], grid_zoom=4)
                        | {f'{prefix}_function': function, f'{prefix}_factor': 0.5, f'{prefix}_preadd': preadd},
                        ('angular_function', metric, function, 'squared_radius' if preadd == 0 else 'general_radius'),
                    )
                )
    for radius in (1.0, 3.0, np.inf, 'knight', '2.0mod'):
        result.append(
            GridTreesCase(
                f'radius_{radius}',
                dict(p='radial', spiral_factor=0.25, spiral_function='fourth', spiral_radius_metric=radius),
                ('radius_metric',),
            )
        )
    for transform in mapping(cast(object, maker.altered_transform_functions)):
        for role in ('pretransform', 'posttransform'):
            result.append(
                GridTreesCase(
                    f'altered_{role}_{transform}',
                    dict(p='altered', combiner='sum') | {role: transform},
                    ('altered_transform', role, transform),
                )
            )
    for combiner in mapping(cast(object, maker.altered_combiner_functions)):
        for exponent in (1.0, 1.5):
            result.append(
                GridTreesCase(
                    f'altered_{combiner}_p{exponent}',
                    dict(p='altered', altered_p=exponent, combiner=combiner),
                    ('altered_combiner', combiner, 'unit_exponent' if exponent == 1 else 'general_exponent'),
                )
            )
    result.append(
        GridTreesCase(
            'altered_long_names_inferred',
            dict(
                p=None,
                altered_p=2.0,
                altered_pretransform='bit_count',
                altered_combiner='xor',
                altered_posttransform='two_adic_norm',
            ),
            ('altered_aliases', 'inferred_metric'),
        )
    )
    for quantize in (None, 'floor', 'half_ceil'):
        result.append(
            GridTreesCase(
                f'zoom_{quantize}',
                dict(
                    grid_zoom=1.5,
                    quantize=quantize,
                    starts_count=None,
                    starts=[(1, 2), (4, 5)],
                    origins=[(2.25, -0.75)],
                ),
                ('zoom', 'quantize', 'shared_origin'),
            )
        )
    for name, params in (
        ('default', dict(starts_count=None)),
        ('duplicates', dict(starts_count=60)),
        ('matched', dict(starts_count=None, starts=[(1, 2), (4, 5)], origins='match')),
        ('border_matched', dict(starts_count=None, starts='border', origins='match')),
        ('border_shared', dict(starts_count=None, starts='border', origins=[(2.25, 3.75)])),
        (
            'all',
            dict(
                starts_count=None,
                starts='all',
                origins=[(2.25, 3.75)],
                search_by='value',
                connectivity=None,
                generate_tree=False,
            ),
        ),
        ('bounds', dict(starts_count=None, starts='nearest', origins='bounds')),
        ('fractional', dict(starts_count=None, starts='nearest', origins=[(1.25, 2.75), (4.25, 5.75)])),
        ('clipped', dict(starts_count=None, origins=[(-2.25, 10.75), (20, -1)])),
    ):
        result.append(GridTreesCase('starts_' + name, params, ('starts_and_origins', name)))
    for name in neighborhoods:
        result.append(
            GridTreesCase(
                'graph_' + name,
                dict(
                    tree_shape=(8, 8),
                    connectivity=name,
                    starts_count=None,
                    starts=component_starts(name, (8, 8)),
                    origins='match',
                    generate_tree=False,
                ),
                ('neighborhood', name),
            )
        )
    for shape in ((1, 1), (1, 8), (8, 1), (4, 8)):
        result.append(
            GridTreesCase(f'shape_{shape[0]}x{shape[1]}', dict(tree_shape=shape, starts_count=1), ('geometry',))
        )
    return result


CASES = cases()
