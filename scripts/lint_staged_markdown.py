"""Check staged Markdown formatting and lint, plus links throughout the index."""

import json
import subprocess
import sys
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


def index_documents(root: Path) -> dict[str, bytes]:
    """Supply all indexed paths as link targets, with Markdown content for anchors."""
    names = subprocess.check_output(['git', 'ls-files', '--cached', '-z'], cwd=root)
    documents = {'.': b''}
    for name in names.split(b'\0'):
        if not name:
            continue
        path = name.decode('utf-8')
        content = (
            subprocess.check_output(['git', 'show', f':{path}'], cwd=root) if path.endswith(MARKDOWN_SUFFIXES) else b''
        )
        documents[path] = content
        # Git tracks files, but Markdown can also link to their parent directories.
        for parent in PurePosixPath(path).parents:
            _ = documents.setdefault(str(parent), b'')
    return documents


def lint_staged(root: Path, paths: list[str]) -> int:
    documents = index_documents(root)
    missing = set(paths) - documents.keys()
    if missing:
        raise ValueError(f'Staged Markdown missing from index: {", ".join(sorted(missing))}')
    ignored_names = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--ignored', '--exclude-standard', '-z'], cwd=root
    )
    ignored = {name.decode('utf-8') for name in ignored_names.split(b'\0') if name}
    active = {
        path
        for path in documents
        if path.endswith(MARKDOWN_SUFFIXES)
        and not path.startswith('archives/')
        and '_vendor' not in PurePosixPath(path).parts
        and path not in ignored
    }
    if not active:
        return 0
    staged = set(paths)
    for path in sorted(active & staged):
        print(f'Checking staged Markdown formatting and lint (rumdl): {path}', flush=True)
    if active - staged:
        print('Checking Markdown links in unchanged files (rumdl)', flush=True)
    payload = bytearray()
    for path, content in documents.items():
        if b'\0' in content:
            raise ValueError(f'Indexed Markdown contains a NUL byte: {path}')
        payload.extend(path.encode('utf-8') + b'\0' + content + b'\0')
    result = subprocess.run(
        [
            'rumdl',
            'check',
            '--config',
            str(root / '.rumdl.toml'),
            '--stdin-batch',
            '--stdin-batch-closed-world',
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
    failed = False
    for diagnostic in cast(list[_Diagnostic], json.loads(result.stdout)):
        if diagnostic['file'] in active and (diagnostic['file'] in staged or diagnostic['rule'] in LINK_RULES):
            print(
                f'{diagnostic["file"]}:{diagnostic["line"]}:{diagnostic["column"]}: '
                + f'[{diagnostic["rule"]}] {diagnostic["message"]}'
            )
            failed = True
    return int(failed)


if __name__ == '__main__':
    try:
        sys.exit(lint_staged(Path.cwd(), sys.argv[1:]))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'Error checking staged Markdown: {error}', file=sys.stderr)
        sys.exit(1)
