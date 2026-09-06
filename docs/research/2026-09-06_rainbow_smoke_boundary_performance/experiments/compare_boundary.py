"""Profile and compare exact-output variants of Rainbow Smoke algorithms 0 and 1."""

import argparse
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path

import numba
import numpy as np
from boundary_benchmark import ORDERS, SAND_EXPERIMENTS, capture_inputs, make_grow, run_grow, sand, source_hashes
from boundary_indexes import get_index, growth_transform


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shape', nargs=2, type=int, default=(128, 256))
    parser.add_argument('--algorithms', nargs='+', type=int, choices=(0, 1), default=(0, 1))
    parser.add_argument('--orders', nargs='+', default=ORDERS)
    parser.add_argument('--variants', nargs='+', default=('baseline', 'no_map_reset', 'pop_no_reset'))
    parser.add_argument('--q', type=int, default=0)
    parser.add_argument('--cd', type=float, default=2.0)
    parser.add_argument('--jitter', type=float, default=1e-9)
    parser.add_argument('--connectivity', default='f')
    parser.add_argument('--start', default='center')
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--fcp', type=float, default=np.inf)
    parser.add_argument('--nra', default='arithmetic_mean')
    parser.add_argument('--repeats', type=int, default=1)
    parser.add_argument('--instrument', action='store_true')
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats must be positive.')
    paths = [
        Path(__file__),
        Path(__file__).with_name('boundary_benchmark.py'),
        Path(__file__).with_name('boundary_indexes.py'),
        SAND_EXPERIMENTS / 'benchmark.py',
    ]
    configuration = dict(vars(args))
    configuration['cd'] = 'inf' if args.cd == np.inf else args.cd
    configuration['fcp'] = str(args.fcp) if not np.isfinite(args.fcp) else args.fcp
    sand.emit(
        dict(
            event='environment',
            timestamp=datetime.now(UTC).isoformat(),
            python=sys.version,
            executable=sys.executable,
            machine=platform.machine(),
            numba=numba.__version__,
            numpy=np.__version__,
            configuration=configuration,
            source_sha256=source_hashes(paths),
        )
    )
    options = dict(
        q=args.q,
        cd=args.cd,
        jitter=args.jitter,
        connectivity=args.connectivity,
        start=args.start,
        seed=args.seed,
        fcp=args.fcp,
        nra=args.nra,
    )
    for algorithm in args.algorithms:
        warm = capture_inputs((8, 8), algorithm, '~', **options)
        variants = []
        warm_baseline = warm_rng = None
        for variant in args.variants:
            grow = make_grow(
                algorithm, warm['factory'], get_index(variant, args.instrument), growth_transform(variant, algorithm)
            )
            paint, index, final_rng, elapsed, checks = run_grow(grow, warm, warm_baseline, warm_rng)
            if warm_baseline is None:
                warm_baseline, warm_rng = paint.copy(), final_rng
            sand.emit(dict(event='compiled', algorithm=algorithm, variant=variant, seconds=elapsed, **checks))
            variants.append((variant, grow))
            del index
        for order in args.orders:
            case = capture_inputs(args.shape, algorithm, order, **options)
            baseline = baseline_rng = None
            for repeat in range(args.repeats):
                for variant, grow in variants[:: 1 if repeat % 2 == 0 else -1]:
                    sand.emit(
                        dict(event='growth_started', algorithm=algorithm, order=order, variant=variant, repeat=repeat)
                    )
                    paint, index, final_rng, elapsed, checks = run_grow(grow, case, baseline, baseline_rng)
                    if baseline is None:
                        baseline, baseline_rng = paint.copy(), final_rng
                    record = dict(
                        event='growth',
                        algorithm=algorithm,
                        order=order,
                        variant=variant,
                        repeat=repeat,
                        seconds=elapsed,
                        prep_seconds=case['prep_seconds'],
                        **checks,
                    )
                    if args.instrument:
                        record['index'] = sand.stats(index)
                        for name in ('update_count', 'refit_steps'):
                            if hasattr(index, name):
                                record['index'][name] = int(getattr(index, name))
                    sand.emit(record)
                    del index


if __name__ == '__main__':
    main()
