# Resolve the optional npm tooling installation for Git hooks and local commands.
vir_node=${VIR_NODE:-}
if [ -z "$vir_node" ]; then
  vir_node=$(git config --local --get vir.nodeExecutable 2>/dev/null || true)
fi
if [ -z "$vir_node" ]; then
  vir_node=$(command -v node 2>/dev/null || true)
elif [[ "$vir_node" != */* ]]; then
  vir_node=$(command -v "$vir_node" 2>/dev/null || true)
fi

if [ -z "$vir_node" ] || [ ! -x "$vir_node" ]; then
  echo "Error: the configured Node.js executable is unavailable." >&2
  echo "Run 'scripts/setup-npm.sh' after installing Node.js and npm." >&2
  exit 1
fi

vir_node_modules=${VIR_NODE_MODULES:-}
if [ -z "$vir_node_modules" ] && [ -n "${VIR_NPM_PREFIX:-}" ]; then
  vir_node_modules="$VIR_NPM_PREFIX/node_modules"
fi
if [ -z "$vir_node_modules" ]; then
  vir_node_modules=$(git config --local --get vir.nodeModules 2>/dev/null || true)
fi
if [ -z "$vir_node_modules" ]; then
  vir_repo_root=$(git rev-parse --show-toplevel 2>/dev/null || pwd)
  vir_node_modules="$vir_repo_root/node_modules"
fi
