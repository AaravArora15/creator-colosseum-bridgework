"""BridgeWork FastAPI app: REST + SSE endpoints and the static SPA mount.

Deterministic endpoints (matches, bridge, providers, outcomes) work without an API
key; the LLM-backed ones (chat, profile refresh, adjacency notes, rationale) require
GROQ_API_KEY and degrade gracefully when it's missing.
"""
from __future__ import annotations

import json

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import agent, config, matching, roles as R, store
from . import memory as mem
from .schemas import (
    AccountUpdate,
    ChatRequest,
    CreateSessionRequest,
    OutcomeEventIn,
    ProviderOut,
    SessionResponse,
    SkillsProfile,
)

app = FastAPI(title="BridgeWork API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[config.FRONTEND_ORIGIN],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    config.ensure_dirs()
    store.init_db()


@app.middleware("http")
async def _no_cache_spa(request, call_next):
    """Serve the SPA assets (html/js/css) with no-cache so a redirect from the
    landing page never lands on a stale, previously-cached build of the app."""
    resp = await call_next(request)
    if not request.url.path.startswith("/api"):
        resp.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return resp


def _sse(obj: dict) -> str:
    return f"data: {json.dumps(obj)}\n\n"


# ---------- health ----------
@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "ai_enabled": config.has_api_key(),
        "taxonomy_version": R.TAXONOMY_VERSION,
        "roles": len(R.ROLES),
        "providers": len(R.PROVIDERS),
    }


# ---------- demo personas ----------
@app.get("/api/personas")
def personas() -> list[dict]:
    """Demo workers for the 'Tell your story' chooser. Each carries the `story`
    text that gets sent into the chat — the same path a real worker takes."""
    return R.get_personas()


# ---------- session ----------
@app.post("/api/session", response_model=SessionResponse)
def create_session(req: CreateSessionRequest) -> SessionResponse:
    wid, resumed = store.get_or_create_worker(req.worker_id, req.name)
    mem.ensure_memory(wid, req.name or store.get_worker_name(wid))
    return SessionResponse(
        worker_id=wid,
        resumed=resumed,
        has_profile=store.get_profile(wid) is not None,
        name=store.get_worker_name(wid),
    )


# ---------- chat (SSE) ----------
@app.post("/api/chat")
def chat(req: ChatRequest):
    store.add_chat(req.worker_id, "user", req.message)
    mem.ensure_memory(req.worker_id)
    mem.append_story(req.worker_id, req.message)

    def gen():
        if not config.has_api_key():
            yield _sse({"error": "GROQ_API_KEY not set — add it to .env to enable chat."})
            return
        chunks: list[str] = []
        try:
            for text in agent.stream_chat(req.worker_id):
                chunks.append(text)
                yield _sse({"delta": text})
            store.add_chat(req.worker_id, "assistant", "".join(chunks))
            yield _sse({"done": True})
        except Exception as exc:  # surface a readable error to the UI
            yield _sse({"error": str(exc)})

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------- profile ----------
def _with_labels(profile: SkillsProfile) -> SkillsProfile:
    """Fill each skill's human-readable taxonomy label for display."""
    for s in profile.skills:
        s.label = R.label_for(s.skill_id)
    return profile


@app.post("/api/workers/{worker_id}/profile/refresh", response_model=SkillsProfile)
def refresh_profile(worker_id: str) -> SkillsProfile:
    if not config.has_api_key():
        raise HTTPException(503, "GROQ_API_KEY not set — cannot extract skills.")
    if not store.get_story_text(worker_id).strip():
        raise HTTPException(400, "No story yet — chat first so there's something to extract.")
    profile = agent.extract_profile(worker_id)
    store.save_profile(profile)
    mem.update_skills(worker_id, profile)
    return _with_labels(profile)


@app.get("/api/workers/{worker_id}/profile", response_model=SkillsProfile)
def get_profile(worker_id: str) -> SkillsProfile:
    return _with_labels(store.get_profile(worker_id) or SkillsProfile(worker_id=worker_id))


# ---------- dashboard / matches ----------
@app.get("/api/workers/{worker_id}/dashboard")
def dashboard(worker_id: str) -> dict:
    profile = store.get_profile(worker_id)
    if profile is None or not profile.skills:
        return {"has_profile": False, "matches": []}
    matches = matching.rank_roles(profile, top_k=5)
    if config.has_api_key():
        try:
            notes = agent.adjacency_notes(profile, matches)
            for m in matches:
                m.adjacency_note = notes.get(m.role_id, "")
        except Exception:
            pass  # narrative is best-effort; scores stand on their own
    mem.update_targets(worker_id, matches)
    return {"has_profile": True, "matches": [m.model_dump() for m in matches]}


# ---------- bridge ----------
@app.get("/api/workers/{worker_id}/roles/{role_id}/bridge")
def bridge(worker_id: str, role_id: str) -> dict:
    profile = store.get_profile(worker_id)
    if profile is None or not profile.skills:
        raise HTTPException(400, "No profile yet — refresh the profile first.")
    role = R.get_role(role_id)
    if role is None:
        raise HTTPException(404, f"Unknown role {role_id}")
    plan = matching.build_bridge(profile, role, store.effective_outcomes())
    if config.has_api_key():
        try:
            plan.why_this_bridge = agent.write_bridge_rationale(profile, role, plan)
        except Exception:
            pass
    return plan.model_dump()


# ---------- providers ----------
@app.get("/api/providers")
def providers(sector: str | None = None, module: str | None = None) -> list[dict]:
    overrides = store.effective_outcomes()
    out: list[ProviderOut] = []
    for p in R.PROVIDERS:
        mods = p["modules"]
        if module:
            mods = [m for m in mods if module in m["module_id"] or module.lower() in m["title"].lower()]
            if not mods:
                continue
        out.append(
            ProviderOut(
                id=p["id"],
                name=p["name"],
                accreditation=p.get("accreditation", ""),
                outcome_score=overrides.get(p["id"], p.get("seed_outcome_score", 0)),
                seed_outcome_score=p.get("seed_outcome_score", p.get("outcome_score", 0)),
                modules=mods,
            )
        )
    out.sort(key=lambda x: x.outcome_score, reverse=True)
    return [p.model_dump() for p in out]


# ---------- outcomes ----------
@app.post("/api/outcomes")
def record_outcome(event: OutcomeEventIn) -> dict:
    saved = store.add_outcome(event)
    role = R.get_role(event.role_id)
    title = role["title"] if role else event.role_id
    line = f"{event.state.capitalize()} — {title}"
    if event.salary_offered:
        line += f" (£{event.salary_offered:,})"
    mem.ensure_memory(event.worker_id)
    mem.append_progress(event.worker_id, line)
    return saved.model_dump()


@app.get("/api/workers/{worker_id}/outcomes")
def list_outcomes(worker_id: str) -> list[dict]:
    return [e.model_dump() for e in store.get_outcomes(worker_id)]


@app.delete("/api/outcomes")
def delete_outcome(worker_id: str, role_id: str, state: str) -> dict:
    return {"deleted": store.delete_outcome(worker_id, role_id, state)}


# ---------- account / profile ----------
@app.get("/api/workers/{worker_id}/account")
def get_account(worker_id: str) -> dict:
    acct = store.get_account(worker_id)
    if not acct:
        raise HTTPException(404, "Unknown worker — start a session first.")
    acct["has_profile"] = store.get_profile(worker_id) is not None
    return acct


@app.post("/api/workers/{worker_id}/account")
def update_account(worker_id: str, body: AccountUpdate) -> dict:
    if not store.get_account(worker_id):
        raise HTTPException(404, "Unknown worker — start a session first.")
    acct = store.update_account(worker_id, body.name, body.email, body.location)
    if body.name:  # keep the memory file header in step with the name
        mem.ensure_memory(worker_id, body.name)
    return acct


# ---------- static SPA (mounted last so /api routes win) ----------
# "/" serves the marketing landing page (frontend/index.html); the app lives at "/app".
@app.get("/app")
def app_spa() -> FileResponse:
    return FileResponse(config.FRONTEND_DIR / "app.html")


if config.FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(config.FRONTEND_DIR), html=True), name="spa")
