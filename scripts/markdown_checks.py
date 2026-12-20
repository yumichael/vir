"""Check Markdown math and indexed Markdown formatting, lint, and links."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import TypedDict, cast


class _Diagnostic(TypedDict):
    file: str
    line: int
    column: int
    rule: str
    message: str


# Match rumdl's native directory discovery and the hook's Markdown selection.
MARKDOWN_SUFFIXES = ('.md', '.markdown', '.mdown', '.mdwn', '.mkd', '.mkdn', '.mdx', '.qmd', '.rmd')
# These rules resolve heading anchors and relative file links against other files.
LINK_RULES = {'MD051', 'MD057'}


def active_markdown(path: str, ignored: set[str]) -> bool:
    return (
        path.endswith(MARKDOWN_SUFFIXES)
        and not path.startswith('archives/')
        and '_vendor' not in PurePosixPath(path).parts
        and path not in ignored
    )


def ignored_paths(root: Path) -> set[str]:
    names = subprocess.check_output(['git', 'ls-files', '--cached', '--ignored', '--exclude-standard', '-z'], cwd=root)
    return {name.decode('utf-8') for name in names.split(b'\0') if name}


def check_math(root: Path, documents: dict[str, bytes]) -> int:
    """Send selected documents to the shared CLI once, with rendering enabled."""
    if not documents:
        return 0
    payload = json.dumps([{'path': path, 'source': content.decode('utf-8')} for path, content in documents.items()])
    result = subprocess.run(
        [str(Path(__file__).with_name('run-markdown-math').resolve())],
        input=payload.encode('utf-8'),
        cwd=root,
        check=False,
    )
    if result.returncode:
        print('Error: Markdown failed math compatibility or KaTeX rendering checks.', file=sys.stderr)
        return 1
    print(f'Markdown math checks passed ({len(documents)} files, including KaTeX rendering).', flush=True)
    return 0


def check_working_math(root: Path, paths: list[str]) -> int:
    selected: list[Path] = []
    for path in paths:
        file = root / path
        if not file.exists():
            raise ValueError(f'Path does not exist: {path}')
        selected.append(file.resolve())
    ignored = ignored_paths(root)
    names = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=root)
    documents: dict[str, bytes] = {}
    for name in names.split(b'\0'):
        if not name:
            continue
        path = name.decode('utf-8')
        file = root / path
        if (
            active_markdown(path, ignored)
            and (not selected or any(file.is_relative_to(prefix) for prefix in selected))
            and not file.is_symlink()
            and file.is_file()
        ):
            documents[path] = file.read_bytes()
    return check_math(root, documents)


def index_documents(root: Path) -> tuple[dict[str, bytes], list[bytes]]:
    """Read indexed Markdown and collect the other indexed link targets."""
    names = subprocess.check_output(['git', 'ls-files', '--cached', '-z'], cwd=root)
    documents: dict[str, bytes] = {}
    targets = [b'./']
    for name in names.split(b'\0'):
        if not name:
            continue
        path = name.decode('utf-8')
        if path.endswith(MARKDOWN_SUFFIXES):
            documents[path] = subprocess.check_output(['git', 'show', f':{path}'], cwd=root)
        else:
            targets.append(name)
    return documents, targets


def lint_staged(root: Path, paths: list[str]) -> int:
    documents, targets = index_documents(root)
    missing = set(paths) - documents.keys()
    if missing:
        raise ValueError(f'Staged Markdown missing from index: {", ".join(sorted(missing))}')
    ignored = ignored_paths(root)
    active = {path for path in documents if active_markdown(path, ignored)}
    if not active:
        return 0
    staged = set(paths)
    for path in sorted(active & staged):
        print(f'Checking staged Markdown formatting and lint (rumdl): {path}', flush=True)
    if active - staged:
        print('Checking Markdown links in unchanged files (rumdl)', flush=True)
    math_failed = check_math(root, {path: documents[path] for path in sorted(active & staged)})
    payload = bytearray()
    for path, content in documents.items():
        if b'\0' in content:
            raise ValueError(f'Indexed Markdown contains a NUL byte: {path}')
        payload.extend(path.encode('utf-8') + b'\0' + content + b'\0')
    with tempfile.TemporaryDirectory() as directory:
        targets_path = Path(directory) / 'targets'
        targets_path.write_bytes(b'\0'.join(targets) + b'\0')
        result = subprocess.run(
            [
                'rumdl',
                'check',
                '--config',
                str(root / '.rumdl.toml'),
                '--stdin-batch',
                '--stdin-batch-closed-world',
                '--stdin-batch-targets',
                str(targets_path),
                # Include inactive documents when resolving anchors; filter diagnostics below.
                '--no-exclude',
                '--respect-gitignore=false',
                '--no-cache',
                '--deny-config-warnings',
                '--output-format',
                'json',
            ],
            input=payload,
            stdout=subprocess.PIPE,
            cwd=root,
            check=False,
        )
    if result.returncode not in (0, 1):
        print(result.stdout.decode('utf-8', errors='replace'), file=sys.stderr, end='')
        return 1
    # Inactive files supply link targets only. Check links in unchanged active
    # Markdown too, since editing or deleting a target can break those documents.
    failed = bool(math_failed)
    for diagnostic in cast(list[_Diagnostic], json.loads(result.stdout)):
        if diagnostic['file'] in active and (diagnostic['file'] in staged or diagnostic['rule'] in LINK_RULES):
            print(
                f'{diagnostic["file"]}:{diagnostic["line"]}:{diagnostic["column"]}: '
                f'[{diagnostic["rule"]}] {diagnostic["message"]}'
            )
            failed = True
    return int(failed)


if __name__ == '__main__':
    try:
        if sys.argv[1:2] == ['--working-math']:
            sys.exit(check_working_math(Path.cwd(), sys.argv[2:]))
        if sys.argv[1:2] == ['--staged']:
            sys.exit(lint_staged(Path.cwd(), sys.argv[2:]))
        raise ValueError('Expected --staged or --working-math followed by paths')
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'Error checking Markdown: {error}', file=sys.stderr)
        sys.exit(1)
