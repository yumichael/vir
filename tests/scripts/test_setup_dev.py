"""Exercise setup-dev.sh against temporary Git checkouts."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SETUP_SCRIPT = ROOT / "setup-dev.sh"

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="POSIX shell setup script")


@dataclass(frozen=True)
class SetupFixture:
    base: Path
    repo: Path
    bin_dir: Path
    log: Path

    def run(self, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["PATH"] = f"{self.bin_dir}:{env.get('PATH', '')}"
        env["SETUP_LOG"] = str(self.log)
        env["VIRTUAL_ENV"] = "stale"
        env.pop("UV_PROJECT_ENVIRONMENT", None)
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [str(self.repo / "setup-dev.sh")],
            cwd=self.repo,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def git_config(self, key: str) -> str:
        return subprocess.check_output(
            ["git", "-C", str(self.repo), "config", "--local", "--get", key],
            text=True,
        ).strip()

    def calls(self) -> list[list[str]]:
        if not self.log.exists():
            return []
        content = self.log.read_text(encoding="utf-8").strip()
        return [line.split("\t") for line in content.splitlines()] if content else []


@pytest.fixture
def setup_fixture(tmp_path: Path) -> SetupFixture:
    base = tmp_path.resolve()
    repo = base / "repo"
    bin_dir = base / "bin"
    log = base / "uv.tsv"
    (repo / "scripts/hooks").mkdir(parents=True)
    bin_dir.mkdir()
    shutil.copy2(SETUP_SCRIPT, repo / "setup-dev.sh")
    (repo / "scripts/hooks/pre-commit").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (repo / "scripts/run-prettier").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    uv_stub = bin_dir / "uv"
    uv_stub.write_text(
        """#!/bin/sh
{
    printf '%s\\t%s' "${UV_PROJECT_ENVIRONMENT-unset}" "${VIRTUAL_ENV-unset}"
    printf '\\t%s' "$@"
    printf '\\n'
} >> "$SETUP_LOG"
""",
        encoding="utf-8",
    )
    uv_stub.chmod(0o755)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return SetupFixture(base=base, repo=repo, bin_dir=bin_dir, log=log)


def test_local_setup_when_unset(setup_fixture: SetupFixture) -> None:
    result = setup_fixture.run()
    assert result.returncode == 0, result.stderr
    assert setup_fixture.calls() == [["unset", "unset", "sync"]]
    assert not (setup_fixture.repo / ".venv").is_symlink()
    assert setup_fixture.git_config("core.hooksPath") == "scripts/hooks"


def test_explicit_external_env_creates_symlink(setup_fixture: SetupFixture) -> None:
    external = setup_fixture.base / "venvs/vir"
    result = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": str(external)})
    assert result.returncode == 0, result.stderr
    assert setup_fixture.calls() == [[str(external), "unset", "sync"]]
    assert os.readlink(setup_fixture.repo / ".venv") == str(external)
    assert setup_fixture.git_config("core.hooksPath") == "scripts/hooks"


def test_infers_external_env_from_existing_symlink(setup_fixture: SetupFixture) -> None:
    external = setup_fixture.base / "venvs/vir"
    external.mkdir(parents=True)
    (setup_fixture.repo / ".venv").symlink_to(external)

    result = setup_fixture.run()
    assert result.returncode == 0, result.stderr
    assert setup_fixture.calls() == [[str(external), "unset", "sync"]]
    assert os.readlink(setup_fixture.repo / ".venv") == str(external)


def test_infers_external_env_when_target_dir_is_missing_inside_existing_parent(setup_fixture: SetupFixture) -> None:
    parent = setup_fixture.base / "venvs"
    parent.mkdir()
    external = parent / "vir"
    (setup_fixture.repo / ".venv").symlink_to(external)

    result = setup_fixture.run()
    assert result.returncode == 0, result.stderr
    assert setup_fixture.calls() == [[str(external), "unset", "sync"]]


def test_infers_and_matches_through_non_canonical_parent_symlink(setup_fixture: SetupFixture) -> None:
    real_parent = setup_fixture.base / "real-venvs"
    alias_parent = setup_fixture.base / "alias-venvs"
    real_env = real_parent / "vir"
    real_env.mkdir(parents=True)
    alias_parent.symlink_to(real_parent)
    (setup_fixture.repo / ".venv").symlink_to(f"{alias_parent / 'vir'}/")

    inferred = setup_fixture.run()
    assert inferred.returncode == 0, inferred.stderr
    explicit = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": str(real_env)})
    assert explicit.returncode == 0, explicit.stderr
    assert setup_fixture.calls() == [[str(real_env), "unset", "sync"], [str(real_env), "unset", "sync"]]


def test_default_venv_env_var_uses_local_or_inferred(setup_fixture: SetupFixture) -> None:
    local_venv = setup_fixture.repo / ".venv"
    local_venv.mkdir()
    local_run = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": str(local_venv)})
    assert local_run.returncode == 0, local_run.stderr
    assert setup_fixture.calls() == [["unset", "unset", "sync"]]

    local_venv.rmdir()
    external = setup_fixture.base / "venvs/vir"
    external.mkdir(parents=True)
    local_venv.symlink_to(external)
    symlink_run = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": ".venv"})
    assert symlink_run.returncode == 0, symlink_run.stderr
    assert setup_fixture.calls()[1] == [str(external), "unset", "sync"]


def test_refuses_to_replace_symlink_pointing_elsewhere(setup_fixture: SetupFixture) -> None:
    first = setup_fixture.base / "venvs/first"
    second = setup_fixture.base / "venvs/second"
    first.mkdir(parents=True)
    (setup_fixture.repo / ".venv").symlink_to(first)

    result = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": str(second)})
    assert result.returncode == 1
    assert "different virtual environment" in result.stderr
    assert os.readlink(setup_fixture.repo / ".venv") == str(first)
    assert setup_fixture.calls() == []


def test_refuses_when_local_venv_directory_exists(setup_fixture: SetupFixture) -> None:
    local_venv = setup_fixture.repo / ".venv"
    local_venv.mkdir()
    external = setup_fixture.base / "venvs/vir"

    result = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": str(external)})
    assert result.returncode == 1
    assert "not a symbolic link" in result.stderr
    assert local_venv.is_dir() and not local_venv.is_symlink()
    assert setup_fixture.calls() == []
    assert not external.parent.exists()


@pytest.mark.parametrize("with_repo_link", [False, True])
def test_rejects_explicit_chained_symlink(setup_fixture: SetupFixture, with_repo_link: bool) -> None:
    parent = setup_fixture.base / "venvs"
    real = setup_fixture.base / "real-env"
    parent.mkdir()
    real.mkdir()
    chained = parent / "vir"
    chained.symlink_to(real)
    if with_repo_link:
        (setup_fixture.repo / ".venv").symlink_to(chained)

    result = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": str(chained)})
    assert result.returncode == 1
    assert "external virtual environment is a symbolic link" in result.stderr
    assert setup_fixture.calls() == []


def test_rejects_reserved_relative_and_file_paths(setup_fixture: SetupFixture) -> None:
    alias_base = setup_fixture.base / "base-alias"
    alias_base.symlink_to(setup_fixture.base)

    for bad_path in [
        "/",
        str(setup_fixture.repo),
        f"{setup_fixture.repo}/",
        str(alias_base / "repo"),
        str(setup_fixture.repo / ".venv/nested"),
        str(alias_base / "repo/.venv/nested/deeper"),
        f"{setup_fixture.base}/venvs/..",
    ]:
        result = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": bad_path})
        assert result.returncode == 1, f"expected failure for {bad_path}"
        assert "dedicated external directory" in result.stderr
        assert not (setup_fixture.repo / ".venv").exists()

    relative = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": "relative/venv"})
    assert relative.returncode == 1
    assert "absolute path" in relative.stderr

    regular_file = setup_fixture.base / "not-a-dir"
    regular_file.write_text("file\n", encoding="utf-8")
    file_result = setup_fixture.run({"UV_PROJECT_ENVIRONMENT": str(regular_file)})
    assert file_result.returncode == 1
    assert "directory path" in file_result.stderr
    assert setup_fixture.calls() == []


@pytest.mark.parametrize("case", ["relative", "missing_parent", "chained", "self_referencing", "repo_root"])
def test_rejects_uninferable_symlinks(setup_fixture: SetupFixture, case: str) -> None:
    link = setup_fixture.repo / ".venv"
    if case == "relative":
        link.symlink_to("../external-venv")
    elif case == "missing_parent":
        link.symlink_to(setup_fixture.base / "missing/vir")
    elif case == "chained":
        parent = setup_fixture.base / "venvs"
        real = setup_fixture.base / "real-env"
        parent.mkdir()
        real.mkdir()
        chained = parent / "vir"
        chained.symlink_to(real)
        link.symlink_to(chained)
    elif case == "self_referencing":
        link.symlink_to(link)
    else:
        link.symlink_to(setup_fixture.repo)

    result = setup_fixture.run()
    assert result.returncode == 1
    assert "could not infer UV_PROJECT_ENVIRONMENT" in result.stderr
    assert setup_fixture.calls() == []
