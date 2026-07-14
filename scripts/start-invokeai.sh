#!/usr/bin/env bash
set -euo pipefail

invokeai_root="${INVOKEAI_ROOT:-/home/codex/workspace/invokeai}"
log_path="$invokeai_root/invokeai-web.log"

if pgrep -af "invokeai-web --root $invokeai_root" >/dev/null; then
  printf 'InvokeAI is already running\n'
else
  nohup "$invokeai_root/.venv/bin/invokeai-web" --root "$invokeai_root" \
    > "$log_path" 2>&1 < /dev/null &
fi

for _ in $(seq 1 45); do
  if curl -fsS "http://127.0.0.1:9090/app" >/dev/null; then
    ip="$(hostname -I | awk '{print $1}')"
    printf 'InvokeAI: http://%s:9090/app\n' "$ip"
    exit 0
  fi
  sleep 2
done

printf 'InvokeAI did not become ready. See %s\n' "$log_path" >&2
exit 1
