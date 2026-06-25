"""Claude integration: streaming chat, skill extraction, adjacency notes, and bridge
rationale. The LLM extracts and narrates; it never produces the numeric scores.

Conventions (CLAUDE.md §3): model claude-opus-4-8; adaptive thinking on reasoning calls;
NEVER temperature/top_p/top_k/budget_tokens; structured outputs via messages.parse;
stream chat and run extraction as a separate call.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Iterator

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


def _prompt(name: str) -> str:
    return (_PROMPTS / name).read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def _client():
    if not config.has_api_key():
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Add it to .env to enable the AI features."
        )
    import anthropic  # imported lazily so the deterministic parts run without the SDK key

    return anthropic.Anthropic()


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
    messages = store.get_history(worker_id)
    if not messages:
        messages = [{"role": "user", "content": "Hello"}]
    with client.messages.stream(
        model=config.CHAT_MODEL,
        max_tokens=config.CHAT_MAX_TOKENS,
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text


# ---------- structured extraction ----------
def extract_profile(worker_id: str) -> SkillsProfile:
    """Map the worker's story onto the taxonomy. Separate, non-streaming call."""
    client = _client()
    story = store.get_story_text(worker_id)
    user_block = (
        "Worker's career story:\n"
        f"{story}\n\n"
        "Available skills — use ONLY these skill_ids:\n"
        f"{R.taxonomy_lines()}"
    )
    resp = client.messages.parse(
        model=config.EXTRACT_MODEL,
        max_tokens=config.EXTRACT_MAX_TOKENS,
        system=_prompt("extraction.md"),
        messages=[{"role": "user", "content": user_block}],
        thinking={"type": "adaptive"},
        output_format=ExtractedProfile,
    )
    extracted: ExtractedProfile = resp.parsed_output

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
    client = _client()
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
    resp = client.messages.parse(
        model=config.CHAT_MODEL,
        max_tokens=1500,
        messages=[{"role": "user", "content": user_block}],
        thinking={"type": "adaptive"},
        output_format=AdjacencyNoteList,
    )
    return {n.role_id: n.note for n in resp.parsed_output.notes}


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
        "Write a short (3–4 sentence), warm, encouraging rationale a 40–55 year-old worker "
        "would find motivating: connect their existing strengths to this plan, emphasise how "
        "little is missing and that it fits alongside their job search. Plain language, no jargon."
    )
    resp = client.messages.create(
        model=config.CHAT_MODEL,
        max_tokens=config.RATIONALE_MAX_TOKENS,
        messages=[{"role": "user", "content": user_block}],
    )
    return "".join(b.text for b in resp.content if b.type == "text").strip()
