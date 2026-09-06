"""Exercise the real rumdl gate against a read-only, simulated Git index."""

import importlib.util
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('lint_staged_markdown', ROOT / 'scripts/lint_staged_markdown.py')
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)


@pytest.fixture
def indexed_repo(tmp_path, monkeypatch):
    shutil.copyfile(ROOT / '.rumdl.toml', tmp_path / '.rumdl.toml')
    documents = {}

    def read_git(args, *, cwd):
        assert cwd == tmp_path
        if args == ['git', 'ls-files', '--cached', '-z']:
            return b''.join(path.encode() + b'\0' for path in documents)
        if args == ['git', 'ls-files', '--cached', '--ignored', '--exclude-standard', '-z']:
            return b''.join(path.encode() + b'\0' for path in documents if path.startswith('scratch/'))
        if args[:2] == ['git', 'show']:
            return documents[args[2][1:]]
        pytest.fail(f'Unexpected Git operation: {args}')

    monkeypatch.setattr(gate.subprocess, 'check_output', read_git)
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
def test_rejects_indexed_errors_even_when_worktree_is_clean(indexed_repo, capsys, content, rule):
    root, documents = indexed_repo
    documents['README.md'] = content.encode()
    (root / 'README.md').write_text('# Clean worktree\n')

    assert gate.lint_staged(root, ['README.md']) == 1
    assert f'[{rule}]' in capsys.readouterr().out
    assert (root / 'README.md').read_text() == '# Clean worktree\n'


def test_ignores_unstaged_edits_and_unchanged_diagnostics(indexed_repo, capsys):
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


@pytest.mark.parametrize('source', ['README.md', 'docs/guide.markdown', 'docs/guide.mdx'])
def test_unchanged_markdown_rejects_a_changed_heading(indexed_repo, capsys, source):
    root, documents = indexed_repo
    target = 'target.md' if source == 'README.md' else '../target.md'
    documents.update({source: f'# Guide\n\n[Target]({target}#original)\n'.encode(), 'target.md': b'# Renamed\n'})
    (root / 'target.md').write_text('# Original\n')

    assert gate.lint_staged(root, ['target.md']) == 1
    output = capsys.readouterr().out
    assert 'Checking Markdown links in unchanged files (rumdl)' in output
    assert f'{source}:3:' in output
    assert '[MD051]' in output
    assert (root / 'target.md').read_text() == '# Original\n'


@pytest.mark.parametrize('source', ['archives/old.md', 'src/_vendor/old.md', 'scratch/ignored.md'])
def test_inactive_markdown_only_supplies_link_targets(indexed_repo, capsys, source):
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
@pytest.mark.parametrize('suffix', gate.MARKDOWN_SUFFIXES)
def test_link_anchors_use_indexed_targets(indexed_repo, worktree_target, suffix):
    root, documents = indexed_repo
    target = f'docs/target{suffix}'
    documents.update(
        {
            'README.md': f'# Title\n\n[Documentation]({target}#staged-heading)\n'.encode(),
            target: b'# Staged heading\n',
        }
    )
    if worktree_target is not None:
        (root / 'docs').mkdir()
        (root / target).write_text(worktree_target)

    assert gate.lint_staged(root, ['README.md']) == 0


@pytest.mark.parametrize('indexed_target', [None, b'# Different heading\n'])
@pytest.mark.parametrize('suffix', gate.MARKDOWN_SUFFIXES)
def test_worktree_target_cannot_hide_a_broken_indexed_link(indexed_repo, capsys, indexed_target, suffix):
    root, documents = indexed_repo
    target = f'target{suffix}'
    documents['README.md'] = f'# Title\n\n[Documentation]({target}#expected-heading)\n'.encode()
    if indexed_target is not None:
        documents[target] = indexed_target
    (root / target).write_text('# Expected heading\n')

    assert gate.lint_staged(root, ['README.md']) == 1
    expected_rule = 'MD057' if indexed_target is None else 'MD051'
    assert f'[{expected_rule}]' in capsys.readouterr().out


def test_link_targets_include_binary_files_directories_and_excluded_markdown(indexed_repo):
    root, documents = indexed_repo
    documents.update(
        {
            'README.md': (
                b'# Title\n\n![Example image](assets/image.png)\n\n'
                b'[Assets](assets/)\n\n[Root](./)\n\n[Legacy](archives/old.md#legacy)\n'
            ),
            'assets/image.png': b'\x89PNG\0\xff',
            'archives/old.md': b'## Legacy\n',
        }
    )

    assert gate.lint_staged(root, ['README.md']) == 0


def test_preserves_unusual_filenames(indexed_repo, capsys):
    root, documents = indexed_repo
    path = 'docs/spaces and 雨\nnewline.md'
    documents[path] = b'# Title\n\n[Broken](missing.md)\n'

    assert gate.lint_staged(root, [path]) == 1
    assert path in capsys.readouterr().out


def test_config_errors_fail_even_without_staged_diagnostics(indexed_repo):
    root, documents = indexed_repo
    documents['README.md'] = b'# Title\n'
    (root / '.rumdl.toml').write_text('[global]\nenable = ["MD999"]\n')

    assert gate.lint_staged(root, ['README.md']) == 1


@pytest.mark.parametrize('suffix', gate.MARKDOWN_SUFFIXES)
def test_markdown_gate_checks_formatting(indexed_repo, capsys, suffix):
    root, documents = indexed_repo
    path = f'README{suffix}'
    documents[path] = b'# Title\n\n* First item  \n* Second item\n\n~~~\nExample\n~~~\n'

    assert gate.lint_staged(root, [path]) == 1
    assert '[MD004]' in capsys.readouterr().out


def test_directory_scan_matches_the_active_file_boundary(tmp_path):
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
    )

    assert result.returncode == 1, result.stderr
    assert {diagnostic['file'] for diagnostic in json.loads(result.stdout)} == active


@pytest.fixture
def hook_repo(tmp_path):
    # Git is simulated so these tests never stage files or change any Git state.
    scripts = tmp_path / 'scripts'
    scripts.mkdir()
    for filename in ('lint_staged_markdown.py', 'run-prettier'):
        shutil.copy2(ROOT / 'scripts' / filename, scripts / filename)
    for filename in ('.rumdl.toml', '.prettierrc.mjs', '.prettierignore', '.gitignore', 'pyproject.toml'):
        shutil.copyfile(ROOT / filename, tmp_path / filename)
    commands = {
        'git': '''
import json, sys
from pathlib import Path, PurePosixPath
index = json.load(open('index.json'))
args = sys.argv[1:]
if args == ['--no-pager', 'diff', '--cached', '--check']:
    sys.exit(0)
if args == ['rev-parse', '--show-toplevel']:
    print(Path.cwd())
elif args[:3] == ['diff', '--cached', '--name-only']:
    sys.stdout.write(''.join(path + '\\0' for path in json.load(open('staged_paths.json'))))
elif args[0] == 'ls-files':
    paths = index
    if '--ignored' in args:
        paths = [path for path in paths if path.startswith('scratch/')]
    sys.stdout.write(''.join(path + '\\0' for path in paths))
elif args[0] == 'check-ignore' or (args[0] == '-c' and args[2] == 'check-ignore'):
    parts = PurePosixPath(args[-1]).parts
    sys.exit(0 if parts[0] in ('archives', 'scratch') or '_vendor' in parts else 1)
elif args[0] == 'show':
    sys.stdout.write(index[args[1][1:]])
else:
    sys.exit('Unexpected Git operation: ' + repr(args))
''',
        'uv': '''
import os, sys
assert sys.argv[1] == 'run', sys.argv
if sys.argv[2] == 'python':
    os.execv(sys.executable, [sys.executable, *sys.argv[3:]])
else:
    assert sys.argv[2] == 'ruff', sys.argv
    os.execvp('ruff', ['ruff', *sys.argv[3:]])
''',
    }
    for name, body in commands.items():
        executable = scripts / name
        executable.write_text(f'#!/usr/bin/env python3\n{body}')
        executable.chmod(0o755)
    env = {
        **os.environ,
        'PATH': f'{scripts}{os.pathsep}{os.environ["PATH"]}',
        'VIR_NODE': str(tmp_path / 'missing-node'),
        'VIR_NODE_MODULES': str(tmp_path / 'missing-node-modules'),
    }
    return tmp_path, env


def run_hook(root, env, documents, *, staged_paths=None):
    (root / 'index.json').write_text(json.dumps(documents))
    (root / 'staged_paths.json').write_text(json.dumps(list(documents) if staged_paths is None else staged_paths))
    result = subprocess.run(
        ['bash', str(ROOT / 'scripts/hooks/pre-commit')], cwd=root, env=env, capture_output=True, text=True
    )
    assert 'Unexpected Git operation' not in result.stderr
    assert (root / 'index.json').read_text() == json.dumps(documents)
    return result


@pytest.mark.parametrize(
    ('path', 'content', 'expected', 'runs_markdown'),
    [
        ('README.md', '# Title\n', 0, True),
        ('README.md', '# Title\n\n* Wrong bullet\n', 1, True),
        *[
            (f'example{suffix}', '# Title\n\n* Wrong bullet\n', 1, True)
            for suffix in gate.MARKDOWN_SUFFIXES
            if suffix != '.md'
        ],
        ('example.mdx', '# Title\n\n<Component value={1 > 0 ? "yes" : "no"} />\n', 0, True),
        ('docs/renamed file.md', '# Title\n\n[Broken](missing.md)\n', 1, True),
        ('archives/old.md', '# Title\n\n[Broken](missing.md)\n', 0, False),
        ('src/_vendor/README.md', '# Title\n\n[Broken](missing.md)\n', 0, False),
        ('archives/old.markdown', '# Title\n\n[Broken](missing.md)\n', 0, False),
        ('src/_vendor/old.mdx', '# Title\n\n[Broken](missing.md)\n', 0, False),
        ('scratch/config.json', '{invalid json', 0, False),
        ('pyproject.toml', '[project]\n', 0, False),
        ('example.py', 'value = 1\n', 0, False),
        ('example.py', 'value=1\n', 1, False),
        ('example.pyi', 'def example(value: int) -> int: ...\n', 0, False),
        ('example.pyi', 'def example(value: Missing) -> int: ...\n', 1, False),
        ('example.pyi', 'def example( -> int: ...\n', 1, False),
        ('src/_vendor/old.pyi', 'def example( -> int: ...\n', 0, False),
    ],
)
def test_hook_without_node(hook_repo, path, content, expected, runs_markdown):
    root, env = hook_repo
    result = run_hook(root, env, {path: content})

    assert result.returncode == expected, result.stdout + result.stderr
    assert ('Checking staged Markdown formatting and lint (rumdl)' in result.stdout) is runs_markdown
    assert 'Prettier is unavailable' not in result.stderr
    assert 'All checks passed!' not in result.stdout
    if path in ('example.py', 'example.pyi') and expected == 0:
        assert f'Python lint checks passed (Ruff): {path}' in result.stdout
    if 'Missing' in content:
        assert 'F821' in result.stdout


@pytest.mark.parametrize('target', ['target.md', 'assets/image.png', 'src/example.py', 'assets/'])
@pytest.mark.parametrize('renamed', [False, True])
def test_hook_checks_unchanged_links_after_target_deletion_or_rename(hook_repo, target, renamed):
    root, env = hook_repo
    documents = {'README.md': f'# Title\n\n[Target]({target})\n'}
    staged_paths = []
    if renamed:
        replacement = f'renamed/{target}'
        if replacement.endswith('/'):
            replacement += 'image.png'
        documents[replacement] = '# Target\n' if target.endswith('.md') else ''
        staged_paths.append(replacement)
    # Unstaged repairs and old targets left on disk must not hide the broken link.
    (root / 'README.md').write_text('# Title\n')
    old_target = root / target
    if target.endswith('/'):
        old_target.mkdir(parents=True)
    else:
        old_target.parent.mkdir(parents=True, exist_ok=True)
        old_target.write_text('# Target\n')

    result = run_hook(root, env, documents, staged_paths=staged_paths)

    assert result.returncode == 1, result.stdout + result.stderr
    assert 'Checking Markdown links in unchanged files (rumdl)' in result.stdout
    assert 'README.md:3:' in result.stdout
    assert '[MD057]' in result.stdout
    assert (root / 'README.md').read_text() == '# Title\n'
    assert old_target.exists()


def test_hook_accepts_a_renamed_target_when_incoming_links_are_updated(hook_repo):
    root, env = hook_repo
    documents = {'README.md': '# Title\n\n[Target](renamed.md#target)\n', 'renamed.md': '# Target\n'}
    (root / 'README.md').write_text('# Title\n\n[Target](old.md#target)\n')

    result = run_hook(root, env, documents)

    assert result.returncode == 0, result.stdout + result.stderr
    assert (root / 'README.md').read_text() == '# Title\n\n[Target](old.md#target)\n'


def test_hook_checks_incoming_links_when_only_an_inactive_target_changes(hook_repo):
    root, env = hook_repo
    documents = {
        'README.md': '# Title\n\n[Legacy](archives/old.md#original)\n',
        'archives/old.md': '# Renamed\n',
    }

    result = run_hook(root, env, documents, staged_paths=['archives/old.md'])

    assert result.returncode == 1, result.stdout + result.stderr
    assert '[MD051]' in result.stdout
    assert 'Checking staged Markdown' not in result.stdout


@pytest.mark.parametrize('staged_clean', [True, False])
def test_python_stub_gate_uses_indexed_content(hook_repo, staged_clean):
    root, env = hook_repo
    clean = 'def example(value: int) -> int: ...\n'
    dirty = 'def example( value:int )->int:...\n'
    staged, worktree = (clean, dirty) if staged_clean else (dirty, clean)
    file = root / 'example.pyi'
    file.write_text(worktree)

    result = run_hook(root, env, {'example.pyi': staged})

    assert result.returncode == (0 if staged_clean else 1), result.stdout + result.stderr
    assert 'Python lint checks passed (Ruff): example.pyi' in result.stdout
    assert file.read_text() == worktree


def test_prettier_files_require_the_formatter(hook_repo):
    root, env = hook_repo
    result = run_hook(root, env, {'settings.json': '{}\n'})

    assert result.returncode == 1
    assert 'Prettier is unavailable' in result.stderr


@pytest.fixture
def prettier_env():
    modules = ROOT / 'node_modules'
    saved_node = subprocess.run(
        ['git', 'config', '--local', '--get', 'vir.nodeExecutable'], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    node = os.environ.get('VIR_NODE') or saved_node or shutil.which('node')
    if not node or not Path(node).is_file() or not (modules / 'prettier/bin/prettier.cjs').is_file():
        pytest.skip('Prettier integration requires the optional npm setup')
    return {'VIR_NODE': node, 'VIR_NODE_MODULES': str(modules)}


@pytest.mark.parametrize(
    ('path', 'dirty'),
    [
        ('config.json', '{"value":1}\n'),
        ('.vscode/settings.json', '// Keep this comment.\n{"value":1,}\n'),
        ('config.jsonc', '// Keep this comment.\n{"value":1,}\n'),
        ('.github/workflows/test.yml', 'name:    Example\n'),
        ('config.yaml', 'name:    Example\n'),
        ('tool.mjs', 'const value={a:1}\n'),
        ('tool.ts', 'const value:number=1\n'),
        ('style.css', 'a{color:red}\n'),
        ('page.html', '<div   class="demo"><span>Example</span></div>\n'),
    ],
)
@pytest.mark.parametrize('staged_clean', [True, False])
def test_prettier_gate_uses_indexed_content(hook_repo, prettier_env, path, dirty, staged_clean):
    root, env = hook_repo
    env.update(prettier_env)
    formatted = subprocess.run(
        [str(ROOT / 'scripts/run-prettier'), '--stdin-filepath', path],
        cwd=ROOT,
        env={**os.environ, **prettier_env},
        input=dirty,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert formatted != dirty
    if '// Keep this comment.' in dirty:
        assert '// Keep this comment.' in formatted
    staged, worktree = (formatted, dirty) if staged_clean else (dirty, formatted)
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(worktree)

    result = run_hook(root, env, {path: staged})

    assert result.returncode == (0 if staged_clean else 1), result.stdout + result.stderr
    assert 'Checking staged formatting (Prettier)' in result.stdout
    assert 'Checking staged Markdown' not in result.stdout
    assert file.read_text() == worktree


def test_prettier_rejects_invalid_json(hook_repo, prettier_env):
    root, env = hook_repo
    env.update(prettier_env)
    result = run_hook(root, env, {'config.json': '{"value": }\n'})

    assert result.returncode == 1
    assert 'SyntaxError' in result.stderr


def test_prettier_bulk_check_excludes_markdown_and_inactive_files(hook_repo, prettier_env):
    root, env = hook_repo
    env.update(prettier_env)
    files = {
        'config.json': '{}\n',
        'README.md': 'This would fail Markdown formatting.\n',
        'archives/config.json': '{broken',
        'src/_vendor/config.json': '{broken',
        'scratch/config.json': '{broken',
    }
    for path, content in files.items():
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
    (root / 'index.json').write_text(json.dumps(files))

    result = subprocess.run(
        [str(root / 'scripts/run-prettier'), '--check-repo'], cwd=root, env=env, capture_output=True, text=True
    )

    assert result.returncode == 0, result.stdout + result.stderr


def test_rumdl_normalizes_paragraphs_and_preserves_dot_numbered_lists(tmp_path):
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


def test_paragraph_normalization_is_lint_checked(indexed_repo, capsys):
    root, documents = indexed_repo
    documents['README.md'] = b'# Title\n\nOne ordinary\nparagraph here.\n'

    assert gate.lint_staged(root, ['README.md']) == 1
    assert '[MD013]' in capsys.readouterr().out
