#!/usr/bin/env bash
# Install dependencies into .deps/ if fastapi is not importable, then start uvicorn.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Install deps into .deps/ so they are always importable regardless of PYTHONNOUSERSITE
python3 -c "import fastapi" 2>/dev/null || \
    python3 -m pip install -r "$ROOT/requirements.txt" --target "$ROOT/.deps" -q

export PYTHONPATH="$ROOT/.deps${PYTHONPATH:+:$PYTHONPATH}"

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
