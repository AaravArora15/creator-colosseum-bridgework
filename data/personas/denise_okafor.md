# Demo persona — Denise Okafor, 50, Facilities & Maintenance Supervisor

A third seed persona for the "Tell your story" chooser — a technical/facilities
background that bridges into **digital infrastructure**, distinct again from Raj
(operations) and Susan (healthcare admin). The **Story** below is the exact text sent
into the chat (served from `data/personas.json`).

## Story (sent into the chat)

> I'm Denise, 50. I spent 26 years in facilities and maintenance, the last 12 as
> maintenance supervisor for a large distribution centre. I ran the building-management
> and maintenance systems — HVAC, power, and the CMMS that logged every job — and I led a
> team of nine technicians across a 24/7 site. Health and safety was mine to own: I kept
> us compliant with every inspection and wrote the method statements and maintenance
> runbooks the whole team worked from. I helped run the site risk assessments, though the
> formal risk sign-off sat above me. I scheduled planned maintenance around production so
> we never stopped the line, and I was comfortable with the digital tools that ran the
> place. When the site was automated and consolidated, my position went. I know systems,
> safety, and keeping critical infrastructure running — I want to find where that's
> needed next.

## Skills the system should extract (expected SkillsProfile)

| skill_id | level | evidence |
|---|---|---|
| `tech.systems_administration` | 4 | "ran the building-management and maintenance systems — HVAC, power, CMMS" |
| `comp.health_safety` | 4 | "health and safety was mine to own … compliant with every inspection" |
| `lead.team_management` | 4 | "led a team of nine technicians across a 24/7 site" |
| `tech.technical_documentation` | 3 | "wrote the method statements and maintenance runbooks" |
| `ops.scheduling_resourcing` | 3 | "scheduled planned maintenance around production" |
| `tech.digital_tooling` | 3 | "comfortable with the digital tools that ran the place" |
| `comp.risk_management` | 2 | "helped run risk assessments … formal sign-off sat above me" |

## Roles that should surface (verified — engine on the expected profile)

1. **Data Center Operations Technician** `role.digital.data_center_ops_tech` — **90%**,
   single gap `comp.risk_management` (2 → 3). Her systems-admin L4, health-safety L4, and
   documentation are exactly the core. **This is the role the demo showcases.**
2. Then Cloud Support Associate (~55%) and IT Service Desk Coordinator (~49%) — lower
   because they want customer-relations she doesn't have; correctly ranked below.
3. Solar Installation Coordinator (~48%) shows a cross-sector option (her safety +
   scheduling transfer to green energy), but it isn't forced to the top.

## Recommended bridge (for the showcase role)

- Gap: `{ comp.risk_management: 2 → 3 }`.
- **Module:** "Workplace HSE & Risk" — `prov.safetyfirst_institute` (`mod.workplace_hse_cert`),
  5 weeks — formalizes the risk-assessment work she already did informally.
- **Total:** ~5 weeks, comfortably inside 3–6 months; `coverage_after` ≈ 1.0.
