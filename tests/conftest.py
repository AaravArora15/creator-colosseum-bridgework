"""Shared test fixtures: the Raj Mehta persona profile."""
import pytest

from backend.schemas import SkillsProfile, WorkerSkill


@pytest.fixture
def raj() -> SkillsProfile:
    return SkillsProfile(
        worker_id="raj",
        summary="A 48-year-old logistics manager displaced by automation",
        prior_occupation="logistics manager",
        years_experience=24,
        skills=[
            WorkerSkill(skill_id="ops.supply_chain", level=5),
            WorkerSkill(skill_id="ops.scheduling_resourcing", level=5),
            WorkerSkill(skill_id="ops.process_optimization", level=4),
            WorkerSkill(skill_id="lead.team_management", level=4),
            WorkerSkill(skill_id="stake.negotiation", level=4),
            WorkerSkill(skill_id="stake.vendor_management", level=4),
            WorkerSkill(skill_id="proj.budget_management", level=4),
            WorkerSkill(skill_id="tech.systems_administration", level=3),
            WorkerSkill(skill_id="data.spreadsheet_modeling", level=3),
            WorkerSkill(skill_id="data.data_literacy", level=3),
        ],
    )
