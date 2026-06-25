# Demo persona — Raj Mehta, 48, Logistics Manager

A replayable seed persona for the end-to-end demo. Paste the **Story** below into the
"Tell your story" chat to reproduce the canonical demo path.

## Story (paste this into the chat)

> I'm Raj, 48. I spent 24 years in logistics — the last 11 as a logistics manager for a
> regional distribution firm running three depots. I planned delivery routes for a fleet
> of 40 vehicles, managed a team of 18 across two shifts, and owned a £2 million annual
> operations budget. I negotiated rates with haulage subcontractors and pretty much lived
> in our warehouse management system and a mountain of spreadsheets — I used the numbers to
> make real-time calls when a route fell over. Six months ago the firm moved to a
> third-party logistics platform and made my whole layer redundant. I've got a mortgage and
> two kids. I don't want to start from zero, but I honestly don't know where 24 years of
> this actually fits anymore.

## Skills the system should extract (expected SkillsProfile)

| skill_id | level | evidence |
|---|---|---|
| `ops.supply_chain` | 5 | "ran three depots, route planning for a fleet of 40 vehicles" |
| `ops.scheduling_resourcing` | 5 | "a team of 18 across two shifts" |
| `ops.process_optimization` | 4 | "made real-time calls when a route fell over" |
| `lead.team_management` | 4 | "managed a team of 18" |
| `stake.negotiation` | 4 | "negotiated rates with haulage subcontractors" |
| `stake.vendor_management` | 4 | "managed haulage subcontractors / 3PL relationships" |
| `proj.budget_management` | 4 | "owned a £2 million annual operations budget" |
| `tech.systems_administration` | 3 | "lived in our warehouse management system" |
| `data.spreadsheet_modeling` | 3 | "a mountain of spreadsheets" |
| `data.data_literacy` | 3 | "used the numbers to make real-time calls" |

(Notably absent → the gap: `data.sql_querying`.)

## Roles that should surface (actual engine output, top of the ranking)

The engine produces these (verified — see `tests/test_matching.py`):

1. **Production Planner (Advanced Manufacturing)** `role.mfg.production_planner` — **84%**
   (coverage 0.85, adjacency 0.75). His scheduling/resourcing L5 and supply-chain L5 are
   exactly the core; only gap is `ops.quality_control`.
2. **Supply Chain Analyst (Green Energy)** `role.green.supply_chain_analyst` — **83%**
   (coverage 0.825, adjacency 0.75). Only gap is `data.sql_querying` (0→2). **This is the
   role the demo showcases** — it's a top match *and* it tells the green-economy story.
3. **Process Improvement Lead (Manufacturing)** `role.mfg.process_improvement_lead` — ~53%.
4. **Solar Installation Coordinator** `role.green.solar_install_coordinator` — ~49%.

Crucially, **Energy Data Analyst** (`role.green.energy_data_analyst`) lands at only **~24%**
— it needs data_literacy L4 + SQL L3 + viz L3, i.e. several new skills — correctly
demonstrating the adjacency penalty rejecting an aspirational leap. That contrast (a 6-week
bridge to an 83% role vs. a multi-skill leap to a 24% one) is the spec's "shortest viable
bridge" thesis on screen.

> Demo note: the system surfaces several strong, adjacent matches; the user opens the
> **Supply Chain Analyst (Green Energy)** because the green economy is the headline growth
> sector. We do not hand-pick a single "winner" — the ranking is whatever the transparent
> scoring produces.

## Recommended bridge (for the hero role)

- Gap: `{ data.sql_querying: 0 → 2 }`.
- **Module:** "SQL for Business Analysts" — `prov.openlearn_analytics` (outcome_score 87,
  the highest-outcome provider covering this gap), 6 weeks, ~£450, online part-time.
- **Optional follow-on:** "Renewable Energy Supply Chains" — `prov.greenskills_academy`
  (81) — to contextualize existing supply-chain expertise for green energy, if it keeps
  the total ≤ 26 weeks.
- **Total:** ~6–14 weeks (well inside 3–6 months); `coverage_after` ≈ 0.95.
