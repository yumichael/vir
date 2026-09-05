#!/usr/bin/env sh
# Install the optional pinned Markdown formatter and record it for Git hooks.
# Requires Node.js and npm.

set -e

vir_repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$vir_repo_root"

command -v node >/dev/null 2>&1 || {
  echo "Error: Node.js is required for the optional Markdown tooling."
  echo "Install from: https://nodejs.org/"
  exit 1
}

command -v npm >/dev/null 2>&1 || {
  echo "Error: npm is required for the optional Markdown tooling."
  echo "Install Node.js from: https://nodejs.org/"
  exit 1
}

echo "Installing Markdown tooling..."

if [ -n "${VIR_NPM_PREFIX:-}" ]; then
  case "$VIR_NPM_PREFIX" in
    /*) ;;
    *)
      echo "Error: VIR_NPM_PREFIX must be an absolute path."
      exit 1
      ;;
  esac

  mkdir -p "$VIR_NPM_PREFIX"
  cp package.json package-lock.json "$VIR_NPM_PREFIX/"
  npm ci --prefix "$VIR_NPM_PREFIX"
  vir_node_modules="$VIR_NPM_PREFIX/node_modules"

  if [ -L "$vir_repo_root/node_modules" ]; then
    unlink "$vir_repo_root/node_modules"
  elif [ -e "$vir_repo_root/node_modules" ]; then
    echo "Error: $vir_repo_root/node_modules exists and is not a symbolic link."
    echo "Move it aside before using an external VIR_NPM_PREFIX."
    exit 1
  fi
  ln -s "$vir_node_modules" "$vir_repo_root/node_modules"
else
  if [ -L "$vir_repo_root/node_modules" ]; then
    unlink "$vir_repo_root/node_modules"
  fi
  npm ci
  vir_node_modules="$vir_repo_root/node_modules"
fi

git config --local vir.nodeExecutable "$(command -v node)"
git config --local vir.nodeModules "$vir_node_modules"
chmod +x scripts/run-prettier

echo "Done. Markdown tooling installed."
