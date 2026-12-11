#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -x .venv/bin/python || ! -d web/node_modules ]]; then
  echo "Dependencies are missing. Run: uv sync --extra test --python 3.12 && (cd web && npm ci)" >&2
  exit 1
fi
if curl --max-time 1 -fsS http://127.0.0.1:8000/api/v1/health/live >/dev/null 2>&1 || curl --max-time 1 -fsS http://127.0.0.1:5173/ >/dev/null 2>&1; then
  echo "A project service is already running on port 8000 or 5173. Stop it before using start.sh." >&2
  exit 1
fi

api_pid=''
web_pid=''
cleanup() {
  trap - EXIT INT TERM
  [[ -n "$web_pid" ]] && kill -TERM -- "-$web_pid" 2>/dev/null || true
  [[ -n "$api_pid" ]] && kill -TERM -- "-$api_pid" 2>/dev/null || true
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

setsid .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 &
api_pid=$!
setsid npm --prefix web run dev -- --host 127.0.0.1 --port 5173 --strictPort &
web_pid=$!
echo "Policy & Contract Q&A: http://127.0.0.1:5173"
echo "API documentation: http://127.0.0.1:8000/docs"
echo "Press Ctrl+C to stop both services."
wait -n "$api_pid" "$web_pid"
