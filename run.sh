#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
if [[ ! -f private/benchmark.json || ! -f private/hidden.zip ]]; then
  echo "Missing private/benchmark.json or private/hidden.zip. Copy the prepared private data to this server."
  exit 1
fi
if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import fastapi, uvicorn' >/dev/null 2>&1; then
  if command -v uv >/dev/null 2>&1; then
    uv pip install --python .venv/bin/python -r requirements-server.txt
  else
    .venv/bin/python -m pip install -r requirements-server.txt
  fi
fi
echo "Workshop: http://127.0.0.1:${PORT:-8000} | Instructor: /admin"
echo "After startup, read your password in private/admin-token.txt. Ctrl+C stops the server."
exec .venv/bin/python -m uvicorn server.app:create_app --factory --host "${BIND_ADDRESS:-127.0.0.1}" --port "${PORT:-8000}"
