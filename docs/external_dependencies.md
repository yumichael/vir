# Installing dependencies outside the repository

Keep Python packages and optional npm tooling in directories outside your cloud sync service's folders. The repository can then contain the source and lockfiles while each machine has its own dependency installations. Git ignore rules do not control cloud syncing.

The commands below are for macOS and Linux shells, run from the repository root. They use `$HOME/.venvs/vir` for Python and `$HOME/.local/share/vir/npm` for npm. Choose absolute paths outside every synced folder, with a separate pair of directories for each checkout so dependency updates stay independent.

This setup leaves `.venv` and `node_modules` symbolic links in the repository. Check that your sync client does not follow those links and upload their targets; exclude the links in the sync client if needed. Both names are already ignored by Git.

## Initial setup

Install [uv](https://docs.astral.sh/uv/). Install [Node.js with npm](https://nodejs.org/) if you edit active Markdown or Prettier files, as defined in the [README](../README.md#setup).

These commands assume `.venv` and `node_modules` do not exist. For an existing installation, follow [Migrating an existing checkout](#migrating-an-existing-checkout) first. If the links already point to your intended installations, go to [Verify the setup](#verify-the-setup).

### Python

```sh
export UV_PROJECT_ENVIRONMENT="$HOME/.venvs/vir"
./setup-dev.sh
```

`setup-dev.sh` installs Python dependencies, including the rumdl Markdown formatter and linter, at the path selected by [`UV_PROJECT_ENVIRONMENT`](https://docs.astral.sh/uv/concepts/projects/config/#project-environment-path), creates an ignored `.venv` symbolic link so tools discover the environment at the usual repository path, and configures the repository's Git hook. Subsequent runs reuse that path from the existing `.venv` link; pass `UV_PROJECT_ENVIRONMENT` when creating the link. An existing local `.venv` directory or a link to another environment requires you to move or remove it before switching; setup preserves it.

### npm tooling (optional)

```sh
export VIR_NPM_PREFIX="$HOME/.local/share/vir/npm"
scripts/setup-npm.sh
```

The script copies `package.json` and `package-lock.json` to the external prefix, installs the pinned Prettier and Markdown math checker dependencies there with `npm ci`, and creates the `node_modules` link. It also records the Node executable and module directory in local Git configuration so checker and formatter commands and Git hooks can find them from GUI applications. Maintain the package manifests in the repository; the external copies are setup inputs.

The resulting links look like this on macOS:

```text
.venv -> /Users/you/.venvs/vir
node_modules -> /Users/you/.local/share/vir/npm/node_modules
```

## Later sessions and dependency updates

The `export` commands above apply to the current shell. In later sessions, `uv run ...` and `uv sync` find the external Python environment through `.venv` without activation or another export. If `UV_PROJECT_ENVIRONMENT` is set, it takes precedence over the link, so keep it pointed at the same environment or unset it.

Run normal project commands as usual:

```sh
uv sync
uv run poe test
scripts/format-markdown
scripts/check-markdown
scripts/run-prettier --check-repo
```

rumdl uses the Python environment and updates through `uv sync`. The math checker and Prettier commands use the saved npm installation. After `package-lock.json` changes, rerun the setup script to install the pinned versions:

```sh
scripts/setup-npm.sh
```

The setup script derives the npm prefix from the existing `node_modules` link. Pass `VIR_NPM_PREFIX` explicitly when creating the link. An existing local `node_modules` directory or a link to another installation requires you to move or remove it before switching; setup preserves it.

## Optional automatic environment loading with direnv

[Direnv](https://direnv.net/) makes installed commands such as `python`, `rumdl`, and `prettier` available directly in hooked shells. The repository's `.envrc` adds `.venv/bin` and `node_modules/.bin` to `PATH` when those installations are present and sets `VIRTUAL_ENV` to the repository's `.venv`. These paths work for both local installations and symbolic links. Direnv restores the previous environment when you leave the checkout.

Install direnv and [hook it into your shell](https://direnv.net/docs/hook.html). For zsh, add this to the end of `~/.zshrc`, then restart the shell:

```sh
eval "$(direnv hook zsh)"
```

After reviewing the repository's `.envrc`, enable it from the repository root:

```sh
direnv allow .
```

Automatic loading depends on the shell hook running. GUI applications and noninteractive tool shells can use the symbolic links, saved formatter paths, and `uv run ...` directly. To load `.envrc` for a single command, use [`direnv exec`](https://direnv.net/man/direnv.1.html#commands):

```sh
direnv exec . python --version
```

## Editors and coding agents

VS Code's workspace configuration points at `.venv`, so the Python link preserves that location. If VS Code has already selected a different interpreter, use "Python: Select Interpreter" and choose the external environment's `bin/python`. The `node_modules` link lets the Prettier extension discover the installed version.

With the Python link in place, coding agents can use `uv run ...` without extra environment settings. If you prefer to omit the link, set `UV_PROJECT_ENVIRONMENT` in every terminal or tool that runs uv, including Git clients, select the external interpreter explicitly in your editor, and override VS Code's `jupytextSync.pythonExecutable` with the external environment's `bin/python`. Keep this variable scoped to this project rather than exporting one shared environment for all projects.

For Claude Code, merge this into the repository's `.claude/settings.local.json`, which is already ignored by Git:

```json
{
  "env": {
    "UV_PROJECT_ENVIRONMENT": "/Users/you/.venvs/vir"
  }
}
```

For Codex, the equivalent in the repository's `.codex/config.toml` is:

```toml
[shell_environment_policy.set]
UV_PROJECT_ENVIRONMENT = "/Users/you/.venvs/vir"
```

Use your actual absolute path in these configuration files. Codex loads project configuration for trusted repositories; see its [configuration locations](https://learn.chatgpt.com/docs/config-file/config-basic) and [shell environment policy](https://learn.chatgpt.com/docs/config-file/config-advanced#shell-environment-policy). Its project config is not ignored by this repository, so use a personal Git exclude if you add machine-specific paths there. These settings are optional when `.venv` already links to the desired environment.

## Migrating an existing checkout

1. Stop Python processes and notebook kernels using the current environment, and deactivate it in any active terminal.
2. Inspect `.venv` and `node_modules` with `ls -ld .venv node_modules`. Keep links that already point to the intended external installations. For real directories inside the checkout, move them to a temporary backup location outside the synced folder before creating the external installations. Renaming them within the repository would leave their contents in the sync service's scope.
3. Follow the initial setup for the dependencies you are relocating. Recreate the Python environment at its final path: [virtual environments contain absolute interpreter paths and should be recreated after relocation](https://docs.python.org/3.15/library/venv.html#how-venvs-work). The moved directory is a backup, not the new working environment. When replacing an old symbolic link, remove only the link before creating its replacement.
4. Verify the new installations, reselect the Python interpreter in your editor if necessary, and remove the old backups when no longer needed.

Repeat setup on each machine and recreate the links for that machine's paths. Local Git configuration and ignored links are not supplied by a fresh clone; rerun setup after cloning or if the recorded Node installation moves.

## Verify the setup

Check Python discovery without the environment variables used during setup:

```sh
ls -ld .venv
env -u UV_PROJECT_ENVIRONMENT -u VIRTUAL_ENV uv run --no-sync python -c 'from pathlib import Path; import sys; print(Path(sys.prefix).resolve())'
```

The resolved path should be your external environment directory. If you intentionally omitted `.venv`, run the Python command with `UV_PROJECT_ENVIRONMENT` set instead of clearing it.

If you installed the npm tooling, check the link, saved paths, math checker, and formatter:

```sh
ls -ld node_modules
git config --local --get vir.nodeExecutable
git config --local --get vir.nodeModules
env -u VIR_NPM_PREFIX -u VIR_NODE_MODULES -u VIR_NODE scripts/run-prettier --version
scripts/check-markdown-math
scripts/run-prettier --check-repo
```

The module directory should be outside the synced checkout, and the formatter version should match `package.json`. These checks confirm tool discovery; use your sync client's activity or web interface to confirm that dependency contents are not being uploaded.

If you use direnv, check which configuration is loaded and compare command discovery in the current shell with explicit loading:

```sh
direnv status
command -v python
direnv exec . python -c 'from pathlib import Path; import sys; print(Path(sys.prefix).resolve())'
```

The last command should print the external environment path. If plain `python` resolves elsewhere, inspect `PATH` changes in your shell startup files; `uv run ...` still selects the project environment explicitly.
