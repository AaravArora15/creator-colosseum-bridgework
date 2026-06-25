# BridgeWork

**The shortest bridge from your experience to your next role.**

BridgeWork is an AI career-transition platform for mid-career workers (40–55) whose jobs
are being automated away. Instead of dropping them into a course catalogue, it starts with
**them**: a conversation extracts the transferable skills hidden in their career story,
matches them to *adjacent* growing roles, computes the **minimal skill gap**, and prescribes
the shortest viable "bridge" — typically a few months, not a degree.

> Built for the **Creator Colosseum Startup Competition** (student founders, 13–18).
> Live source: https://github.com/AaravArora15/creator-colosseum-bridgework

---

## The idea in 20 seconds

Every existing platform (Coursera, LinkedIn Learning, government schemes) starts with
**courses** and asks the worker to find themselves in the catalogue. BridgeWork reverses the
logic: it starts with the **worker** and builds the pathway outward. And it measures success
by one thing only — **did the worker get a job, at what salary, in how long** — never course
completions or satisfaction scores.

---

## What it does (the worker-first loop)

```
  "Tell your story"  ──►  LLM extracts transferable skills
   (streaming chat)              │
        ▲                        ▼
        │        memory/workers/<id>.md  ◄── persists across sessions
   resume next visit             │
        │                        ▼
        └──────────  Skills profile ──► Ranked adjacent roles (explainable scores)
                                              │
                                              ▼
                          Minimal skill gap ──► 3–6 month bridge (outcome-ranked providers)
                                              │
                                              ▼
                          Outcome tracker  ──► feeds provider placement scores
```

## Architecture

```
 Browser (vanilla-JS SPA)
        │  fetch + SSE
        ▼
 FastAPI (backend/main.py)
   ├── agent.py     →  Claude (claude-opus-4-8): streaming chat, messages.parse extraction,
   │                   adjacency notes, bridge rationale          [LLM extracts & narrates]
   ├── matching.py  →  deterministic scoring / gap / bridge       [Python scores & ranks]
   ├── memory.py    →  per-worker markdown memory (cross-session)
   ├── store.py     →  SQLite (history, profiles, outcomes, provider tallies)
   └── roles.py     →  loads + validates data/*.json
                          │
                          ▼
        data/  taxonomy.json · roles.json · providers.json · personas/
```

The split is the point: **the LLM does the unstructured→structured work and writes prose;
all numeric scoring is deterministic Python**, so every match score is reproducible and
shown on screen as an audit trail — explainable, not a black box.

## Quickstart (clone → run in ~2 minutes)

```bash
git clone https://github.com/AaravArora15/creator-colosseum-bridgework
cd creator-colosseum-bridgework
cp .env.example .env          # add ANTHROPIC_API_KEY for the AI features
./run.sh                      # creates venv, installs deps, starts the server
# open http://localhost:8000
```

The deterministic engine (matching, gap, bridge, outcomes, the whole UI) runs **without** an
API key. The AI chat and skill-extraction need `ANTHROPIC_API_KEY` (and credits on the account).

## The five-step model → the code

| Step | What it does | Module |
|---|---|---|
| 1 · Skills Archaeology | Conversational onboarding extracts transferable skills | `backend/agent.py`, `backend/prompts/` |
| 2 · Labour-Market Matching | Score & rank adjacent growth-sector roles | `backend/matching.py`, `data/roles.json` |
| 3 · The Skill Bridge | Compute the minimal gap + a 3–6 month plan | `backend/matching.py` |
| 4 · Accredited Delivery | Outcome-ranked provider modules | `data/providers.json`, `backend/matching.py` |
| 5 · Outcome Tracking | Track placement; feed it back into recommendations | `backend/store.py` |
| Memory across sessions | Per-worker markdown the AI reads & rewrites | `backend/memory.py` |

## The scoring (explainable on purpose)

For each role: `coverage` = weighted fraction of requirements already met (partial credit
below the required level); `adjacency = 1 − 0.18·gaps − 0.06·level_deficit` (+ a small
prior-occupation bonus) — this rewards *minimal-leap* roles; and
`final = 0.55·coverage + 0.45·adjacency + 0.05·demand`. A role you're 70% qualified for and
can finish in ~3 months beats one you mostly qualify for but is a big leap — the spec's
"shortest viable bridge" thesis, encoded. (Verified on the demo persona: see
`tests/test_matching.py`.)

## What's real vs. stubbed (honesty)

- **Real:** streaming AI chat; skill extraction into a persistent markdown memory file; the
  skills taxonomy; role matching with explainable scores; minimal-gap bridge computation;
  outcome-ranked provider selection; the outcome tracker and its feedback into provider
  scores; the full UI. 13 passing unit tests cover the deterministic core.
- **Curated (not yet live):** `roles.json` and `providers.json` are hand-built from public
  labour-market patterns rather than a live job-postings API.
- **Future:** live job-feed ingestion and at-scale adaptive retraining of the matcher.

## How this maps to the judging criteria

| Criterion | Weight | Where to see it |
|---|---|---|
| **Effort & Work Ethic** | 40% | Incremental commit history; `DECISIONS.md` (ADR); `CHANGELOG.md`; curated datasets with provenance (`data/README.md`); 13 unit tests; docstrings; the evolving `CLAUDE.md` Decisions Log |
| **Feasibility & Execution** | 25% | Clone-to-run in ~2 min; working AI + deterministic engine; honest "real vs stubbed"; a realistic 3-phase plan |
| **Potential Impact** | 25% | 1.5–2M UK / 100M+ OECD displaced workers; a free-to-the-worker model; the human demo (Raj) |
| **Communication & Clarity** | 10% | This README; the plain-language UI for non-technical 40–55 users; the demo script |

## Demo

Use `data/personas/raj_mehta.md` — paste Raj's story into "Tell your story", watch skills
extract live, reopen the session to prove memory persists, view ranked roles, open
**Supply Chain Analyst (Green Energy)**, see the one-skill gap and ~6-week bridge, then mark
an outcome and watch the provider's score move.

## Project docs

- `CLAUDE.md` — competition rules + judging criteria (authoritative), architecture
  conventions, the domain taxonomy, and an **append-only Decisions Log** that evolves as the
  project learns.
- `DECISIONS.md` — architecture decision record. `CHANGELOG.md` — dated progress.
- `data/README.md` — how the datasets were curated.

## Roadmap

1. **Pilot** — one regional jobcentre cohort; swap the curated roles for a live job feed.
2. **Providers + employers** — onboard accredited providers; first employer success-fee deals.
3. **Scale** — more sectors/geographies; the outcomes dataset becomes the moat.

## Tech

Python · FastAPI · Pydantic v2 · SQLite · vanilla-JS SPA · Anthropic Claude (`claude-opus-4-8`).

## AI assistance

Built with help from Claude (Anthropic) for design, code, and the datasets, directed and
reviewed throughout. Decisions and trade-offs are logged in `DECISIONS.md` and `CLAUDE.md`.
