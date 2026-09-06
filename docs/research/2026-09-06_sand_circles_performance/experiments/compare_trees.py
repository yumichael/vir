"""Compare the original growth loop with experimental tree strategies."""

import argparse
import time

from benchmark import case_arguments, emit, inputs, make_grow, paint_checks, require_matching_paint, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    case_arguments(parser)
    parser.add_argument(
        '--instrument', action='store_true', help='Count tree operations instead of comparing all variants.'
    )
    parser.add_argument(
        '--suite',
        choices=('standard', 'large'),
        default='standard',
        help='Use large for the variants measured at 1024 by 2048.',
    )
    args = parser.parse_args()
    shape = tuple(args.shape)
    variants = [
        ('baseline', {}),
        ('pop_prune', dict(pop_prune=True)),
        ('rebuild_8192', dict(rebuild_interval=8192)),
        ('prebuilt', dict(static=True)),
        ('prebuilt_pop', dict(static=True, pop_prune=True)),
    ]
    if args.instrument:
        variants = [('baseline', {}), ('prebuilt_pop', dict(static=True, pop_prune=True))]
    elif args.suite == 'large':
        variants = [
            ('baseline', {}),
            ('pop_prune', dict(pop_prune=True)),
            ('prebuilt_pop', dict(static=True, pop_prune=True)),
            ('prebuilt_pop_no_map_reset', dict(static=True, pop_prune=True, map_reset=False)),
        ]
    warm, _ = inputs(8, '~')
    compiled = []
    for name, options in variants:
        grow = make_grow(instrument=args.instrument, **options)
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
                event='growth',
                side=shape,
                order=order,
                q=0,
                variant=name,
                instrument=args.instrument,
                prep_seconds=prep,
                seconds=elapsed,
                **checks,
            )
            if args.instrument:
                record.update(placed=stats(placed), frontier=stats(frontier))
            emit(record)
            require_matching_paint(checks)
            del placed, frontier


if __name__ == '__main__':
    main()
