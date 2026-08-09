# tori

Generative art toolkit — a monorepo for `rainbow_smoke`, `grid_trees`, and related generative art systems.

## Setup

Requires [uv](https://docs.astral.sh/uv/). Node.js and npm are optional unless you commit active Markdown.

```sh
sh setup-dev.sh
```

This installs the Python development dependencies and points Git at the repo's versioned hook in [scripts/hooks/](scripts/hooks/) (run once after cloning — not needed on subsequent terminal sessions). Developers who never commit active Markdown do not need Node.js.

Before editing active Markdown for the first time, install [Node.js with npm](https://nodejs.org/) and run:

```sh
sh scripts/setup-markdown.sh
```

This installs the exact Prettier version recorded by the repository and records the Node executable and Prettier installation in local Git configuration. Set the optional `TORI_NPM_PREFIX` environment variable to a dedicated absolute directory before running it to keep the installed packages outside the repository; setup creates an ignored `node_modules` symbolic link so the VS Code extension still discovers the pinned version. The hook then works from Git clients such as VS Code even when they do not inherit the repository's shell environment.

Active files are the files that Git does not ignore and that are not under `archives/` or `_vendor/` — exactly what Ruff, Prettier, and the pre-commit hook check. Active Markdown and active Python are its Markdown and Python subsets.

The hook always runs `git diff --cached --check`, checks staged active Python through Ruff, and invokes Prettier only when active Markdown is staged. Both formatters receive staged content directly via `git show`, so unstaged edits are never stashed or modified.

`uv run ...` needs no activated environment and does not care where that environment lives, so it is the reliable way to run project commands. Activating is a convenience for interactive sessions:

```sh
source .venv/bin/activate
```

`uv` creates the environment as `.venv` inside the repository by default. Set the optional `UV_PROJECT_ENVIRONMENT` environment variable to an absolute path before running `sh setup-dev.sh` to keep it outside — worth doing when the working copy sits on a synced or shared drive, because a virtualenv records absolute paths and architecture-specific binaries and cannot be shared between machines.

When this repo is open as a VS Code workspace and the environment is the default `.venv`, VS Code activates it in new integrated terminals (`python.terminal.activateEnvironment` defaults to `true`) and uses `.venv/bin/python` as the interpreter (configured in [`.vscode/settings.json`](.vscode/settings.json)). With the environment outside the repository, choose it once with "Python: Select Interpreter" instead.

VS Code is optional. Ruff is the source of truth for Python formatting and linting. Prettier is the source of truth for active Markdown, using [`.prettierrc.mjs`](.prettierrc.mjs) and [`.prettierignore`](.prettierignore). The recommended VS Code extension is the workspace default for Markdown and discovers the exact version pinned in `package-lock.json` after the optional Markdown setup. Its bundled fallback may differ from that version and is not authoritative.

The hook runs three checks, each shown as the hook itself invokes it so you can reproduce a failure verbatim:

- `git diff --cached --check` — rejects whitespace errors in staged changes.
- `uv run ruff format --check` / `uv run ruff check` — rejects commits with unformatted or unlinted staged active Python.
- `scripts/run-prettier --check` — rejects commits with staged active Markdown that does not follow the repository configuration.

Format or check active Markdown from the command line with:

```sh
scripts/format-markdown
scripts/check-markdown
```

Both cover the whole repository and need nothing on `PATH`. For a single file, or for any other Prettier invocation, call `scripts/run-prettier` directly — it passes its arguments straight through to Prettier.

CI runs `scripts/check-markdown` on every push and pull request, so unformatted active Markdown fails the build even when the hook was skipped or the optional Markdown tooling was never installed locally.

## Notebooks

`.ipynb` files are gitignored. The `.py` percent-format file is the source of truth and the only thing committed. Jupytext pairs them — edits to either file sync to the other automatically.

**VS Code:** Install the recommended extensions (prompted on first open, or via the Extensions panel). The Jupytext extension renders `.py` files as live notebooks with full image/output display, and the Ruff extension formats each cell on save.

**JupyterLab:**

```sh
uv run jupyter lab
```

Open any `.py` file in `studio/` — Jupytext's server extension (installed with dev dependencies) renders it as a notebook and syncs changes back to `.py` on save. Format-on-save is not automatic; run `uv run ruff format <file>.py` before committing.

**Daily workflow:**

1. Open a `.py` notebook file in VS Code or JupyterLab.
2. Run cells, view outputs, iterate.
3. Commit the `.py`. The `.ipynb` stays local and git never sees it.

**Creating a new notebook:** create a `.py` file with a percent-format header:

```python
# %% [markdown]
# # My Notebook Title

# %%
import numpy as np
```

No pairing setup needed — commit the `.py` directly.

**Archiving a notebook:**

```sh
uv run jupytext --to py:percent the_notebook.ipynb
# move resulting .py to archives/, commit it
```

## Tests

Tests live in `tests/`, mirroring the `src/tori/` structure. Run them via the poe tasks:

```sh
poe test        # fast — JIT disabled (NUMBA_DISABLE_JIT=1), use this for normal dev
poe test-jit    # JIT enabled — verifies numba kernels compile; slower
poe test-large  # adds -m large — runs large-data variants skipped by default
```

CI runs `poe test` then `poe test-jit` on every push and pull request.

## Structure

```
src/tori/        # core library
  core/          # math, data structures, algorithms, color, random utilities
  framework/     # parameterization, search helpers
  systems/       # generative art systems (rainbow_smoke, grid_trees, …)
  io/            # notebook display and file I/O helpers
  ops/           # curation scripts
studio/          # working interface (play notebooks, systematic runs)
tests/           # unit tests
docs/            # specifications, public API contracts, and contributor documentation
archives/        # legacy / reference code
assets/          # saved media, possibly external sources
```
