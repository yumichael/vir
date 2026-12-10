from collections.abc import Iterable, Mapping
from dataclasses import asdict
from typing import TypedDict, cast

import numpy as np
from numba import njit

from vir.core.algorithms.array import flatten_indices
from vir.core.base.misc import set_seed
from vir.core.base.numeric_types import (
    Array3D,
    Integer,
    Matrix,
    StandardFloat,
    StandardFloatType,
    StandardInt,
    StandardIntType,
    Vector,
    at1,
)
from vir.core.color import ColorArray, ColorRepresentation, ColorTranslations
from vir.core.color.color_utilities import get_all_rgb_colors
from vir.core.structures.grid import create_connected_2d_grid, neighborhoods
from vir.framework.parameterization.param_alias_helper import (
    AliasedValues,
    ParamAliasHelper,
    ParameterSpec,
)
from vir.framework.parameterization.param_utilities import clean_param_string
from vir.framework.progress import ProgressReporter
from vir.systems.iris import ColorDomain, Policy, compile_generator, compile_permuter
from vir.systems.rainbow_smoke.rainbow_smoke import rainbow_smoke_internal_factory
from vir.systems.rainbow_smoke.rainbow_smoke_helper import (
    get_canvas_placements,
    get_color_reorder,
    is_legacy_color_order,
)
from vir.systems.rainbow_smoke_runtime.selection import (
    resolve_algorithm_version,
    select_implementation,
    validate_optimized_capacity,
)


class RainbowSmokeResult(TypedDict):
    params: dict[str, object]
    params_aliased: dict[str, object]
    paint: Vector[StandardInt]
    image: Array3D[np.uint8]
    implementation: dict[str, object]
    timings: dict[str, float]
    time_internal: float
    time: float


class _IrisCompileSettings(TypedDict):
    environment: str
    count_dtype: StandardIntType
    value_dtype: StandardFloatType
    inexact_index_policy: Policy
    representative_read_policy: Policy


inf = np.inf


@njit
def make_image_from_paint(canvas_shape: tuple[int, int], paint: Vector[StandardInt], colors: Matrix[np.uint8]):
    image = np.zeros((*canvas_shape, 3), dtype=np.uint8)
    for i in range(canvas_shape[0]):
        for j in range(canvas_shape[1]):
            color_index = at1(paint, i * canvas_shape[1] + j)
            assert color_index != -1
            image[i, j] = colors[color_index]
    return image


def is_int_2tuple(z: object) -> bool:
    return (
        isinstance(z, tuple)
        and len(cast(tuple[object, ...], z)) == 2
        and isinstance(z[0], int)
        and isinstance(z[1], int)
    )


def _validate_algorithm_parameters(values: Mapping[str, object], supplied: frozenset[str]) -> None:
    algorithm = values['algorithm']
    version = values['legacy_algorithm']
    assert isinstance(algorithm, str)
    assert version is None or isinstance(version, int)
    resolve_algorithm_version(algorithm, version)
    algorithm_by_parameter = dict(
        frontier_choice_power='grow_by_best_neighbor_from_ordered_colors',
        neighborhood_representative_algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
        pixel_distance_metric='grow_by_closest_pixel_to_best_from_ordered_colors',
    )
    for name, allowed_algorithm in algorithm_by_parameter.items():
        if name in supplied and algorithm != allowed_algorithm:
            raise ValueError(f"'{name}' may only be supplied for algorithm '{allowed_algorithm}' (got '{algorithm}')")


rainbow_smoke_specs = ParamAliasHelper(
    dict[str, ParameterSpec](
        seed=ParameterSpec(alias='x', type=int, allow=lambda seed: isinstance(seed, int) and seed >= 0),
        canvas_shape=ParameterSpec(alias='z', type=tuple, allow=is_int_2tuple),
        algorithm=ParameterSpec(
            alias='a',
            values=AliasedValues(
                ('grow_by_best_neighbor_from_ordered_colors', 0, 'minimum_neighbor_ordered_colors'),
                ('grow_by_best_neighborhood_representative_from_ordered_colors', 1, 'average_neighbors_ordered_colors'),
                ('grow_by_closest_pixel_to_best_from_ordered_colors', 2),
            ),
        ),
        legacy_algorithm=ParameterSpec(alias='la', type=int | None, default=None),
        growth_priority=ParameterSpec(
            alias='go',
            values=AliasedValues(('node', -1), ('earliest', 0), ('latest', 1), ('random', 2)),
            default='earliest',
        ),
        connectivity=ParameterSpec(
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
        color_generator=ParameterSpec(
            alias=('c', 'color_set'),
            type=str,
            allow=lambda _color_generator: True,
            values=('allrgb',),
            default='allrgb',
        ),
        frontier_choice_power=ParameterSpec(
            alias='fcp',
            type=float,
            allow=lambda _fcp: True,
            values=AliasedValues((0.0, 0)),
            default=inf,
        ),
        neighborhood_representative_algorithm=ParameterSpec(
            alias='nra',
            values=AliasedValues(
                ('arithmetic_mean', 'a'),
                ('coordinate_median', 'md'),
                ('coordinate_minimum', 'mn'),
                ('coordinate_maximum', 'mx'),
                ('midrange', 'mr'),
                ('random_member', 'x'),
            ),
            default='arithmetic_mean',
        ),
        # The metric measuring color distance when the growth loop looks up the nearest boundary color. A number
        # selects the Lp metric with that exponent; metrics outside the Lp family would be named by string.
        color_distance_metric=ParameterSpec(
            alias='cd',
            type=int | float,
            allow=lambda cd: isinstance(cd, (int, float)) and cd >= 1.0,
            values=AliasedValues((1.0, 1), (2.0, 2), (3.0, 3), (4.0, 4), (5.0, 5), (6.0, 6), (7.0, 7), (8.0, 8)),
            default=2.0,
        ),
        # A number selects the Lp metric with that exponent; metrics outside the Lp family would be named by string.
        pixel_distance_metric=ParameterSpec(
            alias='pd',
            type=int | float,
            allow=lambda pd: isinstance(pd, (int, float)) and pd >= 1.0,
            values=AliasedValues((1.0, 1), (2.0, 2), (3.0, 3), (4.0, 4), (5.0, 5), (6.0, 6), (7.0, 7), (8.0, 8)),
            default=2.0,
        ),
        color_permuter=ParameterSpec(alias=('o', 'co', 'color_order'), type=str | None, default=None),
        colorspace=ParameterSpec(
            alias=('q', 'cs'),
            values=AliasedValues(('rgb', 0), ('oklab', 1)),
        ),
        hue_offset=ParameterSpec(
            alias='h',
            type=int | float,
            allow=lambda h: 0.0 <= h < 1.0 if isinstance(h, float) else isinstance(h, int) and h in range(360),
            default=0.0,
        ),
        start=ParameterSpec(alias='s', type=str, allow=lambda _start: True, values=('',), default=''),
        starts=ParameterSpec(
            alias='ss',
            type=list | None,
            allow=lambda ss: (
                ss is None
                or (
                    isinstance(ss, list)
                    and len(cast(list[object], ss)) >= 1
                    and all(is_int_2tuple(s) for s in cast(list[object], ss))
                )
            ),
            default=None,
        ),
        starts_count=ParameterSpec(
            alias='sn',
            type=int | None,
            allow=lambda sn: sn is None or (isinstance(sn, int) and sn >= 1),
            default=None,
        ),
        color_jitter=ParameterSpec(
            alias='cj',
            type=float,
            allow=lambda cj: isinstance(cj, float) and cj >= 0.0,
            values=AliasedValues((0.0, 0)),
            default=0.0,
        ),
        int_type=ParameterSpec(alias='int', values=AliasedValues((np.int32, 32), (np.int64, 64)), default=np.int32),
        float_type=ParameterSpec(
            alias='float', values=AliasedValues((np.float64, 64), (np.float32, 32)), default=np.float64
        ),
    ),
    validators=[_validate_algorithm_parameters],
)


@rainbow_smoke_specs
def rainbow_smoke(
    parameters: dict[str, object],
    /,
    *,
    seed: int,
    canvas_shape: tuple[int, int],
    algorithm: str,
    legacy_algorithm: int | None,
    growth_priority: str,
    connectivity: str,
    color_generator: str,
    frontier_choice_power: float,
    neighborhood_representative_algorithm: str,
    color_distance_metric: float,
    pixel_distance_metric: float,
    color_permuter: str | None,
    colorspace: str,
    hue_offset: int | float,
    start: str,
    starts: list[tuple[int, int]] | None,
    starts_count: int | None,
    color_jitter: float,
    int_type: StandardIntType,
    float_type: StandardFloatType,
):
    progress = ProgressReporter('rainbow_smoke')
    with progress.phase('validate_parameters'):
        pixels_count = canvas_shape[0] * canvas_shape[1]
        if min(canvas_shape) <= 0 or pixels_count > int(np.iinfo(int_type).max):
            raise ValueError('Canvas dimensions must be positive and its pixel count must fit int_type.')
        if resolve_algorithm_version(algorithm, legacy_algorithm) != 0:
            validate_optimized_capacity(pixels_count)
        if isinstance(hue_offset, int):
            hue_offset = hue_offset / 360.0

        # An Lp exponent is accepted as an int for convenience, but the metric is defined over real exponents.
        if isinstance(color_distance_metric, int):
            color_distance_metric = float(color_distance_metric)

    with progress.phase('initialize_random'):
        set_seed(seed)
        ss = np.random.SeedSequence(seed)
        child_seed_sequences = ss.spawn(6)
        rng_growth = np.random.default_rng(child_seed_sequences[0])
        rng_color_jitter = np.random.default_rng(child_seed_sequences[1])
        rng_color_shuffle = np.random.default_rng(child_seed_sequences[2])
        rng_gray_hues = np.random.default_rng(child_seed_sequences[3])
        rng_start = np.random.default_rng(child_seed_sequences[4])
        priority_rng = None if growth_priority == 'node' else np.random.default_rng(child_seed_sequences[5])

    with progress.phase('create_canvas'):
        canvas = create_connected_2d_grid(canvas_shape, connectivity)

    with progress.phase('allocate_paint'):
        paint = np.full(canvas.graph.nodes_count, -1, dtype=int_type)

    with progress.phase('choose_starts'):
        if start == '':
            if starts is not None:
                assert starts_count is None
                start_nodes = flatten_indices(np.asarray(starts, dtype=int_type), canvas, int_type)
            elif starts_count is not None:
                assert starts is None
                start_nodes = rng_start.choice(canvas.graph.nodes_count, size=starts_count, replace=False)
            else:
                assert False, 'bad not-`start` start parameters'
        else:
            assert starts is None and starts_count is None
            start_nodes = get_canvas_placements(start, canvas=canvas, rng=rng_start)

    with progress.phase('generate_colors'):
        pixels_count = canvas.graph.nodes_count
        iris_compile_settings = _IrisCompileSettings(
            environment='color',
            count_dtype=int_type,
            value_dtype=float_type,
            inexact_index_policy=Policy.ALLOW,
            representative_read_policy=Policy.ALLOW,
        )
        if color_generator == 'allrgb':
            for color_bits in range(1, 9):
                if 2 ** (color_bits * 3) == pixels_count:
                    break
            else:
                assert False, 'Canvas size wrong for all RGB'
            rgb_uint8 = (get_all_rgb_colors(color_bits) * (256 // (1 << color_bits))).astype(np.uint8)
            source_colors = ColorArray(rgb_uint8.astype(float_type) / 255.0, ColorRepresentation.SRGB)
            source_vectors = ColorDomain.to_vector_array(source_colors)
            color_translations = ColorTranslations(colors=source_colors, rgb_uint8=rgb_uint8)
        else:
            generator = compile_generator(
                color_generator,
                nan_output_policy=Policy.ERROR,
                **iris_compile_settings,
            )
            source_vectors = generator.generate(pixels_count, rng_key=seed)
            color_translations = ColorTranslations(colors=ColorDomain.to_color_array(source_vectors))

    with progress.phase('permute_colors'):
        if color_permuter is None:
            color_reorder = np.arange(pixels_count, dtype=int_type)
        elif is_legacy_color_order(color_permuter):
            color_reorder = get_color_reorder(
                clean_param_string(color_permuter),
                color_translations=color_translations,
                rng_color_shuffle=rng_color_shuffle,
                rng_gray_hues=rng_gray_hues,
                hue_offset=hue_offset,
            )
        else:
            permuter = compile_permuter(
                color_permuter,
                **iris_compile_settings,
            )
            color_reorder = permuter.get_permutation(source_vectors, rng_key=seed)
        assert color_translations.rgb_uint8 is not None
        ordered_rgb_uint8 = color_translations.rgb_uint8[color_reorder]

    with progress.phase('prepare_colors'):
        match colorspace:
            case 'rgb':
                representation = ColorRepresentation.SRGB
            case 'oklab':
                representation = ColorRepresentation.OKLAB
            case _:
                assert False

        ordered_colors = ColorArray(color_translations.get(representation).values[color_reorder], representation)
        ordered_colors.values[...] += rng_color_jitter.random(ordered_colors.values.shape) * color_jitter

    # Both generators produce (N, 3) palettes; conversion and the 1-D permutation preserve rank.
    # ColorArray validates float32/float64 storage, and jitter updates the same array in place.
    ordered_values = cast(Matrix[StandardFloat], ordered_colors.values)

    with progress.phase('select_implementation'):
        implementation_plan = select_implementation(
            algorithm_name=algorithm,
            requested_version=legacy_algorithm,
            colors=ordered_values,
            colorspace=colorspace,
            allrgb=color_generator == 'allrgb',
            color_jitter=color_jitter,
            color_metric=color_distance_metric,
            representative=neighborhood_representative_algorithm,
            pixel_metric=pixel_distance_metric,
            canvas_shape=canvas_shape,
            starts_count=len(cast(Vector[StandardInt], start_nodes)),
        )

    with progress.phase('compile_algorithm'):
        rainbow_smoke_internal = rainbow_smoke_internal_factory(
            int_type=int_type,
            float_type=float_type,
            algorithm_name=algorithm,
            frontier_choice_power=frontier_choice_power,
            neighborhood_representative_algorithm=neighborhood_representative_algorithm,
            color_distance_metric=color_distance_metric,
            pixel_distance_metric=pixel_distance_metric,
            implementation_plan=implementation_plan,
            growth_priority=growth_priority,
        )

    with progress.phase('grow'):
        rainbow_smoke_internal(
            rng=rng_growth,
            canvas=canvas,
            paint=paint,
            starts=cast(Iterable[Integer], start_nodes),
            colors=ordered_values,
            priority_rng=priority_rng,
        )

    with progress.phase('render_image'):
        image = make_image_from_paint(canvas_shape, paint, ordered_rgb_uint8)

    total_time = progress.finish()
    result = RainbowSmokeResult(
        params=parameters,
        params_aliased=rainbow_smoke_specs.convert_to_alias(**parameters),
        paint=paint,
        image=image,
        implementation=asdict(implementation_plan),
        timings=dict(progress.timings),
        time_internal=progress.timings['grow'],
        time=total_time,
    )
    return result
