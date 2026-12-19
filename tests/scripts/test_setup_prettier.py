"""Exercise scripts/setup-prettier.sh against temporary Git checkouts."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SETUP_SCRIPT = ROOT / "scripts/setup-prettier.sh"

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
        env.pop("VIR_NPM_PREFIX", None)
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [str(self.repo / "scripts/setup-prettier.sh")],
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

    def npm_calls(self) -> list[str]:
        if not self.log.exists():
            return []
        content = self.log.read_text(encoding="utf-8").strip()
        return content.splitlines() if content else []


@pytest.fixture
def setup_fixture(tmp_path: Path) -> SetupFixture:
    base = tmp_path.resolve()
    repo = base / "repo"
    bin_dir = base / "bin"
    log = base / "npm.log"
    (repo / "scripts").mkdir(parents=True)
    bin_dir.mkdir()
    shutil.copy2(SETUP_SCRIPT, repo / "scripts/setup-prettier.sh")
    (repo / "scripts/run-prettier").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (repo / "package.json").write_text('{"name":"fixture"}\n', encoding="utf-8")
    (repo / "package-lock.json").write_text('{"lockfileVersion":3}\n', encoding="utf-8")
    node_stub = bin_dir / "node"
    node_stub.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    node_stub.chmod(0o755)
    npm_stub = bin_dir / "npm"
    npm_stub.write_text(f'#!/bin/sh\nprintf \'%s\\n\' "$*" >> "{log}"\n', encoding="utf-8")
    npm_stub.chmod(0o755)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return SetupFixture(base=base, repo=repo, bin_dir=bin_dir, log=log)


def test_explicit_prefix_installs_externally_and_creates_symlink(setup_fixture: SetupFixture) -> None:
    prefix = setup_fixture.base / "external-npm"
    result = setup_fixture.run({"VIR_NPM_PREFIX": str(prefix)})
    assert result.returncode == 0, result.stderr
    assert setup_fixture.npm_calls() == [f"ci --prefix {prefix}"]
    assert os.readlink(setup_fixture.repo / "node_modules") == str(prefix / "node_modules")
    assert (prefix / "package.json").read_text(encoding="utf-8") == '{"name":"fixture"}\n'
    assert (prefix / "package-lock.json").read_text(encoding="utf-8") == '{"lockfileVersion":3}\n'
    assert setup_fixture.git_config("vir.nodeExecutable") == str(setup_fixture.bin_dir / "node")
    assert setup_fixture.git_config("vir.nodeModules") == str(prefix / "node_modules")


def test_infers_prefix_from_existing_symlink(setup_fixture: SetupFixture) -> None:
    prefix = setup_fixture.base / "external-npm"
    modules = prefix / "node_modules"
    modules.mkdir(parents=True)
    (setup_fixture.repo / "node_modules").symlink_to(modules)

    result = setup_fixture.run()
    assert result.returncode == 0, result.stderr
    assert setup_fixture.npm_calls() == [f"ci --prefix {prefix}"]
    assert os.readlink(setup_fixture.repo / "node_modules") == str(modules)
    assert setup_fixture.git_config("vir.nodeModules") == str(modules)


def test_infers_prefix_when_linked_node_modules_is_missing(setup_fixture: SetupFixture) -> None:
    prefix = setup_fixture.base / "external-npm"
    modules = prefix / "node_modules"
    prefix.mkdir(parents=True)
    (setup_fixture.repo / "node_modules").symlink_to(modules)

    result = setup_fixture.run()
    assert result.returncode == 0, result.stderr
    assert setup_fixture.npm_calls() == [f"ci --prefix {prefix}"]
    assert setup_fixture.git_config("vir.nodeModules") == str(modules)


def test_infers_and_matches_prefix_through_non_canonical_parent_symlink(setup_fixture: SetupFixture) -> None:
    real_prefix = setup_fixture.base / "real-npm"
    alias_prefix = setup_fixture.base / "alias-npm"
    (real_prefix / "node_modules").mkdir(parents=True)
    alias_prefix.symlink_to(real_prefix)
    (setup_fixture.repo / "node_modules").symlink_to(f"{alias_prefix / 'node_modules'}/")

    inferred = setup_fixture.run()
    assert inferred.returncode == 0, inferred.stderr
    explicit = setup_fixture.run({"VIR_NPM_PREFIX": str(real_prefix)})
    assert explicit.returncode == 0, explicit.stderr
    assert setup_fixture.npm_calls() == [f"ci --prefix {real_prefix}", f"ci --prefix {real_prefix}"]
    assert setup_fixture.git_config("vir.nodeModules") == str(real_prefix / "node_modules")


def test_refuses_to_replace_symlink_pointing_to_different_installation(setup_fixture: SetupFixture) -> None:
    first = setup_fixture.base / "first"
    second = setup_fixture.base / "second"
    first_modules = first / "node_modules"
    first_modules.mkdir(parents=True)
    (setup_fixture.repo / "node_modules").symlink_to(first_modules)

    result = setup_fixture.run({"VIR_NPM_PREFIX": str(second)})
    assert result.returncode == 1
    assert "different installation" in result.stderr
    assert os.readlink(setup_fixture.repo / "node_modules") == str(first_modules)
    assert setup_fixture.npm_calls() == []
    assert not (second / "package.json").exists()


def test_refuses_when_local_node_modules_directory_exists(setup_fixture: SetupFixture) -> None:
    prefix = setup_fixture.base / "external-npm"
    local_modules = setup_fixture.repo / "node_modules"
    local_modules.mkdir()

    result = setup_fixture.run({"VIR_NPM_PREFIX": str(prefix)})
    assert result.returncode == 1
    assert "not a symbolic link" in result.stderr
    assert local_modules.is_dir() and not local_modules.is_symlink()
    assert setup_fixture.npm_calls() == []
    assert not prefix.exists()


@pytest.mark.parametrize("with_repo_link", [False, True])
def test_rejects_explicit_prefix_whose_node_modules_is_symlink(
    setup_fixture: SetupFixture, with_repo_link: bool
) -> None:
    prefix = setup_fixture.base / "external-npm"
    real = setup_fixture.base / "real-modules"
    prefix.mkdir()
    real.mkdir()
    (prefix / "node_modules").symlink_to(real)
    if with_repo_link:
        (setup_fixture.repo / "node_modules").symlink_to(prefix / "node_modules")

    result = setup_fixture.run({"VIR_NPM_PREFIX": str(prefix)})
    assert result.returncode == 1
    assert "external node_modules is a symbolic link" in result.stderr
    assert setup_fixture.npm_calls() == []
    assert not (prefix / "package.json").exists()


def test_rejects_prefix_resolving_to_repo_root_or_relative(setup_fixture: SetupFixture) -> None:
    alias_repo = setup_fixture.base / "repo-alias"
    alias_repo.symlink_to(setup_fixture.repo)

    for bad_prefix in [str(setup_fixture.repo), f"{setup_fixture.repo}/", str(alias_repo), "/"]:
        result = setup_fixture.run({"VIR_NPM_PREFIX": bad_prefix})
        assert result.returncode == 1, f"expected failure for {bad_prefix}"
        assert "dedicated external directory" in result.stderr

    relative = setup_fixture.run({"VIR_NPM_PREFIX": "relative/npm"})
    assert relative.returncode == 1
    assert "absolute path" in relative.stderr
    assert setup_fixture.npm_calls() == []


@pytest.mark.parametrize("case", ["relative", "non_node_modules", "missing_parent", "chained", "self_referencing"])
def test_rejects_uninferable_symlinks(setup_fixture: SetupFixture, case: str) -> None:
    link = setup_fixture.repo / "node_modules"
    if case == "relative":
        link.symlink_to("../ext/node_modules")
    elif case == "non_node_modules":
        other = setup_fixture.base / "other"
        other.mkdir()
        link.symlink_to(other)
    elif case == "missing_parent":
        link.symlink_to(setup_fixture.base / "missing/node_modules")
    elif case == "chained":
        prefix = setup_fixture.base / "external-npm"
        real = setup_fixture.base / "real-modules"
        prefix.mkdir()
        real.mkdir()
        (prefix / "node_modules").symlink_to(real)
        link.symlink_to(prefix / "node_modules")
    else:
        link.symlink_to(link)

    result = setup_fixture.run()
    assert result.returncode == 1
    assert "could not infer the npm prefix" in result.stderr
    assert setup_fixture.npm_calls() == []


def test_installs_locally_without_prefix_or_symlink(setup_fixture: SetupFixture) -> None:
    result = setup_fixture.run()
    assert result.returncode == 0, result.stderr
    assert setup_fixture.npm_calls() == ["ci"]
    assert not (setup_fixture.repo / "node_modules").exists()
    assert setup_fixture.git_config("vir.nodeModules") == str(setup_fixture.repo / "node_modules")
