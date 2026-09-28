from math import prod
from typing import Unpack

import numpy as np

from vir.core.algorithms.array import (
    copy_colors_using_walk,
    generate_grayscale_from_cycle_walk,
    set_walk,
)
from vir.core.algorithms.spacefill import (
    generate_corner_colors_walk,
    generate_moore_colors_walk,
)
from vir.core.base.math import is_power_of_two
from vir.core.color import ColorArray, ColorRepresentation
from vir.core.color.color_utilities import format_image, format_image_with_cmap
from vir.core.structures.graph.graph_helper import get_hamiltonian_cycle_walk
from vir.core.vector.vector_2d import mulscalar_2d
from vir.framework.parameterization.param_utilities import get_param_string
from vir.systems.grid_trees.tree_maker_new_high_float import (
    GridTreeOptions,
    GridTreeParameters,
    create_grid_tree_using_zoom_priority_new_high_previous_count_float_priority,
)

create_grid_tree_using_zoom_priority = create_grid_tree_using_zoom_priority_new_high_previous_count_float_priority


def generate_tree_grid_artifacts(
    *,
    tree_shape: tuple[int, int],
    generate_cycle: bool | None = None,
    generate_corner: bool | None = None,
    generate_moore: bool | None = None,
    colorspace_cycle_walks: dict[str, ColorArray] | None = None,
    **kwargs: Unpack[GridTreeOptions],
):
    seed = kwargs['seed']
    assert isinstance(seed, int)
    base_pixels_count = prod(tree_shape)
    if not is_power_of_two(base_pixels_count):
        warn('tree_shape does not have power of two number of pixels')
    assert isinstance(tree_shape, tuple) and len(tree_shape) == 2

    if generate_cycle is None:
        generate_cycle = 'connectivity' not in kwargs or kwargs['connectivity'] == 'four'
    if generate_corner is None:
        generate_corner = is_power_of_two(base_pixels_count)
    if generate_moore is None:
        generate_moore = generate_cycle and is_power_of_two(base_pixels_count)
    if generate_moore:
        assert generate_cycle
    generate_tree = generate_cycle

    corner_skip = corner_bits = moore_skip = moore_bits = None
    if generate_corner:
        for i in range(1, 9):
            colors_size = 1 << (i * 3)
            if colors_size % base_pixels_count == 0:
                corner_bits = i
                corner_skip = colors_size // base_pixels_count
                break
        assert corner_bits is not None
    if generate_cycle and generate_moore:
        for i in range(1, 10):
            colors_size = 1 << (i * 3)
            if colors_size % (base_pixels_count * 4) == 0:
                moore_bits = i
                moore_skip = colors_size // (base_pixels_count * 4)
                break
        assert moore_bits is not None

    if colorspace_cycle_walks:
        assert generate_cycle
        for cs_cycle_walk in colorspace_cycle_walks.values():
            assert isinstance(cs_cycle_walk, ColorArray)
            assert cs_cycle_walk.representation is ColorRepresentation.SRGB
            assert len(cs_cycle_walk.values) == prod(tree_shape) * 4

    search, tree, cycle, *_ = create_grid_tree_using_zoom_priority(
        tree_shape=tree_shape,
        generate_cycle=generate_cycle,
        generate_tree=generate_tree,
        **kwargs,
    )

    search_grayscale = np.empty(tree.shape[:2], dtype=np.int64)
    set_walk(search_grayscale, search)
    search_grayscale_image = search_grayscale / (search_grayscale.max() + 1)

    if generate_corner:
        assert corner_bits is not None
        colors_corner_walk = generate_corner_colors_walk(seed, corner_bits)
        corner_skip_indexing = slice(None, None, corner_skip)
        search_corner_image = copy_colors_using_walk(colors_corner_walk[corner_skip_indexing], tree_shape, search)

    if generate_cycle:
        assert cycle is not None
        cycle_walk = get_hamiltonian_cycle_walk(cycle.graph)

        cycle_shape = mulscalar_2d(tree_shape, 2)
        cycle_grayscale = generate_grayscale_from_cycle_walk(seed, cycle_shape, cycle_walk)
        cycle_grayscale_image = cycle_grayscale / (cycle_grayscale.max() + 1)
        cycle_skip_indexing = slice(None, None, moore_skip)
        if generate_moore:
            assert moore_bits is not None
            colors_moore_walk = generate_moore_colors_walk(seed, moore_bits)
            cycle_moore_image = copy_colors_using_walk(colors_moore_walk[cycle_skip_indexing], cycle_shape, cycle_walk)

    if colorspace_cycle_walks:
        cs_cycle_walks_output = {}
        for cs_cycle_walk_name, cs_cycle_walk in colorspace_cycle_walks.items():
            cs_image_name = 'cycle_' + cs_cycle_walk_name + '_image'
            cs_cycle_walks_output[cs_image_name] = copy_colors_using_walk(cs_cycle_walk.values, cycle_shape, cycle_walk)

    return (
        dict(locals())
        | (cs_cycle_walks_output if colorspace_cycle_walks else {})
        | dict(tree_shape=tree_shape, params=kwargs, param_string=get_param_string(**kwargs))
    )


def view_toy_grid_trees_result():
    import matplotlib.pyplot as plt

    # Just checking the classic to make sure there's no regression
    test_params: GridTreeOptions = {
        'seed': 0,
        'connectivity': 'four',
        'p': np.inf,
        'force_grow': 0.001,
        'growth_metric_p': None,
        'cloudy': 1.0,
        'starts_count': 25,
        'previous_count': 5,
        'original_start': True,
        'initial_behavior': 'average',
    }

    size = 8

    test = generate_tree_grid_artifacts(
        tree_shape=(size, size),
        generate_cycle=True,
        generate_corner=True,
        generate_moore=None,
        colorspace_cycle_walks=None,
        **test_params,
    )

    plt.figure(figsize=(2, 2))
    plt.imshow(test['search_grayscale_image'], cmap='gray')
    plt.axis('off')

    plt.figure(figsize=(2, 2))
    plt.imshow(test['search_corner_image'], cmap='gray')
    plt.axis('off')

    plt.figure(figsize=(2, 2))
    plt.imshow(test['cycle_grayscale_image'], cmap='cmr.infinity_s')
    plt.axis('off')

    plt.figure(figsize=(2, 2))
    plt.imshow(test['cycle_moore_image'])
    plt.axis('off')

    # plt.figure(figsize=(2, 2))
    # plt.imshow(test['cycle_corner_image'])
    # plt.axis('off')


def get_output_images(*, generate_cycle, generate_corner, artifacts=None, dry_run=False):
    if not dry_run:
        assert artifacts is not None
    formatted_images = {}
    if generate_cycle:
        formatted_images['cycle_grayscale'] = (
            format_image_with_cmap(artifacts['cycle_grayscale_image'], 'cmr.emergency') if not dry_run else None
        )
        formatted_images['cycle_moore'] = format_image(artifacts['cycle_moore_image']) if not dry_run else None
    formatted_images['search_grayscale'] = (
        format_image_with_cmap(artifacts['search_grayscale_image'], 'cmr.flamingo') if not dry_run else None
    )
    if generate_corner:
        formatted_images['search_corner'] = format_image(artifacts['search_corner_image']) if not dry_run else None
    return formatted_images


def write_grid_tree_images(
    *,
    tree_shape,
    seed,
    folder,
    tag,
    generate_cycle,
    generate_corner,
    use_sorted_naming_convention,
    filler=False,
    **params: Unpack[GridTreeParameters],
):
    import imageio.v3 as iio

    if not folder.exists():
        folder.mkdir(parents=True)
    param_string = get_param_string(seed=seed, **params)
    output_names = get_output_images(generate_cycle=generate_cycle, generate_corner=generate_corner, dry_run=True)
    output_files = {
        name: (
            folder / f'{tag}@{name}{param_string}.png'
            if not use_sorted_naming_convention
            else folder / f'{tag}{param_string}{name}.png'
        )
        for name in output_names.keys()
    }
    for _name, file in output_files.items():
        if file.exists():
            print(f'File {file} already exists, skipping.')
    if all(file.exists() for file in output_files.values()):
        print(f'All files exist for {param_string}, skipping generation.')
        return
    if not filler:
        artifacts = generate_tree_grid_artifacts(
            tree_shape=tree_shape,
            seed=seed,
            generate_cycle=generate_cycle,
            generate_corner=generate_corner,
            **params,
        )
        formatted_images = get_output_images(
            artifacts=artifacts, generate_cycle=generate_cycle, generate_corner=generate_corner
        )
        for name, formatted_image in formatted_images.items():
            file = output_files[name]
            if not file.exists():
                iio.imwrite(file, formatted_image)
    else:
        for _name, file in output_files.items():
            if not file.exists():
                iio.imwrite(file, np.full((256, 256, 3), ((0, 255, 0) if params else (255, 0, 0)), dtype=np.uint8))


warn = print
