"""Tests for the deterministic matching engine (no API key needed)."""
from backend import matching, roles as R


def test_taxonomy_is_consistent():
    # Every skill referenced by a role/provider must exist in the taxonomy.
    for role in R.ROLES:
        for rs in role["required_skills"]:
            assert rs["skill_id"] in R.SKILLS
    for p in R.PROVIDERS:
        for m in p["modules"]:
            for ts in m["teaches_skills"]:
                assert ts["skill_id"] in R.SKILLS


def test_raj_top_matches_are_operations_adjacent(raj):
    ranked = matching.rank_roles(raj, top_k=13)
    top_two = {m.role_id for m in ranked[:2]}
    # His two strongest, most-adjacent matches:
    assert top_two == {"role.mfg.production_planner", "role.green.supply_chain_analyst"}
    assert ranked[0].final_score > 0.8 and ranked[1].final_score > 0.8


def test_supply_chain_analyst_gap_is_only_sql(raj):
    sca = next(m for m in matching.rank_roles(raj, top_k=13)
               if m.role_id == "role.green.supply_chain_analyst")
    gap_ids = {g.skill_id for g in sca.missing_skills}
    assert gap_ids == {"data.sql_querying"}
    assert sca.match_percent >= 80


def test_adjacency_penalty_rejects_aspirational_leap(raj):
    ranked = {m.role_id: m for m in matching.rank_roles(raj, top_k=13)}
    sca = ranked["role.green.supply_chain_analyst"]
    eda = ranked["role.green.energy_data_analyst"]
    # The Energy Data Analyst needs several brand-new data skills -> much lower despite
    # overlapping sector. This is the "shortest viable bridge" thesis in a number.
    assert eda.final_score < sca.final_score
    assert eda.adjacency_score < sca.adjacency_score
    assert len(eda.missing_skills) > len(sca.missing_skills)


def test_scores_are_bounded(raj):
    for m in matching.rank_roles(raj, top_k=13):
        assert 0.0 <= m.coverage_score <= 1.0
        assert 0.0 <= m.adjacency_score <= 1.0
        assert 0.0 <= m.final_score <= 1.0
