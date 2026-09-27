"""Run basedpyright on working files or an isolated snapshot of Git's index."""

from __future__ import annotations

import argparse
import ast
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
CHECK_ROOTS = ('src', 'scripts', 'tests')


def allowed_source(path: Path) -> bool:
    """Repository code permitted as a dependency of maintained Python."""
    if not path.parts or path.parts[0] not in CHECK_ROOTS or 'throwaway' in path.parts:
        return False
    return '_vendor' not in path.parts or path.parts[0] == 'src'


def analysis_input(path: Path) -> bool:
    if str(path) in ('pyproject.toml', 'uv.lock', '.gitignore', BASELINE_PATH):
        return True
    return allowed_source(path) and (
        path.suffix in ('.py', '.pyi', '.toml') or path.name in ('.gitignore', 'py.typed', 'pyrightconfig.json')
    )


def repository_paths(root: Path, *, staged: bool) -> set[str]:
    command = ['git', 'ls-files', '-z', '--cached']
    if not staged:
        command.extend(['--others', '--exclude-standard'])
    names = subprocess.check_output(command, cwd=root)
    return {os.fsdecode(name) for name in names.split(b'\0') if name}


def working_files(root: Path) -> dict[str, bytes]:
    """Include new maintained files, using working contents rather than indexed blobs."""
    files: dict[str, bytes] = {}
    for name in repository_paths(root, staged=False):
        path = root / name
        if not analysis_input(Path(name)) or not path.exists():
            continue
        if path.resolve() != root.resolve() / name:
            raise ValueError(f'Type-check inputs must be regular repository files: {name}')
        files[name] = path.read_bytes()
    return files


def check_import_boundaries(files: dict[str, bytes], local_paths: set[str]) -> None:
    """Check static imports independently of diagnostic suppression and the baseline."""
    document = tomllib.loads(files['pyproject.toml'].decode())
    config = cast(dict[str, object], document['tool']['basedpyright'])
    # The snapshot and boundary resolver must agree with basedpyright's search roots.
    expected: dict[str, object] = {
        'include': list(CHECK_ROOTS),
        'exclude': ['**/_vendor', '**/throwaway'],
        'ignore': ['**/_vendor'],
        'extraPaths': ['src'],
    }
    for key, value in expected.items():
        if config.get(key) != value:
            raise ValueError(f'Import boundary requires basedpyright {key} = {value!r}')
    for key in ('extends', 'stubPath', 'typeshedPath', 'venvPath', 'venv'):
        if key in config:
            raise ValueError(f'Import boundary does not permit basedpyright {key}')
    for environment in cast(list[dict[str, object]], config.get('executionEnvironments', [])):
        if 'extraPaths' in environment and environment['extraPaths'] != ['src']:
            raise ValueError('Import boundary requires execution-environment extraPaths = ["src"]')

    lock = tomllib.loads(files['uv.lock'].decode())
    packages = cast(list[dict[str, object]], lock['package'])
    locked = {
        str(package['name']).lower().replace('_', '-')
        for package in packages
        if 'registry' in cast(dict[str, object], package['source'])
    }
    external = set(sys.stdlib_module_names)
    for module, distributions in importlib.metadata.packages_distributions().items():
        if any(name.lower().replace('_', '-') in locked for name in distributions):
            external.add(module)
    sources = {Path(name) for name in files if Path(name).suffix in ('.py', '.pyi')}
    local_sources = sources | {Path(name) for name in local_paths if Path(name).suffix in ('.py', '.pyi')}
    directories = {parent for path in local_sources for parent in path.parents if parent != Path('.')}

    def check_module(source: Path, node: ast.stmt, module: str, level: int = 0) -> None:
        parts = module.split('.') if module else []
        if level:
            if level > len(source.parent.parts):
                raise ValueError(f'{source}:{node.lineno}: import escapes maintained scope')
            bases = [source.parents[level - 1]]
        else:
            bases = [source.parent, Path('src'), Path('.')]
        for base in bases:
            first = base / parts[0] if parts else base
            local = first in directories or any(
                first.with_suffix(suffix) in local_sources for suffix in ('.py', '.pyi')
            )
            if not level and not local:
                continue
            target = base.joinpath(*parts)
            if allowed_source(target):
                return
            break
        else:
            if not level and parts and parts[0] in external:
                return
        raise ValueError(f'{source}:{node.lineno}: import outside maintained scope: {"." * level}{module}')

    for source in sorted(sources):
        tree = ast.parse(files[str(source)], filename=str(source))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    check_module(source, node, alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ''
                check_module(source, node, module, node.level)
                for alias in node.names:
                    if alias.name != '*':
                        check_module(source, node, '.'.join(filter(None, (module, alias.name))), node.level)


# Git exports author metadata before invoking pre-commit; dates change on each commit.
GIT_COMMIT_METADATA = frozenset(
    {
        'GIT_AUTHOR_NAME',
        'GIT_AUTHOR_EMAIL',
        'GIT_AUTHOR_DATE',
        'GIT_COMMITTER_NAME',
        'GIT_COMMITTER_EMAIL',
        'GIT_COMMITTER_DATE',
    }
)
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


def indexed_files(root: Path, *, local_paths: set[str] | None = None) -> dict[str, bytes]:
    """Read analysis inputs and optionally collect all paths from the same index listing."""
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
        if local_paths is not None:
            local_paths.add(name)
        if not analysis_input(path):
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
    environment = {
        key: value
        for key, value in os.environ.items()
        if key not in ('PYTHONPATH', 'PYTHONHOME') and key not in GIT_COMMIT_METADATA
    }
    return subprocess.run(
        [sys.executable, '-m', 'basedpyright', '--project', str(config_path), '--warnings', '--baselinemode=lock'],
        cwd=root,
        env=environment,
        check=False,
    ).returncode


def dependency_state() -> str:
    """Fingerprint installed files, including editable dependency targets, without parsing them."""
    digest = hashlib.sha256()
    roots = [Path(sysconfig.get_path('purelib')), Path(sysconfig.get_path('platlib'))]
    visited: set[tuple[int, int]] = set()
    for root in dict.fromkeys(roots):
        for directory, children, names in os.walk(root, followlinks=True):
            path = Path(directory)
            info = path.stat()
            identity = (info.st_dev, info.st_ino)
            if identity in visited:
                children.clear()
                continue
            visited.add(identity)
            children[:] = sorted(name for name in children if name != '__pycache__')
            for name in sorted([*children, *names]):
                item = path / name
                stat = item.stat()
                record = (
                    str(item),
                    os.readlink(item) if item.is_symlink() else None,
                    stat.st_ino,
                    stat.st_mode,
                    stat.st_size,
                    stat.st_mtime_ns,
                    stat.st_ctime_ns,
                )
                digest.update(repr(record).encode())
    interpreter = Path(sys.executable)
    info = interpreter.stat()
    digest.update(repr((str(interpreter.resolve()), info.st_size, info.st_mtime_ns, info.st_ctime_ns)).encode())
    return digest.hexdigest()


def staged_cache_key(root: Path, files: dict[str, bytes], dependencies: str) -> str:
    digest = hashlib.sha256()
    for name, content in sorted(files.items()):
        digest.update(name.encode() + b'\0')
        digest.update(hashlib.sha256(content).digest())
    digest.update(Path(__file__).read_bytes())
    digest.update(repr((str(root), sys.version, sys.platform, sys.prefix, dependencies)).encode())
    environment = {key: value for key, value in os.environ.items() if key not in GIT_COMMIT_METADATA}
    digest.update(json.dumps(environment, sort_keys=True).encode())
    return digest.hexdigest()


def staged_cache_path(root: Path) -> Path:
    identity = hashlib.sha256(str(root).encode()).hexdigest()
    return Path(tempfile.gettempdir()) / 'vir-typecheck-cache' / identity / 'success'


def run_staged(root: Path, files: dict[str, bytes], *, local_paths: set[str], use_cache: bool) -> int:
    # Baseline comparison happens before this function, even on a cache hit.
    cache = staged_cache_path(root)
    try:
        dependencies = dependency_state() if use_cache else ''
    except OSError:
        use_cache, dependencies = False, ''
    key = staged_cache_key(root, files, dependencies) if use_cache else ''
    python_paths = sorted(name for name in local_paths if Path(name).suffix in ('.py', '.pyi'))
    paths_key = hashlib.sha256(json.dumps(python_paths).encode()).hexdigest()
    record = {'inputs': key, 'paths': paths_key}
    types_cached = False
    if use_cache:
        try:
            previous = cast(object, json.loads(cache.read_text()))
            if previous == record:
                print('Indexed Python types unchanged (basedpyright); import boundary cached', flush=True)
                return 0
            if isinstance(previous, dict):
                saved = cast(dict[str, object], previous)
                types_cached = set(saved) == set(record) and saved['inputs'] == key and isinstance(saved['paths'], str)
        except (OSError, ValueError):
            pass
    print('Checking indexed Python import boundary', flush=True)
    check_import_boundaries(files, local_paths)
    if types_cached:
        print('Indexed Python types unchanged since the last successful check (basedpyright)', flush=True)
        result = 0
    else:
        with tempfile.TemporaryDirectory(prefix='vir-typecheck-') as directory:
            snapshot = Path(directory)
            write_snapshot(snapshot, files)
            print('Checking indexed Python types (basedpyright)', flush=True)
            result = run_checker(snapshot, staged=True)
    try:
        unchanged = use_cache and result == 0 and dependency_state() == dependencies
    except OSError:
        unchanged = False
    if types_cached and not unchanged:
        # A dependency changed during boundary validation; the cached type result is no longer reusable.
        return run_staged(root, files, local_paths=local_paths, use_cache=False)
    if unchanged:
        # Concurrent runs can replace each other's result, but cannot produce a partial hit.
        try:
            cache.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=cache.parent) as directory:
                temporary = Path(directory) / 'success'
                _ = temporary.write_text(json.dumps(record) + '\n')
                _ = temporary.replace(cache)
        except OSError:
            pass  # An unavailable cache must not prevent a full successful check.
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    _ = parser.add_argument('--staged', action='store_true', help="check Git's complete indexed Python state")
    _ = parser.add_argument('--base-ref', help='compare the working baseline against this Git revision (CI)')
    _ = parser.add_argument('--no-cache', action='store_true', help='force a fresh staged check')
    arguments = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    reference = cast(str | None, arguments.base_ref)
    if cast(bool, arguments.staged):
        if reference is not None:
            raise ValueError('--staged always compares against HEAD; do not supply --base-ref')
        local_paths: set[str] = set()
        files = indexed_files(root, local_paths=local_paths)
        check_baseline(root, files.get(BASELINE_PATH), 'HEAD')
        use_cache = (
            not cast(bool, arguments.no_cache) and not os.environ.get('CI') and not os.environ.get('GITHUB_ACTIONS')
        )
        return run_staged(root, files, local_paths=local_paths, use_cache=bool(use_cache))
    baseline = root / BASELINE_PATH
    check_baseline(root, baseline.read_bytes() if baseline.exists() else None, reference or 'HEAD')
    check_import_boundaries(working_files(root), repository_paths(root, staged=False))
    return run_checker(root)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (
        OSError,
        ValueError,
        SyntaxError,
        KeyError,
        StopIteration,
        subprocess.CalledProcessError,
        importlib.metadata.PackageNotFoundError,
    ) as error:
        print(f'Type checking failed: {error}', file=sys.stderr)
        sys.exit(1)
