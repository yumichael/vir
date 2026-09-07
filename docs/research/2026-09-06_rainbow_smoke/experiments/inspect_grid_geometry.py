"""Compare GridN cell addresses with allrgb lattice indices using one-dimensional levels."""

import json

import numpy as np


def main():
    rows = []
    for palette_side in (16, 32, 64, 128, 256):
        levels = np.arange(palette_side) * (256 // palette_side) / 255
        for grid_side in (32, 64, 128, 256):
            width = (levels[-1] - levels[0]) / grid_side
            cells = np.minimum(grid_side - 1, np.floor((levels - levels[0]) / width).astype(int))
            occupied = len(np.unique(cells)) ** 3
            rows.append(
                dict(
                    palette_side=palette_side,
                    grid_side=grid_side,
                    generator_spacing=float(levels[1] - levels[0]),
                    bucket_width=float(width),
                    same_integer_addresses=bool(np.array_equal(cells, np.arange(palette_side))),
                    occupied_cells=occupied,
                    populated_fraction=occupied / grid_side**3,
                    head_bytes=4 * grid_side**3,
                )
            )
    print(
        json.dumps(
            dict(
                method='One-dimensional unjittered generator levels; no image growth or full cubic palette allocation.',
                rows=rows,
            ),
            indent=2,
        )
    )


if __name__ == '__main__':
    main()
