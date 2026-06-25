# BridgeWork — Written Submission (Question & Answer)

*Creator Colosseum Startup Competition. This is the question:answer document for the
"Additional Info" upload. Lightly edit the bracketed bits (e.g. real effort numbers) before
submitting.*

---

**Q1 — What is BridgeWork, in one sentence?**

BridgeWork is an AI-powered career-transition platform that finds the *shortest viable
bridge* between where a displaced mid-career worker stands today and an adjacent, growing
role the labour market actually needs them in — by extracting the transferable skills hidden
in their career story, matching them to reachable roles, and prescribing only the minimal
training that's missing.

---

**Q2 — What problem are you solving, and why does it matter?**

Automation, AI, and the green-energy transition are destroying routine jobs while creating
new ones — but the people being displaced are not the people being hired. The hardest hit
are mid-career workers aged 40–55: logistics managers, factory supervisors, administrative
coordinators, bank tellers. In the UK alone, over **1.5 million** routine jobs face high
automation risk this decade, the majority held by this age group.

The tragedy is not that these workers lack ability — it's that every system built to help
them was designed for someone else. Coursera and LinkedIn Learning assume a young, digitally
fluent learner who already knows what to study. Government retraining schemes hand out
generic course vouchers without solving the matching problem, producing low uptake, low
completion, and poor employment outcomes while spending significant public money.

The result is **structural unemployment** — a coordination failure where willing workers and
available employers never connect, not because jobs don't exist but because the
infrastructure to bridge them doesn't. It matters because the cost is permanent wage
scarring, longer welfare dependence, worse health, harm to children's outcomes, and a real
drag on productivity and social stability. Coordination failures do not fix themselves.

---

**Q3 — What is your solution and how does it work, in detail?**

BridgeWork runs in five steps:

1. **Skills Archaeology.** The worker tells their career story in a calm, conversational
   chat. Our AI extracts the granular, *transferable* competencies embedded in their work
   history — skills they may not even recognise as marketable — and saves them to a private
   per-worker memory file that persists across sessions, so they never have to start over.
2. **Labour-Market Matching.** We map that skills profile against a structured set of
   growth-sector roles (green energy, digital infrastructure, healthcare operations,
   advanced manufacturing) and rank the *adjacent* roles genuinely reachable from where the
   worker stands — favouring minimal-leap roles over aspirational ones.
3. **The Skill Bridge.** For a chosen role we compute the precise minimal skill gap — the
   difference between the role's requirements and what the worker already has — and
   prescribe only what's missing: typically a 3–6 month plan, not a degree.
4. **Accredited Delivery.** We don't build courses; we curate accredited provider modules,
   *ranked by employment outcomes* (placement rates) rather than satisfaction scores.
5. **Outcome Tracking.** We follow the worker through placement and feed every outcome back
   into the system, so a provider whose graduates get hired rises in our recommendations and
   the matching improves with every user.

We built a working prototype of all five steps (Python + FastAPI backend, a vanilla-JS web
app, Anthropic's Claude for the conversation and extraction). The design principle: **the AI
extracts and explains in plain language; all the scoring is deterministic Python**, so every
match score is reproducible and shown on screen — explainable, not a black box.

---

**Q4 — What makes BridgeWork original?**

Two things. First, the **direction of the logic**: every existing platform starts with a
course catalogue and asks the worker to find themselves in it; BridgeWork starts with the
worker and builds the pathway outward. That is an architectural difference, not cosmetic — it
changes the experience, the relevance of the output, and ultimately whether the worker gets
hired. Second, the **unit of success**: others measure course completions and satisfaction
(easy to measure, largely irrelevant). BridgeWork measures one thing — *did the worker get a
job, at what salary, in how long* — and every design decision flows from that.

---

**Q5 — Who are your users, and how big is the market?**

Primary users: mid-career workers aged 40–55 in routine roles facing automation — an
estimated **1.5–2 million in the UK** over the next decade, and **over 100 million across
OECD economies**. The product is designed for them specifically: plain language, large text,
no jargon, and a tone that respects 20+ years of experience.

Secondary beneficiaries (and our payers): employers in growth sectors with hundreds of
thousands of unfilled UK roles, accredited training providers seeking qualified students,
and governments that currently overspend on generic schemes with weak outcomes.

---

**Q6 — What is the business / revenue model?**

The displaced worker pays **nothing**. BridgeWork charges the three parties who benefit most:
**employers** pay a success fee for pre-qualified, role-ready candidates (cheaper and
better-fit than recruitment); **training providers** pay for qualified referrals and for
placement in our outcome-ranked directory; **governments** pay per *successful employment
outcome* — far less than they currently spend per head on generic voucher schemes.

This is grounded in economics: the problem is a coordination failure whose *social* return
(lower welfare spend, higher productivity, less inequality) far exceeds the private return
any single actor can capture — a classic public-goods underinvestment. By charging the
beneficiaries, BridgeWork aligns private incentive with social benefit, making it
commercially sustainable where purely public solutions have failed.

---

**Q7 — What is your execution plan?**

- **Phase 0 — built (this prototype):** working chat-based skills extraction with persistent
  per-worker memory; a curated transferable-skills taxonomy; role matching with transparent,
  explainable scores; minimal-gap bridge generation; an outcome-ranked provider directory;
  and an outcome tracker that feeds back into provider scores. Covered by unit tests.
- **Phase 1 (≈3 months):** pilot with one regional jobcentre / local-authority cohort;
  replace the curated roles dataset with a live job-postings feed; validate skill-gap
  accuracy against real hires.
- **Phase 2 (6–12 months):** onboard accredited providers; sign first employer success-fee
  agreements; instrument the outcome-feedback loop at scale.
- **Phase 3:** expand sectors and geographies. The proprietary dataset of *which pathways
  actually lead to jobs* becomes the defensible moat — it improves with every placement.

We deliberately scoped the prototype to prove the **novel** parts (worker-first extraction,
minimal-bridge logic, outcome ranking) rather than rebuild a generic course marketplace.

---

**Q8 — What is actually built versus planned? (honesty)**

- **Built and working:** streaming AI chat; real-time skill extraction into a persistent
  markdown memory file; the skills taxonomy; role matching with explainable scores;
  minimal-gap bridge computation; outcome-ranked provider selection; the outcome tracker and
  its feedback into provider scores; the full web UI. 13 passing unit tests cover the
  deterministic core.
- **Curated, not yet live:** the roles and providers datasets are hand-built from public
  labour-market patterns rather than a live API.
- **Future:** live job-feed ingestion and at-scale adaptive retraining of the matcher.

We state this explicitly in the repository's README because we would rather be trusted than
oversell — and the competition judges feasibility "rather than completeness."

---

**Q9 — How did you build it, and what was the effort?**

Solo build: Python + FastAPI backend, a vanilla-JavaScript web app, SQLite, and Anthropic's
Claude (`claude-opus-4-8`) for the conversation and skill extraction. We hand-curated the
transferable-skills taxonomy (8 categories, 26 skills), 13 growth-sector roles, and 7
accredited providers from public sources. The work is measurable in the public repository: an
incremental commit history, an architecture decision record (`DECISIONS.md`), a dated
changelog (`CHANGELOG.md`), a project memory file (`CLAUDE.md`) with an append-only decisions
log, unit tests, and docstrings throughout. *[Insert your real numbers: ~X hours over Y days,
Z commits.]*

Public repository: **https://github.com/AaravArora15/creator-colosseum-bridgework**

---

**Q10 — What is your single metric of success?**

Employment outcomes — did the worker get a job, at what salary, and how long it took.
Nothing else.
