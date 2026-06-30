# BridgeWork — Project Memory (CLAUDE.md)

This file is the **project/dev memory** for everyone (humans + AI agents) building
BridgeWork. It is NOT product data about an end user — per-worker data lives in
`memory/workers/<id>.md`. Keep the two separate.

Sections §4–§6 evolve over time (see the evolution rules at the bottom). Section §1
is **authoritative** and changes only with explicit sign-off.

---

## 1. Competition Rules (AUTHORITATIVE — do not edit without sign-off)

Entry: **Creator Colosseum Startup Competition** (global, online, free).

- **Eligibility:** student founders aged **13–18**.
- **What to build:** a realistic startup concept that addresses a clear problem with a
  thoughtful, practical solution. Early-stage is fine; clarity, originality, and
  feasibility matter more than completeness. A technical/coding component should ship a
  **public GitHub repo**.
- **What to submit (in question:answer format, as an uploaded document):**
  1. A written description of the startup idea.
  2. The problem being solved and why it matters.
  3. A detailed explanation of the solution and how it works.
  4. A basic execution / business plan.
  5. Identification of target users / market.
  - Plus (recommended): a ~5-minute pitch video; mockups/prototypes.
- **Judging criteria & weights (design every decision around these):**
  | Criterion | Weight | What it rewards |
  |---|---|---|
  | **Effort & Work Ethic** | **40%** | Effort that is *shown and measurable* — visible thought, countable work |
  | **Feasibility & Execution** | **25%** | A realistic plan; thoughtful, functional implementation; real-world workability |
  | **Potential Impact** | **25%** | A meaningful problem; real value; clearly defined audience the solution serves |
  | **Communication & Clarity** | **10%** | Clear idea, materials, demo; vision + plan well communicated |
  - Judged on originality, clarity, feasibility, and real-world impact **rather than polish or completeness.**

**Implication for this repo:** the 40% Effort criterion is the dominant lever and must be
*measurable*. Maintain a clean incremental commit history, the Decisions Log (§6),
`CHANGELOG.md`, curated datasets with provenance, tests, and docstrings.

---

## 2. Product North Star

BridgeWork finds the **shortest viable skill bridge** between where a displaced
mid-career worker (25–55) stands today and an adjacent, growing role the labour market
needs them in. The logic runs **worker-first** (extract their transferable skills, then
project outward to roles) — the opposite of course-catalogue platforms. The single
metric of success is **employment outcome** (got a job, at what salary, in how long) —
never course completions or satisfaction scores.

---

## 3. Architecture Conventions

- **Stack:** Python + FastAPI backend; vanilla-JS SPA served by FastAPI; SQLite +
  per-worker markdown memory.
- **Pydantic v2** everywhere for API models and LLM structured outputs.
- **LLM API — Groq (authoritative — follow exactly):**
  - Official `groq` Python SDK; `groq.Groq()` reads `GROQ_API_KEY`. OpenAI-compatible
    surface (`client.chat.completions.create(...)`).
  - Model: **`llama-3.3-70b-versatile`** by default for both chat and extraction
    (override via `BRIDGEWORK_CHAT_MODEL` / `BRIDGEWORK_EXTRACT_MODEL`). If you switch to
    a cheaper/faster model for the extraction pass, log it in §6 / DECISIONS.md.
  - Structured outputs via `response_format={"type": "json_object"}` + a JSON-schema hint
    in the system prompt, validated with `PydanticModel.model_validate_json(...)` (see
    `agent._parse_json`). Keep LLM schemas flat (no recursion); enforce numeric ranges in
    the prompt + a Python clamp. Groq strict `json_schema` mode is only on a few newer
    models, so `json_object` is the portable default.
  - The `system` prompt is passed as the first `{"role": "system"}` message (no separate
    `system=` arg). No Anthropic-style `thinking`/adaptive param exists — omitted.
  - Chat via `chat.completions.create(..., stream=True)`, reading
    `chunk.choices[0].delta.content`; never parse JSON out of the token stream — run
    extraction as a **separate** non-streaming call after the turn.
- **Division of labour:** the **LLM extracts & narrates**; **Python scores & ranks**
  (deterministic, reproducible, rendered on screen as an audit trail).
- **Session-end harvest:** when a working session produces durable project learnings,
  propose Decisions-Log (§6) entries for them; append the approved ones.

---

## 4. Domain Taxonomy — v1 (SOURCE OF TRUTH: `data/taxonomy.json`)

Every skill referenced anywhere (worker profiles, role requirements, provider modules,
gaps) MUST use a `skill_id` from this taxonomy. Levels are integers **1–5**
(1 = aware/basic, 3 = independently competent, 5 = expert/can lead others).

8 categories, 26 skills (`category` → `skill_id`):

- **ops** — `ops.process_optimization`, `ops.supply_chain`, `ops.scheduling_resourcing`, `ops.quality_control`
- **lead** — `lead.team_management`, `lead.training_mentoring`, `lead.conflict_resolution`
- **data** — `data.data_literacy`, `data.spreadsheet_modeling`, `data.sql_querying`, `data.data_visualization`
- **stake** — `stake.negotiation`, `stake.customer_relations`, `stake.vendor_management`
- **comp** — `comp.regulatory_compliance`, `comp.health_safety`, `comp.risk_management`
- **tech** — `tech.systems_administration`, `tech.digital_tooling`, `tech.technical_documentation`
- **proj** — `proj.project_coordination`, `proj.budget_management`, `proj.change_management`
- **comms** — `comms.written_communication`, `comms.presentation`, `comms.cross_cultural`

`data/taxonomy.json` carries a matching `"version"` field. If the taxonomy changes,
bump the version in BOTH this section and the JSON, and append a §6 entry.

---

## 5. Data Contracts

- `data/taxonomy.json` — `{version, prerequisites, skills:[{skill_id, category, label, definition}]}`.
- `data/roles.json` — roles with `required_skills:[{skill_id, weight(0–1), min_level(1–5)}]`,
  `sector` ∈ {green_energy, digital_infrastructure, healthcare_operations, advanced_manufacturing},
  `typical_salary_band`, `demand_signal(0–100)`, `adjacency_hints`.
- `data/providers.json` — providers with `outcome_score(0–100)` and `modules:[{teaches_skills:[{skill_id, target_level}], duration_weeks, cost}]`.
- Scoring (deterministic, in `backend/matching.py`):
  `coverage = Σ(w·clamp(level/min_level,0,1)) / Σw`;
  `adjacency = clamp(1 − 0.18·n_gaps − 0.06·level_deficit, 0, 1)` (+0.05 adjacency-hint bonus, capped);
  `final = 0.55·coverage + 0.45·adjacency + 0.05·(demand/100)`.
- Bridge total duration must land **12–26 weeks** (3–6 months); clamp/trim to fit.

---

## 6. Decisions Log (APPEND-ONLY, newest at bottom)

- 2026-06-25 — Created public repo `creator-colosseum-bridgework`. Initial commit = spec.
- 2026-06-25 — Stack locked: Python + FastAPI + vanilla-JS SPA; SQLite + per-worker
  markdown memory. Rationale: reliable clone-to-run, one language surface for a solo build.
- 2026-06-25 — Adopted transferable-skills **taxonomy v1** (8 categories, 26 skills).
- 2026-06-25 — Matching split: LLM extracts skills + writes adjacency/bridge rationale;
  Python does all numeric scoring so the ranking is reproducible and explainable on screen.
- 2026-06-25 — `final_score` weights set to coverage 0.55 / adjacency 0.45 / demand 0.05,
  so a role you 70% qualify for and can finish in ~3 months beats a role you mostly
  qualify for but is a big leap. This encodes the spec's "shortest viable bridge" thesis.
- 2026-06-25 — Prototype built end-to-end (FastAPI backend + vanilla-JS SPA) and verified:
  13 unit tests pass; the deterministic engine on the Raj persona ranks Production Planner
  (84%) and Supply Chain Analyst / Green Energy (83%) at the top, with the aspirational
  Energy Data Analyst at 24% — confirming the adjacency penalty works. Decision: keep the
  datasets honest and let the transparent scoring pick the order; do NOT hand-rig a
  predetermined "hero" role (it would undermine the explainability selling point).
- 2026-06-25 — Verified the outcome→provider feedback loop live: a `placed` event nudged a
  provider's blended placement score 87 → 91 (0.7·seed + 0.3·empirical), as designed.
- 2026-06-25 — Drafted the submission Q&A (`docs/submission.md`) and the pitch script +
  slide outline (`docs/pitch.md`).
- 2026-06-30 — Frontend visual overhaul (still vanilla, no build step): added a webfont
  pair (Sora/Inter), an ambient aurora background, glass panels, a connected stepper,
  conic role-match score rings, skill-level meters, and a vertical bridge timeline. Pure
  CSS + 2 tiny `app.js` hooks (`meter()`, a `--p` ring var); all JS IDs/classes preserved.
- 2026-06-30 — **Provider swap: Claude → Groq** (per founder direction). Now the official
  `groq` SDK (`GROQ_API_KEY`), default model `llama-3.3-70b-versatile`, OpenAI-compatible
  `chat.completions`. Structured extraction moved from `messages.parse(output_format=…)`
  to `response_format={"type":"json_object"}` + `model_validate_json` (helper
  `agent._parse_json`); adaptive `thinking` dropped (no Groq equivalent); `system` is now
  the first message. Rationale: faster + free-tier-friendly inference for a solo student
  build. The LLM-extracts / Python-scores division of labour is unchanged, so the
  deterministic ranking is unaffected. Supersedes the Claude convention in §3 and ADR-005.
- 2026-06-30 — New data contract `data/personas.json` (`{version, personas:[{id, name,
  age, former_role, sector_label, headline, blurb, story}]}`), served at `GET /api/personas`.
  Replaced the open-ended chat start with a "Tell your story" chooser: 3 demo workers (Raj
  / logistics→manufacturing+green, Susan / healthcare admin→healthcare-ops, Denise /
  facilities→digital-infra) plus a "Tell your own story" path that shows a what-to-include
  checklist to remove prompt ambiguity. Personas span different people + all four sectors
  on purpose, to demonstrate the engine has **no persona bias** — picking a demo sends its
  `story` through the *same* live extraction path a real worker takes (no faked
  transcripts). New expected-output docs `data/personas/{susan_whitfield,denise_okafor}.md`;
  top roles verified on the deterministic engine (Susan → Patient Services Coordinator 100%
  / Healthcare Ops Admin 90%; Denise → Data Center Ops Technician 90%). `label_for` now
  humanizes any off-taxonomy `skill_id` for display, and the progress tab shows readable
  role titles instead of raw `role_id`s.
- 2026-06-30 — Widened the target audience from **40–55 → 25–55** (per founder direction)
  across all copy (§2 North Star, landing stat, prompts, README, specs, submission). Brings
  in younger displaced/automation-hit workers; the engine/datasets are age-agnostic so no
  scoring change. NOTE: "mid-career" phrasing is now loose at the 25 end — left as-is for
  now; revisit the framing wording if the founder wants.
- 2026-06-30 — **Vercel deploy-ready** (no build step): single ASGI function. Added
  `api/index.py` (re-exports `backend.main:app`, puts repo root on `sys.path`), `vercel.json`
  (routes `/(.*)` → the function; `includeFiles` bundles `backend/**`, `frontend/**`,
  `data/**`), `.vercelignore`, and `DEPLOY.md`. `config.py` now routes stateful files (SQLite
  DB + per-worker memory) to a writable `_STATE_DIR` — `/tmp/bridgework` when `VERCEL` is set,
  else `BASE_DIR` (local unchanged); override via `BRIDGEWORK_STATE_DIR`. `store.init_db`
  mkdir's the DB parent for serverless cold starts. Caveats documented: `/tmp` is ephemeral
  (demo-scoped state) and SSE may buffer on serverless — both acceptable for the demo, with
  durable-DB / long-lived-host paths noted in `DEPLOY.md`.

---

### How this file evolves (the mechanism)

1. **Append** a dated bullet to §6 on any durable decision (a tuned weight, a new
   convention, a renamed skill). Never rewrite history — only append.
2. **Version** §4: if the taxonomy changes, bump the version here and in
   `data/taxonomy.json` together, then add a §6 entry pointing at the change.
3. **Trigger:** update on data-contract changes, scoring-constant tuning, new
   role/sector categories, or a recurring chat insight becoming a rule. Routine code
   edits do NOT trigger an update.
4. **Authority:** §1 is locked (sign-off only); §4–§6 evolve freely so the AI can never
   corrupt the locked competition facts.
