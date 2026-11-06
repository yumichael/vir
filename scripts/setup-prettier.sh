#!/usr/bin/env sh
# Install the pinned Prettier formatter and record it for Git hooks.
# Requires Node.js and npm.

set -e

vir_repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$vir_repo_root"

command -v node >/dev/null 2>&1 || {
  echo "Error: Node.js is required for Prettier."
  echo "Install from: https://nodejs.org/"
  exit 1
}

command -v npm >/dev/null 2>&1 || {
  echo "Error: npm is required for Prettier."
  echo "Install Node.js from: https://nodejs.org/"
  exit 1
}

vir_npm_prefix=${VIR_NPM_PREFIX:-}
if [ -z "$vir_npm_prefix" ] && [ -L node_modules ]; then
  vir_target=$(readlink node_modules)
  case "$vir_target" in
    */node_modules)
      # Resolve the parent so this also works when node_modules needs recreating.
      vir_npm_prefix=$(CDPATH= cd -P -- "${vir_target%node_modules}" && pwd) || vir_npm_prefix=
      ;;
  esac
  if [ -z "$vir_npm_prefix" ] || [ -L "$vir_npm_prefix/node_modules" ]; then
    echo "Error: could not infer the npm prefix from the node_modules link." >&2
    echo "Set VIR_NPM_PREFIX to the intended absolute installation path." >&2
    exit 1
  fi
fi

echo "Installing Prettier..."

if [ -n "$vir_npm_prefix" ]; then
  case "$vir_npm_prefix" in
    /*) ;;
    *)
      echo "Error: VIR_NPM_PREFIX must be an absolute path."
      exit 1
      ;;
  esac

  mkdir -p "$vir_npm_prefix"
  cp package.json package-lock.json "$vir_npm_prefix/"
  npm ci --prefix "$vir_npm_prefix"
  vir_node_modules="$vir_npm_prefix/node_modules"

  if [ -n "${VIR_NPM_PREFIX:-}" ]; then
    if [ -L "$vir_repo_root/node_modules" ]; then
      unlink "$vir_repo_root/node_modules"
    elif [ -e "$vir_repo_root/node_modules" ]; then
      echo "Error: $vir_repo_root/node_modules exists and is not a symbolic link."
      echo "Move it aside before using an external VIR_NPM_PREFIX."
      exit 1
    fi
    ln -s "$vir_node_modules" "$vir_repo_root/node_modules"
  fi
else
  npm ci
  vir_node_modules="$vir_repo_root/node_modules"
fi

git config --local vir.nodeExecutable "$(command -v node)"
git config --local vir.nodeModules "$vir_node_modules"
chmod +x scripts/run-prettier

echo "Done. Prettier installed."
