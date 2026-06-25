"""Deterministic matching, gap, and bridge logic — the explainable core.

The LLM never touches these numbers. Every score is reproducible and rendered on
screen as an audit trail. Scoring constants live here and are logged in CLAUDE.md §6.
"""
from __future__ import annotations

from . import roles as R
from .schemas import (
    BridgeModule,
    BridgePlan,
    CostBand,
    RoleMatch,
    SkillGapItem,
    SkillRef,
    SkillsProfile,
)

# Scoring constants (see CLAUDE.md §5/§6 / DECISIONS.md ADR-004).
W_COVERAGE = 0.55
W_ADJACENCY = 0.45
W_DEMAND = 0.05
ADJ_GAP_PENALTY = 0.18
ADJ_DEFICIT_PENALTY = 0.06
ADJ_HINT_BONUS = 0.05
# Bridge guardrail: total core duration must land 3-6 months.
MAX_BRIDGE_WEEKS = 26
# Provider-selection weights.
SEL_OUTCOME = 0.6
SEL_COVERAGE = 0.25
SEL_AFFORDABILITY = 0.15


def _clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def _levels(profile: SkillsProfile) -> dict[str, int]:
    return {s.skill_id: s.level for s in profile.skills}


def _worker_context(profile: SkillsProfile) -> str:
    return f"{profile.summary} {profile.prior_occupation}".lower()


def _coverage_from_levels(levels: dict[str, int], role: dict) -> float:
    total_w = sum(rs["weight"] for rs in role["required_skills"]) or 1.0
    contrib = sum(
        rs["weight"] * _clamp(levels.get(rs["skill_id"], 0) / rs["min_level"])
        for rs in role["required_skills"]
    )
    return contrib / total_w


def score_role(profile: SkillsProfile, role: dict) -> RoleMatch:
    """Score a single role against a worker profile. Pure + deterministic."""
    levels = _levels(profile)
    ctx = _worker_context(profile)
    total_w = sum(rs["weight"] for rs in role["required_skills"]) or 1.0

    contrib = 0.0
    matched: list[SkillRef] = []
    missing: list[SkillGapItem] = []
    n_gaps = 0
    level_deficit = 0

    for rs in role["required_skills"]:
        sid, w, minl = rs["skill_id"], rs["weight"], rs["min_level"]
        wl = levels.get(sid, 0)
        contrib += w * _clamp(wl / minl) if minl else 0.0
        if wl >= minl:
            matched.append(SkillRef(skill_id=sid, label=R.label_for(sid)))
        else:
            n_gaps += 1
            level_deficit += minl - wl
            missing.append(
                SkillGapItem(
                    skill_id=sid,
                    label=R.label_for(sid),
                    current_level=wl,
                    required_level=minl,
                    deficit=minl - wl,
                    weight=w,
                )
            )

    coverage = contrib / total_w
    adjacency = _clamp(1 - ADJ_GAP_PENALTY * n_gaps - ADJ_DEFICIT_PENALTY * level_deficit)
    if any(h.lower() in ctx for h in role.get("adjacency_hints", [])):
        adjacency = _clamp(adjacency + ADJ_HINT_BONUS)

    demand = role.get("demand_signal", 0)
    final = _clamp(W_COVERAGE * coverage + W_ADJACENCY * adjacency + W_DEMAND * (demand / 100))

    missing.sort(key=lambda g: g.weight, reverse=True)
    band = role.get("typical_salary_band")
    return RoleMatch(
        role_id=role["id"],
        title=role["title"],
        sector=role["sector"],
        short_description=role.get("short_description", ""),
        coverage_score=round(coverage, 3),
        adjacency_score=round(adjacency, 3),
        final_score=round(final, 3),
        match_percent=round(final * 100),
        matched_skills=matched,
        missing_skills=missing,
        salary_band=CostBand(currency=band["currency"], amount=band["low"]) if band else None,
        demand_signal=demand,
    )


def rank_roles(profile: SkillsProfile, top_k: int = 5) -> list[RoleMatch]:
    matches = [score_role(profile, r) for r in R.get_roles()]
    matches.sort(key=lambda m: m.final_score, reverse=True)
    return matches[:top_k]


def compute_gap(profile: SkillsProfile, role: dict) -> list[SkillGapItem]:
    return score_role(profile, role).missing_skills


def effective_outcome(provider: dict, overrides: dict[str, int] | None = None) -> int:
    if overrides and provider["id"] in overrides:
        return overrides[provider["id"]]
    return provider.get("outcome_score", provider.get("seed_outcome_score", 0))


def build_bridge(
    profile: SkillsProfile, role: dict, outcome_overrides: dict[str, int] | None = None
) -> BridgePlan:
    """Greedy, outcome-ranked set-cover over provider modules to close the minimal gap.

    Selection score per candidate module:
        0.6*outcome + 0.25*coverage_fraction + 0.15*affordability
    Modules are sequenced foundational-first, then trimmed to <= 26 weeks (3-6 months);
    overflow goes to optional_followon.
    """
    match = score_role(profile, role)
    gap_required = {g.skill_id: g.required_level for g in match.missing_skills}
    uncovered = set(gap_required)
    total_gaps = len(gap_required) or 1

    # Candidate (provider, module, covers) where module reaches the needed level.
    candidates: list[tuple[dict, dict, set[str]]] = []
    max_cost = 1
    for p in R.PROVIDERS:
        for m in p["modules"]:
            covers = {
                ts["skill_id"]
                for ts in m["teaches_skills"]
                if ts["skill_id"] in gap_required and ts["target_level"] >= gap_required[ts["skill_id"]]
            }
            if covers:
                candidates.append((p, m, covers))
                max_cost = max(max_cost, m["cost"]["amount"])

    chosen: list[tuple[dict, dict, set[str]]] = []
    while uncovered and candidates:
        best = None
        best_score = -1.0
        for p, m, covers in candidates:
            new = covers & uncovered
            if not new:
                continue
            outcome = effective_outcome(p, outcome_overrides)
            coverage_frac = len(new) / total_gaps
            affordability = 1 - (m["cost"]["amount"] / max_cost)
            sel = (
                SEL_OUTCOME * (outcome / 100)
                + SEL_COVERAGE * coverage_frac
                + SEL_AFFORDABILITY * affordability
            )
            if sel > best_score:
                best_score = sel
                best = (p, m, new)
        if best is None:
            break
        p, m, new = best
        chosen.append((p, m, new))
        uncovered -= new
        candidates = [c for c in candidates if c[1]["module_id"] != m["module_id"]]

    # Sequence foundational-first: modules teaching a prerequisite skill come earlier.
    def seq_key(item: tuple[dict, dict, set[str]]):
        _p, m, _new = item
        max_tl = max((ts["target_level"] for ts in m["teaches_skills"]), default=0)
        has_prereq = any(R.PREREQS.get(ts["skill_id"]) for ts in m["teaches_skills"])
        return (1 if has_prereq else 0, max_tl, m["duration_weeks"])

    chosen.sort(key=seq_key)

    def to_module(item: tuple[dict, dict, set[str]], order: int) -> BridgeModule:
        p, m, new = item
        return BridgeModule(
            module_id=m["module_id"],
            title=m["title"],
            provider_id=p["id"],
            provider_name=p["name"],
            provider_outcome_score=effective_outcome(p, outcome_overrides),
            closes_skills=[SkillRef(skill_id=s, label=R.label_for(s)) for s in sorted(new)],
            duration_weeks=m["duration_weeks"],
            cost=CostBand(**m["cost"]),
            delivery=m.get("delivery", ""),
            order=order,
        )

    all_modules = [to_module(it, i + 1) for i, it in enumerate(chosen)]

    # Guardrail: keep core <= 26 weeks; overflow -> optional follow-on.
    core: list[BridgeModule] = []
    optional: list[BridgeModule] = []
    running = 0
    for mod in all_modules:
        if running + mod.duration_weeks <= MAX_BRIDGE_WEEKS or not core:
            core.append(mod)
            running += mod.duration_weeks
        else:
            optional.append(mod)
    for i, mod in enumerate(core):
        mod.order = i + 1

    # Coverage after completing the core bridge.
    after_levels = _levels(profile).copy()
    for mod in core:
        for ref in mod.closes_skills:
            after_levels[ref.skill_id] = max(
                after_levels.get(ref.skill_id, 0), gap_required.get(ref.skill_id, 0)
            )

    total_weeks = sum(m.duration_weeks for m in core)
    total_amount = sum(m.cost.amount for m in core)
    currency = core[0].cost.currency if core else "GBP"

    return BridgePlan(
        worker_id=profile.worker_id,
        target_role_id=role["id"],
        target_role_title=role["title"],
        modules=core,
        optional_followon=optional,
        total_duration_weeks=total_weeks,
        total_cost=CostBand(currency=currency, amount=total_amount),
        coverage_before=match.coverage_score,
        coverage_after=round(_coverage_from_levels(after_levels, role), 3),
    )
