# vir

Generative art toolkit — a monorepo for `rainbow_smoke`, `grid_trees`, and related generative art systems.

## Setup

Requires [uv](https://docs.astral.sh/uv/). Node.js (22.12 or newer) and npm are needed for the Markdown math checker and Prettier.

The project uses Python 3.15.2, pinned in `.python-version`. `uv sync` installs the matching interpreter and locked dependencies.

If the repository is in a cloud-synced folder, follow [Installing dependencies outside the repository](docs/external_dependencies.md) before running setup. It covers external Python and npm installations, local symbolic links, optional direnv configuration, editors and coding agents, and migrating an existing installation.

```sh
./setup-dev.sh
```

This installs the Python development dependencies, including Ruff, rumdl, and basedpyright, and points Git at the repo's versioned hook in [scripts/hooks/](scripts/hooks/). Run it once after cloning; use `uv sync` for later dependency updates. Python-only development needs only the uv environment.

Use `tmp/` for disposable local files. Directories named `tmp` or `throwaway` at any depth are ignored by Git and excluded from repository formatting, linting, and type checks; maintained Python cannot depend on their code.

Active files are the files that Git does not ignore and that are not under `archives/` or `_vendor/`. Each checker selects its file types from that set:

| Files                  | Formatter and checker                                                    |
| ---------------------- | ------------------------------------------------------------------------ |
| Python (`.py`, `.pyi`) | Ruff formatting and lint                                                 |
| Markdown files         | rumdl formatting and lint, math compatibility and KaTeX rendering checks |
| Prettier files         | Prettier formatting                                                      |

Markdown files use rumdl's native extensions: `.md`, `.markdown`, `.mdown`, `.mdwn`, `.mkd`, `.mkdn`, `.mdx`, `.qmd`, and `.rmd`. The hook, indexed link-target loading, and bulk checks cover this same set. rumdl automatically selects the MDX or Quarto flavor for the relevant extensions; embedded-language checking remains disabled.

Prettier files comprise JSON, JSONC, JSON5, YAML, VS Code workspace and snippet files, and the configuration filenames `.prettierrc`, `.babelrc`, `.stylelintrc`, and `.lintstagedrc`. The commit hook, CI, and repository-wide commands share the file-type selection in [scripts/run-prettier](scripts/run-prettier). Formatting web source and GraphQL with Prettier is opt-in.

Before editing active Markdown or Prettier files for the first time, install [Node.js with npm](https://nodejs.org/) and run:

```sh
scripts/setup-npm.sh
```

This installs the pinned Prettier and [markdown-math](https://github.com/yumichael/markdown-math) packages from `package-lock.json` and records the Node executable and npm installation in local Git configuration. The root npm override keeps the checker and the VS Code math plugin on the same KaTeX version. Rerun setup after dependency updates. To set up an [external installation](docs/external_dependencies.md#npm-tooling-optional), pass a dedicated absolute directory as `VIR_NPM_PREFIX`. Setup creates an ignored `node_modules` symbolic link so the VS Code extension discovers the same installation. Later setup runs reuse the installation through that link. Saved paths let the hook find both tools from Git clients that do not inherit the shell environment.

`uv run ...` needs no activated environment. It uses `UV_PROJECT_ENVIRONMENT` when set, otherwise `.venv`, which can be a symbolic link to an external environment. Activating is a convenience for interactive sessions:

```sh
source .venv/bin/activate
```

`uv` creates `.venv` inside the repository by default. The [external dependency setup](docs/external_dependencies.md) relocates it and adds a `.venv` symbolic link so later commands can find it without the variable. VS Code uses `.venv` for Python and `.venv/bin/rumdl` for Markdown; select the external interpreter with "Python: Select Interpreter" if VS Code has retained another selection.

VS Code workspace settings enable format on save with Ruff for Python, rumdl for Markdown, and Prettier for configuration language modes. Prettier uses [`.prettierrc.mjs`](.prettierrc.mjs) and [`.prettierignore`](.prettierignore). VS Code settings files are parsed as JSONC so comments and trailing commas are supported.

rumdl uses the repository's [`.rumdl.toml`](.rumdl.toml) for both formatting and linting. It follows rumdl's default rule set, including new default rules when the dependency is upgraded, and adds opt-in checks for table formatting, nested code fences, and heading-anchor collisions. Fenced code blocks may omit a language label. Structural repairs remain manual. Paragraph normalization (MD013) automatically joins wrapped source lines so each ordinary paragraph occupies one line. In rumdl 0.2.66, reflow can merge `1)`/`2)` numbered-list items; use `1.`/`2.` markers. Embedded-language formatters are not enabled for fenced code blocks.

Format or check active files from the repository with:

```sh
scripts/format-markdown
scripts/check-markdown
scripts/run-prettier --write-repo
scripts/run-prettier --check-repo
```

Follow the shared [Markdown math compatibility guide](https://github.com/yumichael/markdown-math/blob/main/GUIDE.md) when writing math. Both Markdown commands validate math compatibility and perform KaTeX rendering checks; fix math diagnostics manually. The Markdown commands accept specific paths, such as `scripts/format-markdown README.md`. `scripts/format-markdown` applies permitted fixes and exits with an error if any lint issues remain. To format a specific file with Prettier, pass its path explicitly, for example `scripts/run-prettier --write .vscode/settings.json` or `scripts/run-prettier --write path/to/index.html`. Use `--check` to check formatting.

The hook always runs `git diff --cached --check`, checks staged active Python through Ruff, staged active Markdown through rumdl and the math checker, and staged Prettier files through Prettier. Every commit also checks relative file links and heading anchors throughout indexed active Markdown, including unchanged documents and commits that only rename or delete a link target. Other Markdown diagnostics block commits only in staged active files. The Python Markdown runner sends staged active documents to the shared math CLI in one batch. The hook requires the optional npm setup only when active Markdown or Prettier files are staged. The checkers receive indexed content through `git show`, so unstaged edits are never stashed or modified. rumdl receives indexed link targets and Markdown headings; an untracked file or unstaged heading change cannot make a broken link pass. Inactive files remain available as link targets, but their own diagnostics do not block commits.

CI runs the Ruff checks, `scripts/check-markdown`, and `scripts/run-prettier --check-repo`, so formatting, lint, and math violations fail the build even when the hook was skipped. Invalid rumdl configuration also fails the gate.

To validate changes locally, use the command that corresponds to your workflow:

| Command                             | Scope                                                                                     |
| ----------------------------------- | ----------------------------------------------------------------------------------------- |
| `scripts/hooks/pre-commit`          | Preview the commit gate for staged changes.                                               |
| `scripts/check-pr`                  | Run the commit gate on a simulated merge of the current branch's HEAD into `origin/main`. |
| `scripts/check-ci`                  | Run the repository-wide CI hygiene checks on the current checkout.                        |
| `scripts/check-ci --with-tests`     | Include the fast test suite.                                                              |
| `scripts/check-ci --with-jit-tests` | Include both the fast and local JIT test suites.                                          |

`scripts/check-pr` accepts an optional target ref, uses committed content in a temporary checkout, and preserves the current branch, index, and working tree. Fetch the target branch first when you need its latest remote state. The command reuses the local project's installed dependencies, so set up dependencies for the PR before running it.

## Python type checking

This repository uses basedpyright with a strict configuration in `pyproject.toml`. The current `typeCheckingMode = "all"` is a starting point rather than a requirement to keep every diagnostic enabled: rules may be disabled when they cause more noise, boilerplate, or code distortion than value.

Runtime correctness, numerical behavior, performance, and clarity take priority over satisfying the typechecker. See [AGENTS.md](AGENTS.md#type-checking) for the detailed contributor guidelines.

Checks cover maintained Python in `src/`, `scripts/`, and `tests/`, including new modules automatically. Vendored code is excluded; notebooks, experimental projects, research projects, and archives are outside the enforced scope. NumPy shape/value validation and Numba compilation tests remain necessary.

An independent import-boundary check permits maintained Python to import other maintained modules, standard-library modules, and installed packages from the resolved dependencies in `uv.lock`. The repository-code exception is `_vendor/` directories anywhere under `src/`; their imports are checked against the same boundary. Static imports, including relative imports and imports in type stubs, cannot depend on other repository code. This check uses indexed content in the hook and working content locally and in CI. Runtime module loading must also respect this boundary; the static check does not resolve arbitrary runtime paths.

```sh
uv run poe typecheck
uv run poe typecheck-staged
```

The first command checks working files. The second checks all maintained modules from a temporary snapshot of the Git index, including the indexed configuration and lockfile. It never stages, stashes, or modifies working files. Installed dependencies are exposed without editable `vir` imports or `.pth` search paths, so unstaged local modules cannot satisfy snapshot imports. The installed basedpyright version must match the indexed lockfile; run `uv sync --locked` after dependency changes. The commit hook runs this staged check on every commit, and CI checks the checkout with the same configuration and locked checker.

Successful staged type and import-boundary checks share one cache record in the system temporary directory, one dependency fingerprint, and one Git index listing. Indexed inputs cover maintained Python and its permitted vendored dependencies, configuration, typing metadata and the lockfile. The key also includes the runner, Python and environment settings, and installed-file metadata. A second fingerprint covers indexed Python paths throughout the repository. Unchanged fingerprints reuse both results; changes only to outside Python paths rerun the boundary check and retain the type result if it passes. Unrelated research, notebook, archive, `throwaway/`, and `tmp/` content edits reuse both results. Changed maintained inputs or dependencies require both checks. CI and working-file checks remain fresh; use `uv run poe typecheck-staged --no-cache` to force both checks without reading or updating the cache.

All maintained Python must pass with zero diagnostics under the repository's intentionally chosen configuration. The runner rejects diagnostic baseline files and configuration, including before staged cache reuse. Checks use baseline lock mode to prevent automatic suppression updates.

In VS Code, install the recommended basedpyright extension and select the project interpreter. Pylance provides completions, navigation, and hover information; basedpyright provides type diagnostics using the version installed in that environment. Reload the VS Code window after installing the extension. Editor diagnostics apply to working files, while the hook applies to indexed files.

## Notebooks

Keep your working notebooks in your own subdirectory of `studio/`. Organize them to suit your workflow and use input and output paths that work on your machine. The examples below use `studio/yumichael/`.

`.ipynb` files are gitignored. The `.py` percent-format file is the source of truth and the only thing committed. Jupytext pairs them — edits to either file sync to the other automatically.

**VS Code:** Install the recommended extensions (prompted on first open, or via the Extensions panel). The workspace settings select the project's `.venv` for [Jupytext Sync](https://github.com/caenrigen/vscode-jupytext-sync) and enable Ruff formatting on notebook save. Jupytext Sync automatically synchronizes the pair when either file is saved. The `studio/` Ruff rules accommodate notebook conventions in the synchronized `.py` files.

**Daily workflow (VS Code):**

1. Open the `.ipynb`, or use **Jupytext: Open paired Notebook via Jupytext** from its `.py` file.
2. Run cells, iterate, and save the notebook. Ruff formats it before Jupytext Sync updates the `.py`.
3. Resolve any remaining Ruff diagnostics and commit the `.py`.

**Creating a new notebook:** create a `.py` file in your studio subdirectory with percent-format cell markers, then open it using the workflow above:

```python
# %% [markdown]
# # My Notebook Title

# %%
import numpy as np
```

**Starting from an existing `.ipynb`:** save it in VS Code to generate its matching `.py` using the repository's pairing configuration. To create the pair from the command line, run this from the repository root:

```sh
uv run jupytext --set-formats ipynb,py:percent studio/yumichael/my_notebook.ipynb
```

**JupyterLab:**

```sh
uv run jupyter lab
```

Open a `.py` file in `studio/` with **Open With → Notebook**. Jupytext synchronizes the pair on save. This setup does not configure notebook formatting in JupyterLab; use the command-line steps below before committing.

**Command-line formatting and sync:** when editing outside the VS Code workflow, format the `.py` and sync it back to the notebook:

```sh
uv run ruff format studio/yumichael/my_notebook.py
uv run jupytext --sync studio/yumichael/my_notebook.py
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
poe test-jit    # JIT enabled — full suite across up to eight worker processes
poe test-jit-ci # JIT enabled — up to three workers for the hosted macOS runner
poe test-large  # adds -m large — runs large-data variants skipped by default
```

Automatic CI runs `poe test` and `poe test-jit-ci` as separate jobs on macOS ARM64 for pushes to `main` and pull requests targeting `main`.

For platform experiments, open **Actions → Platform Test → Run workflow** and select a branch, runner, and JIT mode (`both`, `enabled`, or `disabled`). Leave additional pytest arguments empty to run the standard suite, or supply arguments such as `-k "not golden"`, `--durations=0`, or a test path. Arguments are split using shell-style quoting without shell evaluation and appended to each selected Poe test command. For example, to run the JIT-enabled suite on Linux ARM64:

```sh
gh workflow run test-platform.yml -f runner=ubuntu-24.04-arm -f jit-mode=enabled -f pytest-args='--durations=0'
```

Platform Test runs independently of automatic CI and reports a separate check. Both workflows call the same test implementation in `.github/workflows/test.yml`.

`test-jit` groups cases by file and NumPy dtype parameters, retaining compilation reuse while dividing expensive files between workers. Each worker defaults to two Numba execution threads so parallel kernels execute concurrently. The same cases and assertions run as in serial mode; use `poe test-jit -n 0` for serial execution, live output/debugging, or `--golden-record`. Override the worker count with, for example, `poe test-jit -n 2`. The CI profile caps workers at three for GitHub's smaller `macos-26` runner. Compilation is reused in memory during a run, but the current kernels do not enable Numba's disk cache, so a new run compiles them again. See the [scheduling measurements](research/2026-10-03_jit_test_scheduling/README.md) for comparisons and CI validation limits.

Rainbow Smoke and Grid Trees have stored artwork baselines in both execution modes. See the [golden fixture guide](tests/golden_fixtures.md) for coverage, provenance, and intentional update instructions.

## Structure

```text
src/vir/         # maintained Python library
  core/          # math, data structures, algorithms, color, random utilities
  framework/     # parameters, search helpers, progress reporting
  systems/       # generative art systems and their runtime integration
  io/            # display and file I/O helpers
  ops/           # curation operations
  studio.py      # convenience imports for notebooks
studio/          # personal notebooks and art runs, organized by developer
experimental/    # active experimental algorithms and interactive explorers
scripts/         # environment setup, formatting, type checking, and Git hooks
tests/           # library and tooling tests

docs/            # specifications, API contracts, and contributor documentation
research/        # independent experiments, findings, and recorded evidence

assets/          # media and source assets
archives/        # historical and reference code
```

## Documentation

- [Color representations and conversions](docs/core/color.md)
- [Iris language, APIs, and implementation](docs/systems/iris/README.md)
- [Rainbow Smoke growth rules and implementations](docs/systems/rainbow_smoke.md)
- [Implementation plans](docs/plans/README.md)
- [Experimental projects](experimental/README.md)
- [Research investigations](research/README.md)
- [Repository storage policy](docs/repository_storage.md)
