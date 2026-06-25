# BridgeWork datasets

These curated datasets are the backbone of the matching engine. They are **hand-built**
(effort evidence) and are designed to be swapped for live feeds later.

## `taxonomy.json`
The transferable-skills taxonomy: 8 categories, 26 skills, levels 1–5, a `prerequisites`
map (for sequencing bridges), and a `version`. **Every** `skill_id` used anywhere in the
system comes from here. Sourced from a pragmatic synthesis of transferable-competency
frameworks common to operations, leadership, data, compliance, and project work.

## `roles.json`
13 growth-sector roles across green energy, digital infrastructure, healthcare operations,
and advanced manufacturing. Each role lists `required_skills` (taxonomy `skill_id` +
`weight` 0–1 + `min_level` 1–5), a salary band, a `demand_signal` (0–100 hiring-heat stub),
and `adjacency_hints` (prior occupations it's reachable from). Required-skill levels and
weights reflect common patterns in public job postings for these roles. The set is seeded
so a logistics-manager background reaches ≥3 roles at low cost.

## `providers.json`
7 accredited training providers and their modules. Each module maps to taxonomy skills
with the `target_level` reached on completion, plus duration, cost, and delivery mode. Each
provider has an `outcome_score` (0–100) — a placement-rate proxy that the outcome tracker
nudges at runtime (`0.7*seed + 0.3*empirical`). Provider/module selection for a bridge
ranks by `0.6*outcome + 0.25*gap-coverage + 0.15*affordability`.

## `personas/raj_mehta.md`
The replayable demo persona (48-year-old logistics manager) with the story to paste, the
skills the system should extract, the roles it should surface, and the bridge it should
recommend.

> **What's real vs. stubbed:** the taxonomy and the matching/scoring logic are real and
> deterministic. The roles, providers, and outcome scores are hand-curated stand-ins for
> what would later be a live job-postings feed and real provider placement data.
