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
'''
Big breaking changes TODOs:
-   Revamp random management system.
    ```
    def program(seed):
        ss = np.random.SeedSequence(seed)
        child_seed_sequences = ss.spawn(3)
        rng0 = np.random.default_rng(child_seed_sequences[0])
        subroutine0(rng0)
        rng1 = np.random.default_rng(child_seed_sequences[1])
        subroutine1(rng1)
        rng2 = np.random.default_rng(child_seed_sequences[2])
        subroutine2(rng2)
    ```
    - Actually damn, currently using rng object is much slower than using the top level random functions inside njit environment.
        - Nevermind it's only really doing the shuffle method repeatedly.. other samplings are ok.
-   Use red-black tree instead of treap.
'''

# %%
# %load_ext autoreload
# %autoreload 3

# %%
from tori.studio import *

# %%
output_root = Path('~/Documents/archive/art/tori output/').expanduser()

# %%
view_toy_grid_trees_result()

# %%
colorspace_cycle_wraps = set(
    range(1, 1 + 1)  # list(range(1, 16)) + [2**i for i in range(1, 19 + 1)] + [3**i for i in range(1, 12 + 1)]
)  # + [5**i for i in range(1, 8 + 1)]
colorspace_cycle_walks = create_full_colorspace_cycle_color_walks(colorspace_cycle_wraps)
# colorspace_cycle_walks = None

# %% [markdown]
# ### Now the game begins
#

# %%
'''disco_katamari 4096x4096 @search_corner(seed=0001,p='radial',spiral_function='fourth',spiral_factor=1e-09,connectivity='knight',select_priority=-1)'''

# %%
play_params = dict(
    tree_shape=(4096, 4096),
    p='radial',
    spiral_function='fourth',
    # NOTES:
    # linear: use spiral_factor=10_000.0ish for size=1024
    # sqrt: use spiral_factor=1_000_000.0ish for size=1024, very similar to log, not too exciting
    # square: literally makes tiling of squares, really cool even search_corner. try spiral_factor=0.01-10_000. cycle cool too.
    #         for eight it makes octagons, for knight it makes the vertices have a shape put there too.
    #         when using nontrivial select_priority cycle_moore becomes no good
    #         previous_count=2 looks like octagons, only good for grayscale (cycle also good), colored ones too much high frequency
    #         then only good previous_count is higher, like 10, look like circles, only good for grayscale
    #         for spiral_factor: [0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3000.0]
    # cube: use spiral_factor=0.001ish for size=1024. similar fractally as the functions that grow slow
    # fourth: look like hyperbolas, not sure how it changes going up ro down but spiral_factor=0.000_001 seems decent
    #         for knight 0.000_000_001 is disco_katamari (TODO test previous_count)
    spiral_factor=1e-09,
    connectivity='knight',
    select_priority=-1,
    # invert_distance_diffs=True,
    # starts_count=1,
    # previous_count=1,
    # cloudy=0.0,
    # force_grow=0.0,
    # growth_metric_p=2.0,
    # original_start=True,
    # initial_behavior='average',
    seed=1,
)

# %%
# Overgrowth: (no generate cycle, yes corner) size=2048, 44-48 seconds
play_params = dict(
    tree_shape=(2048, 2048),
    connectivity='four',
    p='radial',
    starts_count=25,
    previous_count=1,
    cloudy=10.0,
    force_grow=0.0,
    growth_metric_p=None,
    original_start=True,
    seed=0,
)

# %%
# Disco Katamari: (no generate cycle, yes corner) size=1024, 20-25 seconds
size = 1024
play_params = dict(
    tree_shape=(size, size),
    p='radial',
    spiral_function='fourth',
    spiral_factor=1e-08,
    connectivity='knight',
    select_priority=0.5,
    previous_count=1,
    seed=1,
)

# %%
# Handdrawn squares
play_params = dict(
    tree_shape=(2048, 2048),
    p=np.inf,
    starts_count=100,
    previous_count=5,
    cloudy=1.0,
    force_grow=0.001,
    original_start=True,
    initial_behavior='average',
    seed=83,
)

# %%
# Takes 62 minutes by tree_maker_old: (no generate cycle, yes corner) size=4096, 9:33 minutes on new_low, 10:15 minutes on new_high
play_params = dict(
    tree_shape=(4096, 4096),
    connectivity='eight',
    p='radial',
    spiral_function='square',
    spiral_factor=0.01,
    select_priority=0,
    previous_count=100,
    seed=2,
)

# %%
# Cannot be handled by tree_maker_old or new_low: (no generate cycle, yes corner) size=4096, 1152 minutes
play_params = dict(
    tree_shape=(4096, 4096),
    connectivity='eight',
    p='radial',
    spiral_function='square',
    spiral_factor=0.01,
    select_priority=0,
    previous_count=np.inf,
    seed=2,
)

# %%
# 2.0 mod experiments:
play_params = dict(
    tree_shape=(1024, 1024),
    p='radial',
    spiral_function='square',
    spiral_factor=0.001,
    spiral_radius_metric='2.0mod',
    seed=1,
)

# %%
# fractal (the section experiment) search only size=4096
play_params = dict(
    tree_shape=(4096, 4096),
    connectivity='knight',
    p='radial',
    spiral_factor=1000000.0,
    # initial_behavior='zero',
    # select_priority=0,
    seed=5,
)

# %%
# perfect snail cycle search size=2048
play_params = dict(
    tree_shape=(2048, 2048),
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=2,
    cloudy=1.0,
    force_grow=10.0,
    spiral_factor=10.0,
    # original_start=True,
    # initial_behavior='average',
    seed=12,  # 57, # 137 is idk
)

# %%
play_params = dict(
    tree_shape=(1024, 1024),
    p=inf,
    starts_count=100,
    previous_count=10,
    cloudy=1.0,
    force_grow=0.001,
    seed=183,
)

# %%
# 78 170 197 210? for snail spirals

# %%
# NOTE 57 for base_canvas_shape=(2048, 2048) for starts_count=1 has start dead in the center

# %%
# Dragon Fractal: (yes generate cycle, yes corner) size=2048, 40-45 seconds
size = 2048
middle = (size - 1) / 2
play_params = dict(
    tree_shape=(size, size),
    p='radial',
    spiral_function='square',
    spiral_factor=2.9206084753373673,
    spiral_radius_metric=2.0,
    previous_count=1,
    origins=[(middle, middle)],
    starts=[(0, 0)],
    seed=1,
)

# %%
# "Interference" log spiral fractal
size = 4096
middle = (size - 1) / 2
play_params = dict(
    tree_shape=(size, size),
    connectivity='target',
    select_priority=0,
    p='radial',
    spiral_function='log',
    spiral_factor=300_000.0,
    previous_count=100,  # 100 is only 5m 7.9s, 500 is 13m 18.7s, inf is 132m 40.6s
    origins=[(0, size // 5)],  # do int(size / 4.5) for look best probably
    seed=1,
)

# %%
play_params = dict(
    tree_shape=(2048, 2048),
    p='circular',
    scaling_function='square',
    scaling_factor=0.01,  # 2.9206084753373673,  # 0.01
    # select_priority=0.5,
    # spiral_radius_metric=2.0,
    # connectivity='knight',
    search_by='value',
    circular_bands='sin',
    seed=1,
)

# %%
size = 1024
play_params = dict(
    tree_shape=(size, size),
    p='altered',
    combiner='max',
    pretransform='two_adic_power',
    select_priority=-1,
    search_by='value',
    origins=[(0, 0)],
    starts=[(size - 1, 0)],
    # starts='all',
    grid_zoom=16,
    quantize='half_ceil',
    connectivity='four',
    seed=0,
)

# %%
# Impressionism paint splatters
size = 4096
play_params = dict(
    tree_shape=(size, size),
    p='radial',  # perhaps some parameters are changed for radial
    spiral_factor=10000000.0,
    starts_count=25,
    previous_count=10,
    cloudy=1000.0,
    force_grow=0.0,
    select_priority=0.5,
    connectivity='four',
    seed=189,
)
# s0189 @search_corner(seed=0189,select_priority=0.5,invert_distance_diffs=False,p='radial',starts_count=25,previous_count=10,cloudy=0.1,force_grow=0.001,radial_spiral=10000000.0,original_start=True,initial_behavior='average').png

# %%
size = 4096  # This is coming from the original interference parameters
play_params = dict(
    tree_shape=(size, size),
    p='circular',
    scaling_function='log',
    scaling_factor=10_000_000.0,
    # origins=[(0, size // 5)],
    # starts=[(middle, middle)],
    select_priority=0.5,
    connectivity='four',
    # search_by='value',
    # circular_bands='sin',
    seed=2,
)
# 2m 26.2s for select priority 0 connectivity four | 2m 0.6s
# 1m 16.9s after changing to indirect indexing! | 1m 4.5s
# 3m 52.?s for select priority 0.5 connectivity four | 4m 0.5s
# 2m 41.9s after Array of Struct | wait tried again, got 3m 50.1s? | 3m 0.8s
# 3m 01.3s after making bookkeeping 32bit ints? why it become slower?
# 3m 25.5s for select priority 0 connectivity eight (direct arrays)
# 7m 11.2s for select priority 0.5 connectivity eight

# %%
# Dragon Fractal: (yes generate cycle, yes corner) size=2048, 40-45 seconds
size = 2048
middle = (size - 1) / 2
play_params = dict(
    tree_shape=(size, size),
    p='radial',
    spiral_function='square',
    spiral_factor=1000 % tau,  # 2.9206084753373673, # 1000 % tau
    select_priority=-1,
    # spiral_radius_metric=2.0,
    # previous_count=1,
    origins=[(middle, middle)],
    # starts=[(0, 0)],
    seed=1,
)

# %%
# Handdrawn squares
size = 2048
play_params = dict(
    tree_shape=(size, size),
    p=np.inf,
    starts_count=100,
    previous_count=5,
    # cloudy=1.0,
    cloudy0=0.67,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=0,
)

# %%
# Lollipops
size = 2048
play_params = dict(
    tree_shape=(size, size),
    p=2.0,
    # starts_count=100,
    starts='border',
    origins='match',
    previous_count=10,
    cloudy=0.2,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=0,
)

# %%
# Mandela
size = 1079  # 4001
middle = size // 2
play_params = dict(
    tree_shape=(size, size),
    p='circular',
    scaling_function='log',
    connectivity='eight',
    # search_by='value',
    # circular_bands='sin',
    scaling_preadd=-float(size - 1),
    scaling_factor=200_000.0,
    select_priority=0,
    origins=[(middle, middle)],
    # starts=[(middle, middle)],
    seed=0,
)

# %%
# OG lollipops
size = 2048
play_params = dict(
    tree_shape=(size, size),
    p=2.0,
    starts_count=100,
    previous_count=10,
    cloudy=0.2,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=173,
)

# %%
# play_folder = output_root / '2025-11-08 altered'
play_folder = output_root / '2026-08-01 native color (breaking change)'

# %% [markdown]
# ##### ok runs start here
#

# %%
print(get_param_string(**play_params))

# %%
play_generate_corner = is_power_of_two(prod(play_params['tree_shape']))
play_generate_cycle = (
    play_generate_corner
    and prod(play_params['tree_shape']) < 4096 * 4096
    and play_params.get('connectivity', 'four') == 'four'
)
play_colorspace_cycle_walks = colorspace_cycle_walks if play_generate_cycle else None
play = generate_tree_grid_artifacts(
    **play_params,
    generate_corner=play_generate_corner,
    generate_cycle=play_generate_cycle,
    colorspace_cycle_walks=play_colorspace_cycle_walks,
)

# %%
# electric_ball = play

# %%
artifact_name = 'search_grayscale'
cmap = 'cubehelix'
tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
wrap = 1  # 1024 * 4
image = play[artifact_name + '_image'] * wrap % 1.0
wrap_string = str(wrap) if wrap != 1 else ''
iio.imwrite(
    play_folder / f'{tag}{play['param_string']}{artifact_name}|{cmap}{wrap_string}.png',
    format_image_with_cmap(image, cmap),
)


def trans(image):
    return image  # np.sin(image * tau / 4)


# viridis, plasma, inferno, magma, cividis, gist_earth, ocean, cmr.ocean, cmr.flamingo, cmr.voltage, cmr.tree, cubehelix, cmr.amethyst, cmr.cosmic, cmr.arctic
# bone, cool, hot, afmhot, gist_heat
view(trans(image), cmap=cmap)

# %%
# artifact_name = 'search_grayscale'
# tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
# cmap = 'gray'
# cut = 0.5
# iio.imwrite(
#     play_folder / f'{tag}{play['param_string']}{artifact_name}|bw{cut}.png',
#     format_image_with_cmap((play[artifact_name + '_image'] >= cut).astype(np.float64), cmap),
# )


# def trans(image):
#     return image  # np.sin(image * tau / 4)


# # viridis, plasma, inferno, magma, cividis, gist_earth, ocean, cmr.ocean, cmr.flamingo, cmr.voltage, cmr.tree, cubehelix, cmr.amethyst, cmr.cosmic, cmr.arctic
# # bone, cool, hot, afmhot, gist_heat
# view(trans(play[artifact_name + '_image']) >= cut, cmap=cmap)

# %%
# artifact_name = 'search_grayscale'
# cmap = 'cmr.freeze'
# tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
# iio.imwrite(
#     play_folder / f'{tag}{play['param_string']}{artifact_name}_inverted|{cmap}.png',
#     format_image_with_cmap(1.0 - play[artifact_name + '_image'], cmap),
# )

# # viridis, plasma, inferno, magma, cividis, gist_earth, ocean, cmr.ocean, cmr.flamingo, cmr.voltage, cmr.tree, cubehelix
# view(1.0 - play[artifact_name + '_image'], cmap=cmap)

# %%
artifact_name = 'search_corner'
tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
iio.imwrite(
    play_folder / f'{tag}{play['param_string']}{artifact_name}.png',
    format_image(play[artifact_name + '_image']),
)

view(play[artifact_name + '_image'])

# %%
# artifact_name = 'search_corner'
# tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
# iio.imwrite(
#     play_folder / f'{tag}{play['param_string']}{artifact_name}_inverted.png',
#     255 - format_image(play[artifact_name + '_image']),
# )

# view(1.0 - play[artifact_name + '_image'])

# %%
artifact_name = 'cycle_grayscale'
cmap = 'cmr.emergency'
tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
wrap = 1  # 1024 * 4
image = play[artifact_name + '_image'] * wrap % 1.0
wrap_string = str(wrap) if wrap != 1 else ''
iio.imwrite(
    play_folder / f'{tag}{play['param_string']}{artifact_name}|{cmap}{wrap_string}.png',
    format_image_with_cmap(image, cmap=cmap),
)

# cmr.copper, cmr.emergency, cmr.infinity, cmr.seasons, twilight
view(image, cmap=cmap)

# %%
artifact_name = 'cycle_moore'
tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
iio.imwrite(
    play_folder / f'{tag}{play['param_string']}{artifact_name}.png',
    format_image(play[artifact_name + '_image']),
)

view(play[artifact_name + '_image'])

# %%
##### Different colormaps cycle walks

# %%
artifact_name = 'cycle_okh'
tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
iio.imwrite(
    play_folder / f'{tag}{play['param_string']}{artifact_name}.png',
    format_image(play[artifact_name + '_image']),
)

view(play[artifact_name + '_image'])

# %%
moore_bits = play['moore_bits']
cycle_skip_indexing = play['cycle_skip_indexing']
cycle_shape = play['cycle_shape']
cycle_walk = play['cycle_walk']
###
cycle_moore_images = []
seeds = (0, 1, 2, 3, 4)
chroma_scaling = 3.0
for seed in seeds:
    colors_moore_walk = generate_moore_colors_walk(seed, moore_bits)
    cycle_moore_image = copy_colors_using_walk(colors_moore_walk[cycle_skip_indexing], cycle_shape, cycle_walk)
    cycle_moore_images.append(cycle_moore_image)
cycle_moore_image = sum(cycle_moore_images) / len(cycle_moore_images)
cycle_moore_image_oklch = convert_colors(
    ColorArray(cycle_moore_image, ColorRepresentation.SRGB), ColorRepresentation.OKLCH
)
cycle_moore_image_oklch.values[..., 1] *= chroma_scaling
cycle_moore_image = convert_colors(cycle_moore_image_oklch, ColorRepresentation.SRGB).values

artifact_name = 'cycle_moore'
tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
iio.imwrite(
    play_folder / f'{tag}{play['param_string']}{artifact_name}|blended{len(seeds)}|chroma*{chroma_scaling}.png',
    format_image(cycle_moore_image),
)

view(cycle_moore_image)

# %%
moore_bits = play['moore_bits']
cycle_skip_indexing = play['cycle_skip_indexing']
cycle_shape = play['cycle_shape']
cycle_walk = play['cycle_walk']
###
cycle_moore_images_ok = []
seeds = (0, 1, 3, 4)
chroma_scaling = 2.0
for seed in seeds:
    colors_moore_walk = generate_moore_colors_walk(seed, moore_bits)
    cycle_moore_image = copy_colors_using_walk(colors_moore_walk[cycle_skip_indexing], cycle_shape, cycle_walk)
    cycle_moore_image_ok = convert_colors(
        ColorArray(cycle_moore_image, ColorRepresentation.SRGB), ColorRepresentation.OKLAB
    )
    cycle_moore_images_ok.append(cycle_moore_image_ok.values)
cycle_moore_image_ok = ColorArray(sum(cycle_moore_images_ok) / len(cycle_moore_images_ok), ColorRepresentation.OKLAB)
cycle_moore_image_oklch = convert_colors(cycle_moore_image_ok, ColorRepresentation.OKLCH)
cycle_moore_image_oklch.values[..., 1] *= chroma_scaling
cycle_moore_image_ok = convert_colors(cycle_moore_image_oklch, ColorRepresentation.OKLAB)
cycle_moore_image = convert_colors(cycle_moore_image_ok, ColorRepresentation.SRGB).values

artifact_name = 'cycle_moore'
tag = f'{play['tree_shape'][0]}x{play['tree_shape'][1]}'
iio.imwrite(
    play_folder / f'{tag}{play['param_string']}{artifact_name}|blended{len(seeds)}_ok|chroma*{chroma_scaling}.png',
    format_image(cycle_moore_image),
)

view(cycle_moore_image)
