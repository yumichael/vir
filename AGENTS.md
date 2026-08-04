# AGENTS.md

Guidance for Claude Code, Codex, and other coding agents working in this repository.

This file is the single source of truth for agent instructions. `CLAUDE.md` only points here, so add or change instructions in this file and leave `CLAUDE.md` as a pointer rather than duplicating content into it.

## Project Overview

Tori is a Python 3.12 generative art toolkit. The core library lives in `src/tori/`, exploratory notebook-style scripts live in `studio/play/`, tests mirror the package structure under `tests/`, specifications and contributor documentation live in `docs/`, and `archives/` holds legacy reference code.

## Environment

Active Markdown means Markdown that is not excluded by `.prettierignore` or by `.gitignore`. It is exactly the Markdown that Prettier and the pre-commit hook check.

- Use `uv` for dependency management.
- Run `sh setup-dev.sh` once after cloning to install dependencies and configure the repo-managed git hook.
- Use `source .venv/bin/activate` for interactive terminal sessions.
- If the virtualenv is not active, prefer `uv run ...` for project commands.
- Node.js and npm are optional unless editing active Markdown; run `sh scripts/setup-markdown.sh` once before the first such edit to install the pinned Prettier dependency.
- `scripts/setup-markdown.sh` may install Prettier outside the repository when `TORI_NPM_PREFIX` is set; it creates an ignored `node_modules` symbolic link so editor integrations discover the pinned version.

## Common Commands

```sh
uv sync
uv run ruff format .
uv run ruff check .
npm run format:markdown
npm run check:markdown
uv run poe test
uv run poe test-jit
uv run poe test-large
```

Run tests through the Poe tasks rather than bare `pytest`; they set the intended environment, including `NUMBA_DISABLE_JIT=1` for the fast default test pass.

## Code Style

- Ruff is the source of truth for Python formatting and linting, and both are enforced by the pre-commit hook and by CI.
  - The formatter uses a 120-character line length, but lint rule `E501` is ignored, so long lines are not flagged.
  - The formatter preserves quote style; do not churn quotes unnecessarily.
  - Naming rules (`N`) are disabled: short math-style variable names such as `x`, `y`, `n`, and `dx` are intentional.
  - Docstring rules (`D`) are disabled: docstrings are not required unless they clarify non-obvious behavior.
- `archives/` is legacy/reference code and is excluded from linting and formatting; avoid cleanup there unless explicitly requested.
- `_vendor/` is excluded from Ruff; avoid editing vendored code unless the task specifically requires it.
- Prettier is the source of truth for active Markdown and is enforced by the pre-commit hook, not by CI; fix with `npm run format:markdown`.

## Specifications And Design Documents

- Keep each ordinary Markdown paragraph on one source line and rely on editor soft wrapping rather than arbitrary hard wrapping.
- Use `snake_case` filenames for new active repository-authored Markdown. Keep conventional fixed names such as `README.md`, `AGENTS.md`, and `CLAUDE.md`, and leave existing historical, vendored, or throwaway files unchanged unless renaming them serves a purpose beyond stylistic consistency.
- When multiple rules filter on the same coherent set of cases, define that concept once with a precise boundary and refer to the concept by name. Avoid repeating purportedly exhaustive lists at each use because the copies can drift.
  - Use judgment when introducing such abstractions: name stable concepts that improve reasoning and maintenance, not arbitrary or one-off collections that are clearer inline.
- Describe the current design directly. When a superseded draft introduced a misconception that no longer appears in the maintained text, remove the stale framing instead of preserving rebuttals, compatibility disclaimers, or contrasts with that nonexistent version.
- In Iris specifications and related design writing, refer to the postfix-negation symbol as `'`, not as a "prime"; use phrases such as "trailing `'`" or "a `'` chain" when prose needs a name.

## Notebooks

- `.ipynb` files are gitignored.
- Commit only Jupytext paired `.py` percent-format files; Jupytext pairs the two formats automatically.
- After editing or formatting a Jupytext-paired `.py` file under `studio/`, run `uv run jupytext --sync <path.py>` as the final notebook step.
- Notebook-style files in `studio/` intentionally use patterns such as `from tori.studio import *`, cell-separated imports, and bare display expressions; `pyproject.toml` carries matching per-file lint ignores.
- Editor-specific setup for VS Code and JupyterLab is documented in `README.md`.

## Tests

- Tests mirror the `src/tori/` structure under `tests/`. There is no test infrastructure for notebooks.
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

The hook first runs `git diff --cached --check`, then checks staged `.py` files outside `archives/` with `ruff format --check` and `ruff check`, and invokes the pinned Prettier installation recorded by `scripts/setup-markdown.sh` only when active Markdown is staged. Both formatters receive indexed content through `git show :<path>` and an stdin filename, so the hook checks precisely what will be committed without touching the working tree; unstaged edits are never stashed or modified.

**Why we don't use the pre-commit framework:** the framework stashes unstaged changes before running hooks (so hooks see only staged content), then restores them afterward. For a check-only hook like ours, the stash-restore round-trip adds risk with no benefit — if the process is killed mid-restore, edits are stranded in a patch file. The `git show` approach achieves the same accuracy without any working-tree involvement.
