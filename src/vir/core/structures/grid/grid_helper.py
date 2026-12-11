from numba import njit, prange

from vir.core.structures.grid.grid import Grid2D, GridCoordinates, GridState
from vir.core.vector.vector_2d import (
    add_2d,
    eq_2d,
    floordivscalar_2d,
    mulscalar_2d,
    sub_2d,
    subscalar_2d,
)

# cardinal_directions = np.asarray(((1, 0), (0, 1), (-1, 0), (0, -1)))
# ordinal_directions = np.asarray(((1, 1), (1, -1), (-1, 1), (-1, -1)))
# all_directions = np.concatenate((cardinal_directions, ordinal_directions))

cardinal_neighbors = ((1, 0), (0, 1), (-1, 0), (0, -1))
ordinal_neighbors = ((1, 1), (1, -1), (-1, 1), (-1, -1))
cardinal2_neighbors = ((2, 0), (0, 2), (-2, 0), (0, -2))
ordinal2_neighbors = ((2, 2), (2, -2), (-2, 2), (-2, -2))
cardinal3_neighbors = ((3, 0), (0, 3), (-3, 0), (0, -3))
ordinal3_neighbors = ((3, 3), (3, -3), (-3, 3), (-3, -3))
eight_neighbors = cardinal_neighbors + ordinal_neighbors
eight2_neighbors = cardinal2_neighbors + ordinal2_neighbors
eight3_neighbors = cardinal3_neighbors + ordinal3_neighbors
knight_neighbors = ((2, 1), (1, 2), (-1, 2), (-2, 1), (-2, -1), (-1, -2), (1, -2), (2, -1))
knight_3_2_neighbors = ((3, 2), (2, 3), (-3, -2), (-2, -3), (-3, 2), (-2, 3), (3, -2), (2, -3))
knight_4_1_neighbors = ((4, 1), (1, 4), (-4, -1), (-1, -4), (-4, 1), (-1, 4), (4, -1), (1, -4))
knight_4_3_neighbors = ((4, 3), (3, 4), (-4, -3), (-3, -4), (-4, 3), (-3, 4), (4, -3), (3, -4))
knight_5_2_neighbors = ((5, 2), (2, 5), (-5, -2), (-2, -5), (-5, 2), (-2, 5), (5, -2), (2, -5))
knight_5_4_neighbors = ((5, 4), (4, 5), (-5, -4), (-4, -5), (-5, 4), (-4, 5), (5, -4), (4, -5))

neighborhoods = dict(
    four=cardinal_neighbors,
    eight=eight_neighbors,
    knight=knight_neighbors,
    four_knight=cardinal_neighbors + knight_neighbors,
    eight_knight=eight_neighbors + knight_neighbors,
    cross2=cardinal_neighbors + cardinal2_neighbors,
    star2=eight_neighbors + eight2_neighbors,
    sixteen=eight2_neighbors + knight_neighbors,
    fence=cardinal2_neighbors + knight_neighbors,
    corner=ordinal2_neighbors + knight_neighbors,
    corner_square=ordinal_neighbors + ordinal2_neighbors + knight_neighbors,
    four_ordinal2=cardinal_neighbors + ordinal2_neighbors,
    eight_ordinal2=eight_neighbors + ordinal2_neighbors,
    diamond=cardinal_neighbors + cardinal2_neighbors + ordinal_neighbors,
    ball=eight_neighbors + cardinal2_neighbors + knight_neighbors,
    cross3=cardinal_neighbors + cardinal2_neighbors + cardinal3_neighbors,
    target=cardinal2_neighbors + cardinal3_neighbors,
    star3=eight_neighbors + eight2_neighbors + eight3_neighbors,
    knight_3_2=knight_3_2_neighbors,
    knight_4_1=knight_4_1_neighbors,
    knight_4_3=knight_4_3_neighbors,
    knight_5_2=knight_5_2_neighbors,
    knight_5_4=knight_5_4_neighbors,
)
assert len({tuple(set(neighborhood)) for neighborhood in neighborhoods.values()}) == len(neighborhoods)


@njit
def create_not_connected_2d_grid_core(shape: tuple[int, int], neighborhood: tuple[tuple[int, int], ...]):
    return Grid2D(shape, len(neighborhood))


@njit
def create_connected_2d_grid_core(shape: tuple[int, int], neighborhood: tuple[tuple[int, int], ...]):
    grid = create_not_connected_2d_grid_core(shape, neighborhood)
    m, n = shape
    # Can't use prange here for some not super clear reason
    for i in range(m):
        for j in range(n):
            for di, dj in neighborhood:
                i1, j1 = i + di, j + dj
                if not (0 <= i1 < m and 0 <= j1 < n):
                    continue
                grid.add_connection((i, j), (i1, j1))
    return grid


def create_not_connected_2d_grid(shape: tuple[int, int], neighborhood_name: str):
    return create_not_connected_2d_grid_core(shape, neighborhoods[neighborhood_name])


def create_connected_2d_grid(shape: tuple[int, int], neighborhood_name: str):
    return create_connected_2d_grid_core(shape, neighborhoods[neighborhood_name])


@njit(inline='always')
def contains_passage(grid: GridState, from_: GridCoordinates, to: GridCoordinates) -> bool:
    return grid.is_connected(from_, to)


@njit
def stringify_grid(grid: GridState, border_horizontal: str = '_', border_vertical: str = '|') -> str:
    m, n = grid.shape
    lines: list[list[str]] = []
    lines.append([' '] * (2 * n + 1) if border_horizontal == ' ' else ['ˍ'] + [border_horizontal] * (2 * n - 1) + ['ˍ'])
    for i in range(m):
        line: list[str] = []
        if border_vertical == ' ':
            if i != m - 1 and not contains_passage(grid, (i, 0), (i + 1, 0)):
                line.append('ˍ')
            else:
                line.append(border_vertical)
        else:
            line.append('|')
        for j in range(n):
            if not contains_passage(grid, (i, j), (i + 1, j)):
                line.append('_')
            else:
                line.append(' ')
            if j < n - 1:
                if not contains_passage(grid, (i, j), (i, j + 1)):
                    line.append('|')
                elif not contains_passage(grid, (i, j), (i + 1, j)) and not contains_passage(
                    grid, (i, j + 1), (i + 1, j + 1)
                ):
                    line.append('_')
                elif not contains_passage(grid, (i, j), (i + 1, j)) or not contains_passage(
                    grid, (i, j + 1), (i + 1, j + 1)
                ):
                    line.append('ˍ')
                else:
                    line.append(' ')
            else:
                line.append('|')
        if border_vertical == ' ':
            line.pop()
            if i != m - 1 and not contains_passage(grid, (i, n - 1), (i + 1, n - 1)):
                line.append('ˍ')
            else:
                line.append(border_vertical)
        lines.append(line)
    if border_horizontal == ' ':
        for t, x in enumerate(lines[-1]):
            if x == '_':
                lines[-1][t] = border_horizontal
    return '\n'.join([''.join(line) for line in lines])


# # Unoptimized
# @njit(parallel=True)
# def create_hamiltonian_cycle_grid_from_tree_grid_slower(tree):
#     cycle_shape = tree.shape * 2
#     cycle = Grid2D(cycle_shape, 2)
#     for i in prange(cycle_shape[0]):
#         for j in prange(cycle_shape[1]):
#             node = np.asarray((i, j), dtype=np.int64)  # NOTE: This `dtype` argument is mandatory!
#             center = node // 2
#             bias = (node - center * 2) * 2 - 1
#             for direction in cardinal_directions:
#                 node1 = node + direction
#                 if not ((0 <= node1) & (node1 < cycle_shape)).all():
#                     continue
#                 center1 = node1 // 2
#                 bias1 = (node1 - center1 * 2) * 2 - 1
#                 if (center == center1).all():
#                     other_center = center + (bias + bias1) // 2
#                     if not tree.is_connected(center, other_center):
#                         cycle.add_connection(node, node1)
#                 else:
#                     if tree.is_connected(center, center1):
#                         cycle.add_connection(node, node1)
#     return cycle


# # Optimized but can't be parallel so not optimized
# @njit
# def create_hamiltonian_cycle_grid_from_tree_grid_slow(tree):
#     cycle_shape = tree.shape * 2
#     cycle = Grid2D(cycle_shape, 2)
#     node = np.empty(2, dtype=np.int64)
#     center = np.empty_like(node)
#     bias = np.empty_like(node)
#     node1 = np.empty_like(node)
#     center1 = np.empty_like(node)
#     bias1 = np.empty_like(node)
#     other_center = np.empty_like(node)
#     for i in prange(cycle_shape[0]):
#         for j in prange(cycle_shape[1]):
#             node[:] = i, j
#             center[:] = node
#             center //= 2
#             bias[:] = center
#             bias *= -2
#             bias += node
#             bias *= 2
#             bias -= 1
#             for direction in cardinal_directions:
#                 node1[:] = node
#                 node1 += direction
#                 if not ((0 <= node1) & (node1 < cycle_shape)).all():
#                     continue
#                 center1[:] = node1
#                 center1 //= 2
#                 bias1[:] = center1
#                 bias1 *= -2
#                 bias1 += node1
#                 bias1 *= 2
#                 bias1 -= 1
#                 if (center == center1).all():
#                     other_center[:] = bias
#                     other_center += bias1
#                     other_center //= 2
#                     other_center += center
#                     if not tree.is_connected(center, other_center):
#                         cycle.add_connection(node, node1)
#                 else:
#                     if tree.is_connected(center, center1):
#                         cycle.add_connection(node, node1)
#     return cycle


# # Unoptimized
# @njit(parallel=True)
# def create_hamiltonian_cycle_grid_from_tree_grid_slower(tree):
#     cycle_shape = tree.shape * 2
#     cycle = Grid2D(cycle_shape, 2)
#     for i in prange(cycle_shape[0]):
#         for j in prange(cycle_shape[1]):
#             node = np.asarray((i, j), dtype=np.int64)  # NOTE: This `dtype` argument is mandatory!
#             center = node // 2
#             bias = (node - center * 2) * 2 - 1
#             for direction in cardinal_directions:
#                 node1 = node + direction
#                 if not ((0 <= node1) & (node1 < cycle_shape)).all():
#                     continue
#                 center1 = node1 // 2
#                 bias1 = (node1 - center1 * 2) * 2 - 1
#                 if (center == center1).all():
#                     other_center = center + (bias + bias1) // 2
#                     if not tree.is_connected(center, other_center):
#                         cycle.add_connection(node, node1)
#                 else:
#                     if tree.is_connected(center, center1):
#                         cycle.add_connection(node, node1)
#     return cycle
# Fastest
@njit(parallel=True)
def create_hamiltonian_cycle_grid_from_tree_grid(tree: GridState):
    tree_shape = tree.shape
    cycle_shape = mulscalar_2d(tree_shape, 2)
    cycle = Grid2D(cycle_shape, 2)
    for i in prange(cycle_shape[0]):
        for j in prange(cycle_shape[1]):
            node = (i, j)
            center = floordivscalar_2d(node, 2)
            bias = subscalar_2d(mulscalar_2d(sub_2d(node, mulscalar_2d(center, 2)), 2), 1)
            for direction in cardinal_neighbors:
                node1 = add_2d(node, direction)
                within_bounds = 0 <= node1[0] < cycle_shape[0] and 0 <= node1[1] < cycle_shape[1]
                if not within_bounds:
                    continue
                center1 = floordivscalar_2d(node1, 2)
                bias1 = subscalar_2d(mulscalar_2d(sub_2d(node1, mulscalar_2d(center1, 2)), 2), 1)
                if eq_2d(center, center1):
                    other_center = add_2d(center, floordivscalar_2d(add_2d(bias, bias1), 2))
                    # Flattening an out-of-bounds coordinate can alias a valid tree node.
                    other_in_bounds = 0 <= other_center[0] < tree_shape[0] and 0 <= other_center[1] < tree_shape[1]
                    if not other_in_bounds or not tree.is_connected(center, other_center):
                        cycle.add_connection(node, node1)
                else:
                    if tree.is_connected(center, center1):
                        cycle.add_connection(node, node1)
    return cycle
