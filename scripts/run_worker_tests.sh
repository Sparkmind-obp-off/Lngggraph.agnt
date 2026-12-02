#!/usr/bin/env bash
# Run integration tests against the ACTUAL local Python Worker runtime (workerd + Pyodide).
# Local only: uses .wrangler/ local D1 + local Workflows. No remote resources are touched.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
PORT="${PORT:-8787}"

if [ ! -f .dev.vars ]; then
  python3 -c "import secrets;print('AUTH_SIGNING_KEY='+secrets.token_hex(32));print('KILL_SWITCH=off')" > .dev.vars
  chmod 600 .dev.vars
fi

uv run pywrangler sync
uv run pywrangler d1 migrations apply DB --local

fuser -k "${PORT}/tcp" 2>/dev/null || true
uv run pywrangler dev --ip 127.0.0.1 --port "$PORT" > /tmp/orvethen-worker.log 2>&1 &
DEV_PID=$!
trap 'kill $DEV_PID 2>/dev/null || true; fuser -k ${PORT}/tcp 2>/dev/null || true' EXIT

for _ in $(seq 1 60); do
  curl -sf "http://127.0.0.1:${PORT}/health" >/dev/null && break
  sleep 3
done

WORKER_BASE_URL="http://127.0.0.1:${PORT}" uv run pytest -q tests/worker "$@"
