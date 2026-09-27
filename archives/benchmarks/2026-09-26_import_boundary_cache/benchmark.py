"""Measure the current warm staged gate against an isolated boundary-cache prototype.

Run from the repository root with uv run --no-sync python <this file>.
Only this benchmark's temporary caches and results.json are written.
"""

import argparse
from collections import defaultdict
import contextlib
from datetime import datetime
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def child(mode, cache_directory):
    spec = importlib.util.spec_from_file_location('bench_gate', ROOT / 'scripts/typecheck.py')
    gate = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gate)
    phases = defaultdict(float)
    calls = defaultdict(int)
    dependency_digests = []

    def instrument(owner, name, label=None):
        original = getattr(owner, name)
        label = label or name

        def wrapped(*args, **kwargs):
            started = time.perf_counter()
            try:
                result = original(*args, **kwargs)
                if name == 'dependency_state':
                    dependency_digests.append(result)
                return result
            finally:
                phases[label] += time.perf_counter() - started
                calls[label] += 1

        setattr(owner, name, wrapped)

    for name in ('indexed_files', 'check_baseline', 'repository_paths', 'check_import_boundaries',
                 'dependency_state', 'staged_cache_key'):
        instrument(gate, name)
    instrument(gate.importlib.metadata, 'packages_distributions')
    instrument(gate.ast, 'parse', 'ast_parse')
    gate.staged_cache_path = lambda _root: cache_directory / 'types_success'
    boundary_hit = False
    if mode == 'prototype':
        real_boundary = gate.check_import_boundaries
        real_dependencies = gate.dependency_state
        dependency = None

        def shared_dependencies():
            nonlocal dependency
            if dependency is None:
                dependency = real_dependencies()
            return dependency

        gate.dependency_state = shared_dependencies

        def cached_boundary(files, local_paths):
            nonlocal boundary_hit
            # Reuse the environment fingerprint needed by the existing type cache.
            dependencies = shared_dependencies()
            started = time.perf_counter()
            base = gate.staged_cache_key(ROOT, files, dependencies)
            paths = sorted(name for name in local_paths if Path(name).suffix in ('.py', '.pyi'))
            key = hashlib.sha256(base.encode() + json.dumps(paths).encode() + Path(__file__).read_bytes()).hexdigest()
            cache = cache_directory / 'boundary_success'
            boundary_hit = cache.exists() and cache.read_text() == key
            phases['boundary_cache_key_and_lookup'] += time.perf_counter() - started
            if not boundary_hit:
                real_boundary(files, local_paths)
                cache.write_text(key)

        gate.check_import_boundaries = cached_boundary

    sys.argv = ['typecheck', '--staged']
    output = io.StringIO()
    started = time.perf_counter()
    with contextlib.redirect_stdout(output):
        result = gate.main()
    gate_seconds = time.perf_counter() - started
    if result:
        raise RuntimeError(f'Gate failed: {result}: {output.getvalue()}')
    print(json.dumps({
        'mode': mode,
        'gate_s': gate_seconds,
        'phases_s': dict(phases),
        'calls': dict(calls),
        'type_cache_hit': 'Indexed Python types unchanged' in output.getvalue(),
        'boundary_cache_hit': boundary_hit,
        'dependency_digests': dependency_digests,
    }))


def summary(values):
    ordered = sorted(values)
    return {'median': statistics.median(values), 'min': ordered[0], 'max': ordered[-1],
            'p10': ordered[int((len(ordered) - 1) * .1)], 'p90': ordered[int((len(ordered) - 1) * .9)]}


def run(pairs):
    if os.environ.get('CI') or os.environ.get('GITHUB_ACTIONS'):
        raise RuntimeError('This benchmark requires local cache-enabled execution')
    environment = dict(os.environ, UV_NO_CACHE='1')
    before = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
              for name in ('scripts/typecheck.py', 'pyproject.toml', 'uv.lock', '.basedpyright/baseline.json')}
    samples = []
    with tempfile.TemporaryDirectory(prefix='vir-boundary-benchmark-') as temporary:
        def trial(mode):
            started = time.perf_counter()
            process = subprocess.run(
                ['uv', 'run', '--no-sync', 'python', str(Path(__file__).resolve()),
                 '--child', mode, '--cache-directory', temporary],
                cwd=ROOT, env=environment, capture_output=True, text=True, check=True,
            )
            elapsed = time.perf_counter() - started
            # Initial cold basedpyright output precedes the child's JSON record.
            result = json.loads(process.stdout.splitlines()[-1])
            result['end_to_end_s'] = elapsed
            return result

        # Both caches are created by real successful checks, outside timed samples.
        warmups = [trial('current'), trial('prototype')]
        for mode in ('current', 'prototype'):
            warmups.append(trial(mode))
        for pair in range(pairs):
            modes = ('current', 'prototype') if pair % 2 == 0 else ('prototype', 'current')
            for mode in modes:
                sample = trial(mode)
                sample['pair'] = pair
                if not sample['type_cache_hit'] or (mode == 'prototype' and not sample['boundary_cache_hit']):
                    raise RuntimeError(f'Unexpected cache miss in measured sample: {sample}')
                samples.append(sample)
        digests = {digest for sample in samples for digest in sample['dependency_digests']}
        if len(digests) != 1:
            raise RuntimeError('Installed dependency state changed during measurement')
    after = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in before}
    if before != after:
        raise RuntimeError('Project inputs changed during measurement')
    by_mode = {mode: [sample for sample in samples if sample['mode'] == mode]
               for mode in ('current', 'prototype')}
    summaries = {
        mode: {'end_to_end_s': summary([s['end_to_end_s'] for s in records]),
               'phases_s_median': {phase: statistics.median(s['phases_s'].get(phase, 0) for s in records)
                                  for phase in set().union(*(s['phases_s'] for s in records))}}
        for mode, records in by_mode.items()
    }
    differences = []
    for pair in range(pairs):
        times = {s['mode']: s['end_to_end_s'] for s in samples if s['pair'] == pair}
        differences.append(times['current'] - times['prototype'])
    result = {
        'measured_at': datetime.now().astimezone().isoformat(),
        'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'python': sys.version,
        'platform': platform.platform(),
        'source_sha256': before,
        'pairs': pairs,
        'summary': summaries,
        'paired_savings_s': summary(differences),
        'warmups': warmups,
        'samples': samples,
    }
    (HERE / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'summary': summaries, 'paired_savings_s': result['paired_savings_s']}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pairs', type=int, default=21)
    parser.add_argument('--child', choices=('current', 'prototype'))
    parser.add_argument('--cache-directory', type=Path)
    args = parser.parse_args()
    if args.child:
        child(args.child, args.cache_directory)
    else:
        run(args.pairs)
