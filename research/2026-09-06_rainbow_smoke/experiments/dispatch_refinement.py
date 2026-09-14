"""Dispatch follow-up: bounded coordinate probes and phase-changing palettes/orders.

Reuse the project's frozen research subjects and serial complete-growth runner. This extension adds input
recipes and measurements, without changing any candidate index or growth implementation.
"""

import argparse
import importlib.metadata
import json
import platform
import sys
import tarfile
import time
from pathlib import Path

import numpy as np
import palette_dispatch as previous
from dispatch_refinement_policy import grid_side, needs_exact_population
from dispatch_refinement_policy import select_index as refined_selection
from dispatch_refinement_preflight import grid_population

from vir.core.color import ColorRepresentation

ORIGINAL_PALETTE = previous.palette_values
ORIGINAL_ORDER = previous.order_values
ORIGINAL_FEATURES = previous.features
ORIGINAL_HASHES = previous.hashes
ORIGINAL_SELECTION = previous.select_index
ORIGINAL_CAPTURE = previous.capture


def palette_values(length, spec, seed):
    if spec['kind'] not in ('components', 'power_volume'):
        return ORIGINAL_PALETTE(length, spec, seed)
    rng = np.random.default_rng(64189 + seed)
    result = np.empty((length, 3))
    for begin in range(0, length, 262144):
        end = min(length, begin + 262144)
        if spec['kind'] == 'power_volume':
            values = rng.random((end - begin, 3)) ** np.asarray(spec.get('power', [1, 1, 12]))
            values = values * (1 - spec.get('floor', 0)) + spec.get('floor', 0)
        else:
            weights = np.asarray(spec['weights'], dtype=float)
            assignment = rng.choice(len(weights), end - begin, p=weights / weights.sum())
            values = np.empty((end - begin, 3))
            for part, component in enumerate(spec['parts']):
                mask = assignment == part
                count = int(mask.sum())
                if count:
                    values[mask] = palette_values(count, component, seed + begin + 104729 * (part + 1))
        result[begin:end] = values
    return result


def order_key(translations, spec):
    kind = spec.get('key', 'hue')
    if kind in ('hue', 'chroma'):
        values = translations.get(ColorRepresentation.OKLCH).values
        return np.nan_to_num(values[:, 2 if kind == 'hue' else 1])
    rep = ColorRepresentation.OKLAB if spec.get('space') == 'oklab' else ColorRepresentation.SRGB
    values = translations.get(rep).values
    if kind == 'radius':
        return np.sum((values - spec.get('point', [0.5, 0.5, 0.5])) ** 2, axis=1)
    return values[:, spec.get('axis', 0)]


def order_values(indices, translations, spec, seed):
    if spec['kind'] not in ('block_bands', 'phases'):
        return ORIGINAL_ORDER(indices, translations, spec, seed)
    rng = np.random.default_rng(4219 + seed)
    ordered = indices[np.argsort(order_key(translations, spec)[indices], kind='stable')]
    if spec.get('reverse', False):
        ordered = ordered[::-1]
    if spec['kind'] == 'block_bands':
        groups = np.array_split(ordered, spec.get('bands', 24))
        visits = rng.permutation(len(groups)) if spec.get('shuffle_bands', False) else np.arange(len(groups))
        if spec.get('shuffle_within', False):
            groups = [rng.permutation(group) for group in groups]
        # A stable schedule handles unequal band lengths and partial final blocks without dropping rows.
        keys = [np.arange(len(groups[band])) // spec['block'] * len(groups) + rank for rank, band in enumerate(visits)]
        return np.concatenate([groups[band] for band in visits])[np.argsort(np.concatenate(keys), kind='stable')]
    if spec.get('partition', 'rank') == 'position':
        ordered = indices
    phases = spec['phases']
    weights = np.asarray([phase.get('weight', 1) for phase in phases], dtype=float)
    edges = np.rint(np.cumsum(weights) / weights.sum() * len(indices)).astype(int)
    groups = np.split(ordered, edges[:-1])
    result = []
    for group, phase in zip(groups, phases, strict=True):
        if phase.get('key') == 'shuffle':
            result.append(rng.permutation(group))
        else:
            ranked = group[np.argsort(order_key(translations, phase)[group], kind='stable')]
            result.append(ranked[::-1] if phase.get('reverse', False) else ranked)
    return np.concatenate(result)


def cell_ids(points, side):
    coordinates = np.clip(np.floor(points * side), 0, side - 1).astype(np.int64)
    return (coordinates[:, 0] * side + coordinates[:, 1]) * side + coordinates[:, 2]


def occupancy(points, side):
    _, counts = np.unique(cell_ids(points, side), return_counts=True)
    mass = counts / len(points)
    return dict(occupied=len(counts), max_mass=float(mass.max()), pair_mass=float(np.dot(mass, mass)))


def features(colors, sample_size=16384):
    """Describe unique support, order phases, and sampled predecessor/query pairs without interpreting a DSL."""
    base = ORIGINAL_FEATURES(colors, sample_size)
    size = len(colors)
    low = colors.min(axis=0)
    scale = base['coordinate_range'] or 1.0
    edges = np.linspace(0, size, min(size, sample_size) + 1, dtype=np.int64)
    rows = edges[:-1] + np.random.default_rng(1138).integers(0, np.diff(edges))
    sample = (colors[rows] - low) / scale
    distinct, counts = np.unique(colors[rows], axis=0, return_counts=True)
    unique = (distinct - low) / scale
    support = dict(
        distinct_rows=len(unique),
        largest_exact_mass=float(counts.max() / len(sample)),
        repeated_row_mass=float(counts[counts > 1].sum() / len(sample)),
        unique_covariance_eigenvalues=np.linalg.eigvalsh(np.cov(unique.T)).tolist() if len(unique) > 1 else [0, 0, 0],
        grids={str(side): occupancy(sample, side) for side in (32, 64, 128, 256, 512)},
    )
    phases = []
    for phase in np.array_split(sample, 8):
        phases.append(
            dict(
                **occupancy(phase, 32),
                duplicate_fraction=1 - len(np.unique(phase, axis=0)) / len(phase),
                extent=float(np.ptp(phase, axis=0).max()),
            )
        )
    prefixes = []
    # These are approximate sample distances, not exact full-prefix queries. Their actual cost is timed.
    probe_rng = np.random.default_rng(1139)
    for fraction in (0.001, 0.01, 0.1, 0.5, 0.9):
        stop = min(size - 1, max(1, int(size * fraction)))
        prior_edges = np.linspace(0, stop, min(stop, 4096) + 1, dtype=np.int64)
        prior_rows = prior_edges[:-1] + probe_rng.integers(0, np.diff(prior_edges))
        end = min(size, stop + max(1, size // 100))
        query_edges = np.linspace(stop, end, min(64, end - stop) + 1, dtype=np.int64)
        query_rows = query_edges[:-1] + probe_rng.integers(0, np.diff(query_edges))
        prior = (colors[prior_rows] - low) / scale
        queries = (colors[query_rows] - low) / scale
        delta = queries[:, None, :] - prior[None, :, :]
        distances = np.sqrt(np.einsum('qpd,qpd->qp', delta, delta))
        nearest = distances.min(axis=1)
        coarse_rows = np.linspace(0, len(prior) - 1, min(256, len(prior)), dtype=np.int64)
        coarse_nearest = distances[:, coarse_rows].min(axis=1)
        sample_ratio = len(prior) / len(coarse_rows)
        exponent = (
            np.clip(
                np.log(np.maximum(coarse_nearest, 1e-300) / np.maximum(nearest, 1e-300)) / np.log(sample_ratio), 0, 1
            )
            if sample_ratio > 1
            else np.zeros_like(nearest)
        )
        predicted_nearest = nearest * (stop / len(prior)) ** -exponent
        neighbors = min(16, len(prior))
        near_rank = min(4, max(1, neighbors // 2))
        ranked = np.partition(distances, [near_rank - 1, neighbors - 1], axis=1)
        inner, outer = ranked[:, near_rank - 1], ranked[:, neighbors - 1]
        ratio = np.maximum(outer, 1e-300) / np.maximum(inner, 1e-300)
        dimension = np.clip(np.log(neighbors / near_rank) / np.maximum(np.log(ratio), 1e-12), 1, 3)
        estimated_bucket_work = {}
        density_bucket_work = {}
        for side in (128, 256, 512):
            cells, populations = np.unique(cell_ids(prior, side), return_counts=True)
            query_cells = cell_ids(queries, side)
            positions = np.searchsorted(cells, query_cells)
            safe = np.minimum(positions, len(cells) - 1)
            matches = (positions < len(cells)) & (cells[safe] == query_cells)
            work = np.where(matches, populations[safe] * (stop / len(prior)), 0)
            estimated_bucket_work[str(side)] = np.quantile(work, [0.5, 0.95, 1]).tolist()
            # A local-density extrapolation is a predictor; sparse samples and support gaps can defeat it.
            cell_radius_ratio = np.minimum(1e6, 1 / (side * 2 * np.maximum(outer, 1e-300)))
            density = np.minimum(stop, neighbors * (stop / len(prior)) * cell_radius_ratio**dimension)
            density_bucket_work[str(side)] = np.quantile(density, [0.5, 0.95, 1]).tolist()
        prefixes.append(
            dict(
                fraction=fraction,
                prefix_samples=len(prior),
                query_samples=len(queries),
                nearest_quantiles=np.quantile(nearest, [0.5, 0.95, 1]).tolist(),
                coarse_nearest_quantiles=np.quantile(coarse_nearest, [0.5, 0.95, 1]).tolist(),
                predicted_nearest_quantiles=np.quantile(predicted_nearest, [0.5, 0.95, 1]).tolist(),
                sample_distance_exponent_quantiles=np.quantile(exponent, [0.5, 0.95, 1]).tolist(),
                local_dimension_quantiles=np.quantile(dimension, [0.5, 0.95, 1]).tolist(),
                sample_zero_distance_fraction=float(np.mean(nearest == 0)),
                estimated_same_bucket_work=estimated_bucket_work,
                density_bucket_work=density_bucket_work,
            )
        )
    return base | dict(support=support, phases=phases, prefixes=prefixes)


def selection(case, values):
    previous.common.previous.emit(
        dict(event='reference_selection', case_id=case['id'], selection=ORIGINAL_SELECTION(case, values))
    )
    return refined_selection(case, values)


def capture(case, *, warm=False):
    def case_features(colors, sample_size=16384):
        values = features(colors, sample_size)
        if needs_exact_population(case, values):
            started = time.perf_counter()
            values['grid_population'] = grid_population(colors, grid_side(case), case['starts_count'])
            values['grid_population_seconds'] = time.perf_counter() - started
        return values

    previous.features = case_features
    try:
        return ORIGINAL_CAPTURE(case, warm=warm)
    finally:
        previous.features = features


def hashes():
    paths = [Path(__file__), Path(__file__).with_name('dispatch_refinement_policy.py')]
    paths.append(Path(__file__).with_name('dispatch_refinement_preflight.py'))
    paths.append(Path(__file__).with_name('full_resolution_worker.py'))
    return ORIGINAL_HASHES() | {
        str(path.relative_to(previous.ROOT)): previous.common.digest(path.read_bytes()) for path in paths
    }


def configure():
    previous.palette_values, previous.order_values = palette_values, order_values
    previous.features, previous.select_index, previous.hashes = features, selection, hashes
    previous.capture = capture


def main(*, worker_script=None):
    configure()
    if '--output' not in sys.argv:
        previous.worker()
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--cap', type=float, default=90)
    parser.add_argument('--deadline', type=float, required=True)
    parser.add_argument('--memory-gib', type=float, default=16)
    args = parser.parse_args()
    args.worker_script = Path(__file__) if worker_script is None else worker_script
    args.output.parent.mkdir(parents=True, exist_ok=True)
    metadata_path = args.output.with_name(args.output.stem + '_metadata.json')
    source_hashes = hashes()
    metadata = dict(
        manifest_sha256=previous.common.digest(args.manifest.read_bytes()),
        source_sha256=source_hashes,
        python=sys.version,
        platform=platform.platform(),
        packages={name: importlib.metadata.version(name) for name in ('numpy', 'numba', 'psutil')},
        deadline=args.deadline,
    )
    if metadata_path.exists():
        saved = json.loads(metadata_path.read_text())
        if any(saved[key] != metadata[key] for key in ('manifest_sha256', 'source_sha256')):
            raise RuntimeError('Resume requires the same sources and manifest; start a new ledger for changed inputs.')
    else:
        with tarfile.open(args.output.with_name(args.output.stem + '_sources.tar.gz'), 'w:gz') as archive:
            for name in sorted(source_hashes):
                archive.add(previous.ROOT / name, arcname=name)
            archive.add(args.manifest, arcname=str(args.manifest.resolve().relative_to(previous.ROOT)))
        metadata_path.write_text(json.dumps(metadata, indent=2) + '\n')
    previous.run(args)


if __name__ == '__main__':
    main()
