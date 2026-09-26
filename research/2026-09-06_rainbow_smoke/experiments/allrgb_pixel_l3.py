"""Extend the square-canvas occupancy index to exact integer cubed distance through 4096x4096."""

import inspect
from functools import cache
from pathlib import Path

import allrgb_audit as base
import pixel_frontier_indexes as pixels


@cache
def pixel_class(scan_factor=32):
    replace, compile_source = base.common.previous.replace, base.common.previous.compile_source
    source = inspect.getsource(getattr(pixels.measure, 'py_func', pixels.measure))
    source = replace(
        source,
        '    return max(abs(dy), abs(dx))',
        '''    if metric == 3:
        y, x = np.int64(abs(dy)), np.int64(abs(dx))
        return y * y * y + x * x * x
    return max(abs(dy), abs(dx))''',
    )
    namespace = dict(vars(pixels))
    namespace['measure'] = compile_source(source, namespace, 'pixel_l3_measure')['measure']
    source = inspect.getsource(getattr(pixels.box_measure, 'py_func', pixels.box_measure))
    namespace['box_measure'] = compile_source(source, namespace, 'pixel_l3_box')['box_measure']

    source = replace(
        inspect.getsource(pixels.packed_scan_class), 'assert metric in (1, 2, np.inf)', 'assert metric == 3'
    )
    source = replace(
        source,
        '                else:\n                    distance = np.int32(max(abs(dy), abs(dx)))',
        '''                else:
                    y, x = np.int64(abs(dy)), np.int64(abs(dx))
                    distance = y * y * y + x * x * x''',
    )
    namespace['packed_scan_class'] = compile_source(source, namespace, 'pixel_l3_scan')['packed_scan_class']
    source = replace(
        inspect.getsource(pixels.occupancy_class),
        'assert metric in (1, 2, np.inf) and tile in (1, 2, 4, 8)',
        'assert metric == 3 and tile in (1, 2, 4, 8)',
    )
    source = replace(
        source,
        '            assert not (scan_factor and initially_full)',
        '            assert 0 < height <= 4096 and 0 < width <= 4096\n            assert not (scan_factor and initially_full)',
    )
    # Cubing the original 2**30 sentinel would overflow int64. This remains above every canvas distance.
    source = replace(source, 'gap = np.int64(2**30)', 'gap = np.int64(2**20)')
    source = replace(
        source,
        '    return PixelOccupancy',
        '''        def nearest_lp(self, point, exponent):
            assert exponent == 3
            return self.nearest(point)

    return PixelOccupancy''',
    )
    return compile_source(source, namespace, 'pixel_l3_occupancy')['occupancy_class'](
        3, local=True, scan_factor=scan_factor
    )


def compiled_grow(algorithm, parameters, variant, settings_json, instrument):
    if variant not in ('canvas_l3_scan32', 'canvas_l3_tree'):
        return base.compiled_grow(algorithm, parameters, variant, settings_json, instrument)
    if algorithm != 2 or dict(parameters)['pixel_distance_metric'] != 3:
        raise ValueError('The integer cubed-distance canvas comparison requires a=2 and pd=3.')
    cls = pixel_class(32 if variant == 'canvas_l3_scan32' else 0)
    original = base.base.ORIGINAL_PIXEL_FACTORY
    base.base.ORIGINAL_PIXEL_FACTORY = lambda requested, metric, instrument=False: cls
    try:
        return base.compiled_grow(algorithm, parameters, 'selected', settings_json, instrument)
    finally:
        base.base.ORIGINAL_PIXEL_FACTORY = original


def hashes():
    paths = [Path(__file__), Path(__file__).parents[1] / 'checks/test_allrgb_pixel_l3.py']
    return base.hashes() | {
        str(path.relative_to(base.previous.ROOT)): base.common.digest(path.read_bytes()) for path in paths
    }


if __name__ == '__main__':
    base.configure()
    base.previous.compiled_grow = compiled_grow
    base.study.hashes = hashes
    base.study.main(worker_script=Path(__file__))
