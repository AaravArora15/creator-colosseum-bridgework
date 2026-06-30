# Architecture Decision Record (ADR)

Each entry: context → options → decision → consequences. Newest at the bottom.
This file is effort evidence for the Effort & Work Ethic criterion (40%).

---

## ADR-001 — Tech stack: Python + FastAPI + vanilla-JS SPA
**Context.** Solo student build for a hackathon; needs to demo reliably from a clone and
show a working AI chat with memory.
**Options.** (a) Next.js + TS; (b) Python + Streamlit; (c) Python + FastAPI + vanilla-JS SPA.
**Decision.** (c). FastAPI for a real, typed backend; vanilla JS for the frontend.
**Consequences.** Zero build step → reliable `pip install && uvicorn` clone-to-run
(serves Feasibility). One primary language. JS kept in small ES modules to stay readable.

## ADR-002 — Persistence: SQLite + per-worker markdown memory
**Context.** Need cross-session memory for chat context, plus queryable structured state.
**Decision.** Per-worker markdown files (`memory/workers/<id>.md`) as the human-visible
memory the AI reads/writes; SQLite for structured/queryable state (outcomes, cached
matches/bridges). Markdown is also what makes the "memory persists" story demoable on screen.
**Consequences.** Two stores to keep in sync; `profile_version` invalidates caches.

## ADR-003 — LLM extracts & narrates; Python scores & ranks
**Context.** Matching must be credible and explainable to non-technical users and judges.
**Decision.** The LLM does unstructured→structured extraction and writes rationale only.
All numeric scoring (coverage, adjacency, gap, provider rank) is deterministic Python.
**Consequences.** Reproducible, on-screen audit trail for every score; no black box.

## ADR-004 — Adjacency-weighted scoring encodes "shortest viable bridge"
**Context.** The spec's differentiator is favouring *minimal-leap* roles over aspirational ones.
**Decision.** `final = 0.55*coverage + 0.45*adjacency + 0.05*demand`, where
`adjacency = clamp(1 − 0.18*n_gaps − 0.06*level_deficit, 0, 1)`.
**Consequences.** A role you 70% qualify for and can finish in ~3 months outranks a role
you mostly qualify for but is a big leap. Weights are tunable; tracked here on change.

## ADR-006 — UI refresh stays on vanilla JS (React considered, declined)
**Context.** The first UI felt "blocky"; React was on the table as a possible fix.
**Decision.** Blockiness is a CSS/design concern, not a framework one — vanilla JS and React
render identical DOM + CSS. Refreshed the styling (softer cards, shadows, spacing,
transitions, refined palette, avatar, segmented tabs) and **kept vanilla JS**.
**Consequences.** Zero build step preserved → reliable clone-to-run. If the UI later grows
many reusable interactive components, revisit React then; it would not have changed the look.

## ADR-007 — Outcome model: idempotent, toggleable stages
**Context.** Re-tapping a progress stage stacked duplicate events; users expected a toggle.
**Decision.** `add_outcome` upserts (delete same key, then insert) so a stage is one row per
`(worker, role, state)`; `delete_outcome` un-marks it; provider placement scores are
**recomputed from the outcomes table** on every read, so untoggling a `placed` event reverts
the provider's blended score automatically.
**Consequences.** Stages are idempotent and toggleable; provider scores never drift out of
sync with the current outcomes.

## ADR-005 — Claude API guardrails
**Context.** `claude-opus-4-8` rejects several legacy params.
**Decision.** Default model `claude-opus-4-8`; `thinking={"type":"adaptive"}` on reasoning
calls; **never** send `temperature`/`top_p`/`top_k`/`budget_tokens`; structured outputs via
`messages.parse(output_format=...)`; stream chat and run extraction as a separate call.
**Consequences.** All Claude calls go through one helper so forbidden params can't slip in.

## ADR-006 — Frontend stays vanilla JS (not React)
**Context.** The UI looked flat/blocky and the question came up of whether that meant we
should move to React. Investigation showed the blockiness was *styling*, not the stack.
**Decision.** Keep the vanilla-JS SPA served directly by FastAPI; invest the effort in a
real CSS/design-system overhaul instead (webfonts, ambient background, glass panels,
connected stepper, conic score rings, skill meters, a bridge timeline). Two tiny `app.js`
hooks were added (a `meter()` helper and a `--p` ring variable); no JS IDs/classes changed.
**Consequences.** Preserves the logged "clone-to-run, no build step" advantage (`./run.sh`,
port 8000 — no node/Vite, no `:5173`). Modern CSS reaches the target aesthetic without a
framework, and a judge can still run the project with one command.

## ADR-007 — LLM provider: Claude → Groq
**Context.** A solo student build wants fast, low-cost (free-tier-friendly) inference;
the founder directed a swap to Groq. Groq exposes an OpenAI-compatible API, not
Anthropic's, so `messages.parse` / adaptive `thinking` have no direct equivalent.
**Decision.** Use the official `groq` SDK (`GROQ_API_KEY`), default model
`llama-3.3-70b-versatile`. Chat streams via `chat.completions.create(stream=True)`;
structured extraction uses `response_format={"type":"json_object"}` with the target
JSON schema injected into the system prompt, validated by Pydantic
(`model_validate_json`). The `system` prompt becomes the first message; no `thinking` arg.
`json_object` (not strict `json_schema`) is the portable choice — strict mode is limited
to a few newer Groq models. Supersedes ADR-005.
**Consequences.** One helper (`agent._parse_json`) centralises JSON-mode + validation, so
the LLM-extracts / Python-scores split is preserved and the deterministic ranking is
unchanged. Schemas were already flat (ADR/CLAUDE §5), so they round-trip cleanly. Trade-off:
no token-level schema guarantee — we rely on json_object + Pydantic validation instead.
