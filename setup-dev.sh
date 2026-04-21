#!/usr/bin/env sh
# Run once after cloning to install git hooks and filters.
# Requires uv: https://docs.astral.sh/uv/

set -e

command -v uv >/dev/null 2>&1 || {
  echo "Error: uv is required but not installed."
  echo "Install from: https://docs.astral.sh/uv/"
  exit 1
}

echo "Setting up dev environment..."
uv sync --extra dev

echo "Installing pre-commit hooks..."
uv run pre-commit install

echo "Done. Git hooks installed."
