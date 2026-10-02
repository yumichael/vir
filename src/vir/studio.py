import functools as functools
import itertools as itertools
import math as math
from importlib import import_module as _import_module
from itertools import product as product
from math import prod as prod
from pathlib import Path as Path

import imageio.v3 as iio
import matplotlib as mpl
import matplotlib.pyplot as plt
import numba as nb
import numpy as np
from numba import njit as njit
from numba import prange as prange
from numpy import inf as inf

from vir.core.algorithms.array import (
    copy_colors_using_unflattened_walk as copy_colors_using_unflattened_walk,
)
from vir.core.algorithms.array import (
    copy_colors_using_unflattened_walk_length_mismatch as copy_colors_using_unflattened_walk_length_mismatch,
)
from vir.core.algorithms.array import (
    copy_colors_using_walk as copy_colors_using_walk,
)
from vir.core.algorithms.spacefill import generate_moore_colors_walk as generate_moore_colors_walk
from vir.core.base.math import is_power_of_two as is_power_of_two
from vir.core.base.math import prod_njit as prod_njit
from vir.core.base.math import tau as tau
from vir.core.base.misc import get_human_readable_time_delta as get_human_readable_time_delta
from vir.core.base.misc import set_seed as set_seed
from vir.core.color import (
    ColorArray as ColorArray,
)
from vir.core.color import (
    ColorConversionSettings as ColorConversionSettings,
)
from vir.core.color import (
    ColorRepresentation as ColorRepresentation,
)
from vir.core.color import (
    configure_color_conversion as configure_color_conversion,
)
from vir.core.color import (
    convert_colors as convert_colors,
)
from vir.core.color import (
    get_color_conversion_settings as get_color_conversion_settings,
)
from vir.core.color import (
    reset_color_conversion_settings as reset_color_conversion_settings,
)
from vir.core.color.color_utilities import (
    create_full_colorspace_cycle_color_walks as create_full_colorspace_cycle_color_walks,
)
from vir.core.color.color_utilities import (
    format_image as format_image,
)
from vir.core.color.color_utilities import (
    format_image_255 as format_image_255,
)
from vir.core.color.color_utilities import (
    format_image_with_cmap as format_image_with_cmap,
)
from vir.core.color.color_utilities import (
    get_all_rgb_colors as get_all_rgb_colors,
)
from vir.core.vector.vector_2d import (
    add_2d as add_2d,
)
from vir.core.vector.vector_2d import (
    floordivscalar_2d as floordivscalar_2d,
)
from vir.core.vector.vector_2d import (
    mul_2d as mul_2d,
)
from vir.core.vector.vector_2d import (
    mulscalar_2d as mulscalar_2d,
)
from vir.core.vector.vector_2d import (
    sub_2d as sub_2d,
)
from vir.core.vector.vector_2d import (
    subscalar_2d as subscalar_2d,
)
from vir.framework.parameterization.param_utilities import (
    get_param_string as get_param_string,
)
from vir.framework.parameterization.param_utilities import (
    get_param_string_new as get_param_string_new,
)
from vir.io.notebook.display import show_random_colormap as show_random_colormap
from vir.io.notebook.display import view as view
from vir.systems.grid_trees import (
    generate_tree_grid_artifacts as generate_tree_grid_artifacts,
)
from vir.systems.grid_trees import (
    view_toy_grid_trees_result as view_toy_grid_trees_result,
)
from vir.systems.grid_trees import (
    write_grid_tree_images as write_grid_tree_images,
)
from vir.systems.rainbow_smoke import rainbow_smoke as rainbow_smoke
from vir.systems.rainbow_smoke import rainbow_smoke_specs as rainbow_smoke_specs

cmasher = _import_module("cmasher")

__all__ = [
    'ColorArray',
    'ColorConversionSettings',
    'ColorRepresentation',
    'Path',
    'add_2d',
    'cmasher',
    'configure_color_conversion',
    'convert_colors',
    'copy_colors_using_unflattened_walk',
    'copy_colors_using_unflattened_walk_length_mismatch',
    'copy_colors_using_walk',
    'create_full_colorspace_cycle_color_walks',
    'floordivscalar_2d',
    'format_image',
    'format_image_255',
    'format_image_with_cmap',
    'functools',
    'generate_moore_colors_walk',
    'generate_tree_grid_artifacts',
    'get_all_rgb_colors',
    'get_color_conversion_settings',
    'get_human_readable_time_delta',
    'get_param_string',
    'get_param_string_new',
    'iio',
    'inf',
    'is_power_of_two',
    'itertools',
    'math',
    'mpl',
    'mul_2d',
    'mulscalar_2d',
    'nb',
    'njit',
    'np',
    'plt',
    'prange',
    'prod',
    'prod_njit',
    'product',
    'rainbow_smoke',
    'rainbow_smoke_specs',
    'reset_color_conversion_settings',
    'set_seed',
    'show_random_colormap',
    'sub_2d',
    'subscalar_2d',
    'tau',
    'view',
    'view_toy_grid_trees_result',
    'write_grid_tree_images',
]
