# AGENTS.md

Guidance for Codex and other coding agents working in this repository.

- When changing AI-agent instructions in either `AGENTS.md` or `CLAUDE.md`, review and update the other file in the
  same change so their shared guidance stays synchronized.

## Project Overview

Tori is a Python 3.12 generative art toolkit. The core library lives in `src/tori/`, exploratory notebook-style scripts live in `studio/play/`, and tests mirror the package structure under `tests/`.

## Environment

- Use `uv` for dependency management.
- Run `sh setup-dev.sh` once after cloning to install dependencies and configure the repo-managed git hook.
- Use `source .venv/bin/activate` for interactive terminal sessions.
- If the virtualenv is not active, prefer `uv run ...` for project commands.

## Common Commands

```sh
uv sync
uv run ruff format .
uv run ruff check .
uv run poe test
uv run poe test-jit
uv run poe test-large
```

Run tests through the Poe tasks rather than bare `pytest`; they set the intended environment, including `NUMBA_DISABLE_JIT=1` for the fast default test pass.

## Code Style

- Ruff is the source of truth for formatting and linting.
- Line length is 120 characters.
- The formatter preserves quote style; do not churn quotes unnecessarily.
- Short math-style variable names such as `x`, `y`, `n`, and `dx` are intentional.
- Docstrings are not required unless they clarify non-obvious behavior.
- `archives/` is legacy/reference code and is excluded from linting and formatting; avoid cleanup there unless explicitly requested.
- `_vendor/` is excluded from Ruff; avoid editing vendored code unless the task specifically requires it.

## Specifications And Design Documents

- Keep each ordinary Markdown paragraph on one source line and rely on editor soft wrapping rather than arbitrary hard wrapping.
- Use `snake_case` filenames for new active repository-authored Markdown. Keep conventional fixed names such as
  `README.md`, `AGENTS.md`, and `CLAUDE.md`, and leave existing historical, vendored, or throwaway files unchanged
  unless renaming them serves a purpose beyond stylistic consistency.
- When multiple rules filter on the same coherent set of cases, define that concept once with a precise boundary and
  refer to the concept by name. Avoid repeating purportedly exhaustive lists at each use because the copies can drift.
- Use judgment when introducing such abstractions: name stable concepts that improve reasoning and maintenance, not
  arbitrary or one-off collections that are clearer inline.
- Describe the current design directly. When a superseded draft introduced a misconception that no longer appears in
  the maintained text, remove the stale framing instead of preserving rebuttals, compatibility disclaimers, or
  contrasts with that nonexistent version.
- In Iris specifications and related design writing, refer to the postfix-negation symbol as `'`, not as a "prime";
  use phrases such as "trailing `'`" or "a `'` chain" when prose needs a name.

## Notebooks

- `.ipynb` files are gitignored.
- Commit only Jupytext paired `.py` percent-format files.
- After editing or formatting a Jupytext-paired `.py` file under `studio/`, run
  `uv run jupytext --sync <path.py>` as the final notebook step.
- Notebook-style files in `studio/` intentionally use patterns such as `from tori.studio import *`, cell-separated imports, and bare display expressions.

## Tests

- Use focused tests for narrow changes and broaden coverage when touching shared structures, algorithms, or public workflow.
- Fast default test command: `uv run poe test`.
- JIT verification: `uv run poe test-jit`.
- Large-data variants: `uv run poe test-large`.

## Git And Hooks

The pre-commit hook is versioned at `scripts/hooks/pre-commit` and activated by `setup-dev.sh` via:

```sh
git config core.hooksPath scripts/hooks
```

The hook first runs `git diff --cached --check`, then checks staged Python content with Ruff using `git show :<path>` and `--stdin-filename`, so it does not stash or modify unstaged working tree edits.
