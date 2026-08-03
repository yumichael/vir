# tori

Generative art toolkit — a monorepo for `rainbow_smoke`, `grid_trees`, and related generative art systems.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```sh
sh setup-dev.sh
```

This installs dependencies and points git at the repo's versioned hook in [scripts/hooks/](scripts/hooks/) (run once after cloning — not needed on subsequent terminal sessions). `uv` is the only global requirement; `ruff` runs through it.

The hook uses `uv run` internally, so it works regardless of whether the venv is activated when you commit. It runs `git diff --cached --check`, then checks staged Python content directly (via `git show`) without touching your working tree, so unstaged edits are never stashed.

The `.venv` environment must be active in any terminal session working with this repo (running scripts, tests, or CLI tools) for things to work correctly:

```sh
source .venv/bin/activate
```

When this repo is open as a VS Code workspace, VS Code handles this automatically — it activates `.venv` in new integrated terminals (`python.terminal.activateEnvironment` defaults to `true`) and uses `.venv/bin/python` as the interpreter (configured in `.vscode/settings.json`).

VS Code is optional. Shared text conventions live in [`.editorconfig`](.editorconfig), which most editors support directly or through a plugin. Ruff remains the source of truth for Python formatting and linting; configure your editor to use Ruff, or run it through `uv` before committing.

- **git diff --cached --check** — rejects whitespace errors in staged changes.
- **ruff format --check** / **ruff check** — rejects commits with unformatted or unlinted Python files outside `archives/`.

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
