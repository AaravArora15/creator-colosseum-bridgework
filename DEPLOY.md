# Deploying BridgeWork to Vercel

BridgeWork is a single FastAPI (ASGI) app that serves both the API and the vanilla-JS
SPA. The repo is wired to deploy on Vercel as one Python serverless function — no build
step, no separate frontend host.

## What makes it deploy-ready

| File | Purpose |
|---|---|
| `api/index.py` | Vercel serverless entrypoint — re-exports the ASGI `app` from `backend.main` and puts the repo root on `sys.path`. |
| `vercel.json` | Routes **all** requests to the function and bundles the runtime-read assets (`backend/**`, `frontend/**`, `data/**`) via `includeFiles`. |
| `requirements.txt` | Python deps Vercel installs (already in the repo root). |
| `.vercelignore` | Keeps the upload lean (excludes `.venv/`, `tests/`, `migrate/`, the local DB, etc.). |
| `backend/config.py` | On Vercel, writes the SQLite DB + per-worker memory to `/tmp` (the only writable path on the serverless filesystem). |

## One-time setup

1. **Push to GitHub** (the repo is already public).
2. In Vercel: **Add New… → Project → Import** this repo.
3. **Framework Preset:** *Other* (leave build & output settings empty — `vercel.json` drives everything).
4. **Python version:** set to **3.12** in *Project → Settings → General → Node.js / Python Version* (the app is 3.12-compatible).
5. **Environment Variables** (*Project → Settings → Environment Variables*):
   - `GROQ_API_KEY` — required for chat + skill extraction. Without it the deterministic
     engine (skills already extracted, role matching, bridges, outcomes) still works; only
     the LLM features degrade gracefully.
   - *(optional)* `BRIDGEWORK_CHAT_MODEL` / `BRIDGEWORK_EXTRACT_MODEL` — override the
     default `llama-3.3-70b-versatile`.
   - *(optional)* `BRIDGEWORK_STATE_DIR` — point state at a custom writable path; defaults
     to `/tmp/bridgework` on Vercel.
6. **Deploy.** The app is served at the project URL — `/` is the landing page, `/app` is
   the product, `/api/*` is the JSON/SSE API.

## Or deploy from the CLI

```bash
npm i -g vercel
vercel            # preview deploy
vercel --prod     # production deploy
# set the key once (or add it in the dashboard):
vercel env add GROQ_API_KEY
```

## Known serverless caveats (by design, fine for the demo)

- **State is ephemeral.** `/tmp` is per-instance and wiped between cold starts, so saved
  sessions/skills/outcomes are demo-scoped, not durable. For persistence, set
  `BRIDGEWORK_STATE_DIR` to a mounted volume or swap SQLite for a hosted DB (e.g. Postgres
  via Vercel/Neon) — the `store.py` boundary is small and isolated.
- **Chat SSE may buffer.** Vercel serverless can buffer streamed responses, so the chat
  reply may arrive in fewer, larger chunks rather than token-by-token. The reply content
  is identical. For true low-latency streaming, run the same app on a long-lived host
  (`uvicorn backend.main:app`) on Render/Railway/Fly, or Vercel Fluid Compute.

## Running locally (unchanged)

```bash
pip install -r requirements.txt
echo "GROQ_API_KEY=sk-..." > .env
./run.sh          # or: uvicorn backend.main:app --reload
```
