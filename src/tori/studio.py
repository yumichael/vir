import functools
import itertools
import math
from itertools import product
from math import prod
from pathlib import Path

import cmasher
import imageio.v3 as iio
import matplotlib as mpl
import matplotlib.pyplot as plt
import numba as nb
import numpy as np
from numba import njit, prange
from numpy import inf

from tori.core.algorithms.array import (
    copy_colors_using_unflattened_walk,
    copy_colors_using_unflattened_walk_length_mismatch,
    copy_colors_using_walk,
)
from tori.core.algorithms.spacefill import generate_moore_colors_walk
from tori.core.base.math import is_power_of_two, prod_njit, tau
from tori.core.base.misc import get_human_readable_time_delta, set_seed
from tori.core.color import (
    ColorArray,
    ColorConversionSettings,
    ColorRepresentation,
    configure_color_conversion,
    convert_colors,
    get_color_conversion_settings,
    reset_color_conversion_settings,
)
from tori.core.color.color_utilities import (
    create_full_colorspace_cycle_color_walks,
    format_image,
    format_image_255,
    format_image_with_cmap,
    get_all_rgb_colors,
)
from tori.core.vector.vector_2d import (
    add_2d,
    floordivscalar_2d,
    mul_2d,
    mulscalar_2d,
    sub_2d,
    subscalar_2d,
)
from tori.framework.parameterization.param_utilities import (
    get_param_string,
    get_param_string_new,
)
from tori.io.notebook.display import show_random_colormap, view
from tori.systems.grid_trees import (
    generate_tree_grid_artifacts,
    view_toy_grid_trees_result,
    write_grid_tree_images,
)
from tori.systems.rainbow_smoke import rainbow_smoke, rainbow_smoke_specs
