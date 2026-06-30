"""Groq integration: streaming chat, skill extraction, adjacency notes, and bridge
rationale. The LLM extracts and narrates; it never produces the numeric scores.

Conventions (CLAUDE.md §3): Groq, OpenAI-compatible chat.completions; default model
llama-3.3-70b-versatile; structured outputs via response_format=json_object validated
with Pydantic; stream chat and run extraction as a separate call.
"""
from __future__ import annotations

import json
from functools import lru_cache
from typing import Iterator, Optional, Type, TypeVar

from pydantic import BaseModel

from . import config, roles as R, store
from . import memory as mem
from .schemas import (
    AdjacencyNoteList,
    ExtractedProfile,
    BridgePlan,
    RoleMatch,
    SkillsProfile,
    WorkerSkill,
)

_PROMPTS = config.BASE_DIR / "backend" / "prompts"
_T = TypeVar("_T", bound=BaseModel)


def _prompt(name: str) -> str:
    return (_PROMPTS / name).read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def _client():
    if not config.has_api_key():
        raise RuntimeError(
            "GROQ_API_KEY is not set. Add it to .env to enable the AI features."
        )
    from groq import Groq  # imported lazily so the deterministic parts run without the key

    return Groq()


def _parse_json(model: str, user_block: str, schema_cls: Type[_T], max_tokens: int,
                system: Optional[str] = None) -> _T:
    """Run a non-streaming completion in JSON mode and validate it against ``schema_cls``.

    Groq has no equivalent of Anthropic's ``messages.parse``; instead we request a JSON
    object (``response_format={"type": "json_object"}``), hand the model the target schema
    in the system prompt, and validate the reply with Pydantic. Schemas stay flat
    (CLAUDE.md §5) so this round-trips reliably."""
    client = _client()
    sys = (system.rstrip() + "\n\n") if system else ""
    sys += (
        "Return ONLY a single JSON object — no prose, no markdown code fences — that "
        "conforms to this JSON schema:\n" + json.dumps(schema_cls.model_json_schema())
    )
    resp = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": sys},
            {"role": "user", "content": user_block},
        ],
        response_format={"type": "json_object"},
    )
    return schema_cls.model_validate_json(resp.choices[0].message.content or "{}")


# ---------- streaming chat ----------
def stream_chat(worker_id: str) -> Iterator[str]:
    """Yield assistant reply text for the latest turn. Reads history + memory from the
    stores; the caller is responsible for having added the user turn first and for
    persisting the assembled assistant text afterward."""
    client = _client()
    system = _prompt("conversation.md")
    memory_md = mem.read_memory(worker_id)
    if memory_md.strip():
        system += "\n\n--- Worker memory (from past sessions) ---\n" + memory_md
    history = store.get_history(worker_id)
    if not history:
        history = [{"role": "user", "content": "Hello"}]
    messages = [{"role": "system", "content": system}, *history]
    stream = client.chat.completions.create(
        model=config.CHAT_MODEL,
        max_tokens=config.CHAT_MAX_TOKENS,
        messages=messages,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


# ---------- structured extraction ----------
def extract_profile(worker_id: str) -> SkillsProfile:
    """Map the worker's story onto the taxonomy. Separate, non-streaming call."""
    story = store.get_story_text(worker_id)
    user_block = (
        "Worker's career story:\n"
        f"{story}\n\n"
        "Available skills — use ONLY these skill_ids:\n"
        f"{R.taxonomy_lines()}"
    )
    extracted = _parse_json(
        config.EXTRACT_MODEL,
        user_block,
        ExtractedProfile,
        config.EXTRACT_MAX_TOKENS,
        system=_prompt("extraction.md"),
    )

    # Validate against the taxonomy: drop unknown skill_ids, clamp levels.
    clean: list[WorkerSkill] = []
    seen: set[str] = set()
    for s in extracted.skills:
        if s.skill_id in R.SKILLS and s.skill_id not in seen:
            seen.add(s.skill_id)
            clean.append(
                WorkerSkill(skill_id=s.skill_id, level=max(1, min(5, s.level)), evidence=s.evidence)
            )
    return SkillsProfile(
        worker_id=worker_id,
        summary=extracted.summary,
        prior_occupation=extracted.prior_occupation,
        years_experience=extracted.years_experience,
        skills=clean,
    )


# ---------- narrative helpers (do not affect numeric ranking) ----------
def adjacency_notes(profile: SkillsProfile, matches: list[RoleMatch]) -> dict[str, str]:
    role_lines = []
    for m in matches:
        have = ", ".join(s.label for s in m.matched_skills) or "—"
        need = ", ".join(g.label for g in m.missing_skills) or "nothing major"
        role_lines.append(f"- {m.role_id} | {m.title}: already has [{have}]; missing [{need}]")
    user_block = (
        f"Worker: {profile.summary} (was a {profile.prior_occupation}).\n\n"
        "For each role below, write ONE short, warm sentence explaining how reachable it is "
        "from this worker's background. Be concrete about which existing strengths transfer.\n\n"
        + "\n".join(role_lines)
    )
    notes = _parse_json(config.CHAT_MODEL, user_block, AdjacencyNoteList, 1500)
    return {n.role_id: n.note for n in notes.notes}


def write_bridge_rationale(profile: SkillsProfile, role: dict, plan: BridgePlan) -> str:
    client = _client()
    modules = "; ".join(f"{m.title} ({m.duration_weeks}w)" for m in plan.modules) or "no modules needed"
    gap = ", ".join(g.label for g in [
        *[s for m in plan.modules for s in m.closes_skills]
    ]) or "very little"
    user_block = (
        f"Worker: {profile.summary} (was a {profile.prior_occupation}).\n"
        f"Target role: {role['title']} ({role['sector']}).\n"
        f"They already bring most of what the role needs. The bridge to close the gap "
        f"({gap}) is: {modules}, about {plan.total_duration_weeks} weeks total.\n\n"
        "Write a short (3–4 sentence), warm, encouraging rationale a 25–55 year-old worker "
        "would find motivating: connect their existing strengths to this plan, emphasise how "
        "little is missing and that it fits alongside their job search. Plain language, no jargon."
    )
    resp = client.chat.completions.create(
        model=config.CHAT_MODEL,
        max_tokens=config.RATIONALE_MAX_TOKENS,
        messages=[{"role": "user", "content": user_block}],
    )
    return (resp.choices[0].message.content or "").strip()
