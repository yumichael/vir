from dataclasses import dataclass
from pathlib import Path
from typing import NotRequired, TypedDict, TypeGuard, cast

import numpy as np
from numba import njit
from PIL import Image

from vir.core.algorithms.array import copy_colors_using_walk
from vir.core.algorithms.spacefill import generate_moore_colors_walk, hilbert_index_to_xy
from vir.core.base.math import is_power_of_two
from vir.core.base.numeric_types import Array, Array3D, Matrix, StandardFloat, Vector, at1
from vir.core.color.color_utilities import format_image
from vir.core.structures.graph import get_hamiltonian_cycle_walk
from vir.systems.grid_trees.cycle_video.image_guided import image_guided_edge_weights, minimum_spanning_cycle
from vir.systems.grid_trees.cycle_video.reconstruct import reconstruct_moore_walk
from vir.systems.grid_trees.grid_trees_helper import create_grid_tree_using_zoom_priority
from vir.systems.grid_trees.tree_maker_new_high_float import GridTreeOptions


class CycleTreeSpec(GridTreeOptions, total=False):
    name: str
    tree_shape: tuple[int, int]


class NamedImageSpec(TypedDict, closed=True):
    name: str
    path: str | Path


class CyclePathSpec(TypedDict, closed=True):
    name: str
    path: str | Path
    require_cycle: NotRequired[bool]
    moore_seed: NotRequired[int]


type ImageSource = str | Path | Image.Image | Array[np.generic]
type ImageSpec = ImageSource | NamedImageSpec | CycleTreeSpec


class ImageGuidedCycleSpec(TypedDict, closed=True):
    guide: ImageSource | NamedImageSpec
    name: NotRequired[str]
    double_pixels: NotRequired[bool]
    color_weight: NotRequired[float]
    orientation_weight: NotRequired[float]
    segmentation_weight: NotRequired[float]
    segmentation: NotRequired[Matrix[np.integer] | None]
    orientation_scales: NotRequired[tuple[int, ...]]
    noise_weight: NotRequired[float]
    seed: NotRequired[int]


type CycleSpec = CycleTreeSpec | CyclePathSpec | ImageGuidedCycleSpec | ImageSource


def _is_path_spec(specs: CycleTreeSpec | CyclePathSpec) -> TypeGuard[CyclePathSpec]:
    return 'path' in specs


@dataclass(frozen=True)
class CycleImage:
    pixels: Array3D[np.uint8]
    # Each entry is a row-major pixel index, in traversal order.
    walk: Vector[np.int32]
    closed: bool = True
    require_neighbors: bool = True


@njit
def cycle_ranks(
    walk: Vector[np.int32], width: int, closed: bool = True, require_neighbors: bool = True
) -> Vector[np.int32]:
    ranks = np.full(len(walk), -1, dtype=np.int32)
    previous = int(at1(walk, -1))
    for rank in range(len(walk)):
        pixel = int(at1(walk, rank))
        if pixel < 0 or pixel >= len(walk) or ranks[pixel] != -1:
            raise ValueError('The cycle must visit every pixel exactly once.')
        if require_neighbors and (rank != 0 or closed):
            y, x = divmod(pixel, width)
            previous_y, previous_x = divmod(previous, width)
            if abs(y - previous_y) + abs(x - previous_x) != 1:
                raise ValueError(
                    'Consecutive traversal pixels must be four-neighbors, including wraparound for a cycle.'
                )
        ranks[pixel] = rank
        previous = pixel
    return ranks


@njit
def _moore_walk(side: int) -> Vector[np.int32]:
    """Flatten the same four Hilbert quadrants as create_2d_moore_curve_walk."""
    half = side // 2
    area = half * half
    walk = np.empty(4 * area, dtype=np.int32)
    for i in range(area):
        row, col = hilbert_index_to_xy(half, i)
        left = row * side + (half - 1 - col)
        right = row * side + (half + col)
        walk[i] = left
        walk[area + i] = left + half * side
        walk[3 * area - 1 - i] = right + half * side
        walk[4 * area - 1 - i] = right
    return walk


def load_pixels(image: ImageSource | NamedImageSpec) -> Array3D[np.uint8]:
    if isinstance(image, dict):
        image = image['path']
    if isinstance(image, (str, Path)):
        with Image.open(Path(image).expanduser()) as opened:
            return np.asarray(opened.convert('RGB'), dtype=np.uint8)
    if isinstance(image, Image.Image):
        return np.asarray(image.convert('RGB'), dtype=np.uint8)

    if image.ndim == 2:
        image = image[..., np.newaxis]
    if image.ndim != 3 or image.shape[2] not in (1, 3, 4):
        raise ValueError('Expected a grayscale, RGB, or RGBA image array.')
    if image.size == 0:
        raise ValueError('Image dimensions must be positive.')

    rgb = image[..., :3]
    if rgb.dtype.kind in 'ui':
        integers = cast(Array[np.integer], rgb)
        if integers.dtype != np.uint8 and (integers.min() < 0 or integers.max() > 255):
            raise ValueError('Integer image values must be in [0, 255].')
        rgb = rgb.astype(np.uint8, copy=False)
    elif rgb.dtype.kind == 'f':
        levels = cast(Array[StandardFloat], rgb)
        if not (0 <= levels.min() <= levels.max() <= 1):
            raise ValueError('Floating-point image values must be finite and in [0, 1].')
        rgb = format_image(levels)
    else:
        raise ValueError('Image arrays must contain integer or floating-point pixel values.')
    if rgb.shape[2] == 1:
        rgb = np.repeat(rgb, 3, axis=2)
    return np.ascontiguousarray(rgb, dtype=np.uint8)


def _tree_walk(tree_shape: tuple[int, int], options: GridTreeOptions) -> Vector[np.int32]:
    if options.get('connectivity') not in (None, 'four'):
        raise ValueError('A grid-tree cycle requires four-neighbor connectivity.')
    starts = options.get('starts')
    if isinstance(starts, list) and (
        not starts or any(not (0 <= row < tree_shape[0] and 0 <= col < tree_shape[1]) for row, col in starts)
    ):
        raise ValueError('Explicit starts must be nonempty and lie inside tree_shape.')
    try:
        cycle = create_grid_tree_using_zoom_priority(tree_shape=tree_shape, generate_cycle=True, **options)[2]
    except (AssertionError, IndexError, TypeError, ValueError) as exc:
        detail = str(exc) or 'check the tree parameters, starts, and origins'
        raise ValueError(f'Invalid grid-tree specifications ({detail}).') from exc
    assert cycle is not None
    return get_hamiltonian_cycle_walk(cycle.graph).astype(np.int32)


def _validate_moore_shape(height: int, width: int) -> None:
    if height != width or height < 2 or not is_power_of_two(height):
        raise ValueError('A standard Moore cycle requires a square image with a power-of-two side of at least 2.')


def _prepare_reference(
    source: ImageSource,
    pixels: Array3D[np.uint8] | None,
    *,
    require_cycle: bool = False,
    moore_seed: int | None = None,
) -> CycleImage:
    reference = load_pixels(source)
    if pixels is not None and pixels.shape != reference.shape:
        raise ValueError('The input and path reference images must have the same dimensions.')
    walk, closed = reconstruct_moore_walk(reference, require_cycle=require_cycle, moore_seed=moore_seed)
    if moore_seed is not None and require_cycle:
        cycle_ranks(walk, reference.shape[1])
    return CycleImage(
        reference if pixels is None else pixels,
        walk,
        closed,
        require_neighbors=moore_seed is None or require_cycle,
    )


def _starting_pixels(image: ImageSpec | None) -> Array3D[np.uint8] | None:
    if image is None:
        return None
    if not isinstance(image, dict) or 'path' in image:
        return load_pixels(image)
    return _prepare_tree_image(image, None, use_moore=False).pixels


def prepare_cycle_image(
    image: ImageSpec | None = None,
    *,
    tree_specs: CycleSpec | None = None,
    use_moore: bool | None = None,
) -> CycleImage:
    """Prepare RGB pixels and the spatial cycle used to animate them.

    An image tree spec generates the starting all-RGB image independently of
    the animation cycle. A named image spec loads its path.

    An ImageGuidedCycleSpec constructs a cycle from an independent guide image,
    which can also be supplied as a named image spec.
    Set double_pixels=True when the guide is at half the desired output dimensions.
    If image is omitted, the guide supplies the starting pixels.

    Set use_moore to True for a standard Moore curve or False for a grid-tree cycle.
    The default uses a grid-tree cycle when tree_specs is supplied and Moore otherwise.
    Without an input image, tree_specs defines the all-RGB image's color arrangement
    for either animation cycle. With an input image, tree_specs applies to grid-tree
    animation and its tree_shape can be inferred. Tree dimensions are half the image
    dimensions in (rows, columns) order.

    Pass an all-RGB reference image or a CyclePathSpec as tree_specs to recover
    its traversal. The reference also provides the starting pixels when image
    is omitted. Set moore_seed to the original Moore RGB palette seed to use its
    exact color order as a loop, including jumps between pixels. Set require_cycle
    to require four-neighbor steps throughout the loop.
    """
    if isinstance(tree_specs, dict) and 'guide' in tree_specs:
        if use_moore:
            raise ValueError('An image-guided cycle cannot use the standard Moore cycle.')
        return _prepare_image_guided(tree_specs, _starting_pixels(image))
    if use_moore is None:
        use_moore = tree_specs is None
    pixels = _starting_pixels(image)
    if tree_specs is not None:
        if not isinstance(tree_specs, dict):
            return _prepare_reference(tree_specs, pixels)
        if _is_path_spec(tree_specs):
            return _prepare_reference(
                tree_specs['path'],
                pixels,
                require_cycle=tree_specs.get('require_cycle', False),
                moore_seed=tree_specs.get('moore_seed'),
            )
    if pixels is not None and use_moore:
        height, width = pixels.shape[:2]
        _validate_moore_shape(height, width)
        if height * width > 2**31:
            raise ValueError('The cycle exceeds the 32-bit pixel index range.')
        return CycleImage(pixels, _moore_walk(height))
    if tree_specs is None:
        if pixels is None:
            raise ValueError('Supply an image or grid-tree specifications to generate one.')
        raise ValueError('Supply grid-tree specifications for a grid-tree cycle.')

    # Reference specifications returned above.
    return _prepare_tree_image(cast(CycleTreeSpec, tree_specs), pixels, use_moore=use_moore)


def _prepare_tree_image(tree_specs: CycleTreeSpec, pixels: Array3D[np.uint8] | None, *, use_moore: bool) -> CycleImage:
    options = tree_specs.copy()
    options.pop('name', None)
    tree_shape = options.pop('tree_shape', None)
    if pixels is not None:
        height, width = pixels.shape[:2]
        if height < 2 or width < 2 or height % 2 or width % 2:
            raise ValueError('A grid-tree cycle requires two positive even image dimensions.')
        inferred_shape = height // 2, width // 2
        if tree_shape is None:
            tree_shape = inferred_shape
        elif tree_shape != inferred_shape:
            raise ValueError(f'tree_shape must be {inferred_shape} for a {height}x{width} image.')

    if (
        not isinstance(tree_shape, tuple)
        or len(tree_shape) != 2
        or any(type(side) is not int or side <= 0 for side in tree_shape)
    ):
        raise ValueError('Supply tree_shape as a pair of positive integers (rows, columns).')
    if type(options.get('seed')) is not int:
        raise ValueError('Grid-tree specifications require an integer seed.')

    if 'p' not in options and 'altered_p' not in options:
        options['p'] = 'radial'

    shape = tree_shape[0] * 2, tree_shape[1] * 2
    count = shape[0] * shape[1]
    if count > 2**31:
        raise ValueError('The cycle exceeds the 32-bit pixel index range.')

    if pixels is not None:
        return CycleImage(pixels, _tree_walk(tree_shape, options))

    if use_moore:
        _validate_moore_shape(*shape)
    bits, remainder = divmod(count.bit_length() - 1, 3)
    if not is_power_of_two(count) or remainder or not 1 <= bits <= 8:
        raise ValueError(
            'An all-RGB image needs 2**(3 * bits) pixels for 1 to 8 bits per channel (4096x4096 for 8 bits).'
        )
    walk = _tree_walk(tree_shape, options)
    colors = format_image(generate_moore_colors_walk(options['seed'], bits))
    # Each entry in the color walk is an RGB triple.
    pixels = cast(Array3D[np.uint8], copy_colors_using_walk(colors, shape, walk))
    return CycleImage(pixels, _moore_walk(shape[0]) if use_moore else walk)


def _prepare_image_guided(spec: ImageGuidedCycleSpec, pixels: Array3D[np.uint8] | None) -> CycleImage:
    guide = load_pixels(spec['guide'])
    h, w = guide.shape[:2]
    double_pixels = spec.get('double_pixels', False)
    output_shape = (2 * h, 2 * w) if double_pixels else (h, w)
    if pixels is not None and pixels.shape[:2] != output_shape:
        raise ValueError('The starting image dimensions must match the image-guided cycle output.')
    costs = image_guided_edge_weights(
        guide,
        double_pixels=double_pixels,
        color_weight=spec.get('color_weight', 1.0),
        orientation_weight=spec.get('orientation_weight', 1.0),
        segmentation_weight=spec.get('segmentation_weight', 0.0),
        segmentation=spec.get('segmentation'),
        orientation_scales=spec.get('orientation_scales', (2, 8, 32)),
        noise_weight=spec.get('noise_weight', 0.01),
        seed=spec.get('seed', 0),
    )
    if pixels is None:
        pixels = np.repeat(np.repeat(guide, 2, axis=0), 2, axis=1) if double_pixels else guide
    walk = minimum_spanning_cycle(*costs)
    return CycleImage(pixels, walk)
