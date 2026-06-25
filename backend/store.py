"""SQLite persistence for structured state: workers, chat history, profiles,
outcomes, and provider placement tallies. Markdown memory (human-visible) lives
separately in backend/memory.py.

A single connection is shared (single-uvicorn-worker assumption) and guarded by a
lock; writes are short and serialized.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone

from . import roles as R
from .config import DB_PATH
from .schemas import OutcomeEvent, OutcomeEventIn, SkillsProfile

_conn: sqlite3.Connection | None = None
_lock = threading.Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(path: str | None = None) -> None:
    global _conn
    _conn = sqlite3.connect(str(path) if path else DB_PATH, check_same_thread=False)
    _conn.row_factory = sqlite3.Row
    _conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS workers (
            worker_id TEXT PRIMARY KEY,
            name      TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS chat_history (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            worker_id TEXT,
            role      TEXT,
            content   TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS profiles (
            worker_id TEXT PRIMARY KEY,
            json      TEXT,
            version   INTEGER,
            updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS outcomes (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            worker_id TEXT,
            role_id   TEXT,
            state     TEXT,
            salary_offered INTEGER,
            provider_ids TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS provider_outcomes (
            provider_id TEXT PRIMARY KEY,
            attempts    INTEGER DEFAULT 0,
            placements  INTEGER DEFAULT 0
        );
        """
    )
    _conn.commit()


def _db() -> sqlite3.Connection:
    if _conn is None:
        init_db()
    assert _conn is not None
    return _conn


# ---------- workers / sessions ----------
def get_or_create_worker(worker_id: str | None, name: str | None) -> tuple[str, bool]:
    """Return (worker_id, resumed). A worker existing == a resumable session."""
    with _lock:
        db = _db()
        if worker_id:
            row = db.execute("SELECT worker_id FROM workers WHERE worker_id=?", (worker_id,)).fetchone()
            if row:
                return worker_id, True
        wid = worker_id or uuid.uuid4().hex[:12]
        db.execute(
            "INSERT OR IGNORE INTO workers (worker_id, name, created_at) VALUES (?,?,?)",
            (wid, name or "", _now()),
        )
        db.commit()
        return wid, False


def get_worker_name(worker_id: str) -> str:
    row = _db().execute("SELECT name FROM workers WHERE worker_id=?", (worker_id,)).fetchone()
    return row["name"] if row else ""


# ---------- chat history ----------
def add_chat(worker_id: str, role: str, content: str) -> None:
    with _lock:
        db = _db()
        db.execute(
            "INSERT INTO chat_history (worker_id, role, content, created_at) VALUES (?,?,?,?)",
            (worker_id, role, content, _now()),
        )
        db.commit()


def get_history(worker_id: str) -> list[dict]:
    rows = _db().execute(
        "SELECT role, content FROM chat_history WHERE worker_id=? ORDER BY id", (worker_id,)
    ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in rows]


def get_story_text(worker_id: str) -> str:
    """All of the worker's own messages concatenated — the raw material for extraction."""
    rows = _db().execute(
        "SELECT content FROM chat_history WHERE worker_id=? AND role='user' ORDER BY id",
        (worker_id,),
    ).fetchall()
    return "\n\n".join(r["content"] for r in rows)


# ---------- profiles ----------
def save_profile(profile: SkillsProfile) -> int:
    with _lock:
        db = _db()
        row = db.execute(
            "SELECT version FROM profiles WHERE worker_id=?", (profile.worker_id,)
        ).fetchone()
        version = (row["version"] + 1) if row else 1
        db.execute(
            "INSERT OR REPLACE INTO profiles (worker_id, json, version, updated_at) VALUES (?,?,?,?)",
            (profile.worker_id, profile.model_dump_json(), version, _now()),
        )
        db.commit()
        return version


def get_profile(worker_id: str) -> SkillsProfile | None:
    row = _db().execute("SELECT json FROM profiles WHERE worker_id=?", (worker_id,)).fetchone()
    return SkillsProfile.model_validate_json(row["json"]) if row else None


# ---------- outcomes ----------
def add_outcome(event: OutcomeEventIn) -> OutcomeEvent:
    with _lock:
        db = _db()
        ts = _now()
        cur = db.execute(
            "INSERT INTO outcomes (worker_id, role_id, state, salary_offered, provider_ids, created_at)"
            " VALUES (?,?,?,?,?,?)",
            (event.worker_id, event.role_id, event.state, event.salary_offered, json.dumps(event.provider_ids), ts),
        )
        # Feed the provider placement tally: a placement counts attempt + placement;
        # a rejection counts an attempt only. Other states don't move the score.
        if event.state in ("placed", "rejected"):
            for pid in event.provider_ids:
                db.execute(
                    "INSERT INTO provider_outcomes (provider_id, attempts, placements) VALUES (?,0,0)"
                    " ON CONFLICT(provider_id) DO NOTHING",
                    (pid,),
                )
                if event.state == "placed":
                    db.execute(
                        "UPDATE provider_outcomes SET attempts=attempts+1, placements=placements+1 WHERE provider_id=?",
                        (pid,),
                    )
                else:
                    db.execute(
                        "UPDATE provider_outcomes SET attempts=attempts+1 WHERE provider_id=?",
                        (pid,),
                    )
        db.commit()
        return OutcomeEvent(
            id=cur.lastrowid,
            worker_id=event.worker_id,
            role_id=event.role_id,
            state=event.state,
            salary_offered=event.salary_offered,
            provider_ids=event.provider_ids,
            timestamp=ts,
        )


def get_outcomes(worker_id: str) -> list[OutcomeEvent]:
    rows = _db().execute(
        "SELECT * FROM outcomes WHERE worker_id=? ORDER BY id", (worker_id,)
    ).fetchall()
    return [
        OutcomeEvent(
            id=r["id"],
            worker_id=r["worker_id"],
            role_id=r["role_id"],
            state=r["state"],
            salary_offered=r["salary_offered"],
            provider_ids=json.loads(r["provider_ids"] or "[]"),
            timestamp=r["created_at"],
        )
        for r in rows
    ]


def effective_outcomes() -> dict[str, int]:
    """Blend seed and empirical placement rates: 0.7*seed + 0.3*empirical.

    Keeps hand-seeded scores stable with few data points while visibly nudging when
    a real outcome lands (the adaptive-improvement loop).
    """
    rows = _db().execute("SELECT provider_id, attempts, placements FROM provider_outcomes").fetchall()
    tally = {r["provider_id"]: (r["attempts"], r["placements"]) for r in rows}
    out: dict[str, int] = {}
    for p in R.PROVIDERS:
        seed = p.get("seed_outcome_score", p.get("outcome_score", 0))
        attempts, placements = tally.get(p["id"], (0, 0))
        if attempts > 0:
            empirical = 100 * placements / attempts
            out[p["id"]] = round(0.7 * seed + 0.3 * empirical)
        else:
            out[p["id"]] = seed
    return out
