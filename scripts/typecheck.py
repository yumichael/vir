"""Run basedpyright on working files or an isolated snapshot of Git's index."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import sysconfig
import tempfile
import tomllib
from collections import Counter
from pathlib import Path
from typing import cast

BASELINE_PATH = '.basedpyright/baseline.json'
# Permit only the already-approved initial baseline at its original parent.
BOOTSTRAP_PARENT = '9a6c4fd33bfdf43d25bb512e9ef93594423b06f5'
BOOTSTRAP_DIGEST = '009cba1860d6153ca0b133aff75bb9bbc4dd57268355782f4573da4739945a6e'
type BaselineEntry = tuple[str, str, int, int, int | None]


def unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate baseline JSON key: {key}')
        result[key] = value
    return result


def baseline_object(value: object, keys: set[str]) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError('Expected a baseline JSON object')
    result = cast(dict[str, object], value)
    if set(result) != keys:
        raise ValueError(f'Unexpected baseline fields: {set(result)}; expected {keys}')
    return result


def baseline_entries(content: bytes | None) -> Counter[BaselineEntry]:
    if content is None:
        return Counter()
    data = cast(object, json.loads(content, object_pairs_hook=unique_object))
    files = baseline_object(data, {'files'})['files']
    if not isinstance(files, dict):
        raise ValueError('Baseline files must be an object')
    result: Counter[BaselineEntry] = Counter()
    for path, entries in cast(dict[str, object], files).items():
        if not isinstance(entries, list):
            raise ValueError(f'Baseline entries for {path} must be an array')
        for entry in cast(list[object], entries):
            diagnostic = baseline_object(entry, {'code', 'range'})
            code = diagnostic['code']
            if not isinstance(code, str):
                raise ValueError('Baseline diagnostic code must be a string')
            position = diagnostic['range']
            if not isinstance(position, dict):
                raise ValueError('Baseline range must be an object')
            fields = cast(dict[str, object], position)
            expected = {'startColumn', 'endColumn'}
            if 'lineCount' in fields:
                expected.add('lineCount')
            fields = baseline_object(fields, expected)
            if any(type(value) is not int or value < 0 for value in fields.values()):
                raise ValueError('Baseline positions must be nonnegative integers')
            start = cast(int, fields['startColumn'])
            end = cast(int, fields['endColumn'])
            lines = cast(int | None, fields.get('lineCount'))
            result[(path, code, start, end, lines)] += 1
    return result


def baseline_digest(entries: Counter[BaselineEntry]) -> str:
    # Sorting serialized keys also handles legacy entries without lineCount.
    records = sorted((json.dumps(key), count) for key, count in entries.items())
    return hashlib.sha256(json.dumps(records).encode()).hexdigest()


def require_baseline_subset(old: bytes | None, new: bytes | None, reference: str) -> None:
    previous, current = baseline_entries(old), baseline_entries(new)
    if old is None and reference == BOOTSTRAP_PARENT and baseline_digest(current) == BOOTSTRAP_DIGEST:
        return
    additions = current - previous
    if additions:
        example = next(iter(additions))
        raise ValueError(
            f'Baseline additions are forbidden: {sum(additions.values())} added occurrence(s); '
            + f'first: {example}. Fix the diagnostics instead of expanding the baseline.'
        )


def baseline_at_ref(root: Path, reference: str) -> tuple[str, bytes | None]:
    # Resolve first: an invalid or unavailable revision must never look like an empty baseline.
    commit = subprocess.check_output(
        ['git', 'rev-parse', '--verify', '--end-of-options', f'{reference}^{{commit}}'], cwd=root, text=True
    ).strip()
    entry = subprocess.check_output(['git', 'ls-tree', commit, '--', BASELINE_PATH], cwd=root)
    if not entry:
        return commit, None
    metadata, _ = entry.split(b'\t', 1)
    mode, kind, _ = metadata.split()
    if mode not in (b'100644', b'100755') or kind != b'blob':
        raise ValueError('Historical baseline must be a regular file')
    return commit, subprocess.check_output(['git', 'show', f'{commit}:{BASELINE_PATH}'], cwd=root)


def check_baseline(root: Path, content: bytes | None, reference: str) -> None:
    commit, previous = baseline_at_ref(root, reference)
    require_baseline_subset(previous, content, commit)


def indexed_files(root: Path) -> dict[str, bytes]:
    """Read regular indexed files needed for Python analysis without changing Git state."""
    entries = subprocess.check_output(['git', 'ls-files', '--stage', '-z'], cwd=root)
    selected: list[tuple[str, str]] = []
    for entry in entries.split(b'\0'):
        if not entry:
            continue
        metadata, raw_path = entry.split(b'\t', 1)
        mode, oid, stage = metadata.decode().split()
        name = os.fsdecode(raw_path)
        path = Path(name)
        if stage != '0':
            raise ValueError(f'Unmerged index entry: {name}')
        if path.is_absolute() or '..' in path.parts:
            raise ValueError(f'Unsafe index path: {name}')
        relevant = (
            path.suffix in ('.py', '.pyi', '.toml')
            or path.name in ('.gitignore', 'py.typed', 'uv.lock', 'pyrightconfig.json')
            or name == '.basedpyright/baseline.json'
        )
        if not relevant:
            continue
        if mode not in ('100644', '100755'):
            raise ValueError(f'Type-check inputs must be regular indexed files: {name}')
        selected.append((name, oid))
    # One process for all blobs, including paths with spaces or newlines.
    result = subprocess.check_output(
        ['git', 'cat-file', '--batch'], input=''.join(f'{oid}\n' for _, oid in selected).encode(), cwd=root
    )
    files: dict[str, bytes] = {}
    offset = 0
    for name, oid in selected:
        end = result.index(b'\n', offset)
        actual_oid, kind, size_text = result[offset:end].decode().split()
        if actual_oid != oid or kind != 'blob':
            raise ValueError(f'Expected indexed blob for {name}')
        size = int(size_text)
        offset = end + 1
        files[name] = result[offset : offset + size]
        offset += size + 1
    return files


def write_snapshot(destination: Path, files: dict[str, bytes]) -> None:
    for name, content in files.items():
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        _ = path.write_bytes(content)


def isolated_environment(destination: Path, site_packages: Path) -> None:
    """Expose installed dependencies without editable imports or .pth search paths."""
    target = (
        destination
        / '.typecheck-env'
        / 'lib'
        / f'python{sys.version_info.major}.{sys.version_info.minor}'
        / 'site-packages'
    )
    target.mkdir(parents=True)
    for item in site_packages.iterdir():
        if item.name in ('vir', 'vir.py', 'vir.pyi', 'sitecustomize.py', 'usercustomize.py'):
            continue
        if item.suffix in ('.pth', '.egg-link') or item.name.startswith('__editable__'):
            continue
        (target / item.name).symlink_to(item, target_is_directory=item.is_dir())


def check_version(root: Path) -> None:
    lock = tomllib.loads((root / 'uv.lock').read_text())
    packages = cast(list[dict[str, object]], lock['package'])
    expected = next(package['version'] for package in packages if package['name'] == 'basedpyright')
    if importlib.metadata.version('basedpyright') != expected:
        raise ValueError('The installed basedpyright differs from uv.lock; run uv sync --locked')


def run_checker(root: Path, *, staged: bool = False) -> int:
    check_version(root)
    config_path = root / 'pyproject.toml'
    document = tomllib.loads(config_path.read_text())
    config = cast(dict[str, object], document['tool']['basedpyright'])
    if config.get('baselineFile', BASELINE_PATH) != BASELINE_PATH:
        raise ValueError(f'baselineFile must remain {BASELINE_PATH} for the no-growth guard')
    if staged:
        # A synthetic environment blocks .pth files pointing back into the live checkout.
        isolated_environment(root, Path(sysconfig.get_path('purelib')))
        config = {**config, 'venvPath': str(root), 'venv': '.typecheck-env'}
        config_path = root / '.typecheck-config.json'
        _ = config_path.write_text(json.dumps(config))
    environment = {key: value for key, value in os.environ.items() if key not in ('PYTHONPATH', 'PYTHONHOME')}
    return subprocess.run(
        [sys.executable, '-m', 'basedpyright', '--project', str(config_path), '--warnings', '--baselinemode=lock'],
        cwd=root,
        env=environment,
        check=False,
    ).returncode


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    _ = parser.add_argument('--staged', action='store_true', help="check Git's complete indexed Python state")
    _ = parser.add_argument('--base-ref', help='compare the working baseline against this Git revision (CI)')
    arguments = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    reference = cast(str | None, arguments.base_ref)
    if cast(bool, arguments.staged):
        if reference is not None:
            raise ValueError('--staged always compares against HEAD; do not supply --base-ref')
        files = indexed_files(root)
        check_baseline(root, files.get(BASELINE_PATH), 'HEAD')
        with tempfile.TemporaryDirectory(prefix='vir-typecheck-') as directory:
            snapshot = Path(directory)
            write_snapshot(snapshot, files)
            print('Checking indexed Python types (basedpyright)', flush=True)
            return run_checker(snapshot, staged=True)
    baseline = root / BASELINE_PATH
    check_baseline(root, baseline.read_bytes() if baseline.exists() else None, reference or 'HEAD')
    return run_checker(root)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (
        OSError,
        ValueError,
        KeyError,
        StopIteration,
        subprocess.CalledProcessError,
        importlib.metadata.PackageNotFoundError,
    ) as error:
        print(f'Type checking failed: {error}', file=sys.stderr)
        sys.exit(1)
