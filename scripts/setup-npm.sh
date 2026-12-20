#!/usr/bin/env sh
# Install the pinned npm development tools and record them for Git hooks.
# Requires Node.js and npm.

set -eu

vir_repo_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
cd "$vir_repo_root"

command -v node >/dev/null 2>&1 || {
  echo "Error: Node.js is required for the npm development tools." >&2
  echo "Install from: https://nodejs.org/" >&2
  exit 1
}

command -v npm >/dev/null 2>&1 || {
  echo "Error: npm is required for the npm development tools." >&2
  echo "Install Node.js from: https://nodejs.org/" >&2
  exit 1
}

vir_infer_prefix() {
  vir_target=$(readlink node_modules)
  vir_target=${vir_target%/}
  case "$vir_target" in
    /*/node_modules)
      # Resolve the parent so this also works when node_modules needs recreating.
      CDPATH= cd -P -- "${vir_target%node_modules}" 2>/dev/null && pwd -P
      ;;
  esac
}

vir_npm_prefix=${VIR_NPM_PREFIX:-}
if [ -z "$vir_npm_prefix" ] && [ -L node_modules ]; then
  vir_npm_prefix=$(vir_infer_prefix) || vir_npm_prefix=
  if [ -z "$vir_npm_prefix" ] || [ -L "$vir_npm_prefix/node_modules" ]; then
    echo "Error: could not infer the npm prefix from the node_modules link." >&2
    echo "Set VIR_NPM_PREFIX to the intended absolute installation path." >&2
    exit 1
  fi
fi

if [ -n "$vir_npm_prefix" ]; then
  case "$vir_npm_prefix" in
    /*) ;;
    *)
      echo "Error: VIR_NPM_PREFIX must be an absolute path." >&2
      exit 1
      ;;
  esac
  if [ "$vir_npm_prefix" = / ] || [ "$vir_npm_prefix" = "$vir_repo_root" ]; then
    echo "Error: use a dedicated external directory for VIR_NPM_PREFIX." >&2
    exit 1
  fi
  if [ -e node_modules ] && [ ! -L node_modules ]; then
    echo "Error: $vir_repo_root/node_modules exists and is not a symbolic link." >&2
    echo "Move it aside before using an external VIR_NPM_PREFIX." >&2
    exit 1
  fi

  mkdir -p "$vir_npm_prefix"
  vir_resolved_prefix=$(CDPATH= cd -P -- "$vir_npm_prefix" && pwd -P)
  if [ "$vir_resolved_prefix" = / ] || [ "$vir_resolved_prefix" = "$vir_repo_root" ]; then
    echo "Error: use a dedicated external directory for VIR_NPM_PREFIX." >&2
    exit 1
  fi
  vir_node_modules="$vir_resolved_prefix/node_modules"
  if [ -L "$vir_node_modules" ]; then
    echo "Error: external node_modules is a symbolic link. Review that link before changing it." >&2
    exit 1
  fi
  if [ -n "${VIR_NPM_PREFIX:-}" ] && [ -L node_modules ]; then
    vir_existing_target=$(readlink node_modules)
    vir_existing_prefix=$(vir_infer_prefix) || vir_existing_prefix=
    if [ "$vir_existing_target" != "$vir_node_modules" ] && [ "$vir_existing_prefix" != "$vir_resolved_prefix" ]; then
      echo "Error: node_modules points to a different installation. Review and remove that link before changing it." >&2
      exit 1
    fi
  fi

  echo "Installing npm development tools..."
  cp package.json package-lock.json "$vir_resolved_prefix/"
  npm ci --prefix "$vir_resolved_prefix"
  if [ ! -L node_modules ]; then
    ln -s "$vir_node_modules" node_modules
  fi
else
  echo "Installing npm development tools..."
  npm ci
  vir_node_modules="$vir_repo_root/node_modules"
fi

git config --local vir.nodeExecutable "$(command -v node)"
git config --local vir.nodeModules "$vir_node_modules"

echo "Done. Prettier and Markdown math checker installed."
