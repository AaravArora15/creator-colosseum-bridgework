# Changelog

A human-readable log of progress. Newest at the top.

## 2026-06-25
- Created public GitHub repo `creator-colosseum-bridgework` from the concept spec.
- Wrote `CLAUDE.md` — competition rules + judging criteria, architecture conventions,
  domain-taxonomy v1, data contracts, and the append-only Decisions Log + evolution rules.
- Curated the datasets: `data/taxonomy.json` (8 categories / 26 skills),
  `data/roles.json` (13 adjacent growth-sector roles), `data/providers.json`
  (7 accredited providers + modules), and the `Raj Mehta` demo persona.
- Started the architecture decision record (`DECISIONS.md`).
- Built the FastAPI backend: `config`, `schemas` (Pydantic), `roles` (dataset loader +
  validation), `matching` (deterministic scoring / gap / bridge), `store` (SQLite),
  `memory` (per-worker markdown), `agent` (Claude: streaming chat, `messages.parse`
  extraction, adjacency notes, bridge rationale), and `main` (REST + SSE endpoints).
- Added the test suite (13 tests, all passing): matching, bridge, memory, and the
  outcome→provider-score feedback loop. Verified the engine on the Raj persona —
  Production Planner (84%) and Supply Chain Analyst, Green Energy (83%) lead; the
  aspirational Energy Data Analyst correctly sinks to 24% (adjacency penalty).
- Verified the API end-to-end in-process (health, session, dashboard, bridge, providers,
  outcomes). LLM features degrade gracefully when the Anthropic call is unavailable.
- Built the vanilla-JS SPA frontend (5 screens: tell-your-story chat with streaming +
  live "skills I'm noticing" panel, your-skills, roles-for-you dashboard, your-plan
  bridge view, your-progress outcome tracker), served by FastAPI. Accessible style for
  40-55 non-technical users (large type, plain language, navy/green/amber palette).
- Added `README.md` (architecture, quickstart, criteria-mapping, real-vs-stubbed) and
  `run.sh` (one-command launch).
- Live-verified: uvicorn serves the SPA + API; the outcome feedback loop nudged a
  provider's blended placement score 87 → 91 after a `placed` event — the adaptive-
  improvement loop working on screen.
- Wrote the written Q&A submission (`docs/submission.md`) and the ~5-minute pitch script +
  slide outline (`docs/pitch.md`).
- Added a **Profile** section (account details with editable name/email/location, journey
  stats, browser-local settings, and a security/credentials area). Moved the Account ID into
  the profile; the top bar now shows an avatar + name chip instead of the raw session code.
- Account API: `GET`/`POST /api/workers/{id}/account` (+ `email`/`location` columns with a
  lightweight migration).
- **Progress tracker is now toggleable:** re-tapping a marked stage un-marks it
  (`DELETE /api/outcomes`); stages are idempotent (one row per worker/role/state); provider
  placement scores recompute from the outcomes table so untoggling reverts them. Verified
  end-to-end (placed 87→91, untoggle → 87).
- Fixed the confusing `Closes:` label → `Teaches:` in the plan view.
- **Visual refresh (CSS only — no framework change):** softer cards, shadows, spacing, and
  transitions, refined palette, avatars, segmented tabs. (See DECISIONS.md ADR-006 on why we
  kept vanilla JS rather than moving to React — the blockiness was styling, not the stack.)
