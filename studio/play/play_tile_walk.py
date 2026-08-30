# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.1
#   kernelspec:
#     display_name: tori (3.12.x)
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
from tori.studio import *

# %%
from tori.core.base.math import sawtooth
from tori.core.color.color_utilities import create_full_colorspace_cycle_color_walks
from tori.systems.grid_trees.tile_walk.tile_walk import (
    generate_spiral_coordinates,
    make_all_squares_then_rectangles,
    make_mosaic_walk,
    remove_consecutive_duplicates,
    make_all_rectangles,
)


# %%
output_root = Path('~/Documents/archive/art/tori output/').expanduser()

# %%
grid_walk = np.asarray(
    [
        [0, 0],
        [0, 1],
        [0, 2],
        [1, 2],
        [1, 1],
        [1, 0],
    ]
)
tile_shapes = [[(2, 2)], [(1, 1)]]
make_mosaic_walk(grid_walk, tile_shapes, is_circular=True)

# %%
test_params = dict(
    seed=0,
    connectivity='four',
    # select_priority=-1,
    p=np.inf,
    force_grow=0.1,
    growth_metric_p=None,
    cloudy=0.1,
    starts_count=500,
    previous_count=5,
    # original_start=True,
    # initial_behavior='average',
    # invert_distance_diffs=True,
)

size = 8

test = generate_tree_grid_artifacts(tree_shape=(size, size), generate_cycle=True, generate_corner=True, **test_params)

# %%
for line in test.keys():
    print(line)

# %%
grid_walk = np.asarray([test['cycle'].unflatten_index(idx) for idx in test['cycle_walk']])

# %%
tile_shapes = [[(i, i)] for i in range(1, size + 1)][::-1]

# %%
tile_map = make_mosaic_walk(grid_walk, tile_shapes, is_circular=True)

# %%
tile_map_tuples = [((tile[0, 0], tile[0, 1]), (tile[1, 0], tile[1, 1])) for tile in tile_map]
picture = -np.ones((size * 2, size * 2), dtype=np.int64)
color = -1
seen = {}
for grid, tile in zip(grid_walk, tile_map_tuples, strict=True):
    if tile not in seen:
        color += 1
        seen[tile] = color
    color = seen[tile]
    picture[grid[0], grid[1]] = color
print(len(seen))
plt.figure(figsize=(10, 10))
# plt.imshow(picture, cmap='cmr.emergency')
show_random_colormap(picture)

# %%
remove_consecutive_duplicates(tile_map)


# %%
@njit(inline='always')
def spiral_detailed_walk(tile, out):
    generate_spiral_coordinates(tile, np.random.randint(4), np.random.randint(2), out)


@njit
def make_detailed_tile_walk(mosaic_shape, detailed_shape, tile_walk, detailed_walk_function):
    mosaic_detailed_shape = mul_2d(mosaic_shape, detailed_shape)
    unit_detailed_count = prod_njit(detailed_shape)
    rs, cs = detailed_shape
    tile_detailed_walk = np.empty((prod_njit(mosaic_detailed_shape), 2), dtype=np.int64)
    i = 0
    for tile in tile_walk:
        (r0, c0), (r1, c1) = tile
        tile_unit_count = (r1 - r0) * (c1 - c0)
        tile_detailed_count = tile_unit_count * unit_detailed_count
        tile_detailed = (r0 * rs, c0 * cs), (r1 * rs, c1 * cs)
        detailed_walk_function(tile_detailed, tile_detailed_walk[i : i + tile_detailed_count])
        i += tile_detailed_count
    return tile_detailed_walk


# %%
def make_custom_mosaic_cycle_walk(*, mosaic_shape, detailed_shape, tiles, order, detail_function, **params):
    seed = params['seed']
    assert len(mosaic_shape) == 2 and mosaic_shape[0] % 2 == 0 and mosaic_shape[1] % 2 == 0
    assert len(detailed_shape) == 2
    tree_shape = floordivscalar_2d(mosaic_shape, 2)
    # print(tree_shape)
    tree_artifacts = generate_tree_grid_artifacts(
        tree_shape=tree_shape, generate_cycle=True, generate_corner=False, **params
    )
    grid_walk = np.asarray([tree_artifacts['cycle'].unflatten_index(idx) for idx in tree_artifacts['cycle_walk']])
    # print(grid_walk.shape)
    if tiles == 'squares':
        tile_shapes = [[(i, i)] for i in range(1, min(mosaic_shape) // 2 + 1)][::-1]
    elif tiles == 'rectangles':
        tile_shapes = make_all_rectangles(min(mosaic_shape) // 2)
    elif tiles == 'squares_rectangles':
        tile_shapes = make_all_squares_then_rectangles(min(mosaic_shape) // 2)
    else:
        raise ValueError(f'Unknown tiles: {tiles}')
    tile_map = make_mosaic_walk(grid_walk, tile_shapes, is_circular=True)
    tile_walk = remove_consecutive_duplicates(tile_map)
    # print(tile_walk)
    set_seed(seed + 1)
    return make_detailed_tile_walk(mosaic_shape, detailed_shape, tile_walk, detail_function)


# %%
extra_bits = 2
mosaic_size = 2**5
detailed_size = 2**4 * extra_bits**3
mosaic_shape = (mosaic_size, mosaic_size)
detailed_shape = (detailed_size, detailed_size)
mosaic_detailed_shape = mul_2d(mosaic_shape, detailed_shape)
mosaic_detailed_count = prod(mosaic_detailed_shape)
tiles = 'squares'
order = 'walk'
params = dict(
    mosaic_shape=mosaic_shape,
    detailed_shape=detailed_shape,
    tiles=tiles,
    order=order,
    p=np.inf,
    force_grow=0.1,
    # growth_metric_p=None,
    cloudy=0.1,
    starts_count=1000,
    previous_count=1,
    # original_start=True,
    # initial_behavior='average',
    # invert_distance_diffs=True,
    select_priority=0,
    seed=2,
)
param_string = get_param_string(**params)
walk = make_custom_mosaic_cycle_walk(detail_function=spiral_detailed_walk, **params)
colors_moore_walk = generate_moore_colors_walk(0, bits=6 + extra_bits)
cycle_moore_image = copy_colors_using_unflattened_walk(colors_moore_walk, mosaic_detailed_shape, walk)
grayscale_cycle_walk_image = copy_colors_using_unflattened_walk(
    np.arange(mosaic_detailed_count) / mosaic_detailed_count, mosaic_detailed_shape, walk
)

# %%
view(cycle_moore_image)

# %%
play_folder = output_root / param_string
play_folder.mkdir(parents=True, exist_ok=True)

# %%
iio.imwrite(
    play_folder / f'{param_string}cycle_moore.png',
    format_image(cycle_moore_image),
)

# %%
2**19

# %%
3**12

# %%
5**8

# %%
wraps = (
    {1}
    # set(range(1, 16))
    # | {2**i for i in range(1, 19 + 1)}
    # | {3**i for i in range(1, 12 + 1)}
    # | {5**i for i in range(1, 8 + 1)}
)
colorspace_cycle_walks = create_full_colorspace_cycle_color_walks(wraps)

# %%
wrap = 1  # 3**9  # 1024 * 16
colorspace_walk_name = f'okh{wrap if wrap > 1 else ''}'
colorspace_cycle_walk = colorspace_cycle_walks[colorspace_walk_name]
colorspace_cycle_image = copy_colors_using_unflattened_walk(colorspace_cycle_walk.values, mosaic_detailed_shape, walk)
iio.imwrite(
    play_folder / f'{param_string}{colorspace_walk_name}.png',
    format_image(colorspace_cycle_image),
)
view(colorspace_cycle_image)

# %%

# %%
# cmr.torch cmr.ember cubehelix cmr.emengency cmr.infinity cmr.copper cmr.seasons twilight

# %%
wrap = 64  # 1024 * 16 * 4 + 1 # 3**9 # 1024 * 16
cmap = 'cmr.copper'
colormap_walk_name = f'{cmap}{wrap if wrap > 1 else ''}'
colormap_cycle_image = grayscale_cycle_walk_image * wrap % 1.0
iio.imwrite(
    play_folder / f'{param_string}{colormap_walk_name}.png',
    format_image_with_cmap(colormap_cycle_image, cmap=cmap),
)
view(colormap_cycle_image, cmap=cmap)

# %%
wrap = 64 // 2  # 3**9  # 1024 * 16
cmap = 'cmr.ocean'
colormap_walk_name = f'{cmap}.mirror{wrap if wrap > 1 else ''}'
colormap_cycle_image = sawtooth(grayscale_cycle_walk_image * wrap % 1.0)
iio.imwrite(
    play_folder / f'{param_string}{colormap_walk_name}.png',
    format_image_with_cmap(colormap_cycle_image, cmap=cmap),
)
view(colormap_cycle_image, cmap=cmap)

# %%
