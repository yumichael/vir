import time
from collections import Counter

import colour
import matplotlib as mpl
import numpy as np
from numba import njit

from tori.core.algorithms.array import flatten_indices
from tori.core.algorithms.spacefill import get_hilbert_walk, transform_hilbert_curve
from tori.core.base.math import invert_permutation
from tori.core.base.misc import set_seed
from tori.core.color.color_utilities import flatten_rgb, get_all_rgb_colors
from tori.core.structures.grid import create_connected_2d_grid, neighborhoods
from tori.framework.parameterization.param_alias_helper import (
    AliasedValue,
    AliasedValues,
    ParamAliasHelper,
)
from tori.framework.parameterization.param_utilities import clean_param_string
from tori.systems.rainbow_smoke.rainbow_smoke import rainbow_smoke_internal_factory
from tori.systems.rainbow_smoke.rainbow_smoke_helper import (
    ColorTranslations,
    get_canvas_placements,
    get_color_reorder,
)

inf = np.inf


@njit
def make_image_from_paint(canvas_shape, paint, colors):
    image = np.zeros((*canvas_shape, 3), dtype=np.uint8)
    for i in range(canvas_shape[0]):
        for j in range(canvas_shape[1]):
            color_index = paint[i * canvas_shape[1] + j]
            assert color_index != -1
            image[i, j] = colors[color_index]
    return image


is_int_2tuple = lambda z: isinstance(z, tuple) and len(z) == 2 and isinstance(z[0], int) and isinstance(z[1], int)


rainbow_smoke_specs = ParamAliasHelper(
    dict(
        seed=dict(alias='x', type=int, allow=lambda seed: seed >= 0),
        canvas_shape=dict(alias='z', type=tuple, allow=is_int_2tuple),
        algorithm=dict(
            alias='a',
            values=AliasedValues(
                ('minimum_neighbor_ordered_colors', 0),
                ('average_neighbors_ordered_colors', 1),
                ('minimum_neighbor_all_colors', 2),
                ('average_neighbors_all_colors', 3),
            ),
        ),
        connectivity=dict(
            alias='g',
            values=AliasedValues(
                ('four', 'f'),
                ('eight', 'e'),
                ('knight', 'k'),
                ('cross2', 'c'),
                ('target', 't'),
                ('knight_3_2', 'k32'),
                ('knight_4_1', 'k41'),
                ('knight_4_3', 'k43'),
                ('knight_5_2', 'k52'),
                ('knight_5_4', 'k54'),
            )
            + tuple(neighborhoods.keys()),
            default='four',
        ),
        color_set=dict(alias='c', values=('allrgb',), default='allrgb'),
        frontier_choice_power=dict(
            alias='fcp',
            type=float,
            allow=lambda fcp: True,
            values=AliasedValues((0.0, 0)),
            default=inf,
        ),
        color_order=dict(alias=('o', 'co'), type=str, default='*'),
        colorspace=dict(
            alias=('q', 'cs'),
            values=AliasedValues(('rgb', 0), ('oklab', 1)),
        ),
        hue_offset=dict(
            alias='h',
            type=int | float,
            allow=lambda h: 0.0 <= h < 1.0 if isinstance(h, float) else h in range(360),
            default=0.0,
        ),
        start=dict(alias='s', type=str, allow=lambda start: True, values=('',), default=''),
        starts=dict(
            alias='ss',
            type=list | None,
            allow=lambda ss: ss is None or len(ss) >= 1 and all(is_int_2tuple(s) for s in ss),
            default=None,
        ),
        starts_count=dict(
            alias='sn',
            type=int | None,
            allow=lambda sn: sn is None or sn >= 1,
            default=None,
        ),
        color_jitter=dict(
            alias='cj',
            type=float,
            allow=lambda cj: cj >= 0.0,
            values=AliasedValues((0.0, 0)),
            default=0.0,
        ),
        int_type=dict(alias='int', values=(np.int64, np.int32), default=np.int64),
        float_type=dict(alias='float', values=(np.float64, np.float32), default=np.float64),
    )
)


@rainbow_smoke_specs
def rainbow_smoke(
    parameters,
    /,
    *,
    seed,
    canvas_shape,
    algorithm,
    connectivity,
    color_set,
    frontier_choice_power,
    color_order,
    colorspace,
    hue_offset,
    start,
    starts,
    starts_count,
    color_jitter,
    int_type,
    float_type,
):
    t0 = time.time()
    debug('parameters', time.time() - t0)
    assert algorithm == 'minimum_neighbor_ordered_colors'

    color_set = clean_param_string(color_set)
    color_order = clean_param_string(color_order)

    if isinstance(hue_offset, int):
        hue_offset = hue_offset / 360.0

    debug('seed', time.time() - t0)
    set_seed(seed)
    ss = np.random.SeedSequence(seed)
    child_seed_sequences = ss.spawn(5)
    rng_growth = np.random.default_rng(child_seed_sequences[0])
    rng_color_jitter = np.random.default_rng(child_seed_sequences[1])
    rng_color_shuffle = np.random.default_rng(child_seed_sequences[2])
    rng_gray_hues = np.random.default_rng(child_seed_sequences[3])
    rng_start = np.random.default_rng(child_seed_sequences[4])

    debug('canvas', time.time() - t0)
    canvas = create_connected_2d_grid(canvas_shape, connectivity)

    debug('paint', time.time() - t0)
    paint = np.full(canvas.graph.nodes_count, -1, dtype=int_type)

    debug('start', time.time() - t0)
    if start == '':
        if starts is not None:
            assert starts_count is None
            start_nodes = flatten_indices(starts, canvas, int_type)
        elif starts_count is not None:
            assert starts is None
            start_nodes = rng_start.choice(canvas.graph.nodes_count, size=starts_count, replace=False)
        else:
            assert False
    else:
        assert starts is None and starts_count is None
        start_nodes = get_canvas_placements(start, canvas=canvas, rng=rng_start)

    debug('color_set', time.time() - t0)
    colors = ColorTranslations()
    if color_set == 'allrgb':
        pixels_count = np.prod(canvas_shape)
        for color_bits in range(1, 9):
            if 2 ** (color_bits * 3) == pixels_count:
                break
        else:
            assert False, 'Canvas size wrong for all RGB'
        _original_colors = get_all_rgb_colors(color_bits) * (256 // 2**color_bits)
        colors.rgb_uint8 = _original_colors.astype(np.uint8)
    else:
        assert False

    colors.rgb = colors.rgb_uint8.astype(float_type) / 255.0

    debug('color_order', time.time() - t0)
    color_reorder = get_color_reorder(
        color_order,
        colors=colors,
        rng_color_shuffle=rng_color_shuffle,
        rng_gray_hues=rng_gray_hues,
        hue_offset=hue_offset,
    )
    ordered_colors = ColorTranslations()
    ordered_colors.rgb_uint8 = colors.rgb_uint8[color_reorder]

    debug('colorspace', time.time() - t0)
    match colorspace:
        case 'rgb':
            ordered_colors.use = colors.rgb[color_reorder]
        case 'oklab':
            if colors.oklab is None:
                colors.xyz = colors.xyz or colour.sRGB_to_XYZ(colors.rgb)
                colors.oklab = colors.oklab or colour.XYZ_to_Oklab(colors.xyz)
            ordered_colors.use = colors.oklab[color_reorder]
        case _:
            assert False

    ordered_colors.use += rng_color_jitter.random(ordered_colors.use.shape) * color_jitter

    debug('rainbow_smoke_internal_factory', time.time() - t0)
    rainbow_smoke_internal = rainbow_smoke_internal_factory(
        count_type=int_type,
        color_channel_type=float_type,
        algorithm_name=algorithm,
        frontier_choice_power=frontier_choice_power,
    )

    debug('rainbow_smoke_internal', time.time() - t0)
    t1 = time.time()
    rainbow_smoke_internal(
        rng=rng_growth,
        canvas=canvas,
        paint=paint,
        starts=start_nodes,
        colors=ordered_colors.use,
    )
    dt_internal = time.time() - t1

    debug('image', time.time() - t0)
    image = make_image_from_paint(canvas_shape, paint, ordered_colors.rgb_uint8)

    debug('return', time.time() - t0)
    return dict(
        params=parameters,
        params_aliased=rainbow_smoke_specs.convert_to_alias(**parameters),
        paint=paint,
        image=image,
        time_internal=dt_internal,
        time=time.time() - t0,
    )


debug = lambda *a, **k: print(*a, **k, flush=True)
