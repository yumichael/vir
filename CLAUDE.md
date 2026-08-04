# CLAUDE.md

Generative art toolkit. Core library in `src/tori/`, working notebooks in `studio/play/`.

- When changing AI-agent instructions in either `AGENTS.md` or `CLAUDE.md`, review and update the other file in the same change so their shared guidance stays synchronized.

## Tech stack

- Python 3.12 via `uv`
- Ruff for formatting (single quotes, 120-char lines) and linting
- Prettier for active Markdown formatting
- Pytest for unit tests
- Jupytext for notebook/script pairing (`.py` percent-format ↔ `.ipynb`)
- Numpy, Pillow, matplotlib, numba as core deps

## Setup

```sh
sh setup-dev.sh   # installs deps, configures git hooks — run once after cloning
source .venv/bin/activate
```

Node.js and npm are optional unless editing non-ignored Markdown. Run `sh scripts/setup-markdown.sh` once before the first such edit; an external installation is exposed through an ignored `node_modules` symbolic link so editor integrations discover the pinned version.

## Notebooks

`.ipynb` files are gitignored. Only `.py` percent-format files are committed. Jupytext pairs them automatically. See README for editor-specific setup (VS Code or JupyterLab).

After editing or formatting a Jupytext-paired `.py` file under `studio/`, run `uv run jupytext --sync <path.py>` as the final notebook step.

## Code style

- Ruff formatting is enforced by the pre-commit hook and CI — fix with `uv run ruff format .`
- Prettier formatting is enforced for non-ignored Markdown by the pre-commit hook — fix with `npm run format:markdown`
- Math-style short variable names (`x`, `y`, `n`, `dx`) are intentional — naming rules are disabled
- No docstrings required
- `archives/` is excluded from all linting and formatting — treat as legacy, do not clean up

## Specifications and design documents

- Keep each ordinary Markdown paragraph on one source line and rely on editor soft wrapping rather than arbitrary hard wrapping.
- Use `snake_case` filenames for new active repository-authored Markdown. Keep conventional fixed names such as `README.md`, `AGENTS.md`, and `CLAUDE.md`, and leave existing historical, vendored, or throwaway files unchanged unless renaming them serves a purpose beyond stylistic consistency.
- When multiple rules filter on the same coherent set of cases, define that concept once with a precise boundary and refer to the concept by name. Avoid repeating purportedly exhaustive lists at each use because the copies can drift.
- Use judgment when introducing such abstractions: name stable concepts that improve reasoning and maintenance, not arbitrary or one-off collections that are clearer inline.
- Describe the current design directly. When a superseded draft introduced a misconception that no longer appears in the maintained text, remove the stale framing instead of preserving rebuttals, compatibility disclaimers, or contrasts with that nonexistent version.
- In Iris specifications and related design writing, refer to the postfix-negation symbol as `'`, not as a "prime"; use phrases such as "trailing `'`" or "a `'` chain" when prose needs a name.

## Tests

Run tests via the poe tasks, not bare pytest — they set the right env vars:

```sh
poe test        # fast (JIT disabled via NUMBA_DISABLE_JIT=1) — use this for normal dev
poe test-jit    # JIT enabled — verifies numba kernels compile; slower
poe test-large  # adds -m large — runs large-data variants skipped by default
```

CI runs `poe test` then `poe test-jit` in sequence (both with `-v`).

Tests mirror `src/tori/` structure under `tests/`. No test infrastructure for notebooks.

## Commit hygiene

The pre-commit hook runs `git diff --cached --check`, checks staged `.py` files outside `archives/` with `ruff format --check` and `ruff check`, and invokes the pinned Prettier installation recorded by `scripts/setup-markdown.sh` only when Markdown not excluded by `.prettierignore` or `.gitignore` is staged. Ruff checks are also enforced in CI.

The hook lives in [`scripts/hooks/pre-commit`](scripts/hooks/pre-commit) and is activated by `setup-dev.sh` via `git config core.hooksPath scripts/hooks`. This means the hook is versioned in the repo — updates propagate on `git pull` without anyone re-running setup.

The hook reads each staged Python or Markdown file through `git show :<path>` and pipes those exact bytes to Ruff or Prettier with the indexed path supplied as the stdin filename. This is intentional: it checks precisely what will be committed without touching the working tree, so unstaged edits are never stashed.

**Why we don't use the pre-commit framework:** the framework stashes unstaged changes before running hooks (so hooks see only staged content), then restores them afterward. For a check-only hook like ours, the stash-restore round-trip adds risk with no benefit — if the process is killed mid-restore, edits are stranded in a patch file. The `git show` approach achieves the same accuracy without any working-tree involvement.
