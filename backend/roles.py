"""Loads and validates the curated datasets (taxonomy, roles, providers).

Fails loudly on load if any role or provider references an unknown skill_id, so a
data error never silently produces a wrong match. Read-only at runtime.
"""
from __future__ import annotations

import json

from .config import DATA_DIR


def _load(name: str) -> dict:
    with open(DATA_DIR / name, "r", encoding="utf-8") as f:
        return json.load(f)


_taxonomy = _load("taxonomy.json")
_roles_doc = _load("roles.json")
_providers_doc = _load("providers.json")
_personas_doc = _load("personas.json")

TAXONOMY_VERSION: int = _taxonomy.get("version", 0)
SKILLS: dict[str, dict] = {s["skill_id"]: s for s in _taxonomy["skills"]}
PREREQS: dict[str, list[str]] = _taxonomy.get("prerequisites", {})

ROLES: list[dict] = _roles_doc["roles"]
ROLES_BY_ID: dict[str, dict] = {r["id"]: r for r in ROLES}

PROVIDERS: list[dict] = _providers_doc["providers"]
PROVIDERS_BY_ID: dict[str, dict] = {p["id"]: p for p in PROVIDERS}

PERSONAS: list[dict] = _personas_doc["personas"]

# module_id -> (provider, module)
MODULE_INDEX: dict[str, tuple[dict, dict]] = {}
for _p in PROVIDERS:
    for _m in _p["modules"]:
        MODULE_INDEX[_m["module_id"]] = (_p, _m)


def _validate() -> None:
    errors: list[str] = []
    for r in ROLES:
        for rs in r["required_skills"]:
            if rs["skill_id"] not in SKILLS:
                errors.append(f"role {r['id']} references unknown skill {rs['skill_id']}")
    for p in PROVIDERS:
        for m in p["modules"]:
            for ts in m["teaches_skills"]:
                if ts["skill_id"] not in SKILLS:
                    errors.append(
                        f"provider {p['id']} module {m['module_id']} references unknown skill {ts['skill_id']}"
                    )
    if errors:
        raise ValueError("Dataset validation failed:\n  " + "\n  ".join(errors))


_validate()


def _humanize(skill_id: str) -> str:
    """Turn a raw skill_id like 'ops.process_optimization' into a readable
    'Process optimization' — used as a graceful fallback when the LLM emits a
    skill_id that isn't in the taxonomy, so the UI never shows dotted code."""
    tail = skill_id.split(".")[-1].replace("_", " ").strip()
    return tail[:1].upper() + tail[1:] if tail else skill_id


def label_for(skill_id: str) -> str:
    s = SKILLS.get(skill_id)
    return s["label"] if s else _humanize(skill_id)


def get_personas() -> list[dict]:
    return PERSONAS


def get_roles() -> list[dict]:
    return ROLES


def get_role(role_id: str) -> dict | None:
    return ROLES_BY_ID.get(role_id)


def taxonomy_lines() -> str:
    """A compact 'skill_id — label: definition' listing, injected into the
    extraction prompt so the LLM only emits valid skill_ids."""
    return "\n".join(
        f"- {s['skill_id']} — {s['label']}: {s['definition']}" for s in SKILLS.values()
    )
