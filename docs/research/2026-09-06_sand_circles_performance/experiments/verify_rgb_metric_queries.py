"""Check lattice queries against exhaustive search on a full 8-bit RGB grid.

Use sparse and clustered colors, palette boundaries, randomized labels, zero
jitter, tiny jitter, and larger jitter admitted by the conservative guards.
"""

import hashlib
from pathlib import Path

import numpy as np
from benchmark import ROOT, emit, verify_source
from rgb_lattice import make_nearest_lattice, offsets, validate_jitter


def main():
    verify_source()
    paths = (Path(__file__), Path(__file__).with_name('rgb_lattice.py'))
    emit(
        dict(
            event='verification_setup',
            palette_side=256,
            seed=912,
            oracle='Exhaustive NumPy distances, then minimum pixel label among exact ties.',
            source_sha256={
                str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
            },
        )
    )
    rng = np.random.default_rng(912)
    local_offsets = np.indices((5, 5, 5)).reshape(3, -1).T - 2
    anchors = np.array([[0, 0, 0], [255, 255, 255], [0, 128, 128], [128, 128, 128]])
    clustered = np.clip(anchors[:, None, :] + local_offsets[None, :, :], 0, 255).reshape(-1, 3)
    base = np.unique(np.concatenate((clustered, rng.integers(0, 256, size=(512, 3)))), axis=0)
    base = base[rng.permutation(len(base))]
    labels = rng.permutation(len(base)).astype(np.int32)
    noise = rng.random(base.shape)
    keys = (base[:, 0] * 256 + base[:, 1]) * 256 + base[:, 2]
    assigned = np.empty(256**3, dtype=np.int32)
    for cd, larger_jitter, rejected_jitter in [(1.0, 0.0005, 0.001), (2.0, 1e-6, 1e-5), (np.inf, 0.0015, 0.003)]:
        query = make_nearest_lattice(cd)
        delta, shells = offsets(cd=cd)
        metric_name = 'inf' if cd == np.inf else int(cd)
        for jitter in (0.0, 1e-9, larger_jitter):
            validate_jitter(cd, jitter)
            colors = base / 255.0 + noise * jitter
            if not np.array_equal(np.rint(colors * 255.0), base):
                raise AssertionError('Jitter lost the original lattice coordinates.')
            assigned[:] = -1
            counters = np.zeros(3, dtype=np.int64)
            for i in range(1, len(colors)):
                assigned[keys[i - 1]] = i - 1
                actual = query(colors, i, assigned, labels, delta, shells, 256, 255.0, counters)
                differences = colors[:i] - colors[i]
                if cd == 1.0:
                    distances = np.sum(np.abs(differences), axis=1)
                elif cd == 2.0:
                    distances = np.sum(differences * differences, axis=1)
                else:
                    distances = np.max(np.abs(differences), axis=1)
                expected = labels[:i][distances == distances.min()].min()
                if actual != expected:
                    raise AssertionError(f'Query mismatch: cd={metric_name}, jitter={jitter}, prefix={i}.')
            emit(
                dict(
                    event='queries_verified',
                    cd=metric_name,
                    jitter=jitter,
                    queries=len(colors) - 1,
                    all_equal=True,
                    color_probe_stats=dict(
                        zip(('offsets', 'fallback_queries', 'fallback_points'), map(int, counters), strict=True)
                    ),
                )
            )
        try:
            validate_jitter(cd, rejected_jitter)
        except ValueError:
            emit(dict(event='jitter_rejected', cd=metric_name, jitter=rejected_jitter))
        else:
            raise AssertionError('The jitter guard admitted an unsupported amplitude.')


if __name__ == '__main__':
    main()
