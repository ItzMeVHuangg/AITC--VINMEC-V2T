#!/bin/bash
# Dev setup (Git Bash / Linux / macOS): Python 3.12 venv + requirements, .env, and the web frontend build.
set -e
if [ -z "${PY:-}" ]; then
  if command -v py >/dev/null 2>&1 && py -3.12 --version >/dev/null 2>&1; then PY="py -3.12"
  elif command -v python3.12 >/dev/null 2>&1; then PY=python3.12; else PY=python3; fi
fi
$PY -c "import sys; assert (3, 11) <= sys.version_info[:2] < (3, 14), 'Python 3.11-3.13 required'"
[ -d .venv ] || $PY -m venv .venv
if [ -x .venv/Scripts/python.exe ]; then VPY=.venv/Scripts/python.exe; else VPY=.venv/bin/python; fi
$VPY -m pip install --upgrade pip -q
$VPY -m pip install -r requirements.txt -q
[ -f .env ] || { cp .env.example .env; echo "Created .env"; }
mkdir -p data models
(cd frontend && npm install --no-audit --no-fund && npm run build)
echo "Done. Run: $VPY -m uvicorn src.v2t.api.app:create_default_app --factory --port 8090  → http://127.0.0.1:8090/"
