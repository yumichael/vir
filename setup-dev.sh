#!/usr/bin/env sh
# Run once after cloning to install git hooks and filters.
# Requires uv: https://docs.astral.sh/uv/

set -e

tori_repo_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$tori_repo_root"

# Unset VIRTUAL_ENV so uv doesn't warn about a stale activated environment
# from a different project leaking in via the shell.
unset VIRTUAL_ENV

command -v uv >/dev/null 2>&1 || {
  echo "Error: uv is required but not installed."
  echo "Install from: https://docs.astral.sh/uv/"
  exit 1
}

echo "Setting up dev environment..."
uv sync

echo "Configuring git hooks path..."
# Point git at the versioned hooks directory so updates to the hook propagate
# on `git pull` without anyone needing to re-run this script.
git config core.hooksPath scripts/hooks
chmod +x scripts/hooks/pre-commit
chmod +x scripts/run-prettier

echo "Done. Git hooks installed."
echo "Markdown tooling is optional; run 'sh scripts/setup-markdown.sh' before editing non-ignored Markdown."
