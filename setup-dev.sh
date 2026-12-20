#!/usr/bin/env sh
# Run once after cloning to install dependencies and configure git hooks.
# Requires uv: https://docs.astral.sh/uv/

set -eu

vir_repo_root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
cd "$vir_repo_root"

# Unset VIRTUAL_ENV so uv doesn't warn about a stale activated environment
# from a different project leaking in via the shell.
unset VIRTUAL_ENV

command -v uv >/dev/null 2>&1 || {
  echo "Error: uv is required but not installed." >&2
  echo "Install from: https://docs.astral.sh/uv/" >&2
  exit 1
}

vir_default_venv="$vir_repo_root/.venv"

vir_trim_slashes() {
  vir_raw=$1
  while [ "$vir_raw" != / ] && [ "${vir_raw%/}" != "$vir_raw" ]; do
    vir_raw=${vir_raw%/}
  done
  printf '%s\n' "$vir_raw"
}

vir_is_reserved_dir() {
  [ "$1" = / ] || [ "$1" = "$vir_repo_root" ]
}

vir_is_under_default_venv() {
  case "$1" in
    "$vir_default_venv"/*) return 0 ;;
    *) return 1 ;;
  esac
}

vir_resolve_env_path() {
  vir_trimmed=$(vir_trim_slashes "$1")
  case "$vir_trimmed" in
    /*) ;;
    *) return 1 ;;
  esac
  if [ "$vir_trimmed" = / ]; then
    printf '/\n'
    return 0
  fi
  vir_parent_dir=$(dirname -- "$vir_trimmed")
  vir_leaf=$(basename -- "$vir_trimmed")
  case "$vir_leaf" in
    .|..) return 1 ;;
  esac
  vir_resolved_parent=$(CDPATH= cd -P -- "$vir_parent_dir" 2>/dev/null && pwd -P) || return 1
  if [ "$vir_resolved_parent" = / ]; then
    printf '/%s\n' "$vir_leaf"
  else
    printf '%s/%s\n' "$vir_resolved_parent" "$vir_leaf"
  fi
}

vir_resolve_existing_parent() {
  vir_trimmed=$(vir_trim_slashes "$1")
  case "$vir_trimmed" in
    /*) ;;
    *) return 1 ;;
  esac
  if [ "$vir_trimmed" = / ]; then
    printf '/\n'
    return 0
  fi
  vir_parent_dir=$(dirname -- "$vir_trimmed")
  vir_leaf=$(basename -- "$vir_trimmed")
  case "$vir_leaf" in
    .|..) return 1 ;;
  esac
  vir_suffix="/$vir_leaf"
  vir_probe=$vir_parent_dir
  while [ ! -e "$vir_probe" ] && [ ! -L "$vir_probe" ]; do
    vir_part=$(basename -- "$vir_probe")
    case "$vir_part" in
      .|..) return 1 ;;
    esac
    vir_suffix="/$vir_part$vir_suffix"
    vir_probe=$(dirname -- "$vir_probe")
  done
  [ -d "$vir_probe" ] || return 1
  vir_resolved_base=$(CDPATH= cd -P -- "$vir_probe" 2>/dev/null && pwd -P) || return 1
  if [ "$vir_resolved_base" = / ]; then
    printf '%s\n' "$vir_suffix"
  else
    printf '%s%s\n' "$vir_resolved_base" "$vir_suffix"
  fi
}

vir_explicit_env=${UV_PROJECT_ENVIRONMENT:-}
if [ -n "$vir_explicit_env" ]; then
  vir_trimmed_explicit=$(vir_trim_slashes "$vir_explicit_env")
  if [ "$vir_trimmed_explicit" = .venv ] || [ "$vir_trimmed_explicit" = ./.venv ]; then
    vir_explicit_env=
  elif vir_resolved_check=$(vir_resolve_env_path "$vir_trimmed_explicit") && [ "$vir_resolved_check" = "$vir_default_venv" ]; then
    vir_explicit_env=
  fi
fi

vir_target_env=$vir_explicit_env
if [ -z "$vir_target_env" ] && [ -L .venv ]; then
  vir_target_env=$(vir_resolve_env_path "$(readlink .venv)") || vir_target_env=
  if [ -z "$vir_target_env" ] || [ -L "$vir_target_env" ] || vir_is_reserved_dir "$vir_target_env" || vir_is_under_default_venv "$vir_target_env"; then
    echo "Error: could not infer UV_PROJECT_ENVIRONMENT from the .venv link." >&2
    echo "Set UV_PROJECT_ENVIRONMENT to its existing path and rerun setup." >&2
    exit 1
  fi
fi

if [ -n "$vir_target_env" ]; then
  vir_trimmed_env=$(vir_trim_slashes "$vir_target_env")
  case "$vir_trimmed_env" in
    /*) ;;
    *)
      echo "Error: UV_PROJECT_ENVIRONMENT must be an absolute path." >&2
      exit 1
      ;;
  esac
  if vir_is_reserved_dir "$vir_trimmed_env" || vir_is_under_default_venv "$vir_trimmed_env"; then
    echo "Error: use a dedicated external directory for UV_PROJECT_ENVIRONMENT." >&2
    exit 1
  fi
  if [ -e .venv ] && [ ! -L .venv ]; then
    echo "Error: $vir_repo_root/.venv exists and is not a symbolic link." >&2
    echo "Move it aside before selecting an external environment." >&2
    exit 1
  fi

  vir_resolved_env=$(vir_resolve_existing_parent "$vir_trimmed_env") || {
    echo "Error: use a dedicated external directory for UV_PROJECT_ENVIRONMENT." >&2
    exit 1
  }
  if vir_is_reserved_dir "$vir_resolved_env" || [ "$vir_resolved_env" = "$vir_default_venv" ] || vir_is_under_default_venv "$vir_resolved_env"; then
    echo "Error: use a dedicated external directory for UV_PROJECT_ENVIRONMENT." >&2
    exit 1
  fi
  if [ -L "$vir_resolved_env" ]; then
    echo "Error: external virtual environment is a symbolic link. Review that link before changing it." >&2
    exit 1
  fi
  if [ -e "$vir_resolved_env" ] && [ ! -d "$vir_resolved_env" ]; then
    echo "Error: UV_PROJECT_ENVIRONMENT must be a directory path." >&2
    exit 1
  fi
  if [ -n "$vir_explicit_env" ] && [ -L .venv ]; then
    vir_existing_target=$(vir_trim_slashes "$(readlink .venv)")
    vir_existing_env=$(vir_resolve_existing_parent "$vir_existing_target") || vir_existing_env=
    if [ "$vir_existing_target" != "$vir_resolved_env" ] && [ "$vir_existing_env" != "$vir_resolved_env" ]; then
      echo "Error: .venv points to a different virtual environment. Review and remove that link before changing it." >&2
      exit 1
    fi
  fi

  mkdir -p "$(dirname -- "$vir_resolved_env")"
  echo "Setting up dev environment..."
  export UV_PROJECT_ENVIRONMENT="$vir_resolved_env"
  uv sync
  if [ ! -L .venv ]; then
    ln -s "$vir_resolved_env" .venv
  fi
else
  echo "Setting up dev environment..."
  unset UV_PROJECT_ENVIRONMENT
  uv sync
fi

echo "Configuring git hooks path..."
# Point git at the versioned hooks directory so updates to the hook propagate
# on `git pull` without anyone needing to re-run this script.
git config core.hooksPath scripts/hooks
chmod +x scripts/hooks/pre-commit
chmod +x scripts/run-prettier

echo "Done. Git hooks installed."
echo "For JSON/YAML and other Prettier files, run 'scripts/setup-prettier.sh'."
