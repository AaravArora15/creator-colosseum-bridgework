"""Per-worker markdown memory: the human-visible context the AI reads at the start
of every session and the app rewrites as it learns.

Structure (fixed H2 sections):
    ## Story               (append-only; the worker's own words, as data)
    ## Transferable skills (rewritten from the validated SkillsProfile)
    ## Target roles & gap  (rewritten from ranked matches)
    ## Progress            (append-only; outcome events)

Safety: only ## Story holds raw worker text (as data). The other sections are rendered
deterministically from validated Pydantic objects, so a worker's story can never inject
instructions that rewrite the file or the system prompt. Writes are atomic (tmp + replace)
and guarded by a per-worker lock.
"""
from __future__ import annotations

import os
import threading
from collections import defaultdict

from .config import MEMORY_DIR
from .schemas import RoleMatch, SkillsProfile

SECTIONS = ["Story", "Transferable skills", "Target roles & gap", "Progress"]
_locks: dict[str, threading.Lock] = defaultdict(threading.Lock)


def memory_path(worker_id: str):
    return MEMORY_DIR / f"{worker_id}.md"


def _skeleton(worker_id: str, name: str) -> str:
    title = name or worker_id
    return (
        f"# BridgeWork memory — {title}\n\n"
        f"_worker_id: {worker_id}_\n\n"
        "## Story\n\n_(the worker's career narrative will appear here)_\n\n"
        "## Transferable skills\n\n_(extracted skills will appear here)_\n\n"
        "## Target roles & gap\n\n_(matched roles will appear here)_\n\n"
        "## Progress\n\n"
    )


def ensure_memory(worker_id: str, name: str = "") -> None:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    path = memory_path(worker_id)
    if not path.exists():
        _atomic_write(worker_id, _skeleton(worker_id, name))


def read_memory(worker_id: str) -> str:
    path = memory_path(worker_id)
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _atomic_write(worker_id: str, content: str) -> None:
    path = memory_path(worker_id)
    tmp = path.with_suffix(".md.tmp")
    tmp.write_text(content, encoding="utf-8")
    os.replace(tmp, path)


def _parse_sections(md: str) -> tuple[list[str], dict[str, str]]:
    """Return (header_lines, {section_title: body}) preserving any pre-section header."""
    lines = md.splitlines()
    header: list[str] = []
    bodies: dict[str, str] = {}
    current: str | None = None
    buf: list[str] = []
    for line in lines:
        if line.startswith("## "):
            if current is not None:
                bodies[current] = "\n".join(buf).strip("\n")
            else:
                header = buf
            current = line[3:].strip()
            buf = []
        else:
            buf.append(line)
    if current is not None:
        bodies[current] = "\n".join(buf).strip("\n")
    else:
        header = buf
    return header, bodies


def _render(header: list[str], bodies: dict[str, str]) -> str:
    out = "\n".join(header).rstrip() + "\n\n" if header else ""
    for sec in SECTIONS:
        out += f"## {sec}\n\n{bodies.get(sec, '').strip()}\n\n"
    return out.rstrip() + "\n"


def _update_section(worker_id: str, section: str, body: str, *, append: bool = False) -> None:
    with _locks[worker_id]:
        header, bodies = _parse_sections(read_memory(worker_id) or _skeleton(worker_id, ""))
        if append:
            existing = bodies.get(section, "")
            if existing.startswith("_(") and existing.endswith(")_"):
                existing = ""  # drop placeholder
            bodies[section] = (existing + "\n" + body).strip() if existing else body.strip()
        else:
            bodies[section] = body.strip()
        _atomic_write(worker_id, _render(header, bodies))


def append_story(worker_id: str, text: str) -> None:
    _update_section(worker_id, "Story", text.strip(), append=True)


def update_skills(worker_id: str, profile: SkillsProfile) -> None:
    if profile.summary:
        lines = [f"_{profile.summary}_", ""]
    else:
        lines = []
    if not profile.skills:
        lines.append("_(no skills extracted yet)_")
    for s in sorted(profile.skills, key=lambda x: x.level, reverse=True):
        ev = f" — {s.evidence}" if s.evidence else ""
        lines.append(f"- **{s.skill_id}** (level {s.level}/5){ev}")
    _update_section(worker_id, "Transferable skills", "\n".join(lines))


def update_targets(worker_id: str, matches: list[RoleMatch]) -> None:
    lines: list[str] = []
    for m in matches:
        gap = ", ".join(g.label for g in m.missing_skills) or "no gap"
        lines.append(f"- **{m.title}** ({m.sector}) — {m.match_percent}% match; gap: {gap}")
    _update_section(worker_id, "Target roles & gap", "\n".join(lines) or "_(no matches yet)_")


def append_progress(worker_id: str, line: str) -> None:
    _update_section(worker_id, "Progress", f"- {line}", append=True)
