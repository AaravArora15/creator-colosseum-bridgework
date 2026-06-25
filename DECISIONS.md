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

## ADR-005 — Claude API guardrails
**Context.** `claude-opus-4-8` rejects several legacy params.
**Decision.** Default model `claude-opus-4-8`; `thinking={"type":"adaptive"}` on reasoning
calls; **never** send `temperature`/`top_p`/`top_k`/`budget_tokens`; structured outputs via
`messages.parse(output_format=...)`; stream chat and run extraction as a separate call.
**Consequences.** All Claude calls go through one helper so forbidden params can't slip in.
