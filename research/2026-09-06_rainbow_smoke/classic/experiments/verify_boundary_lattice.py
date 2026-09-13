"""Independent dynamic-index oracles and actual-growth checks for the lattice study."""

import hashlib
from pathlib import Path

import numba
import numpy as np
from compare_boundary_lattice import capture_inputs, emit, make_grow, run_grow, source_hashes, variant_settings
from lattice_boundary_indexes import STAT_NAMES, get_grid_class, lattice_jitter_supported


def assert_structure(index, expected):
    active = index.active_labels[: index.num_active]
    assert set(map(int, active)) == set(expected)
    assert len(active) == len(expected)
    assert np.array_equal(index.positions[active], np.arange(len(active)))
    assert set(np.flatnonzero(index.positions >= 0)) == set(expected)
    counts = np.zeros(len(index.sides), dtype=np.int64)
    found = set()
    for cell in np.flatnonzero(index.heads >= 0):
        label, previous = int(index.heads[cell]), -1
        while label != -1:
            assert label not in found
            found.add(label)
            assert index.cells[label] == cell
            assert index.previous[label] == previous
            group, point = expected[label]
            assert index.groups[label] == group
            assert np.array_equal(index.points[label], point)
            assert index.group_offsets[group] <= cell < index.group_offsets[group + 1]
            counts[group] += 1
            previous, label = label, int(index.next[label])
    assert found == set(expected)
    assert np.array_equal(counts, index.group_counts)


def assert_nearest(index, expected, query, metric):
    labels = sorted(expected)
    points = np.array([expected[label][1] for label in labels])
    differences = np.abs(points - query)
    if metric == 1.0:
        distances = differences.sum(axis=1)
    elif metric == 2.0:
        distances = (differences * differences).sum(axis=1)
    else:
        distances = differences.max(axis=1)
    winner = labels[int(np.argmin(distances))]
    actual, point = index.nearest(query)
    assert actual == winner, (actual, winner, metric, query)
    assert np.array_equal(point, expected[winner][1])


def dynamic_oracle(mode, metric, factors, jitter):
    rng = np.random.default_rng(734)
    palette_side, capacity = 8, 48
    spacing = (256 // palette_side) / 255.0
    if mode == 'lattice':
        palette = np.array([[0.0] * 3, [(palette_side - 1) * spacing + jitter] * 3])
    else:
        palette = np.array([[-0.4, -0.5, -0.6], [1.2, 1.0, 0.9]])
    cls = get_grid_class(mode, metric, grid_side=16, palette_side=palette_side, factors=factors, jitter=jitter)
    index = cls(palette, capacity)
    expected = {}
    queries = 0
    for step in range(300):
        label = int(rng.integers(capacity))
        if label in expected and rng.random() < 0.4:
            index.remove(label)
            del expected[label]
        else:
            group = int(rng.integers(len(factors))) if mode == 'lattice' else 0
            if expected and step % 9 == 0:
                group, point = expected[min(expected)]
                point = point.copy()
            elif mode == 'lattice':
                factor = factors[group]
                cell = rng.integers(0, (palette_side - 1) * factor + 1, size=3)
                point = cell * (spacing / factor) + rng.random(3) * jitter
            else:
                point = palette[0] + rng.random(3) * (palette[1] - palette[0])
                if step % 19 == 0:
                    point = palette[step % 2].copy()
            index.set_in_group(label, point, group)
            expected[label] = group, point.copy()
        if step % 17 == 0:
            assert_structure(index, expected)
        if expected:
            for _ in range(2):
                if mode == 'lattice':
                    query = rng.integers(palette_side, size=3) * spacing + rng.random(3) * jitter
                else:
                    query = palette[0] + rng.random(3) * (palette[1] - palette[0])
                assert_nearest(index, expected, query, metric)
                queries += 1
    assert_structure(index, expected)
    for label in tuple(expected):
        index.remove(label)
    assert_structure(index, {})
    try:
        index.nearest(palette[0])
    except ValueError:
        pass
    else:
        raise AssertionError('Empty query did not fail.')
    emit(dict(event='dynamic_oracle', mode=mode, metric=str(metric), factors=factors, jitter=jitter, queries=queries))
    return queries


def fallback_oracle(mode, metric):
    palette = np.array([[0.0, 0.0, 0.0], [248 / 255.0, 0.0, 0.0]])
    cls = get_grid_class(mode, metric, grid_side=64, palette_side=64, jitter=0.0, instrument=True)
    index = cls(palette, 12)
    expected = {7: (0, palette[0]), 2: (0, palette[1]), 9: (0, palette[1])}
    for label, (group, point) in expected.items():
        index.set_in_group(label, point, group)
    # Both nearest colors lie outside the radius-16 search; the lower label wins the distance tie.
    query = np.array([124 / 255.0, 0.0, 0.0])
    assert_nearest(index, expected, query, metric)
    assert index.stats[3] > 0
    assert index.nearest(query)[0] == 2
    index.remove(2)
    del expected[2]
    assert_nearest(index, expected, query, metric)
    assert_structure(index, expected)
    emit(
        dict(
            event='fallback_oracle',
            mode=mode,
            metric=str(metric),
            stats=dict(zip(STAT_NAMES, map(int, index.stats), strict=True)),
        )
    )


def growth_oracles():
    representatives = (
        'arithmetic_mean',
        'coordinate_median',
        'coordinate_minimum',
        'coordinate_maximum',
        'midrange',
        'random_member',
    )
    cases = [dict(algorithm=1, nra=nra) for nra in representatives]
    cases += [
        dict(algorithm=0, cd=1.0, jitter=0.0),
        dict(algorithm=0, cd=np.inf, fcp=-np.inf, start='b_~trbl'),
        dict(algorithm=0, q=1),
        dict(algorithm=0, jitter=0.2),
        dict(algorithm=1, q=1, connectivity='k'),
        dict(algorithm=1, cd=1.0, connectivity='k', jitter=0.0),
        dict(algorithm=1, cd=np.inf, nra='coordinate_median', jitter=0.0),
        dict(algorithm=1, nra='random_member', jitter=0.2),
    ]
    runs = 0
    for i, overrides in enumerate(cases):
        options = dict(
            q=0, cd=2.0, jitter=1e-9, connectivity='f', start='3', seed=19, fcp=np.inf, nra='arithmetic_mean'
        )
        options.update(overrides)
        algorithm = options.pop('algorithm')
        case = capture_inputs((16, 32), algorithm, ('~', '_h~', 'ok_a')[i % 3], **options)
        baseline = baseline_rng = None
        for variant in ('baseline', 'tight', 'balanced', 'lattice', 'grid8', 'grid16'):
            try:
                settings = variant_settings(
                    variant,
                    algorithm,
                    palette_side=8,
                    nra=options['nra'],
                    max_neighbors=case['inputs']['canvas'].graph.max_neighbors_count,
                    q=options['q'],
                    cd=options['cd'],
                    jitter=options['jitter'],
                    max_grid_mib=512,
                )
            except ValueError:
                continue
            grow = make_grow(algorithm, case['factory'], variant, settings)
            paint, _, final_rng, _, checks = run_grow(grow, case, baseline, baseline_rng)
            if baseline is None:
                baseline, baseline_rng = paint.copy(), final_rng
            emit(
                dict(
                    event='growth_oracle',
                    case=i,
                    algorithm=algorithm,
                    variant=variant,
                    options={key: str(value) for key, value in options.items()},
                    **checks,
                )
            )
            runs += 1
    return runs


def main():
    if numba.config.DISABLE_JIT or not numba.config.BOUNDSCHECK:
        raise RuntimeError('Run with JIT enabled and NUMBA_BOUNDSCHECK=1.')
    hashes = source_hashes()
    emit(
        dict(
            event='verification_environment',
            boundscheck=True,
            source_sha256=hashes,
            verifier_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        )
    )
    queries = 0
    for metric in (1.0, 2.0, np.inf):
        for factors in ((1,), (2,), (1, 2, 3, 4), tuple(range(1, 9))):
            spacing = (32 / 255.0) / max(factors)
            near_bound = 0.8 * (spacing / 6 if metric == 1.0 else spacing**2 / 12 if metric == 2.0 else spacing / 2)
            assert lattice_jitter_supported(spacing, metric, near_bound)
            assert not lattice_jitter_supported(spacing, metric, 0.2)
            for jitter in (0.0, near_bound):
                queries += dynamic_oracle('lattice', metric, factors, jitter)
        queries += dynamic_oracle('grid', metric, (1,), 0.0)
        for mode in ('lattice', 'grid'):
            fallback_oracle(mode, metric)
    growth_runs = growth_oracles()
    assert source_hashes() == hashes
    emit(dict(event='verified', random_queries=queries, growth_runs=growth_runs))


if __name__ == '__main__':
    main()
