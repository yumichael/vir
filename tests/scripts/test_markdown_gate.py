"""Check indexed Markdown and hook contracts without repeated full-tool pipelines."""

import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Protocol, cast

import pytest


class _MarkdownGate(Protocol):
    MARKDOWN_SUFFIXES: tuple[str, ...]
    subprocess: ModuleType

    def lint_staged(self, root: Path, paths: list[str]) -> int: ...
    def check_math(self, root: Path, documents: dict[str, bytes]) -> int: ...
    def check_working_math(self, root: Path, paths: list[str]) -> int: ...


type IndexedRepo = tuple[Path, dict[str, bytes]]

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('markdown_checks', ROOT / 'scripts/markdown_checks.py')
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
gate = cast(_MarkdownGate, cast(object, MODULE))


@pytest.fixture
def indexed_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # Keep rumdl's project root independent of any parent Git checkout.
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    shutil.copyfile(ROOT / '.rumdl.toml', tmp_path / '.rumdl.toml')
    documents: dict[str, bytes] = {}

    def read_git(args: list[str], *, cwd: Path) -> bytes:
        assert cwd == tmp_path
        if args == ['git', 'ls-files', '--cached', '-z']:
            return b''.join(path.encode() + b'\0' for path in documents)
        if args == ['git', 'ls-files', '--cached', '--ignored', '--exclude-standard', '-z']:
            return b''.join(path.encode() + b'\0' for path in documents if path.startswith('scratch/'))
        if args[:2] == ['git', 'show']:
            return documents[args[2][1:]]
        pytest.fail(f'Unexpected Git operation: {args}')

    monkeypatch.setattr(gate.subprocess, 'check_output', read_git)

    # These cases exercise rumdl. The actual math CLI is covered by the integration tests below.
    def skip_math(_root: Path, _documents: dict[str, bytes]) -> int:
        return 0

    monkeypatch.setattr(gate, 'check_math', skip_math)
    return tmp_path, documents


@pytest.mark.parametrize(
    ('content', 'rule'),
    [
        ('# Title\n\n| A | B |\n| --- | --- |\n| One |\n', 'MD056'),
        ('# Title\n\n```python\nprint(1)\n', 'MD046'),
        ('# Title\n\n[Example][missing]\n', 'MD052'),
        ('# Title\n\n<!-- Unclosed comment\n', 'MD086'),
    ],
)
def test_rejects_indexed_errors_even_when_worktree_is_clean(
    indexed_repo: IndexedRepo, capsys: pytest.CaptureFixture[str], content: str, rule: str
):
    root, documents = indexed_repo
    documents['README.md'] = content.encode()
    (root / 'README.md').write_text('# Clean worktree\n')

    assert gate.lint_staged(root, ['README.md']) == 1
    assert f'[{rule}]' in capsys.readouterr().out
    assert (root / 'README.md').read_text() == '# Clean worktree\n'


def test_ignores_unstaged_edits_and_unchanged_diagnostics(
    indexed_repo: IndexedRepo, capsys: pytest.CaptureFixture[str]
):
    root, documents = indexed_repo
    documents.update({'README.md': b'# Title\n', 'unchanged.md': b'## Missing title\n'})
    unstaged = '# Title\n\n[Broken](missing.md)\n'
    (root / 'README.md').write_text(unstaged)

    assert gate.lint_staged(root, ['README.md']) == 0
    assert capsys.readouterr().out.splitlines() == [
        'Checking staged Markdown formatting and lint (rumdl): README.md',
        'Checking Markdown links in unchanged files (rumdl)',
    ]
    assert (root / 'README.md').read_text() == unstaged
    assert not (root / '.rumdl_cache').exists()


@pytest.mark.parametrize(
    ('source', 'target', 'indexed_content', 'rule'),
    [
        ('README.md', 'target.md', b'# Renamed\n', 'MD051'),
        ('docs/guide.markdown', 'target.md', None, 'MD057'),
        ('docs/guide.mdx', 'target.md', b'# Renamed\n', 'MD051'),
        ('README.md', 'archives/old.md', b'# Renamed\n', 'MD051'),
        ('README.md', 'assets/image.png', None, 'MD057'),
        ('README.md', 'src/example.py', None, 'MD057'),
        ('README.md', 'assets/', None, 'MD057'),
    ],
)
def test_unchanged_markdown_rejects_changed_or_deleted_targets(
    indexed_repo: IndexedRepo,
    capsys: pytest.CaptureFixture[str],
    source: str,
    target: str,
    indexed_content: bytes | None,
    rule: str,
):
    root, documents = indexed_repo
    link = target if source == 'README.md' else f'../{target}'
    if indexed_content is not None:
        documents[target] = indexed_content
        link += '#original'
    documents[source] = f'# Guide\n\n[Target]({link})\n'.encode()
    worktree_target = root / target
    worktree_target.parent.mkdir(parents=True, exist_ok=True)
    if target.endswith('/'):
        worktree_target.mkdir()
    else:
        worktree_target.write_text('# Original\n')

    assert gate.lint_staged(root, [target] if indexed_content is not None else []) == 1
    output = capsys.readouterr().out
    assert 'Checking Markdown links in unchanged files (rumdl)' in output
    assert f'{source}:3:' in output
    assert f'[{rule}]' in output
    assert worktree_target.exists()


@pytest.mark.parametrize('source', ['archives/old.md', 'src/_vendor/old.md', 'scratch/ignored.md'])
def test_inactive_markdown_only_supplies_link_targets(
    indexed_repo: IndexedRepo, capsys: pytest.CaptureFixture[str], source: str
):
    root, documents = indexed_repo
    documents.update(
        {
            'README.md': f'# Title\n\n[Reference]({source}#reference)\n'.encode(),
            source: b'# Reference\n\n[Broken](missing.md)\n',
        }
    )

    assert gate.lint_staged(root, []) == 0
    output = capsys.readouterr().out
    assert '[MD' not in output
    assert f'(rumdl): {source}' not in output


@pytest.mark.parametrize('worktree_target', [None, '# Unstaged heading\n'])
def test_link_anchors_use_indexed_targets(indexed_repo: IndexedRepo, worktree_target: str | None):
    root, documents = indexed_repo
    targets = [f'docs/target{suffix}' for suffix in gate.MARKDOWN_SUFFIXES]
    documents['README.md'] = (
        '# Title\n\n' + '\n'.join(f'[Documentation]({t}#staged-heading)\n' for t in targets)
    ).encode()
    documents.update(dict.fromkeys(targets, b'# Staged heading\n'))
    documents['docs/target.mdx'] += b'\n<Component value={1 > 0 ? "yes" : "no"} />\n'
    if worktree_target is not None:
        (root / 'docs').mkdir()
        for target in targets:
            (root / target).write_text(worktree_target)

    assert gate.lint_staged(root, list(documents)) == 0


@pytest.mark.parametrize('indexed_target', [None, b'# Different heading\n'])
def test_worktree_target_cannot_hide_a_broken_indexed_link(
    indexed_repo: IndexedRepo, capsys: pytest.CaptureFixture[str], indexed_target: bytes | None
):
    root, documents = indexed_repo
    targets = [f'target{suffix}' for suffix in gate.MARKDOWN_SUFFIXES]
    documents['README.md'] = (
        '# Title\n\n' + '\n'.join(f'[Documentation]({t}#expected-heading)\n' for t in targets)
    ).encode()
    if indexed_target is not None:
        documents.update(dict.fromkeys(targets, indexed_target))
    for target in targets:
        (root / target).write_text('# Expected heading\n')

    assert gate.lint_staged(root, ['README.md']) == 1
    expected_rule = 'MD057' if indexed_target is None else 'MD051'
    output = capsys.readouterr().out
    assert output.count(f'[{expected_rule}]') == len(targets)
    for target in targets:
        assert target in output


def test_link_targets_include_non_markdown_files_directories_and_excluded_markdown(indexed_repo: IndexedRepo):
    root, documents = indexed_repo
    documents.update(
        {
            'README.md': (
                b'# Title\n\n![Example image](assets/image.png)\n\n'
                b'[Assets](assets/)\n\n[Root](./)\n\n[Legacy](archives/old.md#legacy)\n\n'
                b'[Source](src/example.py)\n\n[Source directory](src/)\n'
            ),
            'assets/image.png': b'\x89PNG\0\xff',
            'src/example.py': b'print(1)\n',
            'archives/old.md': b'## Legacy\n',
        }
    )

    assert gate.lint_staged(root, ['README.md']) == 0


def test_preserves_unusual_filenames(indexed_repo: IndexedRepo, capsys: pytest.CaptureFixture[str]):
    root, documents = indexed_repo
    path = 'docs/spaces and 雨\nnewline.md'
    documents[path] = b'# Title\n\n[Broken](missing.md)\n'

    assert gate.lint_staged(root, [path]) == 1
    assert path in capsys.readouterr().out


def test_config_errors_fail_even_without_staged_diagnostics(indexed_repo: IndexedRepo):
    root, documents = indexed_repo
    documents['README.md'] = b'# Title\n'
    (root / '.rumdl.toml').write_text('[global]\nenable = ["MD999"]\n')

    assert gate.lint_staged(root, ['README.md']) == 1


def test_markdown_gate_checks_formatting(indexed_repo: IndexedRepo, capsys: pytest.CaptureFixture[str]):
    root, documents = indexed_repo
    for suffix in gate.MARKDOWN_SUFFIXES:
        documents[f'README{suffix}'] = b'# Title\n\n* First item  \n* Second item\n\n~~~\nExample\n~~~\n'

    assert gate.lint_staged(root, list(documents)) == 1
    output = capsys.readouterr().out
    for path in documents:
        assert f'{path}:3:1: [MD004]' in output


def test_directory_scan_matches_the_active_file_boundary(tmp_path: Path):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    shutil.copyfile(ROOT / '.rumdl.toml', tmp_path / '.rumdl.toml')
    (tmp_path / '.gitignore').write_text('scratch/\n')
    active = {'README.md', '.guides/active.md', 'nested/active.md'}
    active.update(f'{prefix}active{suffix}' for prefix in ('', 'nested/') for suffix in gate.MARKDOWN_SUFFIXES)
    inactive = {'archives/old.md', 'src/_vendor/old.md', 'scratch/ignored.md'}
    inactive.update(
        f'{prefix}/old{suffix}'
        for prefix in ('archives', 'src/_vendor', 'scratch')
        for suffix in gate.MARKDOWN_SUFFIXES
    )
    for path in active | inactive:
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text('# Title\n\n[Broken](missing.md)\n')

    result = subprocess.run(
        ['rumdl', 'check', '--no-cache', '--deny-config-warnings', '--output-format', 'json', '.'],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1, result.stderr
    assert {diagnostic['file'] for diagnostic in cast(list[dict[str, object]], json.loads(result.stdout))} == active


@pytest.mark.parametrize(
    ('failure', 'markdown_staged'),
    [
        ('none', True),
        ('none', False),
        ('whitespace', True),
        ('repository_size', True),
        ('markdown', True),
        ('markdown', False),
        ('ruff_format', True),
        ('ruff_check', True),
        ('prettier_check', True),
        ('prettier_missing', True),
        ('typecheck', True),
    ],
)
def test_hook_routes_indexed_content_and_propagates_failures(tmp_path: Path, failure: str, markdown_staged: bool):
    # The hook's contract is dispatch, stdin forwarding, and failure propagation.
    # Test those with shell functions; the helper and formatter get real-tool
    # checks separately, without an interpreter launch for every fake Git call.
    documents = {
        **{f'guide{suffix}': '# Indexed title\n' for suffix in gate.MARKDOWN_SUFFIXES},
        'docs/spaces and 雨\nnewline.md': '# Indexed title\n',
        'example.py': 'value = 1\n',
        'example.pyi': 'def example(value: int) -> int: ...\n',
        'settings.json': '{"indexed": true}\n',
        'index.html': '<main   class = "experiment"><h1>Experiment</h1></main>\n',
        'archives/old.md': 'Excluded\n',
        'src/_vendor/old.pyi': 'Excluded\n',
        'scratch/ignored.json': 'Ignored\n',
        'pyproject.toml': '[project]\n',
    }
    staged_paths = list(documents) if markdown_staged else ['example.py', 'index.html', 'archives/old.md']
    for name in documents:
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text('Unstaged edits must remain untouched.\n')
    trace = tmp_path / 'trace'
    trace.mkdir()
    show_cases = '\n'.join(
        f'{shlex.quote(":" + name)}) printf %s {shlex.quote(content)} ;;' for name, content in documents.items()
    )
    shell = r"""
git() {
  case "$*" in
    '--no-pager diff --cached --check') [ "$VIR_TEST_FAILURE" != whitespace ] ;;
    'diff --cached --name-only -z --diff-filter=ACMR') printf '%s\0' STAGED_PATHS ;;
    'check-ignore --no-index -q -- scratch/ignored.json') return 0 ;;
    'check-ignore '*|'-c '*) return 1 ;;
    'show :'*)
      case "$2" in
        SHOW_CASES
        *) return 99 ;;
      esac ;;
    *) printf 'Unexpected Git operation: %s\n' "$*" >&2; return 99 ;;
  esac
}
uv() {
  printf '%s\0' "$@" >> "$VIR_TEST_TRACE/uv_args"
  if [ "$1" != run ]; then return 99; fi
  if [ "$2" = --no-sync ]; then
    if [ "$3" = python ] && [ "$4" = scripts/check_repository_size.py ]; then
      [ "$VIR_TEST_FAILURE" != repository_size ]
      return
    fi
    [ "$3" = python ] && [ "$4" = scripts/typecheck.py ] && [ "$5" = --staged ] || return 99
    [ "$VIR_TEST_FAILURE" != typecheck ]
  elif [ "$2" = python ]; then
    [ "$VIR_TEST_FAILURE" != markdown ]
  elif [ "$2" = ruff ]; then
    IFS= read -r -d '' content || true
    printf '%s\0' "$content" >> "$VIR_TEST_TRACE/ruff_stdin"
    if [ "$VIR_TEST_FAILURE" = "ruff_$3" ]; then
      printf 'Simulated Ruff diagnostic\n' >&2
      return 1
    fi
  else
    return 99
  fi
}
scripts/run-prettier() {
  case "$1" in
    --supports-path) (source "$VIR_TEST_RUNNER" "$@") ;;
    --version)
      touch "$VIR_TEST_TRACE/prettier_version"
      [ "$VIR_TEST_FAILURE" != prettier_missing ] ;;
    --check-stdin)
      printf '%s\0' "$@" >> "$VIR_TEST_TRACE/prettier_args"
      IFS= read -r -d '' content || true
      printf '%s\0' "$content" >> "$VIR_TEST_TRACE/prettier_stdin"
      [ "$VIR_TEST_FAILURE" != prettier_check ] ;;
    *) return 99 ;;
  esac
}
source "$VIR_TEST_HOOK"
""".replace('STAGED_PATHS', shlex.join(staged_paths)).replace('SHOW_CASES', show_cases)
    result = subprocess.run(
        ['bash', '-c', shell],
        cwd=tmp_path,
        env={
            **os.environ,
            'VIR_TEST_HOOK': str(ROOT / 'scripts/hooks/pre-commit'),
            'VIR_TEST_RUNNER': str(ROOT / 'scripts/run-prettier'),
            'VIR_TEST_TRACE': str(trace),
            'VIR_TEST_FAILURE': failure,
        },
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == (0 if failure == 'none' else 1), result.stdout + result.stderr
    assert 'Unexpected Git operation' not in result.stderr
    assert 'All checks passed!' not in result.stdout
    expected_args = ['run', '--no-sync', 'python', 'scripts/check_repository_size.py']
    expected_args += ['run', 'python', 'scripts/markdown_checks.py', '--staged']
    if markdown_staged:
        expected_args += [*documents][: len(gate.MARKDOWN_SUFFIXES) + 1]
    python_paths = ['example.py', 'example.pyi'] if markdown_staged else ['example.py']
    for name in python_paths:
        expected_args += ['run', 'ruff', 'format', '--check', '--stdin-filename', name, '-']
        expected_args += ['run', 'ruff', 'check', '--quiet', '--stdin-filename', name, '-']
        assert (f'Python lint checks passed (Ruff): {name}' in result.stdout) is (failure != 'ruff_check')
    expected_args += ['run', '--no-sync', 'python', 'scripts/typecheck.py', '--staged']
    assert (trace / 'uv_args').read_bytes().split(b'\0')[:-1] == [arg.encode() for arg in expected_args]
    assert (trace / 'ruff_stdin').read_bytes() == b''.join(
        (documents[name].encode() + b'\0') * 2 for name in python_paths
    )
    if failure.startswith('ruff_'):
        assert 'Simulated Ruff diagnostic' in result.stderr
    assert (trace / 'prettier_version').exists() is markdown_staged
    if markdown_staged and failure != 'prettier_missing':
        assert (trace / 'prettier_args').read_bytes() == b'--check-stdin\0settings.json\0'
        assert (trace / 'prettier_stdin').read_bytes() == documents['settings.json'].encode() + b'\0'
        assert 'Checking staged formatting (Prettier): settings.json' in result.stdout
    else:
        assert not (trace / 'prettier_args').exists()
    if failure == 'prettier_missing':
        assert 'Prettier is unavailable' in result.stderr
    for name in documents:
        assert (tmp_path / name).read_text() == 'Unstaged edits must remain untouched.\n'


def test_prettier_file_selection():
    supported = [
        'config.json',
        '.vscode/settings.json',
        'config.jsonc',
        'config.json5',
        'project.code-workspace',
        'python.code-snippets',
        '.github/workflows/ci.yml',
        'config.yaml',
        '.prettierrc',
        'nested/.babelrc',
        '.stylelintrc',
        'nested/.lintstagedrc',
    ]
    unsupported = [
        'index.html',
        'nested/index.htm',
        *[f'app.{ext}' for ext in ('js', 'cjs', 'mjs', 'jsx', 'ts', 'cts', 'mts', 'tsx')],
        *[f'style.{ext}' for ext in ('css', 'scss', 'less', 'pcss', 'postcss')],
        *[f'page.{ext}' for ext in ('vue', 'hbs', 'handlebars', 'mjml')],
        'query.graphql',
        'query.gql',
        'pyproject.toml',
        'example.py',
        'example.pyi',
        *[f'guide{s}' for s in gate.MARKDOWN_SUFFIXES],
    ]
    # Source each query in a subshell so the script's early exit does not end
    # the loop. No new interpreter or formatter is launched for each filename.
    result = subprocess.run(
        [
            'bash',
            '-c',
            'for path; do if (source "$VIR_TEST_RUNNER" --supports-path "$path"); '
            'then printf "%s\\0" "$path"; fi; done',
            'file-selection',
            *supported,
            *unsupported,
        ],
        env={**os.environ, 'VIR_TEST_RUNNER': str(ROOT / 'scripts/run-prettier')},
        capture_output=True,
        check=True,
    )

    assert result.stdout.split(b'\0')[:-1] == [path.encode() for path in supported]


@pytest.fixture(scope='module')
def prettier_env():
    modules = ROOT / 'node_modules'
    saved_node = subprocess.run(
        ['git', 'config', '--local', '--get', 'vir.nodeExecutable'],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    node = os.environ.get('VIR_NODE') or saved_node or shutil.which('node')
    if not node or not Path(node).is_file() or not (modules / 'prettier/bin/prettier.cjs').is_file():
        pytest.skip('Prettier integration requires the optional npm setup')
    return {**os.environ, 'VIR_NODE': node, 'VIR_NODE_MODULES': str(modules)}


@pytest.mark.parametrize(
    ('path', 'content', 'expected'),
    [
        ('config.json', '{"value": }\n', 2),
        ('.vscode/settings.json', '// Keep this comment.\n{\n  "value": 1,\n}\n', 0),
        ('.vscode/settings.json', '// Keep this comment.\n{"value":1,}\n', 1),
    ],
)
def test_prettier_stdin_contract(prettier_env: dict[str, str], path: str, content: str, expected: int):
    # Cover our JSONC override and the CLI parse-error exit-code regression;
    # formatting every language is Prettier's responsibility.
    result = subprocess.run(
        [str(ROOT / 'scripts/run-prettier'), '--check-stdin', path],
        cwd=ROOT,
        env=prettier_env,
        input=content,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == expected, result.stdout + result.stderr
    if expected == 2:
        assert 'SyntaxError' in result.stderr


@pytest.mark.skipif(os.name != 'posix', reason='Nonblocking pipes require POSIX')
@pytest.mark.parametrize('invalid_suffix', ['', '\n{'])
def test_prettier_reads_large_nonblocking_stdin(prettier_env: dict[str, str], invalid_suffix: str):
    content = json.dumps({'value': '雨' * 100_000}, ensure_ascii=False, indent=2) + '\n' + invalid_suffix
    result = subprocess.run(
        [str(ROOT / 'scripts/run-prettier'), '--check-stdin', 'config.json'],
        cwd=ROOT,
        env=prettier_env,
        input=content,
        capture_output=True,
        text=True,
        preexec_fn=lambda: os.set_blocking(0, False),
        timeout=10,
        check=False,
    )

    assert result.returncode == (2 if invalid_suffix else 0), result.stdout + result.stderr
    assert 'EAGAIN' not in result.stderr
    if invalid_suffix:
        assert 'SyntaxError' in result.stderr


@pytest.mark.parametrize('action', ['--check-repo', '--write-repo'])
@pytest.mark.parametrize('relative_invocation', [False, True])
def test_prettier_bulk_formatting_scope(
    tmp_path: Path, prettier_env: dict[str, str], action: str, relative_invocation: bool
):
    shutil.copyfile(ROOT / '.prettierignore', tmp_path / '.prettierignore')
    formatted_config = '{ "value": 1 }\n'
    files = {
        'config.json': formatted_config if action == '--check-repo' else '{"value":1}\n',
        'index.html': '<main   class = "experiment"><h1>Experiment</h1></main>\n',
        'app.js': 'let x=1\n',
        'README.md': 'This would fail Markdown formatting.\n',
        'archives/config.json': '{broken',
        'src/_vendor/config.json': '{broken',
        'scratch/config.json': '{broken',
    }
    for path, content in files.items():
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
    shell = r"""
git() {
  case "$*" in
    'rev-parse --show-toplevel') printf '%s\n' "$VIR_TEST_ROOT" ;;
    'ls-files --cached --others --exclude-standard -z') printf '%s\0' INDEX_PATHS ;;
    'check-ignore --no-index -q -- scratch/config.json') return 0 ;;
    'check-ignore '*) return 1 ;;
    *) printf 'Unexpected Git operation: %s\n' "$*" >&2; return 99 ;;
  esac
}
source "$VIR_TEST_RUNNER" "$1"
""".replace('INDEX_PATHS', shlex.join(files))
    cwd = tmp_path / 'subdir' if relative_invocation else tmp_path
    cwd.mkdir(exist_ok=True)
    runner = ROOT / 'scripts/run-prettier'
    if relative_invocation:
        (tmp_path / 'tools').symlink_to(runner.parent, target_is_directory=True)
        runner = tmp_path / 'tools' / runner.name
    runner_path = os.path.relpath(runner, cwd) if relative_invocation else str(runner)
    result = subprocess.run(
        ['bash', '-c', shell, 'bulk-formatting', action],
        cwd=cwd,
        env={**prettier_env, 'VIR_TEST_RUNNER': runner_path, 'VIR_TEST_ROOT': str(tmp_path)},
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert 'Unexpected Git operation' not in result.stderr
    for path, original in files.items():
        assert (tmp_path / path).read_text() == (formatted_config if path == 'config.json' else original)


def test_prettier_manual_web_formatting(tmp_path: Path, prettier_env: dict[str, str]):
    html = tmp_path / 'index.html'
    html.write_text('<main   class = "experiment"><h1>Experiment</h1></main>\n')
    result = subprocess.run(
        [str(ROOT / 'scripts/run-prettier'), '--write', html.name],
        cwd=tmp_path,
        env=prettier_env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert html.read_text() == '<main class="experiment"><h1>Experiment</h1></main>\n'


def test_rumdl_normalizes_paragraphs_and_preserves_dot_numbered_lists(tmp_path: Path):
    sample = '# Title\n\nOne ordinary\nparagraph here.\n\nAnother\nparagraph here.\n\n1. First\n2. Second\n'
    result = subprocess.run(
        ['rumdl', 'fmt', '--silent', '--no-cache', '--config', str(ROOT / '.rumdl.toml'), '-'],
        input=sample,
        capture_output=True,
        text=True,
        cwd=tmp_path,
        check=True,
    )

    assert (
        result.stdout == '# Title\n\nOne ordinary paragraph here.\n\nAnother paragraph here.\n\n1. First\n2. Second\n'
    )


def test_paragraph_normalization_is_lint_checked(indexed_repo: IndexedRepo, capsys: pytest.CaptureFixture[str]):
    root, documents = indexed_repo
    documents['README.md'] = b'# Title\n\nOne ordinary\nparagraph here.\n'

    assert gate.lint_staged(root, ['README.md']) == 1
    assert '[MD013]' in capsys.readouterr().out


def test_staged_math_reuses_active_indexed_documents(indexed_repo: IndexedRepo, monkeypatch: pytest.MonkeyPatch):
    root, documents = indexed_repo
    documents.update(
        {
            'README.md': b'# Indexed\n\n$k$\n',
            'unchanged.md': b'# Unchanged\n',
            'archives/old.md': b'# Archived\n',
            'src/_vendor/old.md': b'# Vendored\n',
            'scratch/ignored.md': b'# Ignored\n',
        }
    )
    (root / 'README.md').write_text('# Different working tree\n')
    calls: list[dict[str, bytes]] = []

    def check_math(repo: Path, selected: dict[str, bytes]) -> int:
        assert repo == root
        calls.append(selected)
        return 1

    monkeypatch.setattr(gate, 'check_math', check_math)
    assert gate.lint_staged(root, ['README.md', 'archives/old.md', 'src/_vendor/old.md', 'scratch/ignored.md']) == 1
    assert calls == [{'README.md': documents['README.md']}]


@pytest.fixture
def math_install(monkeypatch: pytest.MonkeyPatch) -> Path:
    # Like the existing Prettier integration tests, this is optional for Python-only development.
    modules = ROOT / 'node_modules'
    saved_node = subprocess.run(
        ['git', 'config', '--local', '--get', 'vir.nodeExecutable'],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    node = os.environ.get('VIR_NODE') or saved_node or shutil.which('node')
    if not node or not Path(node).is_file() or not (modules / '.bin/markdown-math').is_file():
        pytest.skip('Markdown math integration requires the optional npm setup')
    monkeypatch.setenv('VIR_NODE', node)
    monkeypatch.setenv('VIR_NODE_MODULES', str(modules))
    return modules


def test_math_cli_index_and_working_tree_scope(tmp_path: Path, math_install: Path, capfd: pytest.CaptureFixture[str]):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    root = tmp_path.resolve()
    shutil.copyfile(ROOT / '.rumdl.toml', root / '.rumdl.toml')
    (root / '.gitignore').write_text('scratch/\n')
    filename = 'docs/with spaces and 雨\nnewline.markdown'
    valid = '# Title\n\npre- $k$-post.\n'
    unrenderable = '# Title\n\n$\\unknownVirCommand{x}$\n'
    incompatible = '# Title\n\nword-$k$\n'
    files = {
        filename: unrenderable,
        'unchanged.md': incompatible,
        'archives/old.md': unrenderable,
        'src/_vendor/old.md': unrenderable,
        'scratch/ignored.md': unrenderable,
    }
    for path, content in files.items():
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
    subprocess.run(['git', 'add', '-f', '--', *files, '.gitignore', '.rumdl.toml'], cwd=root, check=True)
    (root / filename).write_text(valid)
    assert gate.lint_staged(root, [filename]) == 1
    assert f'{filename}:3: [katex-render]' in capfd.readouterr().err
    assert gate.check_working_math(root, ['docs']) == 0
    assert '1 files' in capfd.readouterr().out
    assert gate.check_working_math(root, ['.']) == 1
    output = capfd.readouterr().err
    assert 'unchanged.md:3: [delimiter-adjacency]' in output
    assert '[katex-render]' not in output
    subprocess.run(['git', 'add', '--', filename], cwd=root, check=True)
    (root / filename).write_text(unrenderable)
    assert gate.lint_staged(root, [filename]) == 0
    assert capfd.readouterr().err == ''
    assert gate.check_working_math(root, [filename]) == 1
    assert '[katex-render]' in capfd.readouterr().err
    (root / 'new.md').write_text(unrenderable)
    assert gate.check_working_math(root, ['new.md']) == 1
    assert 'new.md:3: [katex-render]' in capfd.readouterr().err


def test_math_cli_reads_large_batch(tmp_path: Path, math_install: Path, capfd: pytest.CaptureFixture[str]):
    documents = {'large.md': ('# Title\n\n' + '雨' * 100_000 + '\n\n$k$\n').encode()}
    assert gate.check_math(tmp_path, documents) == 0
    assert 'including KaTeX rendering' in capfd.readouterr().out


def test_math_setup_not_needed_for_empty_batch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
):
    monkeypatch.setenv('VIR_NODE', str(tmp_path / 'missing-node'))
    assert gate.check_math(tmp_path, {}) == 0
    assert capfd.readouterr().err == ''


@pytest.mark.parametrize(
    'paths', [['typo.md'], ['deleted.md'], ['archives/missing.md'], ['archives/old.md', 'typo.md']]
)
def test_working_math_rejects_missing_explicit_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, paths: list[str]):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    (tmp_path / 'deleted.md').write_text('# Deleted\n')
    subprocess.run(['git', 'add', 'deleted.md'], cwd=tmp_path, check=True)
    (tmp_path / 'deleted.md').unlink()
    (tmp_path / 'archives').mkdir()
    (tmp_path / 'archives/old.md').write_text('# Archived\n')
    monkeypatch.setenv('VIR_NODE', str(tmp_path / 'missing-node'))

    result = subprocess.run(
        [sys.executable, str(ROOT / 'scripts/markdown_checks.py'), '--working-math', *paths],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 1
    assert f'Path does not exist: {paths[-1]}' in result.stderr
    assert 'setup-npm.sh' not in result.stderr


def test_working_math_skips_existing_inactive_paths_without_node(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    (tmp_path / '.gitignore').write_text('scratch/\n')
    paths = ['archives/old.md', 'src/_vendor/old.md', 'scratch/ignored.md', 'notes.txt']
    for path in paths:
        file = tmp_path / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text('word-$k$\n')
    (tmp_path / 'empty').mkdir()
    monkeypatch.setenv('VIR_NODE', str(tmp_path / 'missing-node'))

    assert gate.check_working_math(tmp_path.resolve(), [*paths, 'empty']) == 0


def test_staged_link_checks_do_not_require_node(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
):
    root = tmp_path.resolve()
    subprocess.run(['git', 'init', '-q', str(root)], check=True)
    shutil.copyfile(ROOT / '.rumdl.toml', root / '.rumdl.toml')
    (root / 'README.md').write_text('# Title\n\n[Broken](missing.md)\n')
    (root / '.gitignore').write_text('scratch/\n')
    (root / 'scratch').mkdir()
    (root / 'scratch/ignored.md').write_text('# Ignored\n\n$\\unknownVirCommand{x}$\n')
    subprocess.run(['git', 'add', '-f', '--', 'README.md', '.gitignore', 'scratch/ignored.md'], cwd=root, check=True)
    monkeypatch.setenv('VIR_NODE', str(root / 'missing-node'))
    assert gate.lint_staged(root, ['scratch/ignored.md']) == 1
    output = capfd.readouterr()
    assert 'MD057' in output.out
    assert 'setup-npm.sh' not in output.err


def test_math_missing_node_reports_setup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
):
    monkeypatch.setenv('VIR_NODE', str(tmp_path / 'missing-node'))
    assert gate.check_math(tmp_path, {'README.md': b'# Title\n'}) == 1
    assert 'scripts/setup-npm.sh' in capfd.readouterr().err


def test_math_missing_checker_reports_setup(
    tmp_path: Path, math_install: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
):
    monkeypatch.setenv('VIR_NODE_MODULES', str(tmp_path / 'missing-node-modules'))
    assert gate.check_math(ROOT, {'README.md': b'# Title\n'}) == 1
    output = capfd.readouterr().err
    assert 'Markdown math checker is unavailable' in output
    assert 'scripts/setup-npm.sh' in output
