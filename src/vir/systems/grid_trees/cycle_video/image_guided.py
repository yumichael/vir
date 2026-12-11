"""Image-adaptive grid-tree cycles with additive pixel-edge objectives."""

from typing import cast

import numpy as np
from numba import njit

from vir.core.base.numeric_types import Array3D, Matrix, Vector, at1, at2, at3
from vir.core.color.arrays import ColorArray
from vir.core.color.conversions import convert_colors
from vir.core.color.representations import ColorRepresentation
from vir.core.structures.graph import get_hamiltonian_cycle_walk
from vir.core.structures.grid import Grid2D, create_hamiltonian_cycle_grid_from_tree_grid


def is_pixel_doubled(pixels: Array3D[np.uint8]) -> bool:
    """Whether each aligned 2x2 block consists of four identical pixels."""
    h, w = pixels.shape[:2]
    if h % 2 or w % 2 or not h or not w:
        return False
    native = pixels[::2, ::2]
    return (
        np.array_equal(native, pixels[1::2, ::2])
        and np.array_equal(native, pixels[::2, 1::2])
        and np.array_equal(native, pixels[1::2, 1::2])
    )


@njit
def _box_rows(values: Matrix[np.float32], radius: int) -> Matrix[np.float32]:
    """Centered box filter with replicated boundary pixels and rolling sums."""
    h, w = values.shape
    out = np.empty_like(values)
    size = 2 * radius + 1
    for y in range(h):
        total = 0.0
        for dx in range(-radius, radius + 1):
            total += at2(values, y, min(w - 1, max(0, dx)))
        for x in range(w):
            out[y, x] = total / size
            total += at2(values, y, min(w - 1, x + radius + 1)) - at2(values, y, max(0, x - radius))
    return out


def _box_blur(values: Matrix[np.float32], radius: int) -> Matrix[np.float32]:
    return np.ascontiguousarray(_box_rows(np.ascontiguousarray(_box_rows(values, radius).T), radius).T)


@njit
def _gradient_difference(values: Matrix[np.float32]) -> Matrix[np.float32]:
    """Squared horizontal derivative minus squared vertical derivative."""
    h, w = values.shape
    out = np.empty_like(values)
    for y in range(h):
        for x in range(w):
            dx = (at2(values, y, min(x + 1, w - 1)) - at2(values, y, max(x - 1, 0))) * 0.5
            dy = (at2(values, min(y + 1, h - 1), x) - at2(values, max(y - 1, 0), x)) * 0.5
            out[y, x] = dx * dx - dy * dy
    return out


def _tensor_difference(lab: Array3D[np.float32], radii: tuple[int, ...]) -> Matrix[np.float32]:
    """Mean of scale-normalized Jxx - Jyy, using all three Oklab channels.

    Each scale uses a box prefilter and box integration of the gradient tensor.
    Only the diagonal difference affects the additive cardinal-edge objective.
    """
    result = np.zeros(lab.shape[:2], dtype=np.float32)
    for radius in radii:
        difference = np.zeros_like(result)
        for channel in range(3):
            smoothed = _box_blur(np.ascontiguousarray(lab[..., channel]), radius)
            difference += _gradient_difference(smoothed)
        difference = _box_blur(difference, radius)
        magnitude = float(cast(np.float32, np.max(np.abs(difference))))
        if magnitude > 0:
            result += difference / magnitude
    # Dividing a float32 array by a Python integer preserves its dtype and shape.
    return cast(Matrix[np.float32], result / len(radii))


@njit
def _color_edges(lab: Array3D[np.float32]) -> tuple[Matrix[np.float32], Matrix[np.float32]]:
    h, w = lab.shape[:2]
    horizontal = np.empty((h, w - 1), dtype=np.float32)
    vertical = np.empty((h - 1, w), dtype=np.float32)
    for y in range(h):
        for x in range(w):
            if x + 1 < w:
                squared = 0.0
                for c in range(3):
                    delta = at3(lab, y, x, c) - at3(lab, y, x + 1, c)
                    squared += delta * delta
                horizontal[y, x] = np.sqrt(squared)
            if y + 1 < h:
                squared = 0.0
                for c in range(3):
                    delta = at3(lab, y, x, c) - at3(lab, y + 1, x, c)
                    squared += delta * delta
                vertical[y, x] = np.sqrt(squared)
    return horizontal, vertical


def splice_edge_weights(
    horizontal: Matrix[np.float32], vertical: Matrix[np.float32]
) -> tuple[Matrix[np.float32], Matrix[np.float32]]:
    """Exact change in total pixel-edge cost for each possible tree splice.

    Horizontal pixel costs have shape (H, W-1), vertical (H-1, W), with H
    and W positive and even. Each splice adds two edges and removes two.
    """
    h, wm1 = horizontal.shape
    w = wm1 + 1
    if h < 2 or w < 2 or h % 2 or w % 2 or vertical.shape != (h - 1, w):
        raise ValueError('Pixel-edge costs must describe a grid with positive even dimensions.')
    return (
        horizontal[::2, 1::2] + horizontal[1::2, 1::2] - vertical[::2, 1:-1:2] - vertical[::2, 2::2],
        vertical[1::2, ::2] + vertical[1::2, 1::2] - horizontal[1:-1:2, ::2] - horizontal[2::2, ::2],
    )


def _block_constant_edges(
    horizontal: Matrix[np.float32], vertical: Matrix[np.float32]
) -> tuple[Matrix[np.float32], Matrix[np.float32]]:
    return 2 * horizontal, 2 * vertical


def _orientation_edges(
    difference: Matrix[np.float32], *, native: bool
) -> tuple[Matrix[np.float32], Matrix[np.float32]]:
    if native:
        return (
            difference[:, :-1] + difference[:, 1:],
            -difference[:-1, :] - difference[1:, :],
        )
    # Each of the four endpoints contributes half of Jxx-Jyy to a horizontal
    # splice, and its negative to a vertical splice.
    return (
        0.5 * (difference[::2, 1:-1:2] + difference[1::2, 1:-1:2] + difference[::2, 2::2] + difference[1::2, 2::2]),
        -0.5 * (difference[1:-1:2, ::2] + difference[1:-1:2, 1::2] + difference[2::2, ::2] + difference[2::2, 1::2]),
    )


def _accumulate(
    horizontal: Matrix[np.float32],
    vertical: Matrix[np.float32],
    costs: tuple[Matrix[np.float32], Matrix[np.float32]],
    weight: float,
) -> None:
    """Normalize each objective by its largest absolute splice cost."""
    h_cost, v_cost = costs
    maximum = max(
        float(cast(np.float32, np.max(np.abs(h_cost), initial=0))),
        float(cast(np.float32, np.max(np.abs(v_cost), initial=0))),
    )
    if maximum > 0:
        horizontal += h_cost * (weight / maximum)
        vertical += v_cost * (weight / maximum)


def image_guided_edge_weights(
    guide: Array3D[np.uint8],
    *,
    double_pixels: bool = False,
    color_weight: float = 1.0,
    orientation_weight: float = 1.0,
    segmentation_weight: float = 0.0,
    segmentation: Matrix[np.integer] | None = None,
    orientation_scales: tuple[int, ...] = (2, 8, 32),
    noise_weight: float = 0.01,
    seed: int = 0,
) -> tuple[Matrix[np.float32], Matrix[np.float32]]:
    """Return horizontal/vertical tree-edge costs for a guide image.

    With double_pixels=True, guide is at tree resolution. Otherwise it is at
    output resolution; exact 2x2 repetitions are automatically reduced before
    color conversion and tensor estimation. Segmentation can be a tree-size
    integer label map (constant over each block) or an output-size label map.
    """
    if guide.ndim != 3 or guide.shape[2] != 3 or guide.dtype != np.uint8:
        raise ValueError('Guide must be an RGB uint8 image.')
    h, w = guide.shape[:2]
    if not h or not w or (not double_pixels and (h % 2 or w % 2)):
        raise ValueError('Guide must have positive dimensions, even unless double_pixels is set.')
    tree_h, tree_w = (h, w) if double_pixels else (h // 2, w // 2)
    if 4 * tree_h * tree_w > 2**31:
        raise ValueError('The cycle exceeds the 32-bit pixel index range.')
    if any(
        not np.isfinite(weight) or weight < 0
        for weight in (color_weight, orientation_weight, segmentation_weight, noise_weight)
    ):
        raise ValueError('Objective weights must be finite and nonnegative.')
    if orientation_weight and (
        not orientation_scales or any(type(radius) is not int or radius < 0 for radius in orientation_scales)
    ):
        raise ValueError('Orientation scales must be nonnegative integer box radii.')
    if segmentation_weight and segmentation is None:
        raise ValueError('A segmentation map is required when segmentation_weight is positive.')
    if segmentation is not None and (
        segmentation.dtype.kind not in 'iu' or segmentation.shape not in ((tree_h, tree_w), (2 * tree_h, 2 * tree_w))
    ):
        raise ValueError('Segmentation must be an integer label map at tree or output resolution.')

    native = double_pixels or is_pixel_doubled(guide)
    analysis = guide[::2, ::2] if native and not double_pixels else guide
    horizontal = np.zeros((tree_h, tree_w - 1), dtype=np.float32)
    vertical = np.zeros((tree_h - 1, tree_w), dtype=np.float32)

    if color_weight or orientation_weight:
        encoded = np.ascontiguousarray(analysis, dtype=np.float32) / np.float32(255)
        lab = np.ascontiguousarray(
            convert_colors(ColorArray(encoded, ColorRepresentation.SRGB), ColorRepresentation.OKLAB).values,
            dtype=np.float32,
        ).reshape(analysis.shape)
        if color_weight:
            costs = _color_edges(lab)
            costs = _block_constant_edges(*costs) if native else splice_edge_weights(*costs)
            _accumulate(horizontal, vertical, costs, color_weight)
        if orientation_weight:
            difference = _tensor_difference(lab, orientation_scales)
            _accumulate(horizontal, vertical, _orientation_edges(difference, native=native), orientation_weight)

    if segmentation_weight and segmentation is not None:
        costs = (
            np.not_equal(segmentation[:, :-1], segmentation[:, 1:]).astype(np.float32),
            np.not_equal(segmentation[:-1, :], segmentation[1:, :]).astype(np.float32),
        )
        costs = _block_constant_edges(*costs) if segmentation.shape == (tree_h, tree_w) else splice_edge_weights(*costs)
        _accumulate(horizontal, vertical, costs, segmentation_weight)

    if noise_weight:
        rng = np.random.default_rng(seed)
        horizontal += noise_weight * (2 * rng.random(horizontal.shape, dtype=np.float32) - 1)
        vertical += noise_weight * (2 * rng.random(vertical.shape, dtype=np.float32) - 1)
    if not np.all(np.isfinite(horizontal)) or not np.all(np.isfinite(vertical)):
        raise ValueError('Combined edge costs must be finite.')
    return horizontal, vertical


@njit
def _find_root(parent: Vector[np.int32], node: int) -> int:
    while at1(parent, node) != node:
        parent[node] = at1(parent, at1(parent, node))
        node = int(at1(parent, node))
    return node


@njit
def _kruskal_tree(h: int, w: int, order: Vector[np.int64]):
    """Kruskal on implicit grid edges; no Python edge or vertex objects."""
    count = h * w
    parent = np.arange(count, dtype=np.int32)
    sizes = np.ones(count, dtype=np.int32)
    tree = Grid2D((h, w), 4)
    horizontal_count = h * (w - 1)
    selected = 0
    for edge in order:
        if edge < horizontal_count:
            y, x = divmod(int(edge), w - 1)
            ny, nx = y, x + 1
        else:
            y, x = divmod(int(edge) - horizontal_count, w)
            ny, nx = y + 1, x
        a = _find_root(parent, y * w + x)
        b = _find_root(parent, ny * w + nx)
        if a == b:
            continue
        if sizes[a] < sizes[b]:
            a, b = b, a
        parent[b] = a
        sizes[a] += sizes[b]
        tree.add_bidirectional_connection((y, x), (ny, nx))
        selected += 1
        if selected == count - 1:
            break
    return tree


def minimum_spanning_cycle(horizontal: Matrix[np.float32], vertical: Matrix[np.float32]) -> Vector[np.int32]:
    """Construct the minimum-cost grid-tree-induced Hamiltonian cycle."""
    h, wm1 = horizontal.shape
    w = wm1 + 1
    if h < 1 or w < 1 or vertical.shape != (h - 1, w):
        raise ValueError('Tree edge arrays have inconsistent dimensions.')
    if 4 * h * w > 2**31:
        raise ValueError('The cycle exceeds the 32-bit pixel index range.')
    weights = np.concatenate((horizontal.ravel(), vertical.ravel()))
    if not np.all(np.isfinite(weights)):
        raise ValueError('Tree edge costs must be finite.')
    order = np.argsort(weights, kind='stable').astype(np.int64, copy=False)
    tree = _kruskal_tree(h, w, order)
    cycle = create_hamiltonian_cycle_grid_from_tree_grid(tree)
    return get_hamiltonian_cycle_walk(cycle.graph).astype(np.int32)
