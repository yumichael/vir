"""Check indexed Markdown formatting and lint, including indexed link targets."""

import json
import subprocess
import sys
from pathlib import Path, PurePosixPath

# Match rumdl's native directory discovery and the hook's Markdown selection.
MARKDOWN_SUFFIXES = ('.md', '.markdown', '.mdown', '.mdwn', '.mkd', '.mkdn', '.mdx', '.qmd', '.rmd')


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
            documents.setdefault(str(parent), b'')
    return documents


def lint_staged(root: Path, paths: list[str]) -> int:
    documents = index_documents(root)
    missing = set(paths) - documents.keys()
    if missing:
        raise ValueError(f'Staged Markdown missing from index: {", ".join(sorted(missing))}')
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
    # The batch also contains unchanged and excluded files for link resolution.
    # Only diagnostics for the staged active Markdown files block this commit.
    staged = set(paths)
    failed = False
    for diagnostic in json.loads(result.stdout):
        if diagnostic['file'] in staged:
            print(
                f'{diagnostic["file"]}:{diagnostic["line"]}:{diagnostic["column"]}: '
                f'[{diagnostic["rule"]}] {diagnostic["message"]}'
            )
            failed = True
    return int(failed)


if __name__ == '__main__':
    try:
        sys.exit(lint_staged(Path.cwd(), sys.argv[1:]))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'Error checking staged Markdown: {error}', file=sys.stderr)
        sys.exit(1)
