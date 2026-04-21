# tori

Generative art toolkit — a monorepo for `rainbow_smoke`, `grid_trees`, and related generative art systems.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```sh
sh setup-dev.sh
```

This installs dependencies and pre-commit hooks:

- **ruff format --check** / **ruff check** — rejects commits with unformatted or unlinted Python files outside `archives/`.

## Notebooks

Install the recommended VS Code extensions (prompted on first open, or via the Extensions panel).

`.ipynb` files are gitignored. The `.py` percent-format file is the source of truth and the only thing committed.

**Daily workflow:**

1. Open the `.py` file in VS Code — the Jupytext extension renders it as a live notebook with full image/output display.
2. Work normally: run cells, view images, iterate. Ruff formats each cell on save.
3. When done, commit the `.py`. The `.ipynb` (with outputs) stays local and git never sees it.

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

## Structure

```
src/tori/        # core library
  core/          # math, data structures, algorithms, color, random utilities
  framework/     # parameterization, search helpers
  systems/       # generative art systems (rainbow_smoke, grid_trees, …)
  io/            # notebook display and file I/O helpers
  ops/           # curation scripts
studio/          # working interface (play notebooks, systematic runs)
experiments/     # exploratory gen-art ideas
tests/           # unit tests
notes/           # benchmarks and scratch work
archives/        # legacy / reference code
assets/          # saved media, possibly external sources
```
