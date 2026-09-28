# AGENTS.md

Guidance for Claude Code, Codex, and other coding agents working in this repository.

This file is the single source of truth for agent instructions. `CLAUDE.md` only points here, so add or change instructions in this file and leave `CLAUDE.md` as a pointer rather than duplicating content into it.

## Project Overview

Vir is a Python 3.14 generative art toolkit. The core library lives in `src/vir/`, exploratory notebook-style scripts live in `studio/play/`, tests mirror the package structure under `tests/`, specifications and contributor documentation live in `docs/`, independent research projects live in `research/`, and `archives/` holds legacy reference code.

Research code follows the [research organization guidelines](research/README.md). Freeze only code directly under study or actively developed dependencies; import stable dependencies from their maintained location. Ideally, each experiment runner explicitly declares which files or packages its project copies. Use the current project environment and record it in research notes; do not freeze external dependencies or proactively repair research after shared interfaces change.

## Environment

Active files are the files that Git does not ignore and that are not under `archives/` or `_vendor/`. Ruff, rumdl, and Prettier select their supported file types from this set for the commit gate and CI. Active Markdown and active Python are its subsets defined in [README.md](README.md#setup), including Markdown variants and Python type stubs.

- Use `uv` for dependency management.
- Run `sh setup-dev.sh` once after cloning to install dependencies and configure the repo-managed git hook.
- Prefer `uv run ...` for project commands; it needs no activated environment and discovers it through `UV_PROJECT_ENVIRONMENT` or `.venv`, which may be a symbolic link.
- The project environment defaults to `.venv` in the repository and may be activated for interactive sessions; `UV_PROJECT_ENVIRONMENT` set to an absolute path relocates it outside.
- Node.js and npm are optional unless editing Prettier files as defined in [README.md](README.md#setup); run `sh scripts/setup-prettier.sh` once before the first such edit to install the pinned Prettier dependency.
- `scripts/setup-prettier.sh` may install Prettier outside the repository when `VIR_NPM_PREFIX` is set; it creates an ignored `node_modules` symbolic link so editor integrations discover the pinned version, and it records the interpreter and that install in local git config as `vir.nodeExecutable` and `vir.nodeModules`.
- Follow [external dependency setup](docs/external_dependencies.md), including its optional direnv workflow, for cloud-synced checkouts. Preserve existing external installation paths and links; ensure `VIR_NPM_PREFIX` is set to the existing prefix whenever rerunning Prettier setup.

## Common Commands

```sh
uv sync
uv run ruff format .
uv run ruff check .
scripts/format-markdown
scripts/check-markdown
scripts/run-prettier --write-repo
scripts/run-prettier --check-repo
uv run poe test
uv run poe test-jit
uv run poe test-large
uv run poe typecheck
uv run poe typecheck-staged
```

Run tests through the Poe tasks rather than bare `pytest`; they set the intended environment, including `NUMBA_DISABLE_JIT=1` for the fast default test pass.

## Code Style

- Ruff is the source of truth for Python formatting and linting, and both are enforced by the pre-commit hook and by CI.
- The inactive paths are declared in `[tool.ruff] exclude`, `.prettierignore`, and `.rumdl.toml`; these do not repeat `.gitignore`, which all three tools already read.
- `archives/` holds legacy/reference code and `_vendor/` holds vendored code; avoid cleanup or edits in either unless the task specifically requires it.
- rumdl is the source of truth for active Markdown formatting and linting, configured in `.rumdl.toml`; fix with `scripts/format-markdown` and resolve remaining diagnostics manually. Paragraph normalization automatically joins wrapped paragraph lines; use `1.` list markers because rumdl 0.2.66 can merge `1)`/`2)` list items during reflow.
- Prettier formats Prettier files using `.prettierrc.mjs` and `.prettierignore`; fix with `scripts/run-prettier --write-repo`. Its scope is shared by the bulk commands and hook through `scripts/run-prettier`. Both Markdown and Prettier checks are enforced by the commit hook and CI.

## Specifications And Design Documents

- Keep each ordinary Markdown paragraph on one source line and rely on editor soft wrapping rather than arbitrary hard wrapping.
- Use `snake_case` for the descriptive names of new active repository-authored Markdown files. Follow the [plan filename convention](docs/plans/README.md#convention) for implementation plans. Keep conventional fixed names such as `README.md`, `AGENTS.md`, and `CLAUDE.md`, and leave existing historical, vendored, or throwaway files unchanged unless renaming them serves a purpose beyond stylistic consistency.
- When multiple rules filter on the same coherent set of cases, define that concept once with a precise boundary and refer to the concept by name. Avoid repeating purportedly exhaustive lists at each use because the copies can drift.
  - Use judgment when introducing such abstractions: name stable concepts that improve reasoning and maintenance, not arbitrary or one-off collections that are clearer inline.
- Describe the current design directly. When a superseded draft introduced a misconception that no longer appears in the maintained text, remove the stale framing instead of preserving rebuttals, compatibility disclaimers, or contrasts with that nonexistent version.
- In Iris specifications and related design writing, refer to the postfix-negation symbol as `'`, not as a "prime"; use phrases such as "trailing `'`" or "a `'` chain" when prose needs a name.

## Type Checking

- basedpyright checks `src/`, `scripts/`, and `tests/` with the strongest diagnostic preset, `typeCheckingMode = "all"`. Existing errors are recorded in `.basedpyright/baseline.json`; new maintained modules are checked automatically. Notebooks, research, archives, and vendored code are outside the enforced scope.
- Maintained Python may import maintained modules, standard-library modules, installed dependencies in `uv.lock`, and code in `_vendor/` directories under `src/`. Vendored code must respect the same import boundary. The hook, local type checks, and CI enforce static imports independently of the baseline; keep runtime module loading within this boundary too.
- Run `uv run poe typecheck` after Python changes. The commit hook runs `uv run --no-sync python scripts/typecheck.py --staged` against an isolated index snapshot; CI uses the same configuration and locked checker.
- Annotate interfaces and ambiguous values while allowing local inference. Fix errors without weakening configuration, expanding exclusions or the baseline, or adding unjustified `Any`, casts, or ignores. Keep necessary dynamic-library exceptions narrow and explain them.
- Staged checks share a cache for successful type and import-boundary results. Unchanged maintained inputs, permitted vendored dependencies, environment, and indexed Python paths reuse both results; changes only to outside Python paths rerun the boundary check. Out-of-scope content edits reuse both results. The baseline guard still runs every time. Use `uv run poe typecheck-staged --no-cache` to force both checks. CI and working-file checks do not use this cache.
- Checks use baseline lock mode and reject additions through a structural multiset comparison against HEAD (locally) or the CI comparison revision. After fixing existing errors, regenerate the baseline, review the removals, and rerun the checker. Do not change the bootstrap fingerprint or comparison policy to bypass this guard. Do not treat a baseline-suppressed diagnostic as verified correctness.

## Notebooks

- `.ipynb` files are gitignored.
- Commit only Jupytext paired `.py` percent-format files; Jupytext pairs the two formats automatically.
- After editing or formatting a Jupytext-paired `.py` file under `studio/`, run `uv run jupytext --sync <path.py>` as the final notebook step.
- Notebook-style files in `studio/` intentionally use patterns such as `from vir.studio import *`, cell-separated imports, and bare display expressions; `pyproject.toml` carries matching per-file lint ignores.
- Editor-specific setup for VS Code and JupyterLab is documented in `README.md`.

## Tests

- Tests mirror the `src/vir/` structure under `tests/`. There is no test infrastructure for notebooks.
- Use focused tests for narrow changes and broaden coverage when touching shared structures, algorithms, or public workflow.
- Fast default test command: `uv run poe test`.
- JIT verification: `uv run poe test-jit`.
- Large-data variants: `uv run poe test-large`; tests marked `large` are skipped by default.
- CI runs `poe test` then `poe test-jit` in sequence, both with `-v`.

## Git And Hooks

The pre-commit hook is versioned at `scripts/hooks/pre-commit` and activated by `setup-dev.sh` via:

```sh
git config core.hooksPath scripts/hooks
```

Because the hook is versioned in the repository, updates to it propagate on `git pull` without anyone re-running setup.

The hook runs `git diff --cached --check`, checks staged active Python with `ruff format --check` and `ruff check`, checks staged active Markdown with rumdl, and checks staged Prettier files with Prettier. Prettier uses the installation recorded by `scripts/setup-prettier.sh`; rumdl is installed through uv development dependencies, with its exact version recorded in `uv.lock`. The checkers receive indexed content through `git show :<path>`; Ruff and Prettier also receive an stdin filename. `scripts/lint_staged_markdown.py` supplies rumdl with indexed Markdown content and file paths so relative links and heading anchors resolve against the index, including newly staged targets. Every commit checks those links throughout indexed active Markdown, even in unchanged documents or when only a link target is renamed or deleted. Other Markdown diagnostics block commits only in staged active files. Inactive files supply link targets without contributing diagnostics. Unstaged edits are never stashed or modified.

**Why we don't use the pre-commit framework:** the framework stashes unstaged changes before running hooks (so hooks see only staged content), then restores them afterward. For a check-only hook like ours, the stash-restore round-trip adds risk with no benefit — if the process is killed mid-restore, edits are stranded in a patch file. The `git show` approach achieves the same accuracy without any working-tree involvement.
