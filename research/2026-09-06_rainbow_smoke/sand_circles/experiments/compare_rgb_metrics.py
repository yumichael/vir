"""Compare exact RGB lattice with current or balanced tree growth under cd=1, 2, and inf.

Both variants share frontier pruning and map-reset options. Repeats alternate
variant order and exclude preparation and JIT compilation from growth timings.
Per-image index construction, including the balanced build, is timed.
"""

import argparse
import hashlib
import platform
import sys
import time
from pathlib import Path

import numba
import numpy as np
from benchmark import PROJECT, ROOT, case_arguments, emit, inputs, make_grow, paint_checks, require_matching_paint
from rgb_lattice import make_lattice_grow, validate_jitter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    case_arguments(parser)
    parser.add_argument('--metrics', nargs='+', type=float, choices=(1.0, 2.0, np.inf), default=(1.0, 2.0, np.inf))
    parser.add_argument('--jitter', type=float, default=1e-9)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--tree', choices=('current', 'balanced'), default='current')
    parser.add_argument(
        '--optimized-frontier',
        action='store_true',
        help='Enable pop-time frontier pruning and omit full-map resets in both variants.',
    )
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats must be positive.')
    for cd in args.metrics:
        validate_jitter(cd, args.jitter)
    shape = tuple(args.shape)
    sources = [
        Path(__file__),
        Path(__file__).with_name('benchmark.py'),
        Path(__file__).with_name('rgb_lattice.py'),
        PROJECT / 'implementations/nearest_neighbor/metrics.py',
    ]
    emit(
        dict(
            event='environment',
            python=sys.version,
            executable=sys.executable,
            machine=platform.machine(),
            numba=numba.__version__,
            numpy=np.__version__,
            jit_disabled=int(numba.config.DISABLE_JIT),
            source_sha256={
                str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in sources
            },
            shape=shape,
            q=0,
            a=2,
            pd=2,
            g='f',
            start='center',
            seed=0,
            jitter=args.jitter,
            repeats=args.repeats,
            tree=args.tree,
            frontier_pop_prune=args.optimized_frontier,
            frontier_map_reset=not args.optimized_frontier,
            per_image_index_construction_timed=True,
        )
    )
    for cd in args.metrics:
        metric_name = 'inf' if cd == np.inf else int(cd)
        warm, _ = inputs(8, '~', cd=cd, cj=args.jitter)
        common_options = dict(map_reset=not args.optimized_frontier, pop_prune=args.optimized_frontier)
        variants = [
            (
                'balanced' if args.tree == 'balanced' else 'baseline',
                make_grow(static=args.tree == 'balanced', cd=cd, **common_options),
            ),
            ('lattice', make_lattice_grow(cd=cd, cj=args.jitter, **common_options)),
        ]
        warm_baseline = None
        for name, grow in variants:
            warm['paint'][:] = -1
            started = time.perf_counter()
            paint, placed, frontier = grow(**warm)
            elapsed = time.perf_counter() - started
            checks = paint_checks(paint, warm_baseline)
            require_matching_paint(checks)
            if warm_baseline is None:
                warm_baseline = paint.copy()
            emit(dict(event='compiled', cd=metric_name, variant=name, seconds=elapsed, **checks))
            del placed, frontier
        for order in args.orders:
            case, prep = inputs(shape, order, cd=cd, cj=args.jitter)
            baseline = None
            for repeat in range(args.repeats):
                for name, grow in variants[:: 1 if repeat % 2 == 0 else -1]:
                    case['paint'][:] = -1
                    started = time.perf_counter()
                    paint, placed, frontier = grow(**case)
                    elapsed = time.perf_counter() - started
                    checks = paint_checks(paint, baseline)
                    if baseline is None:
                        baseline = paint.copy()
                    record = dict(
                        event='growth',
                        shape=shape,
                        order=order,
                        cd=metric_name,
                        jitter=args.jitter,
                        variant=name,
                        repeat=repeat,
                        prep_seconds=prep,
                        seconds=elapsed,
                        **checks,
                    )
                    if name == 'lattice':
                        record['color_probe_stats'] = dict(
                            zip(('offsets', 'fallback_queries', 'fallback_points'), map(int, placed), strict=True)
                        )
                        record['mean_offsets'] = int(placed[0]) / (len(paint) - len(case['starts']))
                    emit(record)
                    require_matching_paint(checks)
                    del placed, frontier


if __name__ == '__main__':
    main()
