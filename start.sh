#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -d .venv ]]; then python3 -m venv .venv; fi
. .venv/bin/activate
python -m pip install -r backend/requirements.txt
if [[ ! -f backend/.env ]]; then cp backend/.env.example backend/.env; fi
npm --prefix frontend ci
PYTHONPATH=backend python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 &
api_pid=$!
trap 'kill "$api_pid" 2>/dev/null || true' EXIT
npm --prefix frontend run dev -- --host 127.0.0.1
