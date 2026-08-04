#!/usr/bin/env sh
# Install the optional pinned Markdown formatter and record it for Git hooks.
# Requires Node.js and npm.

set -e

tori_repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$tori_repo_root"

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

if [ -n "${TORI_NPM_PREFIX:-}" ]; then
  case "$TORI_NPM_PREFIX" in
    /*) ;;
    *)
      echo "Error: TORI_NPM_PREFIX must be an absolute path."
      exit 1
      ;;
  esac

  mkdir -p "$TORI_NPM_PREFIX"
  cp package.json package-lock.json "$TORI_NPM_PREFIX/"
  npm ci --prefix "$TORI_NPM_PREFIX"
  tori_node_modules="$TORI_NPM_PREFIX/node_modules"

  if [ -L "$tori_repo_root/node_modules" ]; then
    unlink "$tori_repo_root/node_modules"
  elif [ -e "$tori_repo_root/node_modules" ]; then
    echo "Error: $tori_repo_root/node_modules exists and is not a symbolic link."
    echo "Move it aside before using an external TORI_NPM_PREFIX."
    exit 1
  fi
  ln -s "$tori_node_modules" "$tori_repo_root/node_modules"
else
  if [ -L "$tori_repo_root/node_modules" ]; then
    unlink "$tori_repo_root/node_modules"
  fi
  npm ci
  tori_node_modules="$tori_repo_root/node_modules"
fi

git config --local tori.nodeExecutable "$(command -v node)"
git config --local tori.nodeModules "$tori_node_modules"
chmod +x scripts/run-prettier

echo "Done. Markdown tooling installed."
