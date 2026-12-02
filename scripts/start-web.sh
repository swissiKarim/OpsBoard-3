#!/usr/bin/env bash
# Install dependencies into .deps/ if not already importable, then start uvicorn.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
DEPS="$ROOT/.deps"

# Add .deps to PYTHONPATH so uvicorn and app can import from it
export PYTHONPATH="$DEPS${PYTHONPATH:+:$PYTHONPATH}"

# Install deps only if fastapi is not already importable
if ! python3 -c "import fastapi" 2>/dev/null; then
    mkdir -p "$DEPS"
    python3 -m pip install -r "$ROOT/requirements.txt" --target "$DEPS" -q 2>/dev/null || true
fi

exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000
