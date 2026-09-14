"""Measure exact grid-population screening and an adverse alignment of sampled repeated-color blocks."""

import argparse
import hashlib
import json
import sys
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np


def grid_population(colors, side=512, starts_count=24):
    """Count the general grid's complete bucket populations without allocating its dense heads array.

    The resulting own-bucket comparison count is exact for algorithm 2, which keeps all preceding colors.
    Cell addresses are sorted to count populations; this preflight is not a constant-size sample or an O(N)
    promise. Grid512 addresses fit int32, and the pair sums fit int64 at the full 16-million-color size.
    """
    if not 1 <= side <= 512:
        raise ValueError('This research probe supports grid sides from 1 through 512.')
    origin = colors.min(axis=0)
    width = max(float(np.max(colors.max(axis=0) - origin)), 1e-12) / side
    addresses = np.empty(len(colors), dtype=np.int32)
    for begin in range(0, len(colors), 262144):
        end = min(len(colors), begin + 262144)
        cells = np.clip(np.floor((colors[begin:end] - origin) / width), 0, side - 1).astype(np.int32)
        addresses[begin:end] = (cells[:, 0] * side + cells[:, 1]) * side + cells[:, 2]
    _, seed_counts = np.unique(addresses[:starts_count], return_counts=True)
    _, counts = np.unique(addresses, return_counts=True)
    all_pairs = int(np.dot(counts, counts) - len(colors)) // 2
    seed_pairs = int(np.dot(seed_counts, seed_counts) - seed_counts.sum()) // 2
    return dict(
        side=side,
        width=width,
        occupied=len(counts),
        largest_bucket=int(counts.max()),
        all_pairs=all_pairs,
        seed_pairs=seed_pairs,
        own_bucket_comparisons=all_pairs - seed_pairs,
        comparisons_per_color=(all_pairs - seed_pairs) / len(colors),
    )


def repeated_sublattice(length):
    """Shuffle 16,384 distinct RGB centers, then repeat each equally to align with the sampling strata."""
    shape = (64, 16, 16)
    count = int(np.prod(shape))
    if length % count:
        raise ValueError('The alignment probe requires a multiple of 16,384 colors.')
    centers = np.indices(shape).reshape(3, -1).T / (np.array(shape) - 1)
    centers = centers[np.random.default_rng(671).permutation(count)]
    return np.repeat(centers, length // count, axis=0)


def verify_counts():
    identical = np.full((64, 3), 0.4)
    distinct = np.repeat(np.linspace(0, 1, 64)[:, None], 3, axis=1)
    two_groups = np.concatenate((np.zeros((32, 3)), np.ones((32, 3))))
    for colors, expected in ((identical, 1740), (distinct, 0), (two_groups, 716)):
        actual = grid_population(colors)['own_bucket_comparisons']
        if actual != expected:
            raise AssertionError((actual, expected))


def main():
    import dispatch_refinement as study

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--length', type=int, default=4096**2)
    parser.add_argument('--repeats', type=int, default=2)
    parser.add_argument('--archive', type=Path, required=True)
    args = parser.parse_args()
    path = Path(__file__)
    sources = study.hashes() | {
        str(path.relative_to(study.previous.ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
    }
    if args.archive.exists():
        raise FileExistsError(f'Preserve the existing source archive: {args.archive}')
    with tarfile.open(args.archive, 'w:gz') as archive:
        for name in sorted(sources):
            archive.add(study.previous.ROOT / name, arcname=name)
    print(
        json.dumps(dict(event='sources', source_sha256=sources, python=sys.version, numpy=np.__version__)), flush=True
    )
    verify_counts()
    print(json.dumps(dict(event='known_counts_checked', cases=3)), flush=True)
    for kind in ('uniform', 'repeated_sublattice', 'shell_core'):
        colors = (
            repeated_sublattice(args.length)
            if kind == 'repeated_sublattice'
            else study.palette_values(
                args.length,
                dict(kind=kind, core_fraction=0.1, core_width=0, width=1e-12),
                671,
            )
        )
        started = time.perf_counter()
        features = study.features(colors)
        feature_seconds = time.perf_counter() - started
        sample = features['sample_size']
        pair_mass = features['support']['grids']['512']['pair_mass']
        estimated_pairs = args.length * (args.length - 1) / 2 * max(0, (sample * pair_mass - 1) / (sample - 1))
        for repeat in range(args.repeats):
            started = time.perf_counter()
            exact = grid_population(colors)
            seconds = time.perf_counter() - started
            if kind == 'repeated_sublattice':
                expected_pairs = args.length * (args.length // 16384 - 1) // 2
                if exact['all_pairs'] != expected_pairs:
                    raise AssertionError((exact, expected_pairs))
            print(
                json.dumps(
                    dict(
                        event='population_probe',
                        timestamp=datetime.now(UTC).isoformat(),
                        kind=kind,
                        length=args.length,
                        repeat=repeat,
                        seconds=seconds,
                        feature_seconds=feature_seconds,
                        sample_estimated_pairs=estimated_pairs,
                        sample_duplicate_fraction=features['exact_duplicate_fraction'],
                        jump_quantiles=features['jump_quantiles'],
                        exact=exact,
                    )
                ),
                flush=True,
            )
        del colors


if __name__ == '__main__':
    main()
