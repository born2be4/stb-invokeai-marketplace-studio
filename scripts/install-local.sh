#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
venv_path="${STB_VENV:-$repo_root/.venv}"

python3 -m venv "$venv_path"
"$venv_path/bin/python" -m pip install --upgrade pip
"$venv_path/bin/pip" install -e "$repo_root[subject]"

printf 'STB installed at %s\n' "$venv_path"
printf 'Run: %s/bin/stb-studio --help\n' "$venv_path"
