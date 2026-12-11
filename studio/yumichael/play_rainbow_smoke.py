# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
#   kernelspec:
#     display_name: vir (3.12.x)
#     language: python
#     name: python3
# ---

# %%
# import os
# os.environ['NUMBA_DISABLE_JIT'] = '1'

# %%
# %load_ext autoreload
# %autoreload 3

# %%
from vir.studio import *


# %%
def get_param_key(**params):
    # Earlier filenames omit go and identify node-priority artwork.
    priority = params.pop('go', 0)
    if priority != -1:
        params['go'] = priority
    return get_param_string_new(**params)


def get_filename(play):
    return f'{get_param_key(**play['params_aliased'])}{get_human_readable_time_delta(play['time'])}.png'


# %%
output_root = Path('~/gdrive/archive/art/vir output/').expanduser()

# %%
folder_name = '2026-08-01 native color (breaking change)'

# %%
# Growth priority breaks nearest-neighbor ties.
# "earliest" (go=0, default) and "latest" (go=1) use paint or frontier discovery order.
# "random" (go=2) gives each node one seeded rank for the entire run.
# "node" (go=-1) restores the earlier row-major behavior for existing artwork.
# 4096x4096 with 32 bits => 7m 39.3s
# 3m 58.8s
# 2m 48.8s
# ---
# original    3m 5.3s | 3m 30.0s | 3m 35.9s || 2m 58.7s | 2m 49.3s | 2m 48.8s
# quickselect 3m 15.?s | 2m 51.9s | 3m 17.8s || 3m 0.0s | 3m 16.7s | 3m 13.8s | 2m 36.9s | 2m 38.6s | 2m 35.3s | 2m 34.1s
canvas_side = 512
canvas_shape = (canvas_side, canvas_side)
play = rainbow_smoke(
    canvas_shape=canvas_shape,
    # algorithm='grow_by_best_neighbor_from_ordered_colors',
    algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
    # algorithm='grow_by_closest_pixel_to_best_from_ordered_colors',
    # color_generator='<0',
    color_permuter='_c~',  # 'sf_kr;0',
    # hue_offset=2 / 3,
    colorspace='rgb',
    color_distance_metric=2,
    connectivity='knight',
    growth_priority='earliest',
    # frontier_choice_power=-inf,
    neighborhood_representative_algorithm='mn',
    # pixel_distance_metric=2,
    # start='b_~trbl',
    # starts=[(0, 0)],
    starts=[floordivscalar_2d(canvas_shape, 2)],
    # starts_count=5,
    color_jitter=1e-9,
    seed=0,
)

# %%
get_filename(play)

# %%
iio.imwrite(output_root / folder_name / get_filename(play), play['image'])

# %%
view(play['image'])

# %%
# save = play

# %%
for color_order0, color_order1, connectivity in product(
    ['_s', '_t', '_`S', '_`T'],
    ['rgb', 'rbg', 'gbr', 'grb', 'bgr', 'brg'],
    ['eight'],
):
    color_order = color_order0 + color_order1
    canvas_side = 4096
    canvas_shape = (canvas_side, canvas_side)
    play = rainbow_smoke(
        canvas_shape=canvas_shape,
        algorithm='grow_by_best_neighbor_from_ordered_colors',
        color_order=color_order,
        # hue_offset=2 / 3,
        colorspace='rgb',
        connectivity=connectivity,
        frontier_choice_power=np.inf,
        # start='b_~trbl',
        # starts=[(0, 0)],
        starts=[floordivscalar_2d(canvas_shape, 2)],
        # starts_count=1,
        color_jitter=1e-9,
        seed=0,
    )
    iio.imwrite(output_root / folder_name / get_filename(play), play['image'])

# %%
from_i = 0
for i, (connectivity, pixel_distance_metric, color_permuter, start) in enumerate(
    product(
        ['target', 'eight', 'knight', 'four'],
        [2, inf, 1],
        ['~', '_h~', 'ok_h~'],
        [1, 5, 25, 125, 'b_~trbl'],
    )
):
    if i < from_i:
        continue
    print(f'working on ----> {i}', flush=True)
    canvas_side = 4096
    canvas_shape = (canvas_side, canvas_side)
    if start == 1:
        start_params = {'starts': [floordivscalar_2d(canvas_shape, 2)]}
    elif isinstance(start, str):
        start_params = {'start': start}
    else:
        start_params = {'starts_count': start}
    pixel_distance_metric_params = {}
    if pixel_distance_metric != 2:
        pixel_distance_metric_params['pixel_distance_metric'] = pixel_distance_metric
    params = dict(
        canvas_shape=canvas_shape,
        # algorithm='grow_by_best_neighbor_from_ordered_colors',
        # algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
        algorithm='grow_by_closest_pixel_to_best_from_ordered_colors',
        # color_generator='<0',
        color_permuter=color_permuter,
        # hue_offset=2 / 3,
        colorspace='rgb',
        color_distance_metric=2,
        connectivity=connectivity,
        # frontier_choice_power=-inf,
        # neighborhood_representative_algorithm='mx',
        **pixel_distance_metric_params,
        # start='b_~trbl',
        # starts=[(0, 0)],
        # starts=[floordivscalar_2d(canvas_shape, 2)],
        # starts_count=1,
        **start_params,
        color_jitter=1e-9,
        seed=0,
    )
    params_key = get_param_key(**rainbow_smoke_specs.convert_to_alias(**params))
    has_file_already = any(True for f in (output_root / folder_name).iterdir() if f.is_file() and params_key in f.name)
    if not has_file_already:
        print(f'calculating {params_key}', flush=True)
        play = rainbow_smoke(**params)
        iio.imwrite(output_root / folder_name / get_filename(play), play['image'])
    else:
        print(f'skipping {params_key}', flush=True)

# %%
from itertools import permutations

original = 'rgb'
all_rgb_permuters = []
for word in permutations(original):
    for bits in range(8):
        create = []
        for i, key in enumerate(word):
            if (bits >> i) & 1:
                key = '`' + key.upper()
            create.append(key)
        all_rgb_permuters.append(''.join(create))

# %%
from_i = 0
for i, (connectivity, pixel_distance_metric, start, color_permuter) in enumerate(
    product(
        ['four'],
        [2],
        ['b_~t', 'b_~lr', 'b_~trbl'],
        all_rgb_permuters,
    )
):
    if i < from_i:
        continue
    print(f'working on ----> {i}', flush=True)
    canvas_side = 4096
    canvas_shape = (canvas_side, canvas_side)
    if start == 1:
        start_params = {'starts': [floordivscalar_2d(canvas_shape, 2)]}
    elif isinstance(start, str):
        start_params = {'start': start}
    else:
        start_params = {'starts_count': start}
    pixel_distance_metric_params = {}
    # if pixel_distance_metric != 2:
    #     pixel_distance_metric_params['pixel_distance_metric'] = pixel_distance_metric
    params = dict(
        canvas_shape=canvas_shape,
        # algorithm='grow_by_best_neighbor_from_ordered_colors',
        # algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
        algorithm='grow_by_closest_pixel_to_best_from_ordered_colors',
        # color_generator='<0',
        color_permuter=color_permuter,
        # hue_offset=2 / 3,
        colorspace='rgb',
        color_distance_metric=2,
        connectivity=connectivity,
        # frontier_choice_power=-inf,
        # neighborhood_representative_algorithm='mx',
        pixel_distance_metric=pixel_distance_metric,
        # start='b_~trbl',
        # starts=[(0, 0)],
        # starts=[floordivscalar_2d(canvas_shape, 2)],
        # starts_count=1,
        **start_params,
        color_jitter=1e-9,
        seed=0,
    )
    params_key = get_param_key(**rainbow_smoke_specs.convert_to_alias(**params))
    has_file_already = any(True for f in (output_root / folder_name).iterdir() if f.is_file() and params_key in f.name)
    if not has_file_already:
        print(f'calculating {params_key}', flush=True)
        play = rainbow_smoke(**params)
        iio.imwrite(output_root / folder_name / get_filename(play), play['image'])
    else:
        print(f'skipping {params_key}', flush=True)

# %%
# TODO maybe 10 hours left
from_i = 0
for i, (connectivity, color_permuter, start, colorspace) in enumerate(
    product(
        ['four'],
        ['ok_a', 'ok_`A', 'ok_b', 'ok_`B'],
        [1, 'b_~trbl'],
        ['rgb', 'oklab'],
    )
):
    if i < from_i:
        continue
    print(f'working on ----> {i}', flush=True)
    canvas_side = 4096
    canvas_shape = (canvas_side, canvas_side)
    if start == 1:
        start_params = {'starts': [floordivscalar_2d(canvas_shape, 2)]}
    elif isinstance(start, str):
        start_params = {'start': start}
    else:
        assert isinstance(start, int)
        start_params = {'starts_count': start}
    # pixel_distance_metric_params = {}
    # if pixel_distance_metric != 2:
    #     pixel_distance_metric_params['pixel_distance_metric'] = pixel_distance_metric
    params = dict(
        canvas_shape=canvas_shape,
        # algorithm='grow_by_best_neighbor_from_ordered_colors',
        # algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
        algorithm='grow_by_closest_pixel_to_best_from_ordered_colors',
        # color_generator='<0',
        color_permuter=color_permuter,
        # hue_offset=2 / 3,
        colorspace=colorspace,
        color_distance_metric=2,
        connectivity=connectivity,
        # frontier_choice_power=-inf,
        # neighborhood_representative_algorithm='mx',
        # **pixel_distance_metric_params,
        # start='b_~trbl',
        # starts=[(0, 0)],
        # starts=[floordivscalar_2d(canvas_shape, 2)],
        # starts_count=1,
        **start_params,
        color_jitter=1e-9,
        seed=0,
    )
    params_key = get_param_key(**rainbow_smoke_specs.convert_to_alias(**params))
    has_file_already = any(True for f in (output_root / folder_name).iterdir() if f.is_file() and params_key in f.name)
    if not has_file_already:
        print(f'calculating {params_key}', flush=True)
        play = rainbow_smoke(**params)
        iio.imwrite(output_root / folder_name / get_filename(play), play['image'])
    else:
        print(f'skipping {params_key}', flush=True)

# %%
# TODO this one still somewhat worth doing... takes like 10 hours per run, potentially
from_i = 0
for i, (connectivity, color_permuter, start, colorspace, neighborhood_representative_algorithm) in enumerate(
    product(
        ['four', 'knight', 'target', 'eight'],
        ['ok_a', 'ok_`A', 'ok_b', 'ok_`B', 'ok_l', 'ok_`L'],
        [1],
        ['rgb', 'oklab'],
        ['a'],
    )
):
    if i < from_i:
        continue
    print(f'working on ----> {i}', flush=True)
    canvas_side = 4096
    canvas_shape = (canvas_side, canvas_side)
    if start == 1:
        start_params = {'starts': [floordivscalar_2d(canvas_shape, 2)]}
    elif isinstance(start, str):
        start_params = {'start': start}
    else:
        assert isinstance(start, int)
        start_params = {'starts_count': start}
    # pixel_distance_metric_params = {}
    # if pixel_distance_metric != 2:
    #     pixel_distance_metric_params['pixel_distance_metric'] = pixel_distance_metric
    params = dict(
        canvas_shape=canvas_shape,
        # algorithm='grow_by_best_neighbor_from_ordered_colors',
        algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
        # algorithm='grow_by_closest_pixel_to_best_from_ordered_colors',
        # color_generator='<0',
        color_permuter=color_permuter,
        # hue_offset=2 / 3,
        colorspace=colorspace,
        color_distance_metric=2,
        connectivity=connectivity,
        # frontier_choice_power=-inf,
        neighborhood_representative_algorithm=neighborhood_representative_algorithm,
        # **pixel_distance_metric_params,
        # start='b_~trbl',
        # starts=[(0, 0)],
        # starts=[floordivscalar_2d(canvas_shape, 2)],
        # starts_count=1,
        **start_params,
        color_jitter=1e-9,
        seed=0,
    )
    params_key = get_param_key(**rainbow_smoke_specs.convert_to_alias(**params))
    has_file_already = any(True for f in (output_root / folder_name).iterdir() if f.is_file() and params_key in f.name)
    if not has_file_already:
        print(f'calculating {params_key}', flush=True)
        play = rainbow_smoke(**params)
        iio.imwrite(output_root / folder_name / get_filename(play), play['image'])
    else:
        print(f'skipping {params_key}', flush=True)

# %%
# DONE
from_i = 0
for i, (connectivity, color_permuter, start, colorspace, neighborhood_representative_algorithm) in enumerate(
    product(
        ['four'],
        ['_c~', '_`C~'],
        [1],
        ['rgb', 'oklab'],
        ['mn', 'mx'],
    )
):
    if i < from_i:
        continue
    print(f'working on ----> {i}', flush=True)
    canvas_side = 4096
    canvas_shape = (canvas_side, canvas_side)
    if start == 1:
        start_params = {'starts': [floordivscalar_2d(canvas_shape, 2)]}
    elif isinstance(start, str):
        start_params = {'start': start}
    else:
        assert isinstance(start, int)
        start_params = {'starts_count': start}
    # pixel_distance_metric_params = {}
    # if pixel_distance_metric != 2:
    #     pixel_distance_metric_params['pixel_distance_metric'] = pixel_distance_metric
    params = dict(
        canvas_shape=canvas_shape,
        # algorithm='grow_by_best_neighbor_from_ordered_colors',
        algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
        # algorithm='grow_by_closest_pixel_to_best_from_ordered_colors',
        # color_generator='<0',
        color_permuter=color_permuter,
        # hue_offset=2 / 3,
        colorspace=colorspace,
        color_distance_metric=2,
        connectivity=connectivity,
        # frontier_choice_power=-inf,
        neighborhood_representative_algorithm=neighborhood_representative_algorithm,
        # **pixel_distance_metric_params,
        # start='b_~trbl',
        # starts=[(0, 0)],
        # starts=[floordivscalar_2d(canvas_shape, 2)],
        # starts_count=1,
        **start_params,
        color_jitter=1e-9,
        seed=0,
    )
    params_key = get_param_key(**rainbow_smoke_specs.convert_to_alias(**params))
    has_file_already = any(True for f in (output_root / folder_name).iterdir() if f.is_file() and params_key in f.name)
    if not has_file_already:
        print(f'calculating {params_key}', flush=True)
        play = rainbow_smoke(**params)
        iio.imwrite(output_root / folder_name / get_filename(play), play['image'])
    else:
        print(f'skipping {params_key}', flush=True)

# %%
# TODO
from_i = 0
for i, (connectivity, colorspace, start, color_permuter) in enumerate(
    product(
        ['four'],
        ['rgb', 'oklab'],
        [25, 'b_~trbl'],
        ['_c~', '_`C~'],
    )
):
    if i < from_i:
        continue
    print(f'working on ----> {i}', flush=True)
    canvas_side = 4096
    canvas_shape = (canvas_side, canvas_side)
    if start == 1:
        start_params = {'starts': [floordivscalar_2d(canvas_shape, 2)]}
    elif isinstance(start, str):
        start_params = {'start': start}
    else:
        assert isinstance(start, int)
        start_params = {'starts_count': start}
    # pixel_distance_metric_params = {}
    # if pixel_distance_metric != 2:
    #     pixel_distance_metric_params['pixel_distance_metric'] = pixel_distance_metric
    params = dict(
        canvas_shape=canvas_shape,
        # algorithm='grow_by_best_neighbor_from_ordered_colors',
        # algorithm='grow_by_best_neighborhood_representative_from_ordered_colors',
        algorithm='grow_by_closest_pixel_to_best_from_ordered_colors',
        # color_generator='<0',
        color_permuter=color_permuter,
        # hue_offset=2 / 3,
        colorspace=colorspace,
        color_distance_metric=2,
        connectivity=connectivity,
        # frontier_choice_power=-inf,
        # neighborhood_representative_algorithm=neighborhood_representative_algorithm,
        # **pixel_distance_metric_params,
        # start='b_~trbl',
        # starts=[(0, 0)],
        # starts=[floordivscalar_2d(canvas_shape, 2)],
        # starts_count=1,
        **start_params,
        color_jitter=1e-9,
        seed=0,
    )
    params_key = get_param_key(**rainbow_smoke_specs.convert_to_alias(**params))
    has_file_already = any(True for f in (output_root / folder_name).iterdir() if f.is_file() and params_key in f.name)
    if not has_file_already:
        print(f'calculating {params_key}', flush=True)
        play = rainbow_smoke(**params)
        iio.imwrite(output_root / folder_name / get_filename(play), play['image'])
    else:
        print(f'skipping {params_key}', flush=True)

# %%
# def replace_in_filenames(folder_path, old_str, new_str, dry_run=True):
#     directory = Path(folder_path)

#     for file in directory.iterdir():
#         # Only process files, not subdirectories
#         if file.is_file() and old_str in file.name:
#             new_name = file.name.replace(old_str, new_str)
#             new_path = file.parent / new_name

#             if dry_run:
#                 print(f"[DRY RUN] Would rename: '{file.name}' -> '{new_name}'")
#             else:
#                 file.rename(new_path)
#                 print(f"Renamed: '{file.name}' -> '{new_name}'")


# replace_in_filenames(output_root / folder_name, ',cdm=', ',cd=')
