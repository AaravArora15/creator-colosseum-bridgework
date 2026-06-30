"""Vercel serverless entrypoint for BridgeWork.

Vercel's @vercel/python runtime serves the module-level ASGI `app` object. We re-export
the FastAPI app from `backend.main`; the repo root is added to sys.path so `backend` and
`data/`, `frontend/` (bundled via vercel.json `includeFiles`) resolve at runtime.

Stateful files (SQLite, per-worker memory) are written to /tmp on Vercel — see
backend/config.py. /tmp is ephemeral per instance, so sessions are demo-scoped; for
durable storage, point BRIDGEWORK_STATE_DIR at a mounted volume / external DB.
"""
import sys
from pathlib import Path

# Repo root (one level up from this api/ dir) must be importable for `backend`.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.main import app  # noqa: E402  (path setup must run first)

# Vercel looks for a module-level `app` (ASGI) — re-exported here.
__all__ = ["app"]
