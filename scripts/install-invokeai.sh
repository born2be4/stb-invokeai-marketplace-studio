#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
invokeai_root="${INVOKEAI_ROOT:-/home/codex/workspace/invokeai}"
invokeai_version="6.13.6"
uv_bin="${UV_BIN:-$HOME/.local/bin/uv}"

if [[ ! -x "$uv_bin" ]]; then
  printf 'uv is required at %s. Install it from https://docs.astral.sh/uv/\n' "$uv_bin" >&2
  exit 1
fi

mkdir -p "$invokeai_root"
"$uv_bin" venv --python 3.12 "$invokeai_root/.venv"
"$uv_bin" pip install "invokeai==$invokeai_version" \
  --python "$invokeai_root/.venv/bin/python" \
  --torch-backend "${TORCH_BACKEND:-cpu}"
"$uv_bin" pip install \
  "rembg==2.0.67" \
  "numpy==1.26.4" \
  "tifffile==2024.9.20" \
  --python "$invokeai_root/.venv/bin/python"

PYTHONPATH="$repo_root/src" "$invokeai_root/.venv/bin/python" \
  "$repo_root/scripts/setup_invokeai.py" patch

config_path="$invokeai_root/invokeai.yaml"
if [[ ! -f "$config_path" ]]; then
  printf 'schema_version: 4.0.3\nhost: 0.0.0.0\nport: 9090\n' > "$config_path"
fi

printf 'InvokeAI %s installed at %s\n' "$invokeai_version" "$invokeai_root"
printf 'Configure the provider in InvokeAI, then run scripts/start-invokeai.sh\n'
