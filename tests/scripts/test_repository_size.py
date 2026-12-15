"""Exercise the repository size gate against real Git indexes."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CHECKER = ROOT / "scripts/check_repository_size.py"
FILE_LIMIT = 512 * 1024


@pytest.fixture
def indexed_repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    return tmp_path


def _stage(root: Path, relative: str, size: int) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    subprocess.run(["git", "add", "-f", "--", relative], cwd=root, check=True)
    return path


def _check(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(CHECKER)], cwd=root, capture_output=True, text=True, check=False)


@pytest.mark.parametrize(
    "relative", ["research/study/a.bin", "studio/a.bin", "archives/a.bin", "src/_vendor/a.bin", "a.bin"]
)
def test_file_limit_applies_everywhere(indexed_repo: Path, relative: str):
    path = _stage(indexed_repo, relative, FILE_LIMIT)
    assert _check(indexed_repo).returncode == 0

    path.write_bytes(b"x" * (FILE_LIMIT + 1))
    assert _check(indexed_repo).returncode == 0

    _stage(indexed_repo, relative, FILE_LIMIT + 1)
    result = _check(indexed_repo)
    assert result.returncode == 1
    assert relative in result.stderr
    assert "repository file limit" in result.stderr


def test_aggregate_is_reported_without_a_cap(indexed_repo: Path):
    # Reuse a single blob at many paths; the total counts paths, not unique objects.
    oid = subprocess.check_output(
        ["git", "hash-object", "-w", "--stdin"], cwd=indexed_repo, input=b"x" * FILE_LIMIT
    ).strip()
    entries = b"".join(b"100644 " + oid + f"\tstudio/file{i}.bin\n".encode() for i in range(80))
    subprocess.run(["git", "update-index", "--index-info"], cwd=indexed_repo, input=entries, check=True)
    result = _check(indexed_repo)
    assert result.returncode == 0
    assert "80; total size: 41,943,040 bytes (40.00 MiB)" in result.stdout


def test_ignores_untracked_files_and_checks_forced_adds_from_subdirectory(indexed_repo: Path):
    (indexed_repo / ".gitignore").write_text("*.bin\n")
    path = indexed_repo / "ignored.bin"
    path.write_bytes(b"x" * (FILE_LIMIT + 1))
    subdir = indexed_repo / "studio"
    subdir.mkdir()
    result = _check(subdir)
    assert result.returncode == 0
    assert "0; total size: 0 bytes" in result.stdout

    _stage(indexed_repo, path.name, FILE_LIMIT + 1)
    result = _check(subdir)
    assert result.returncode == 1
    assert path.name in result.stderr
