# Demo persona — Susan Whitfield, 53, GP Practice & Care Home Administrator

A second seed persona for the "Tell your story" chooser — a different person, sector,
and skill shape from Raj, so the demo shows the engine has no built-in "winner". The
**Story** below is the exact text sent into the chat (served from `data/personas.json`).

## Story (sent into the chat)

> I'm Susan, 53. For about 22 years I ran the administrative side of healthcare services
> — the last nine as practice manager for a busy GP surgery, and before that as
> administrator at a 60-bed care home. I owned our CQC compliance: I prepped for every
> inspection, kept our policies and records audit-ready, and we passed each time. I built
> the staff rotas for around 30 clinical and reception staff across early and late shifts,
> and I rewrote our booking and onboarding processes when they got clogged — cut our
> wait-list errors right down. I wrote most of our patient-facing letters and internal
> procedures, and I was the person families came to when they were upset or a complaint
> needed calming. I used our practice management system every day, though I wouldn't call
> myself a tech expert. Last year the surgery merged into a regional group and my role was
> cut. I've got decades of knowing how to keep a service running — I just need to know
> where that lands now.

## Skills the system should extract (expected SkillsProfile)

| skill_id | level | evidence |
|---|---|---|
| `comp.regulatory_compliance` | 4 | "owned CQC compliance … passed every inspection" |
| `ops.scheduling_resourcing` | 4 | "staff rotas for ~30 staff across early and late shifts" |
| `ops.process_optimization` | 4 | "rewrote booking and onboarding processes … cut wait-list errors" |
| `comms.written_communication` | 4 | "wrote patient-facing letters and internal procedures" |
| `stake.customer_relations` | 4 | "the person families came to … a complaint needed calming" |
| `lead.conflict_resolution` | 3 | "a complaint needed calming" |
| `lead.team_management` | 3 | "practice manager … reception staff" |
| `tech.digital_tooling` | 2 | "used the practice management system … not a tech expert" |

## Roles that should surface (verified — engine on the expected profile)

1. **Patient Services Coordinator** `role.health.patient_coordinator` — **100%** (no gap):
   customer-relations L4, scheduling L4, written-comm L4 are exactly the core.
2. **Healthcare Operations Administrator** `role.health.care_ops_admin` — **90%**, single
   gap `tech.digital_tooling` (2 → 3). **This is the role the demo showcases** — a strong
   match with one short, finishable bridge.
3. Then IT Service Desk Coordinator (~41%) and Operations Coordinator / Digital Health
   (~34%) — correctly lower; they need project-coordination and data skills she lacks.

## Recommended bridge (for the showcase role)

- Gap: `{ tech.digital_tooling: 2 → 3 }`.
- **Module:** "Digital Health Systems" — `prov.healthops_partners` (`mod.digital_health_systems`),
  6 weeks — contextualizes her tooling fluency for a digital-health setting.
- **Total:** ~6 weeks, well inside the 3–6 month envelope; `coverage_after` ≈ 1.0.
