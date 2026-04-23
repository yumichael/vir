# CLAUDE.md

Generative art toolkit. Core library in `src/tori/`, working notebooks in `studio/play/`.

## Tech stack

- Python 3.12 via `uv`
- Ruff for formatting (single quotes, 120-char lines) and linting
- Pytest for unit tests
- Jupytext for notebook/script pairing (`.py` percent-format ↔ `.ipynb`)
- Numpy, Pillow, matplotlib, numba as core deps

## Setup

```sh
sh setup-dev.sh   # installs deps, configures git hooks — run once after cloning
source .venv/bin/activate
```

## Notebooks

`.ipynb` files are gitignored. Only `.py` percent-format files are committed. Jupytext pairs them automatically. See README for editor-specific setup (VS Code or JupyterLab).

## Code style

- Ruff format enforced by pre-commit hook and CI — fix with `uv run ruff format .`
- Math-style short variable names (`x`, `y`, `n`, `dx`) are intentional — naming rules are disabled
- No docstrings required
- `archives/` is excluded from all linting and formatting — treat as legacy, do not clean up

## Tests

```sh
uv run pytest
```

Tests mirror `src/tori/` structure under `tests/`. No test infrastructure for notebooks.

## Commit hygiene

Pre-commit hook checks staged `.py` files (outside `archives/`) with `ruff format --check` and `ruff check`. Both are also enforced in CI.
