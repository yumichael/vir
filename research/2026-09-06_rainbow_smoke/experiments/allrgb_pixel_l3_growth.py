"""Pass the occupancy constructor's explicit initialization flag inside compiled growth."""

import inspect
from functools import cache
from pathlib import Path

import allrgb_pixel_l3 as prototype

base = prototype.base


@cache
def pixel_factory(scan_factor=32):
    cls = prototype.pixel_class(scan_factor)

    @prototype.pixels.nb.njit
    def create(height, width):
        return cls(height, width, False)

    return create


compiled_grow = base.common.previous.compile_source(
    inspect.getsource(prototype.compiled_grow),
    dict(vars(prototype), pixel_class=pixel_factory),
    'pixel_l3_growth_constructor',
)['compiled_grow']


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_allrgb_pixel_l3_growth.py']
    return prototype.hashes() | {
        str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.configure()
    base.previous.compiled_grow = compiled_grow
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
