# vir

Generative art toolkit — a monorepo for `rainbow_smoke`, `grid_trees`, and related generative art systems.

## Setup

Requires [uv](https://docs.astral.sh/uv/). Node.js and npm are optional unless you commit active Markdown.

If the repository is in a cloud-synced folder, follow [Installing dependencies outside the repository](docs/external_dependencies.md) before running setup. It covers external Python and npm installations, local symbolic links, optional direnv configuration, editors and coding agents, and migrating an existing installation.

```sh
sh setup-dev.sh
```

This installs the Python development dependencies and points Git at the repo's versioned hook in [scripts/hooks/](scripts/hooks/) (run once after cloning — not needed on subsequent terminal sessions). Developers who never commit active Markdown do not need Node.js.

Before editing active Markdown for the first time, install [Node.js with npm](https://nodejs.org/) and run:

```sh
sh scripts/setup-markdown.sh
```

This installs the exact Prettier version recorded by the repository and records the Node executable and Prettier installation in local Git configuration. To install outside the repository, ensure `VIR_NPM_PREFIX` is set to a dedicated absolute directory every time you run this script; [direnv can load it automatically](docs/external_dependencies.md#optional-automatic-environment-loading-with-direnv). Setup creates an ignored `node_modules` symbolic link so the VS Code extension still discovers the pinned version. The hook then works from Git clients such as VS Code even when they do not inherit the repository's shell environment.

Active files are the files that Git does not ignore and that are not under `archives/` or `_vendor/` — exactly what Ruff, Prettier, and the pre-commit hook check. Active Markdown and active Python are its Markdown and Python subsets.

The hook always runs `git diff --cached --check`, checks staged active Python through Ruff, and invokes Prettier only when active Markdown is staged. Both formatters receive staged content directly via `git show`, so unstaged edits are never stashed or modified.

`uv run ...` needs no activated environment. It uses `UV_PROJECT_ENVIRONMENT` when set, otherwise `.venv`, which can be a symbolic link to an external environment. Activating is a convenience for interactive sessions:

```sh
source .venv/bin/activate
```

`uv` creates the environment as `.venv` inside the repository by default. The [external dependency setup](docs/external_dependencies.md) uses `UV_PROJECT_ENVIRONMENT` to create it outside the repository and adds a `.venv` symbolic link so later commands can find it without the variable.

When this repo is open as a VS Code workspace, the default interpreter location is `.venv` (configured in [`.vscode/settings.json`](.vscode/settings.json)), including when it is a symbolic link. VS Code activates the selected environment in new integrated terminals (`python.terminal.activateEnvironment` defaults to `true`). If you omit the link or VS Code has already selected another interpreter, choose the external environment with "Python: Select Interpreter".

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

**VS Code:** Install the recommended extensions (prompted on first open, or via the Extensions panel). The workspace settings select the project's `.venv` for [Jupytext Sync](https://github.com/caenrigen/vscode-jupytext-sync) and enable Ruff formatting on notebook save. Jupytext Sync automatically synchronizes the pair when either file is saved. The `studio/` Ruff rules accommodate notebook conventions in the synchronized `.py` files.

**Daily workflow (VS Code):**

1. Open the `.ipynb`, or use **Jupytext: Open paired Notebook via Jupytext** from its `.py` file.
2. Run cells, iterate, and save the notebook. Ruff formats it before Jupytext Sync updates the `.py`.
3. Resolve any remaining Ruff diagnostics and commit the `.py`.

**Creating a new notebook:** create a `.py` file under `studio/` with percent-format cell markers, then open it using the workflow above:

```python
# %% [markdown]
# # My Notebook Title

# %%
import numpy as np
```

**Starting from an existing `.ipynb`:** save it in VS Code to generate its matching `.py` using the repository's pairing configuration. To create the pair from the command line, run this from the repository root:

```sh
uv run jupytext --set-formats ipynb,py:percent studio/play/my_notebook.ipynb
```

**JupyterLab:**

```sh
uv run jupyter lab
```

Open a `.py` file in `studio/` with **Open With → Notebook**. Jupytext synchronizes the pair on save. This setup does not configure notebook formatting in JupyterLab; use the command-line steps below before committing.

**Command-line formatting and sync:** when editing outside the VS Code workflow, format the `.py` and sync it back to the notebook:

```sh
uv run ruff format studio/play/my_notebook.py
uv run jupytext --sync studio/play/my_notebook.py
```

**Archiving a notebook:**

```sh
uv run jupytext --to py:percent the_notebook.ipynb
# move resulting .py to archives/, commit it
```

## Tests

Tests live in `tests/`, mirroring the `src/vir/` structure. Run them via the poe tasks:

```sh
poe test        # fast — JIT disabled (NUMBA_DISABLE_JIT=1), use this for normal dev
poe test-jit    # JIT enabled — verifies numba kernels compile; slower
poe test-large  # adds -m large — runs large-data variants skipped by default
```

CI runs `poe test` then `poe test-jit` on every push and pull request.

## Structure

```
src/vir/        # core library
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
