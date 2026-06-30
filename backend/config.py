"""Configuration, paths, and model constants for BridgeWork.

All LLM calls use these constants. Per project convention (CLAUDE.md §3) the provider
is Groq (OpenAI-compatible chat.completions) and the default model is
llama-3.3-70b-versatile. Override either model via env without touching code.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
FRONTEND_DIR = BASE_DIR / "frontend"

# Read-only assets (data/, frontend/) ship with the bundle; stateful files (SQLite DB,
# per-worker memory) must live on a WRITABLE path. On serverless hosts (Vercel) the
# project filesystem is read-only and only /tmp is writable, so default state there to
# /tmp. Override explicitly with BRIDGEWORK_STATE_DIR for any host.
_STATE_DIR = Path(
    os.getenv("BRIDGEWORK_STATE_DIR")
    or ("/tmp/bridgework" if os.getenv("VERCEL") else str(BASE_DIR))
)
MEMORY_DIR = Path(os.getenv("BRIDGEWORK_MEMORY_DIR", str(_STATE_DIR / "memory" / "workers")))
DB_PATH = Path(os.getenv("BRIDGEWORK_DB_PATH", str(_STATE_DIR / "bridgework.db")))

# Models — see CLAUDE.md §3. Groq llama-3.3-70b-versatile by default; override via env.
CHAT_MODEL = os.getenv("BRIDGEWORK_CHAT_MODEL", "llama-3.3-70b-versatile")
EXTRACT_MODEL = os.getenv("BRIDGEWORK_EXTRACT_MODEL", "llama-3.3-70b-versatile")
# Reply/output budgets. Kept modest so a single request stays under Groq's free-tier
# rate limit (~12k tokens/min on llama-3.3-70b-versatile); raise on a paid tier.
CHAT_MAX_TOKENS = 2048
EXTRACT_MAX_TOKENS = 4000
RATIONALE_MAX_TOKENS = 700

FRONTEND_ORIGIN = os.getenv("BRIDGEWORK_FRONTEND_ORIGIN", "*")


def has_api_key() -> bool:
    """True if a Groq key is configured (LLM features available)."""
    return bool(os.getenv("GROQ_API_KEY"))


def ensure_dirs() -> None:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
