"""Explicit prepared-coordinate and order attacks on the frozen dispatch assumptions.

Recipes are experiment inputs, never selection features. Allrgb attacks only permute existing jittered rows.
Other prepared fixtures state their search-space coordinates directly and bypass color conversion deliberately.
"""

import numpy as np


def probe_rows(length, *, include_prefixes=True):
    """Positions observed by R4's deterministic samplers, including adjacent-row measurements."""
    count = min(16384, length)
    edges = np.linspace(0, length, count + 1, dtype=np.int64)
    parts = [edges[:-1] + np.random.default_rng(seed).integers(0, np.diff(edges)) for seed in (1138, 1933)]
    if include_prefixes:
        rng = np.random.default_rng(1139)
        for fraction in (0.001, 0.01, 0.1, 0.5, 0.9):
            stop = min(length - 1, max(1, int(length * fraction)))
            prior = np.linspace(0, stop, min(stop, 4096) + 1, dtype=np.int64)
            parts.append(prior[:-1] + rng.integers(0, np.diff(prior)))
            end = min(length, stop + max(1, length // 100))
            query = np.linspace(stop, end, min(64, end - stop) + 1, dtype=np.int64)
            parts.append(query[:-1] + rng.integers(0, np.diff(query)))
    rows = np.unique(np.concatenate(parts))
    return np.unique(np.concatenate((rows, np.minimum(rows + 1, length - 1))))


def coordinates(length, spec, seed):
    """Generate finite, explicitly parameterized geometry with bounded temporary storage."""
    rng = np.random.default_rng(seed + 91273)
    result = np.empty((length, 3), dtype=np.float64)
    kind = spec['kind']
    for begin in range(0, length, 262144):
        end = min(length, begin + 262144)
        u = rng.random((end - begin, 3))
        if kind == 'uniform':
            values = u
        elif kind == 'needle':
            direction = np.asarray(spec.get('direction', [1, 1, 1]), dtype=float)
            values = 0.5 + (u[:, :1] - 0.5) * direction + spec.get('width', 1e-12) * (u - 0.5)
        elif kind == 'quantized':
            levels = spec.get('levels', 31)
            values = np.floor(u * levels) / (levels - 1)
            values += spec.get('width', 0.0) * (rng.random(u.shape) - 0.5)
        elif kind == 'clump':
            values = np.asarray(spec.get('center', [0.4, 0.4, 0.4])) + spec.get('width', 1e-10) * (u - 0.5)
        elif kind == 'shells':
            direction = rng.normal(size=u.shape)
            direction /= np.linalg.norm(direction, axis=1)[:, None]
            radii = np.asarray(spec.get('radii', [0.41, 0.410000000001]))
            radius = radii[rng.integers(len(radii), size=len(u))]
            radius += spec.get('width', 1e-14) * (u[:, 0] - 0.5)
            values = np.asarray(spec.get('center', [0.5, 0.5, 0.5])) + direction * radius[:, None]
        elif kind == 'cantor':
            values = np.zeros_like(u)
            for level in range(spec.get('levels', 12)):
                values += rng.integers(0, 2, u.shape) * (2 / 3 ** (level + 1))
            values += spec.get('width', 1e-13) * (u - 0.5)
        elif kind == 'sheets':
            count = spec.get('count', 7)
            values = u.copy()
            values[:, 2] = np.floor(u[:, 2] * count) / max(1, count - 1)
            values[:, 2] += spec.get('width', 1e-13) * (rng.random(len(u)) - 0.5)
            if spec.get('crossed', False):
                mask = rng.random(len(u)) < 0.5
                values[mask] = values[mask][:, [2, 0, 1]]
        elif kind == 'torus':
            major, minor = spec.get('major', 0.30), spec.get('minor', 0.08)
            theta, phi = 2 * np.pi * u[:, 0], 2 * np.pi * u[:, 1]
            radial = major + minor * np.cos(phi)
            values = 0.5 + np.column_stack((radial * np.cos(theta), radial * np.sin(theta), minor * np.sin(phi)))
            values += spec.get('width', 1e-13) * (u - 0.5)
        else:
            raise ValueError(f'Unknown prepared geometry: {kind}')
        result[begin:end] = values
    return result * spec.get('scale', 1.0) + np.asarray(spec.get('offset', [0, 0, 0]))


def order_rows(colors, spec, seed):
    """Return a permutation for digital, hollow-region, discontinuous, or phase-changing traversal."""
    length = len(colors)
    rng = np.random.default_rng(seed + 7229)
    kind = spec['kind']
    if kind == 'shuffle':
        return rng.permutation(length)
    if kind == 'reverse':
        return np.arange(length - 1, -1, -1)
    if kind in ('radius', 'hollow', 'shell_zipper'):
        radius = np.sum((colors - spec.get('center', [0.5, 0.5, 0.5])) ** 2, axis=1)
        ordered = np.argsort(radius, kind='stable')
        if kind == 'hollow':
            boundary = int(length * spec.get('core_fraction', 0.15))
            outside, inside = ordered[boundary:], ordered[:boundary]
            rng.shuffle(outside)
            return np.concatenate((outside, inside[::-1]))
        if kind == 'shell_zipper':
            block = spec.get('block', 4096)
            position = np.arange(length)
            groups = position // block
            key = np.where(groups % 2 == 0, position, length + groups * block - position)
            return ordered[np.argsort(key, kind='stable')]
        return ordered[::-1] if spec.get('reverse', False) else ordered
    low = colors.min(axis=0)
    extent = max(float(np.ptp(colors, axis=0).max()), 1e-300)
    if kind == 'digital':
        bits = spec.get('bits', 8)
        cells = np.clip(np.floor((colors - low) / extent * (2**bits - 1) + 0.5), 0, 2**bits - 1).astype(np.uint32)
        axes = spec.get('axes', [0, 1, 2])
        if spec.get('gray', False):
            cells ^= cells >> 1
        key = np.zeros(length, dtype=np.uint32)
        levels = range(bits) if spec.get('reverse_bits', False) else range(bits - 1, -1, -1)
        for bit in levels:
            for axis in axes:
                key = (key << 1) | ((cells[:, axis] >> bit) & 1)
        return np.argsort(key, kind='stable')
    if kind == 'checkerboard':
        side = spec.get('side', 16)
        cells = np.clip(np.floor((colors - low) / extent * side), 0, side - 1).astype(np.int32)
        parity = np.sum(cells, axis=1) % 2
        ids = (cells[:, 0] * side + cells[:, 1]) * side + cells[:, 2]
        key = parity.astype(np.int64) * side**3 + ids
        return np.argsort(key, kind='stable')
    if kind == 'projection':
        direction = np.asarray(spec.get('direction', [1, -2, 3]))
        projection = colors[:, 0] * direction[0] + colors[:, 1] * direction[1] + colors[:, 2] * direction[2]
        if 'period' in spec:
            projection %= spec['period']
        order = np.argsort(projection, kind='stable')
        return order[::-1] if spec.get('reverse', False) else order
    if kind == 'late':
        count = int(length * spec.get('fraction', 0.6))
        shuffled = rng.permutation(length)
        remainder = shuffled[count:]
        return np.concatenate((shuffled[:count], remainder[order_rows(colors[remainder], spec['tail'], seed + 1)]))
    raise ValueError(f'Unknown prepared traversal: {kind}')


def prepare(colors, spec, seed, *, allrgb=False):
    """Apply a declared fixture after normal preparation and before features are measured."""
    length = len(colors)
    if allrgb and ('geometry' in spec or 'phases' in spec or 'decoy' in spec):
        raise ValueError('An allrgb fixture may only permute existing rows.')
    if 'geometry' in spec:
        colors = coordinates(length, spec['geometry'], seed)
    if 'phases' in spec:
        weights = np.asarray([part['weight'] for part in spec['phases']], dtype=float)
        edges = np.rint(np.concatenate(([0], np.cumsum(weights) / weights.sum())) * length).astype(np.int64)
        colors = np.empty((length, 3))
        for i, part in enumerate(spec['phases']):
            colors[edges[i] : edges[i + 1]] = coordinates(edges[i + 1] - edges[i], part['geometry'], seed + i)
    if 'order' in spec:
        colors = np.ascontiguousarray(colors[order_rows(colors, spec['order'], seed)])
    if 'camouflage' in spec:
        # Move a random subset to every known observed position. The complement keeps its difficult order.
        rows = probe_rows(length)
        picked = np.random.default_rng(seed + 5669).choice(length, len(rows), replace=False)
        remaining_rows = np.ones(length, dtype=bool)
        remaining_rows[rows] = False
        remaining_colors = np.ones(length, dtype=bool)
        remaining_colors[picked] = False
        output = np.empty_like(colors)
        output[rows], output[remaining_rows] = colors[picked], colors[remaining_colors]
        colors = output
    if 'decoy' in spec:
        rows = probe_rows(length, include_prefixes=spec.get('decoy_prefixes', False))
        colors[rows] = coordinates(len(rows), spec['decoy'], seed + 1)
    if not np.isfinite(colors).all():
        raise ValueError('Prepared fixtures must contain only finite coordinates.')
    return np.ascontiguousarray(colors)
