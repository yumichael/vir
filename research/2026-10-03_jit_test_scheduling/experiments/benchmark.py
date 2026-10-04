"""Sequential full-suite experiments; each run starts fresh Python processes."""

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import tempfile
import time
from pathlib import Path

ROOT = Path.cwd()
PLUGINS = Path(__file__).resolve().parent

parser = argparse.ArgumentParser()
parser.add_argument('--output', type=Path, help='New external directory for raw logs and worker observations.')
parser.add_argument('cases', nargs='+', help='name:workers:scheduler:numba_threads')
args = parser.parse_args()
OUTPUT = args.output or Path(tempfile.mkdtemp(prefix='vir-jit-benchmark-'))
if OUTPUT.resolve().is_relative_to(ROOT):
    parser.error('Write raw measurements outside the repository.')
OUTPUT.mkdir(parents=True, exist_ok=True)


# This study copies only its observer and candidate scheduler. Kernels, test
# bodies, and fixtures remain in the maintained tree; fingerprint them instead.
def source_hashes() -> dict[str, str]:
    result = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
        for folder in ('src', 'tests')
        for p in sorted((ROOT / folder).rglob('*'))
        if p.is_file() and p.suffix in ('.py', '.npz', '.json', '.iristest') and '__pycache__' not in p.parts
    }
    for path in (ROOT / 'pyproject.toml', ROOT / 'uv.lock', *PLUGINS.glob('*.py')):
        result[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


sources = source_hashes()
print(json.dumps({'output': str(OUTPUT), 'source_sha256': sources}), flush=True)
for spec in args.cases:
    name, workers, scheduler, threads = spec.split(':')
    output = OUTPUT / name
    output.mkdir(exist_ok=False)
    env = dict(
        os.environ,
        UV_NO_CACHE='1',
        UV_NO_SYNC='1',
        NUMBA_NUM_THREADS=threads,
        VIR_JIT_BENCH_DIR=str(output),
        PYTHONPATH=os.pathsep.join(filter(None, (str(PLUGINS), os.environ.get('PYTHONPATH')))),
    )
    command = [
        'uv',
        'run',
        '--no-sync',
        'poe',
        'test-jit',
        '-n',
        workers,
        '--maxprocesses=' + str(max(1, int(workers))),
        '--dist=' + scheduler,
        '-p',
        'bench_observer',
        '--durations=30',
        '--junitxml=' + str(output / 'junit.xml'),
    ]
    if scheduler == 'loadgroup':
        command += ['-p', 'bench_groups']
    started = time.time()
    timer = time.perf_counter()
    print(json.dumps({'started': name, 'command': command}), flush=True)
    with (output / 'pytest.log').open('w') as log:
        completed = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT)
    elapsed = time.perf_counter() - timer
    resource_files = sorted(output.glob('gw*.json')) or list(output.glob('controller.json'))
    stats = [json.loads(path.read_text()) for path in resource_files]
    result = {
        'name': name,
        'workers': int(workers),
        'scheduler': scheduler,
        'threads': int(threads),
        'started': started,
        'wall_seconds': elapsed,
        'exitcode': completed.returncode,
        'cpu_seconds': sum(s['cpu_seconds'] for s in stats),
        'sum_worker_peak_rss_bytes': sum(s['peak_rss_bytes'] for s in stats),
        'command': command,
        'platform': platform.platform(),
        'sources': sources,
        'versions': {
            p: importlib.metadata.version(p)
            for p in ('pytest', 'pytest-xdist', 'numba', 'llvmlite', 'numpy', 'poethepoet', 'psutil')
        },
    }
    if scheduler == 'loadgroup' and not completed.returncode:
        collections = [json.loads(p.read_text()) for p in output.glob('collection-gw*.json')]
        if not collections or any(not c['groups'] for c in collections):
            raise RuntimeError('The candidate scheduler did not produce worker groups.')
    (output / 'result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k not in ('sources', 'versions', 'command')}), flush=True)
    if source_hashes() != sources:
        raise RuntimeError('Measured inputs changed during the experiment; discard this comparison.')
    if completed.returncode:
        raise SystemExit(completed.returncode)
