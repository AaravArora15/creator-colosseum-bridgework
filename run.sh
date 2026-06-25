#!/usr/bin/env bash
# One-command launch for BridgeWork.
set -e

if [ ! -d .venv ]; then
  echo "Creating virtualenv..."
  python3 -m venv .venv
fi

./.venv/bin/pip install -q -r requirements.txt

if [ ! -f .env ]; then
  echo "No .env found — copy .env.example to .env and add your ANTHROPIC_API_KEY"
  echo "(the app still runs without it; the AI chat/skill-extraction features need a key + credits)"
fi

echo "BridgeWork running at http://localhost:8000"
exec ./.venv/bin/uvicorn backend.main:app --reload --port 8000
