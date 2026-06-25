"""Configuration, paths, and model constants for BridgeWork.

All Claude calls use these constants. Per project convention (CLAUDE.md §3) the
default model is claude-opus-4-8 and we never pass temperature/top_p/top_k/budget_tokens.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MEMORY_DIR = BASE_DIR / "memory" / "workers"
FRONTEND_DIR = BASE_DIR / "frontend"
DB_PATH = BASE_DIR / "bridgework.db"

# Models — see CLAUDE.md §3. Opus by default; override via env if needed.
CHAT_MODEL = os.getenv("BRIDGEWORK_CHAT_MODEL", "claude-opus-4-8")
EXTRACT_MODEL = os.getenv("BRIDGEWORK_EXTRACT_MODEL", "claude-opus-4-8")
CHAT_MAX_TOKENS = 16000
EXTRACT_MAX_TOKENS = 4000
RATIONALE_MAX_TOKENS = 700

FRONTEND_ORIGIN = os.getenv("BRIDGEWORK_FRONTEND_ORIGIN", "*")


def has_api_key() -> bool:
    """True if an Anthropic key is configured (LLM features available)."""
    return bool(os.getenv("ANTHROPIC_API_KEY"))


def ensure_dirs() -> None:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
