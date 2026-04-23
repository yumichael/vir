#!/usr/bin/env sh
# Run once after cloning to install git hooks and filters.
# Requires uv: https://docs.astral.sh/uv/

set -e

# Unset VIRTUAL_ENV so uv doesn't warn about a stale activated environment
# from a different project leaking in via the shell.
unset VIRTUAL_ENV

command -v uv >/dev/null 2>&1 || {
  echo "Error: uv is required but not installed."
  echo "Install from: https://docs.astral.sh/uv/"
  exit 1
}

echo "Setting up dev environment..."
uv sync --extra dev

echo "Installing pre-commit hooks..."
# Write the hook directly using `uv run` rather than `pre-commit install`.
# This avoids the need for pre-commit to be on PATH or the venv to be activated
# when git invokes the hook.
mkdir -p .git/hooks
cat > .git/hooks/pre-commit << 'EOF'
#!/usr/bin/env sh
unset VIRTUAL_ENV
uv run python -m pre_commit run --hook-stage pre-commit
EOF
chmod +x .git/hooks/pre-commit

echo "Done. Git hooks installed."
