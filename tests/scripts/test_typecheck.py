"""Exercise indexed snapshots and real checker failures without modifying Git state."""

from __future__ import annotations

import hashlib
import importlib.metadata
import importlib.util
import json
import subprocess
import sys
import sysconfig
from pathlib import Path
from types import ModuleType
from typing import Protocol, cast

import pytest


class Gate(Protocol):
    BOOTSTRAP_PARENT: str

    def main(self) -> int: ...
    def dependency_state(self) -> str: ...
    def staged_cache_key(self, root: Path, files: dict[str, bytes], dependencies: str) -> str: ...
    def run_staged(self, root: Path, files: dict[str, bytes], *, local_paths: set[str], use_cache: bool) -> int: ...

    def require_baseline_subset(self, old: bytes | None, new: bytes | None, reference: str) -> None: ...
    def baseline_at_ref(self, root: Path, reference: str) -> tuple[str, bytes | None]: ...
    def indexed_files(self, root: Path, *, local_paths: set[str] | None = None) -> dict[str, bytes]: ...
    def working_files(self, root: Path) -> dict[str, bytes]: ...
    def check_import_boundaries(self, files: dict[str, bytes], local_paths: set[str]) -> None: ...
    def write_snapshot(self, destination: Path, files: dict[str, bytes]) -> None: ...
    def isolated_environment(self, destination: Path, site_packages: Path) -> None: ...
    def run_checker(self, root: Path, *, staged: bool = False) -> int: ...
    def check_version(self, root: Path) -> None: ...


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('typecheck', ROOT / 'scripts/typecheck.py')
assert SPEC is not None and SPEC.loader is not None
MODULE: ModuleType = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
gate = cast(Gate, cast(object, MODULE))


@pytest.fixture(scope='module')
def installed_distributions() -> dict[str, list[str]]:
    # These tests do not install packages; discover the real environment once.
    return dict(importlib.metadata.packages_distributions())


@pytest.fixture(autouse=True)
def reuse_installed_distributions(
    monkeypatch: pytest.MonkeyPatch, installed_distributions: dict[str, list[str]]
) -> None:
    def distributions() -> dict[str, list[str]]:
        return {module: list(names) for module, names in installed_distributions.items()}

    monkeypatch.setattr(importlib.metadata, 'packages_distributions', distributions)


def test_reads_index_blobs_in_batch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    contents = {'src/spaces and 雨\nname.py': b'value: int = 1\n', 'uv.lock': b'version = 1\n'}
    paths = list(contents)
    indexed = b''.join(f'100644 {i:040x} 0\t{name}\0'.encode() for i, name in enumerate(paths))
    indexed += b'100644 ' + b'f' * 40 + b' 0\timage.png\0'
    blobs = b''.join(
        f'{i:040x} blob {len(content)}\n'.encode() + content + b'\n' for i, content in enumerate(contents.values())
    )

    def read_git(command: list[str], *, cwd: Path, input: bytes | None = None) -> bytes:
        assert cwd == tmp_path
        if command == ['git', 'ls-files', '--stage', '-z']:
            return indexed
        assert command == ['git', 'cat-file', '--batch']
        assert input == b''.join(f'{i:040x}\n'.encode() for i in range(len(paths)))
        return blobs

    monkeypatch.setattr(subprocess, 'check_output', read_git)
    local_paths: set[str] = set()
    assert gate.indexed_files(tmp_path, local_paths=local_paths) == contents
    assert local_paths == set(contents) | {'image.png'}


def boundary_files() -> dict[str, bytes]:
    return {name: (ROOT / name).read_bytes() for name in ('pyproject.toml', 'uv.lock')}


@pytest.mark.parametrize(
    'source,statement',
    [
        ('src/vir/example.py', 'import research.experiment'),
        ('src/vir/example.py', 'from studio import notebook'),
        ('src/vir/example.py', 'from archives.legacy import helper'),
        ('src/vir/example.py', 'import throwaway.scratch as scratch'),
        ('src/vir/example.py', 'from vir.throwaway import scratch'),
        ('src/vir/example.py', 'from .throwaway import scratch'),
        ('src/vir/example.py', 'from ...research import experiment'),
        ('src/vir/example.py', 'from scripts._vendor import helper'),
        ('tests/example.py', 'from tests._vendor import helper'),
        ('src/vir/example.pyi', 'from research import experiment'),
        ('src/vir/_vendor/library/api.py', 'import research.experiment'),
        ('src/vir/example.py', 'if False:\n    import research.experiment  # pyright: ignore'),
        ('src/vir/example.py', 'import uninstalled_or_undeclared_dependency'),
    ],
)
def test_import_boundary_rejects_outside_code(source: str, statement: str) -> None:
    files = boundary_files() | {source: statement.encode()}
    outside = {'research/experiment.py', 'studio/notebook.py', 'archives/legacy.py', 'throwaway/scratch.py'}
    with pytest.raises(ValueError, match=r'import (outside|escapes) maintained scope'):
        gate.check_import_boundaries(files, outside)


def test_import_boundary_allows_maintained_vendor_and_installed_dependencies() -> None:
    files = boundary_files() | {
        'src/vir/api.py': b'from . import helper\nfrom ._vendor.one import run\nimport numpy\nfrom pathlib import Path',
        'src/vir/helper.py': b'value = 1',
        'src/vir/_vendor/one.py': b'from ..deep._vendor.two import run',
        'src/vir/deep/_vendor/two.py': b'from collections import deque\ndef run(): pass',
        'scripts/check.py': b'import vir.api',
        'tests/nested/test_example.py': b'import local_helper\nfrom vir.api import helper',
        'tests/nested/local_helper.py': b'from vir._vendor.one import run',
        'src/vir/api.pyi': b'from .helper import value',
    }
    gate.check_import_boundaries(files, set(files))


def test_import_boundary_rejects_repository_shadow_of_external_package() -> None:
    files = boundary_files() | {'scripts/check.py': b'import numpy'}
    with pytest.raises(ValueError, match='import outside maintained scope: numpy'):
        gate.check_import_boundaries(files, {'numpy/__init__.py'})


def test_research_changes_do_not_invalidate_cache_but_vendor_changes_do(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    contents = {
        'src/vir/api.py': b'from ._vendor.helper import value',
        'src/vir/_vendor/helper.py': b'value = 1',
        'research/experiment.py': b'import unfinished',
        'studio/play.py': b'import unfinished',
        'archives/old.py': b'import unfinished',
        'throwaway/scratch.py': b'import unfinished',
        'src/vir/throwaway/scratch.py': b'import unfinished',
        'research/pyproject.toml': b'research config',
        **boundary_files(),
    }

    def read_git(command: list[str], *, cwd: Path, input: bytes | None = None) -> bytes:
        assert cwd == tmp_path
        if command == ['git', 'ls-files', '--stage', '-z']:
            return b''.join(f'100644 {i:040x} 0\t{name}\0'.encode() for i, name in enumerate(contents))
        assert command == ['git', 'cat-file', '--batch'] and input is not None
        blobs = list(contents.values())
        return b''.join(
            oid + f' blob {len(blobs[int(oid, 16)])}\n'.encode() + blobs[int(oid, 16)] + b'\n'
            for oid in input.splitlines()
        )

    monkeypatch.setattr(subprocess, 'check_output', read_git)
    first = gate.indexed_files(tmp_path)
    assert set(first) == {'src/vir/api.py', 'src/vir/_vendor/helper.py', 'pyproject.toml', 'uv.lock'}
    initial = gate.staged_cache_key(tmp_path, first, 'dependencies')
    contents['research/experiment.py'] = b'completely different'
    contents['research/new.py'] = b'another experiment'
    updated = gate.indexed_files(tmp_path)
    gate.check_import_boundaries(updated, set(contents))
    assert gate.staged_cache_key(tmp_path, updated, 'dependencies') == initial
    contents['src/vir/_vendor/helper.py'] = b'value = "different type"'
    assert gate.staged_cache_key(tmp_path, gate.indexed_files(tmp_path), 'dependencies') != initial


@pytest.mark.parametrize('staged', [True, False])
def test_boundary_blocks_before_checker_or_cached_success(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, staged: bool
) -> None:
    files = boundary_files() | {'src/vir/example.py': b'import research.experiment'}
    expected_staged = staged

    def selected(root: Path, *, local_paths: set[str] | None = None) -> dict[str, bytes]:
        assert root == tmp_path
        if local_paths is not None:
            local_paths.update(files)
        return files

    def paths(root: Path, *, staged: bool) -> set[str]:
        assert root == tmp_path and staged == expected_staged
        return set(files) | {'research/experiment.py'}

    def baseline_guard(_root: Path, _content: bytes | None, _reference: str) -> None:
        pass

    def must_not_run(*_args: object, **_kwargs: object) -> int:
        pytest.fail('Unvalidated boundary violations must fail before running basedpyright')

    def cache_key(_root: Path, _files: dict[str, bytes], _dependencies: str) -> str:
        return 'test-key'

    monkeypatch.setattr(MODULE, '__file__', str(tmp_path / 'scripts/typecheck.py'))
    monkeypatch.setattr(sys, 'argv', ['typecheck', '--staged'] if staged else ['typecheck', '--base-ref', 'ci-base'])
    monkeypatch.setattr(MODULE, 'indexed_files' if staged else 'working_files', selected)
    monkeypatch.setattr(MODULE, 'repository_paths', paths)
    monkeypatch.setattr(MODULE, 'check_baseline', baseline_guard)
    monkeypatch.setattr(MODULE, 'dependency_state', lambda: 'stable')
    monkeypatch.setattr(MODULE, 'staged_cache_key', cache_key)
    monkeypatch.setattr(MODULE, 'run_checker', must_not_run)
    with pytest.raises(ValueError, match='import outside maintained scope'):
        _ = gate.main()


def test_working_boundary_reads_unstaged_and_new_sources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    contents = boundary_files() | {
        'src/vir/changed.py': b'import research.experiment',
        'tests/new.pyi': b'from studio import notebook',
        'research/experiment.py': b'not included',
    }
    for name, content in contents.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        _ = path.write_bytes(content)

    def read_git(command: list[str], *, cwd: Path) -> bytes:
        assert cwd == tmp_path
        assert command == ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard']
        return b'\0'.join(name.encode() for name in contents)

    monkeypatch.setattr(subprocess, 'check_output', read_git)
    selected = gate.working_files(tmp_path)
    assert 'research/experiment.py' not in selected
    assert selected['src/vir/changed.py'] == contents['src/vir/changed.py']
    assert selected['tests/new.pyi'] == contents['tests/new.pyi']
    with pytest.raises(ValueError, match='import outside maintained scope'):
        gate.check_import_boundaries(selected, set(contents))


@pytest.mark.parametrize('metadata', ['120000', '100644'])
def test_rejects_symlinks_and_unmerged_inputs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, metadata: str) -> None:
    stage = '0' if metadata == '120000' else '2'

    def read_git(_command: list[str], *, cwd: Path) -> bytes:
        assert cwd == tmp_path
        return f'{metadata} {"a" * 40} {stage}\tsrc/example.py\0'.encode()

    monkeypatch.setattr(subprocess, 'check_output', read_git)
    with pytest.raises(ValueError):
        _ = gate.indexed_files(tmp_path)


def test_dependency_view_excludes_editable_paths(tmp_path: Path) -> None:
    packages = tmp_path / 'packages'
    packages.mkdir()
    for name in ('numpy', 'vir', '__editable___vir_finder.py', 'vir.pth', 'other.egg-link', 'sitecustomize.py'):
        (packages / name).touch()
    destination = tmp_path / 'snapshot'
    gate.isolated_environment(destination, packages)
    exposed = next(destination.rglob('site-packages'))
    assert [path.name for path in exposed.iterdir()] == ['numpy']
    assert (exposed / 'numpy').resolve() == packages / 'numpy'


def test_staged_check_detects_errors_and_isolates_local_imports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The real project environment contains editable vir. Neither it nor this
    # deliberately injected live module may satisfy imports in the snapshot.
    live = tmp_path / 'live'
    live.mkdir()
    _ = (live / 'only_unstaged.py').write_text('value: int = 1\n')
    monkeypatch.setenv('PYTHONPATH', str(live))
    config = '''[tool.basedpyright]
include = ["src"]
extraPaths = ["src"]
pythonVersion = "3.12"
typeCheckingMode = "all"
'''
    files = {
        'pyproject.toml': config.encode(),
        'uv.lock': (ROOT / 'uv.lock').read_bytes(),
        'src/caller.py': b'from provider import value\nresult: str = value\n',
        'src/provider.py': b'value: int = 1\n',
        'src/deleted_imports.py': b'import only_unstaged\nimport vir\n',
        'src/numeric.py': b'import numpy as np\nfrom numpy.typing import NDArray\na: NDArray[np.float64] = np.zeros(3)\n',
    }
    snapshot = tmp_path / 'snapshot'
    gate.write_snapshot(snapshot, files)
    before = dict(files)
    baseline = snapshot / '.basedpyright/baseline.json'
    real_run = subprocess.run
    outputs: list[str] = []

    def capture_checker(
        command: list[str], *, cwd: Path, env: dict[str, str], check: bool
    ) -> subprocess.CompletedProcess[str]:
        assert command == [
            sys.executable,
            '-m',
            'basedpyright',
            '--project',
            str(snapshot / '.typecheck-config.json'),
            '--warnings',
            '--baselinemode=lock',
        ]
        assert cwd == snapshot and 'PYTHONPATH' not in env and 'PYTHONHOME' not in env
        result = real_run([*command, '--outputjson'], cwd=cwd, env=env, check=check, capture_output=True, text=True)
        outputs.append(result.stdout)
        return result

    monkeypatch.setattr(subprocess, 'run', capture_checker)
    assert gate.run_checker(snapshot, staged=True) == 1
    assert not baseline.exists()
    assert all((snapshot / name).read_bytes() == content for name, content in before.items())
    assert (live / 'only_unstaged.py').read_text() == 'value: int = 1\n'
    # Inspect the real runner's diagnostics without repeating the analysis.
    assert len(outputs) == 1
    data = cast(dict[str, object], json.loads(outputs[0]))
    diagnostics = cast(list[dict[str, object]], data['generalDiagnostics'])
    assert any(d.get('rule') == 'reportAssignmentType' for d in diagnostics)
    missing = [str(d['message']) for d in diagnostics if d.get('rule') == 'reportMissingImports']
    assert any('only_unstaged' in message for message in missing)
    assert any('vir' in message for message in missing)
    assert not any(str(d['file']).endswith('numeric.py') for d in diagnostics)


def test_staged_configuration_and_baseline_control_the_result(tmp_path: Path) -> None:
    files = {
        'pyproject.toml': b'[tool.basedpyright]\ninclude = ["src"]\ntypeCheckingMode = "all"\n',
        'uv.lock': (ROOT / 'uv.lock').read_bytes(),
        'src/example.py': b'value: str = 1\n',
    }
    gate.write_snapshot(tmp_path, files)
    command = [str(Path(sysconfig.get_path('scripts')) / 'basedpyright'), '--project', str(tmp_path)]
    result = subprocess.run([*command, '--writebaseline'], check=False, capture_output=True)
    assert result.returncode == 1
    baseline = tmp_path / '.basedpyright/baseline.json'
    before = baseline.read_bytes()
    assert gate.run_checker(tmp_path, staged=True) == 0
    assert baseline.read_bytes() == before
    # Lock mode fails on stale entries and never silently rewrites them.
    _ = (tmp_path / 'src/example.py').write_text('value: str = "fixed"\n')
    assert gate.run_checker(tmp_path) != 0
    assert baseline.read_bytes() == before
    # A new diagnostic must fail rather than being silently added to the baseline.
    _ = (tmp_path / 'src/new.py').write_text('value: int = "wrong"\n')
    assert gate.run_checker(tmp_path) == 1
    assert baseline.read_bytes() == before


def test_requires_locked_checker_version(tmp_path: Path) -> None:
    _ = (tmp_path / 'uv.lock').write_text('[[package]]\nname = "basedpyright"\nversion = "0.0.0"\n')
    with pytest.raises(ValueError, match='uv sync --locked'):
        gate.check_version(tmp_path)


def baseline_content(entries: list[dict[str, object]], path: str = './src/example.py') -> bytes:
    return json.dumps({'files': {path: entries}}).encode()


def diagnostic(code: str = 'reportAny', **position: int) -> dict[str, object]:
    return {'code': code, 'range': {'startColumn': 0, 'endColumn': 3, 'lineCount': 1, **position}}


@pytest.mark.parametrize('case', ['unchanged', 'reorder', 'remove', 'delete', 'empty'])
def test_baseline_permits_only_existing_occurrences(case: str) -> None:
    first, second = diagnostic(), diagnostic('reportExplicitAny')
    old = baseline_content([first, second, first])
    changes = {
        'unchanged': old,
        'reorder': baseline_content([first, first, second]),
        'remove': baseline_content([first]),
        'delete': None,
        'empty': baseline_content([]),
    }
    gate.require_baseline_subset(old, changes[case], 'ordinary-commit')


@pytest.mark.parametrize('case', ['add', 'replace', 'duplicate', 'file', 'start', 'end', 'lines', 'legacy'])
def test_baseline_rejects_growth_and_equal_count_replacements(case: str) -> None:
    original = diagnostic()
    changes = {
        'add': baseline_content([original, diagnostic('reportExplicitAny')]),
        'replace': baseline_content([diagnostic('reportExplicitAny')]),
        'duplicate': baseline_content([original, original]),
        'file': baseline_content([original], './src/different.py'),
        'start': baseline_content([diagnostic(startColumn=1)]),
        'end': baseline_content([diagnostic(endColumn=4)]),
        'lines': baseline_content([diagnostic(lineCount=2)]),
        'legacy': baseline_content([{'code': 'reportAny', 'range': {'startColumn': 0, 'endColumn': 3}}]),
    }
    with pytest.raises(ValueError, match='additions are forbidden'):
        gate.require_baseline_subset(baseline_content([original]), changes[case], 'ordinary-commit')


@pytest.mark.parametrize(
    'content',
    [
        b'not json',
        b'{}',
        b'{"files": [], "extra": 1}',
        b'{"files": {}, "files": {}}',
        baseline_content([{'code': 1, 'range': {}}]),
        baseline_content([{'code': 'x', 'range': {'startColumn': True, 'endColumn': 1}}]),
    ],
)
def test_malformed_baseline_fails_closed(content: bytes) -> None:
    with pytest.raises(ValueError):
        gate.require_baseline_subset(content, content, 'ordinary-commit')


def test_initial_baseline_exception_is_exact_and_cannot_reintroduce_debt(monkeypatch: pytest.MonkeyPatch) -> None:
    approved = baseline_content([diagnostic()])
    records = [(json.dumps(('./src/example.py', 'reportAny', 0, 3, 1)), 1)]
    fingerprint = hashlib.sha256(json.dumps(records).encode()).hexdigest()
    monkeypatch.setattr(MODULE, 'BOOTSTRAP_DIGEST', fingerprint)
    gate.require_baseline_subset(None, approved, gate.BOOTSTRAP_PARENT)
    with pytest.raises(ValueError, match='additions are forbidden'):
        gate.require_baseline_subset(None, baseline_content([diagnostic('reportExplicitAny')]), gate.BOOTSTRAP_PARENT)
    with pytest.raises(ValueError, match='additions are forbidden'):
        gate.require_baseline_subset(None, approved, 'later-commit')
    gate.require_baseline_subset(None, None, 'later-commit')


def test_reference_errors_are_not_treated_as_missing_baselines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(command: list[str], *, cwd: Path, text: bool = False) -> bytes:
        assert cwd == tmp_path and text
        raise subprocess.CalledProcessError(128, command)

    monkeypatch.setattr(subprocess, 'check_output', fail)
    with pytest.raises(subprocess.CalledProcessError):
        _ = gate.baseline_at_ref(tmp_path, 'missing-ref')


def test_historical_baseline_uses_resolved_commit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    commit = 'a' * 40
    content = baseline_content([diagnostic()])

    def read_git(command: list[str], *, cwd: Path, text: bool = False) -> str | bytes:
        assert cwd == tmp_path
        if command[1] == 'rev-parse':
            assert text and command[-1] == 'HEAD^{commit}'
            return commit + '\n'
        if command[1] == 'ls-tree':
            assert command[2] == commit
            return b'100644 blob ' + b'b' * 40 + b'\t.basedpyright/baseline.json\n'
        assert command == ['git', 'show', f'{commit}:.basedpyright/baseline.json']
        return content

    monkeypatch.setattr(subprocess, 'check_output', read_git)
    assert gate.baseline_at_ref(tmp_path, 'HEAD') == (commit, content)


@pytest.mark.parametrize('staged', [True, False])
@pytest.mark.parametrize('bad', [True, False])
def test_guard_uses_index_or_checkout_and_expected_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, staged: bool, bad: bool
) -> None:
    old = baseline_content([diagnostic()])
    expected_staged = staged
    good = baseline_content([])
    invalid = baseline_content([diagnostic('reportExplicitAny')])
    selected = invalid if bad else good
    live = (good if bad else invalid) if staged else selected
    baseline = tmp_path / '.basedpyright/baseline.json'
    baseline.parent.mkdir()
    _ = baseline.write_bytes(live)
    config_files = boundary_files()
    for name, content in config_files.items():
        _ = (tmp_path / name).write_bytes(content)
    monkeypatch.setattr(MODULE, '__file__', str(tmp_path / 'scripts/typecheck.py'))
    monkeypatch.setattr(
        sys, 'argv', ['typecheck', '--staged', '--no-cache'] if staged else ['typecheck', '--base-ref', 'ci-base']
    )

    def indexed(root: Path, *, local_paths: set[str] | None = None) -> dict[str, bytes]:
        assert root == tmp_path
        if local_paths is not None:
            local_paths.update(config_files)
        return config_files | {'.basedpyright/baseline.json': selected}

    def paths(root: Path, *, staged: bool) -> set[str]:
        assert root == tmp_path and staged == expected_staged
        return set(config_files) | {'.basedpyright/baseline.json'}

    def historical(root: Path, reference: str) -> tuple[str, bytes]:
        assert root == tmp_path and reference == ('HEAD' if staged else 'ci-base')
        return 'ordinary-commit', old

    calls: list[Path] = []

    def checker(root: Path, *, staged: bool = False) -> int:
        assert (root / '.basedpyright/baseline.json').read_bytes() == selected
        assert (root != tmp_path) == staged
        calls.append(root)
        return 0

    monkeypatch.setattr(MODULE, 'indexed_files', indexed)
    monkeypatch.setattr(MODULE, 'repository_paths', paths)
    monkeypatch.setattr(MODULE, 'baseline_at_ref', historical)
    monkeypatch.setattr(MODULE, 'run_checker', checker)
    if bad:
        with pytest.raises(ValueError, match='additions are forbidden'):
            _ = gate.main()
        assert not calls
    else:
        assert gate.main() == 0
        assert len(calls) == 1
    assert baseline.read_bytes() == live


def test_staged_success_cache_invalidates_inputs_and_never_caches_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / 'cache/success'
    dependencies = ['initial']
    calls: list[dict[str, bytes]] = []
    status = [0]

    def cache_path(_root: Path) -> Path:
        return cache

    def dependency_state() -> str:
        return dependencies[0]

    def boundary(_files: dict[str, bytes], _paths: set[str]) -> None:
        pass

    def checker(root: Path, *, staged: bool = False) -> int:
        assert staged
        calls.append({path.name: path.read_bytes() for path in root.iterdir()})
        return status[0]

    monkeypatch.setattr(MODULE, 'staged_cache_path', cache_path)
    monkeypatch.setattr(MODULE, 'dependency_state', dependency_state)
    monkeypatch.setattr(MODULE, 'check_import_boundaries', boundary)
    monkeypatch.setattr(MODULE, 'run_checker', checker)
    files = {'example.py': b'value: int = 1\n', 'pyproject.toml': b'config', 'baseline.json': b'baseline'}
    monkeypatch.setenv('GIT_AUTHOR_DATE', '@1790295300 -0700')
    assert gate.run_staged(tmp_path, files, local_paths=set(files), use_cache=True) == 0
    monkeypatch.setenv('GIT_AUTHOR_DATE', '@1790295360 -0700')
    assert gate.run_staged(tmp_path, files, local_paths=set(files), use_cache=True) == 0
    assert len(calls) == 1
    for name in files:
        files[name] += b'changed'
        assert gate.run_staged(tmp_path, files, local_paths=set(files), use_cache=True) == 0
    assert len(calls) == 4
    dependencies[0] = 'updated dependency'
    assert gate.run_staged(tmp_path, files, local_paths=set(files), use_cache=True) == 0
    assert len(calls) == 5
    status[0] = 1
    files['example.py'] = b'invalid'
    assert gate.run_staged(tmp_path, files, local_paths=set(files), use_cache=True) == 1
    assert gate.run_staged(tmp_path, files, local_paths=set(files), use_cache=True) == 1
    assert len(calls) == 7
    status[0] = 0
    assert gate.run_staged(tmp_path, files, local_paths=set(files), use_cache=False) == 0
    assert gate.run_staged(tmp_path, files, local_paths=set(files), use_cache=True) == 0
    assert len(calls) == 9  # Forced checks neither read nor write the cache.


def test_dependency_fingerprint_tracks_changes_and_symlink_targets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    packages = tmp_path / 'packages'
    packages.mkdir()
    external = tmp_path / 'external'
    external.mkdir()
    (packages / 'library').symlink_to(external, target_is_directory=True)
    source = external / 'api.pyi'
    _ = source.write_text('value: int\n')

    def get_path(_name: str) -> str:
        return str(packages)

    monkeypatch.setattr(sysconfig, 'get_path', get_path)
    initial = gate.dependency_state()
    assert gate.dependency_state() == initial
    _ = source.write_text('value: str\n')
    changed = gate.dependency_state()
    assert changed != initial
    added = external / 'new.pyi'
    _ = added.write_text('value: int\n')
    assert gate.dependency_state() != changed
    added.unlink()
    deleted = gate.dependency_state()
    source.unlink()
    assert gate.dependency_state() != deleted


def test_shared_cache_rechecks_only_changed_boundary_and_never_saves_violations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / 'success'
    calls = {'boundary': 0, 'types': 0, 'dependencies': 0}
    real_boundary = gate.check_import_boundaries
    files = boundary_files() | {'src/vir/example.py': b'import numpy'}
    paths = set(files)

    def cache_path(_root: Path) -> Path:
        return cache

    def dependencies() -> str:
        calls['dependencies'] += 1
        return 'stable'

    def boundary(selected: dict[str, bytes], local_paths: set[str]) -> None:
        calls['boundary'] += 1
        real_boundary(selected, local_paths)

    def checker(_root: Path, *, staged: bool = False) -> int:
        assert staged
        calls['types'] += 1
        return 0

    monkeypatch.setattr(MODULE, 'staged_cache_path', cache_path)
    monkeypatch.setattr(MODULE, 'dependency_state', dependencies)
    monkeypatch.setattr(MODULE, 'check_import_boundaries', boundary)
    monkeypatch.setattr(MODULE, 'run_checker', checker)
    assert gate.run_staged(tmp_path, files, local_paths=paths, use_cache=True) == 0
    assert calls == {'boundary': 1, 'types': 1, 'dependencies': 2}
    for _ in range(2):
        before = dict(calls)
        paths.add('research/data.json')
        assert gate.run_staged(tmp_path, files, local_paths=paths, use_cache=True) == 0
        assert calls == before | {'dependencies': before['dependencies'] + 1}
    for outside in ({'research/new.py'}, {'research/renamed.pyi'}, set[str]()):
        selected_paths = paths | outside
        assert gate.run_staged(tmp_path, files, local_paths=selected_paths, use_cache=True) == 0
    assert calls['boundary'] == 4 and calls['types'] == 1
    saved = cache.read_bytes()
    for _ in range(2):
        with pytest.raises(ValueError, match='import outside maintained scope: numpy'):
            _ = gate.run_staged(tmp_path, files, local_paths=paths | {'numpy.py'}, use_cache=True)
        assert cache.read_bytes() == saved
    assert calls['boundary'] == 6 and calls['types'] == 1
    files['src/vir/example.py'] = b'import research.new'
    with pytest.raises(ValueError, match='import outside maintained scope'):
        _ = gate.run_staged(tmp_path, files, local_paths=paths, use_cache=True)
    assert calls['boundary'] == 7 and calls['types'] == 1
    assert cache.read_bytes() == saved


@pytest.mark.parametrize('content', ['a' * 64, '{broken', '[]', '{"inputs": "old", "paths": 1}'])
def test_old_or_invalid_cache_requires_both_checks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    cache = tmp_path / 'success'
    _ = cache.write_text(content)
    calls: list[str] = []

    def cache_path(_root: Path) -> Path:
        return cache

    def dependency_state() -> str:
        return 'stable'

    def boundary(_files: dict[str, bytes], _paths: set[str]) -> None:
        calls.append('boundary')

    def checker(_root: Path, *, staged: bool = False) -> int:
        assert staged
        calls.append('types')
        return 0

    monkeypatch.setattr(MODULE, 'staged_cache_path', cache_path)
    monkeypatch.setattr(MODULE, 'dependency_state', dependency_state)
    monkeypatch.setattr(MODULE, 'check_import_boundaries', boundary)
    monkeypatch.setattr(MODULE, 'run_checker', checker)
    assert gate.run_staged(tmp_path, {}, local_paths=set(), use_cache=True) == 0
    assert calls == ['boundary', 'types']
    assert gate.run_staged(tmp_path, {}, local_paths=set(), use_cache=True) == 0
    assert calls == ['boundary', 'types']


def test_dependency_change_during_boundary_refresh_forces_fresh_types(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = tmp_path / 'success'
    state = ['before']
    calls: list[str] = []

    def cache_path(_root: Path) -> Path:
        return cache

    def dependency_state() -> str:
        return state[0]

    def boundary(_files: dict[str, bytes], local_paths: set[str]) -> None:
        calls.append('boundary')
        if local_paths:
            state[0] = 'after'

    def checker(_root: Path, *, staged: bool = False) -> int:
        assert staged
        calls.append('types')
        return 0

    monkeypatch.setattr(MODULE, 'staged_cache_path', cache_path)
    monkeypatch.setattr(MODULE, 'dependency_state', dependency_state)
    monkeypatch.setattr(MODULE, 'check_import_boundaries', boundary)
    monkeypatch.setattr(MODULE, 'run_checker', checker)
    assert gate.run_staged(tmp_path, {}, local_paths=set(), use_cache=True) == 0
    saved = cache.read_bytes()
    assert gate.run_staged(tmp_path, {}, local_paths={'research/new.py'}, use_cache=True) == 0
    assert calls == ['boundary', 'types', 'boundary', 'boundary', 'types']
    assert cache.read_bytes() == saved


def test_baseline_guard_still_runs_on_shared_cache_hit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    selected = baseline_content([diagnostic()])
    historical = [selected]
    files = boundary_files() | {'.basedpyright/baseline.json': selected}
    runner = tmp_path / 'scripts/typecheck.py'
    runner.parent.mkdir()
    _ = runner.write_text('test runner')
    calls: list[str] = []

    def indexed(root: Path, *, local_paths: set[str] | None = None) -> dict[str, bytes]:
        assert root == tmp_path and local_paths is not None
        local_paths.update(files)
        return files

    def baseline_at_ref(root: Path, reference: str) -> tuple[str, bytes]:
        assert root == tmp_path and reference == 'HEAD'
        calls.append('baseline')
        return 'commit', historical[0]

    def cache_path(_root: Path) -> Path:
        return tmp_path / 'success'

    def dependency_state() -> str:
        return 'stable'

    def boundary(_files: dict[str, bytes], _paths: set[str]) -> None:
        calls.append('boundary')

    def checker(_root: Path, *, staged: bool = False) -> int:
        assert staged
        calls.append('types')
        return 0

    def redundant_listing(_root: Path, *, staged: bool) -> set[str]:
        assert staged
        pytest.fail('Staged checks must reuse the paths collected by indexed_files')

    monkeypatch.delenv('CI', raising=False)
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(MODULE, '__file__', str(runner))
    monkeypatch.setattr(sys, 'argv', ['typecheck', '--staged'])
    monkeypatch.setattr(MODULE, 'indexed_files', indexed)
    monkeypatch.setattr(MODULE, 'repository_paths', redundant_listing)
    monkeypatch.setattr(MODULE, 'baseline_at_ref', baseline_at_ref)
    monkeypatch.setattr(MODULE, 'staged_cache_path', cache_path)
    monkeypatch.setattr(MODULE, 'dependency_state', dependency_state)
    monkeypatch.setattr(MODULE, 'check_import_boundaries', boundary)
    monkeypatch.setattr(MODULE, 'run_checker', checker)
    assert gate.main() == 0
    assert gate.main() == 0
    historical[0] = baseline_content([])
    with pytest.raises(ValueError, match='additions are forbidden'):
        _ = gate.main()
    assert calls == ['baseline', 'boundary', 'types', 'baseline', 'baseline']


def test_unavailable_cache_falls_back_to_checker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def dependency_state() -> str:
        raise OSError('dependency unavailable')

    calls: list[Path] = []

    def checker(root: Path, *, staged: bool = False) -> int:
        assert staged
        calls.append(root)
        return 0

    monkeypatch.setattr(MODULE, 'dependency_state', dependency_state)
    monkeypatch.setattr(MODULE, 'run_checker', checker)
    assert gate.run_staged(tmp_path, boundary_files(), local_paths=set(), use_cache=True) == 0
    assert len(calls) == 1


def test_dependency_change_during_check_does_not_create_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    state = ['before']
    cache = tmp_path / 'success'

    def dependency_state() -> str:
        return state[0]

    def cache_path(_root: Path) -> Path:
        return cache

    def checker(_root: Path, *, staged: bool = False) -> int:
        assert staged
        state[0] = 'after'
        return 0

    monkeypatch.setattr(MODULE, 'dependency_state', dependency_state)
    monkeypatch.setattr(MODULE, 'staged_cache_path', cache_path)
    monkeypatch.setattr(MODULE, 'run_checker', checker)
    assert gate.run_staged(tmp_path, boundary_files(), local_paths=set(), use_cache=True) == 0
    assert not cache.exists()


def test_staged_cache_key_tracks_runner_and_process_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner = tmp_path / 'typecheck.py'
    _ = runner.write_text('original runner')
    monkeypatch.setattr(MODULE, '__file__', str(runner))
    files = {'example.py': b'value = 1'}
    initial = gate.staged_cache_key(tmp_path, files, 'dependencies')
    assert gate.staged_cache_key(tmp_path, files, 'dependencies') == initial
    monkeypatch.setenv('VIR_CACHE_TEST', 'changed')
    changed = gate.staged_cache_key(tmp_path, files, 'dependencies')
    assert changed != initial
    _ = runner.write_text('changed runner')
    assert gate.staged_cache_key(tmp_path, files, 'dependencies') != changed
    assert gate.staged_cache_key(tmp_path, {}, 'dependencies') != changed


def test_staged_cache_key_ignores_commit_metadata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    files = {'example.py': b'value = 1'}
    for role in ('AUTHOR', 'COMMITTER'):
        for field in ('NAME', 'EMAIL', 'DATE'):
            variable = f'GIT_{role}_{field}'
            monkeypatch.delenv(variable, raising=False)
            initial = gate.staged_cache_key(tmp_path, files, 'dependencies')
            monkeypatch.setenv(variable, 'first commit')
            assert gate.staged_cache_key(tmp_path, files, 'dependencies') == initial
            monkeypatch.setenv(variable, 'second commit')
            assert gate.staged_cache_key(tmp_path, files, 'dependencies') == initial
