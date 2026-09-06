"""Compare the general balanced-tree prototype under Oklab distance."""

import argparse
import time

from benchmark import case_arguments, emit, inputs, make_grow, paint_checks, require_matching_paint


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    case_arguments(parser, orders=('~', 'ok_a', 'ok_`A', '_`C~'))
    args = parser.parse_args()
    shape = tuple(args.shape)
    warm, _ = inputs(8, '~', q=1)
    variants = []
    for name, options in [
        ('baseline', {}),
        ('prebuilt_pop_no_map_reset', dict(static=True, pop_prune=True, map_reset=False)),
    ]:
        grow = make_grow(**options)
        warm['paint'][:] = -1
        started = time.perf_counter()
        grow(**warm)
        emit(dict(event='compiled', variant=name, seconds=time.perf_counter() - started))
        variants.append((name, grow))
    for order in args.orders:
        case, prep = inputs(shape, order, q=1)
        baseline = None
        for name, grow in variants:
            case['paint'][:] = -1
            started = time.perf_counter()
            paint, placed, frontier = grow(**case)
            elapsed = time.perf_counter() - started
            checks = paint_checks(paint, baseline)
            if baseline is None:
                baseline = paint.copy()
            emit(
                dict(
                    event='growth',
                    side=shape,
                    order=order,
                    q=1,
                    variant=name,
                    seconds=elapsed,
                    prep_seconds=prep,
                    **checks,
                )
            )
            require_matching_paint(checks)
            del placed, frontier


if __name__ == '__main__':
    main()
