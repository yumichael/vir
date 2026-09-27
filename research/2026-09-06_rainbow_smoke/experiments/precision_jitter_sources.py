"""Specialize frozen research sources without editing or duplicating their files.

Only a fresh numerical worker installs this loader. Point storage, stored point bounds, and factory coordinate
arguments become float32. Grid geometry, distance stacks, counters, and clock values retain their original types.
The transformed text is available to inspect.getsource, including the old adapters' checked string replacements.
The worker records both original and transformed hashes. Stable framework imports are never transformed.
"""

import hashlib
import importlib.abc
import importlib.machinery
import linecache
import re
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
TRANSFORMED = {}


def transform(source, path):
    relative = path.relative_to(PROJECT)
    if relative.parts[0] not in ('experiments', 'classic', 'sand_circles', 'implementations'):
        return source
    if path.name.startswith(('precision_jitter', 'run_', 'summarize_', 'test_')):
        return source
    # Preparation is deliberately shared across precisions; cast its final ordered coordinates in capture().
    if path.name in ('gallery_inputs.py', 'color_order_inputs.py', 'rainbow_smoke_play.py'):
        return source
    source = source.replace('np.int32, np.float64, np.int32', 'np.int32, np.float32, np.int32')
    source = source.replace('coordinate_type=np.float64', 'coordinate_type=np.float32')
    # These replacements also match the literals used by source-generating adapters.
    for field in ('points', 'palette', 'bounds'):
        source = source.replace(f"('{field}', nb.float64[", f"('{field}', nb.float32[")
    source = re.sub(
        r'(self\.(?:points|bounds|palette)\s*=\s*[^\n]*?)np\.float64',
        r'\1np.float32',
        source,
    )
    source = source.replace(
        'bounds = np.empty((size, 3, 2), np.float64)', 'bounds = np.empty((size, 3, 2), np.float32)'
    )
    if path.name == 'rgb_lattice.py':
        source = source.replace('coordinate_type != np.float64', 'coordinate_type != np.float32')
        source = source.replace('coordinate_type == np.float64', 'coordinate_type == np.float32')
        source = source.replace('points.dtype == np.dtype(np.float64)', 'points.dtype == np.dtype(np.float32)')
        source = source.replace(
            '_COORDINATE_MARGIN = 8.0 * np.finfo(np.float64).eps',
            '_COORDINATE_MARGIN = 0.5 * np.finfo(np.float32).eps + 8.0 * np.finfo(np.float64).eps',
        )
        source = source.replace(
            '_DISTANCE_MARGIN = 64.0 * np.finfo(np.float64).eps',
            '_DISTANCE_MARGIN = 8.0 * np.finfo(np.float32).eps',
        )
    if path.name in (
        'lattice_boundary_indexes.py',
        'grid_box_pruning.py',
        'bucket_octree.py',
        'allrgb_metric_adaptive.py',
    ):
        source = source.replace('1e-12', '1e-6')
    if path.name == 'adaptive_color_indexes.py':
        source = source.replace(
            'gap = max(bounds[node, d, 0] - reference[d], reference[d] - bounds[node, d, 1], 0.0)',
            'gap = np.float32(max(bounds[node, d, 0] - reference[d], reference[d] - bounds[node, d, 1], 0.0))',
        )
    if path.name == 'kd_tree_with_active_points.py':
        source = source.replace('gap = 0.0', 'gap = np.float32(0.0)')
    # Numba widens these accumulators already. Make that explicit for the optional interpreter checks too;
    # NumPy 2 otherwise combines a Python float and a float32 scalar in float32.
    source = source.replace(' = 0.0', ' = np.float64(0.0)')
    return source


class SourceLoader(importlib.abc.Loader):
    def __init__(self, path):
        self.path = path

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        import numpy as np

        original = self.path.read_text()
        source = transform(original, self.path)
        TRANSFORMED[str(self.path.relative_to(PROJECT))] = {
            'original_sha256': hashlib.sha256(original.encode()).hexdigest(),
            'transformed_sha256': hashlib.sha256(source.encode()).hexdigest(),
            'changed': source != original,
        }
        # A None mtime keeps linecache from replacing this explicitly registered source with disk bytes.
        linecache.cache[str(self.path)] = (len(source), None, source.splitlines(True), str(self.path))
        module.__dict__.setdefault('np', np)
        exec(compile(source, str(self.path), 'exec'), module.__dict__)


class SourceFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        spec = importlib.machinery.PathFinder.find_spec(fullname, path)
        if spec is None or spec.origin is None or not spec.origin.endswith('.py'):
            return None
        source = Path(spec.origin).resolve()
        if source.is_relative_to(PROJECT) and source.name != Path(__file__).name:
            spec.loader = SourceLoader(source)
            return spec
        return None


def install():
    finder = SourceFinder()
    sys.meta_path.insert(0, finder)
    return finder
