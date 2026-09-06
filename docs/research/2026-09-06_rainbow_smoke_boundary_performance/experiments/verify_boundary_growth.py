"""Verify paint and generator equality across metrics and growth settings."""

from pathlib import Path

import numpy as np
from boundary_benchmark import capture_inputs, make_grow, run_grow, sand, source_hashes
from boundary_indexes import get_index, growth_transform
from compare_frontier_choice import specialized_grow
from compare_representative_mean import direct_mean_transform


def main():
    cases = []
    representatives = (
        'arithmetic_mean',
        'coordinate_median',
        'coordinate_minimum',
        'coordinate_maximum',
        'midrange',
        'random_member',
    )
    for i, representative in enumerate(representatives):
        cases.append(
            dict(
                algorithm=1,
                order='ok_a',
                q=i % 2,
                cd=(1.0, 2.0, np.inf)[i % 3],
                jitter=(0.0, 1e-9, 0.2)[i % 3],
                connectivity=('f', 'e', 'k')[i % 3],
                start=('center', '4', 'b_~trbl')[i % 3],
                seed=31 + i,
                nra=representative,
            )
        )
    for i, power in enumerate((np.inf, -np.inf, 0.0, 1.5)):
        cases.append(
            dict(
                algorithm=0,
                order='ok_h~',
                q=i % 2,
                cd=(1.0, np.inf, 2.0, 1.0)[i],
                jitter=(0.0, 0.2, 1e-9, 0.2)[i],
                connectivity=('e', 'k', 'f', 'e')[i],
                start=('center', 'b_~trbl', '4', 'center')[i],
                seed=41 + i,
                fcp=power,
            )
        )
    files = [Path(__file__)] + [
        Path(__file__).with_name(name)
        for name in (
            'boundary_indexes.py',
            'boundary_benchmark.py',
            'compare_frontier_choice.py',
            'compare_representative_mean.py',
        )
    ]
    sand.emit(dict(event='verification_setup', shape=[64, 64], source_sha256=source_hashes(files)))
    for number, options in enumerate(cases):
        config = {
            key: str(value) if isinstance(value, float) and not np.isfinite(value) else value
            for key, value in options.items()
        }
        sand.emit(dict(event='case_started', case=number, configuration=config))
        case = capture_inputs((64, 64), **options)
        algorithm = options['algorithm']
        variants = ['baseline', 'refit', 'refit_inplace_adaptive']
        if algorithm == 0:
            variants.append('direct_choice')
        elif options['nra'] == 'arithmetic_mean':
            variants.append('mean_refit')
        reference = reference_rng = None
        for variant in variants:
            grow = (
                make_grow(algorithm, case['factory'], get_index('refit'), direct_mean_transform)
                if variant == 'mean_refit'
                else (
                    specialized_grow(case['factory'], variant)
                    if variant == 'direct_choice'
                    else make_grow(algorithm, case['factory'], get_index(variant), growth_transform(variant, algorithm))
                )
            )
            paint, index, final_rng, _, checks = run_grow(grow, case, reference, reference_rng)
            assert all(checks.values()), (number, variant, checks)
            if reference is None:
                reference, reference_rng = paint.copy(), final_rng
            sand.emit(dict(event='growth_verified', case=number, variant=variant, **checks))
            del index


if __name__ == '__main__':
    main()
