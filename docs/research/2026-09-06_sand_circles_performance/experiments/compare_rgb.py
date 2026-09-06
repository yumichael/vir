"""Compare RGB lattice lookup and label-map reset variants with the baseline."""

import argparse
import time

from benchmark import case_arguments, emit, inputs, make_grow, paint_checks, require_matching_paint
from rgb_lattice import make_lattice_grow


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    case_arguments(parser)
    args = parser.parse_args()
    shape = tuple(args.shape)
    warm, _ = inputs(8, '~')
    compiled = []
    for name in ['baseline', 'baseline_no_map_reset', 'lattice', 'lattice_no_map_reset']:
        if name.startswith('lattice'):
            grow = make_lattice_grow(map_reset=(name == 'lattice'))
        else:
            grow = make_grow(map_reset=(name == 'baseline'))
        warm['paint'][:] = -1
        started = time.perf_counter()
        grow(**warm)
        emit(dict(event='compiled', variant=name, seconds=time.perf_counter() - started))
        compiled.append((name, grow))
    for order in args.orders:
        case, prep = inputs(shape, order)
        baseline = None
        for name, grow in compiled:
            case['paint'][:] = -1
            started = time.perf_counter()
            paint, placed, frontier = grow(**case)
            elapsed = time.perf_counter() - started
            checks = paint_checks(paint, baseline)
            if baseline is None:
                baseline = paint.copy()
            record = dict(
                event='growth', side=shape, order=order, variant=name, prep_seconds=prep, seconds=elapsed, **checks
            )
            if name.startswith('lattice'):
                record['color_probe_stats'] = dict(
                    zip(
                        ['offsets', 'fallback_queries', 'fallback_points'],
                        map(int, placed),
                        strict=True,
                    )
                )
            emit(record)
            require_matching_paint(checks)
            del placed, frontier


if __name__ == '__main__':
    main()
