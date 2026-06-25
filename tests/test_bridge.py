"""Tests for skill-gap + bridge generation and the outcome feedback loop."""
import tempfile

from backend import matching, roles as R, store
from backend.schemas import OutcomeEventIn


def test_bridge_for_supply_chain_analyst_is_one_sql_module(raj):
    role = R.get_role("role.green.supply_chain_analyst")
    plan = matching.build_bridge(raj, role)
    # Minimal bridge: a single SQL module from the highest-outcome provider.
    assert len(plan.modules) == 1
    mod = plan.modules[0]
    assert mod.module_id == "mod.sql_foundations"
    assert mod.provider_id == "prov.openlearn_analytics"
    assert "data.sql_querying" in {s.skill_id for s in mod.closes_skills}


def test_bridge_lands_within_3_to_6_months(raj):
    for role in R.ROLES:
        plan = matching.build_bridge(raj, role)
        # Core bridge must be at most 6 months; overflow goes to optional follow-on.
        assert plan.total_duration_weeks <= matching.MAX_BRIDGE_WEEKS


def test_bridge_improves_coverage(raj):
    role = R.get_role("role.green.supply_chain_analyst")
    plan = matching.build_bridge(raj, role)
    assert plan.coverage_after >= plan.coverage_before
    assert plan.coverage_after >= 0.95  # closing the one SQL gap finishes the role


def test_outcome_placed_nudges_provider_score():
    # Isolated DB so the test never touches the app's bridgework.db.
    with tempfile.NamedTemporaryFile(suffix=".db") as tmp:
        store.init_db(tmp.name)
        before = store.effective_outcomes()["prov.metrolytics"]
        # A worker placed after a bridge that used a Metrolytics module.
        store.add_outcome(
            OutcomeEventIn(
                worker_id="w1", role_id="role.green.supply_chain_analyst",
                state="placed", salary_offered=42000, provider_ids=["prov.metrolytics"],
            )
        )
        after = store.effective_outcomes()["prov.metrolytics"]
        # A placement (100% empirical on 1 attempt) pulls the blended score up.
        assert after > before
    store.init_db()  # restore default connection for any later use
