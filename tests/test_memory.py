"""Tests for the per-worker markdown memory (the cross-session persistence layer)."""
from backend import memory as mem
from backend.schemas import RoleMatch, SkillRef, SkillGapItem, SkillsProfile, WorkerSkill


def _use_tmp_memory(tmp_path, monkeypatch):
    monkeypatch.setattr(mem, "MEMORY_DIR", tmp_path)


def test_ensure_creates_all_sections(tmp_path, monkeypatch):
    _use_tmp_memory(tmp_path, monkeypatch)
    mem.ensure_memory("w1", "Raj")
    md = mem.read_memory("w1")
    for section in ("## Story", "## Transferable skills", "## Target roles & gap", "## Progress"):
        assert section in md


def test_skills_and_progress_persist(tmp_path, monkeypatch):
    _use_tmp_memory(tmp_path, monkeypatch)
    mem.ensure_memory("w1", "Raj")
    profile = SkillsProfile(
        worker_id="w1", summary="Logistics manager", prior_occupation="logistics manager",
        skills=[WorkerSkill(skill_id="ops.supply_chain", level=5, evidence="ran 3 depots")],
    )
    mem.update_skills("w1", profile)
    mem.append_progress("w1", "Placed — Supply Chain Analyst (£42,000)")

    md = mem.read_memory("w1")
    assert "ops.supply_chain" in md
    assert "level 5/5" in md
    assert "Placed — Supply Chain Analyst" in md
    # Section structure survives updates (still exactly the four sections).
    assert md.count("## ") == 4


def test_targets_section_round_trips(tmp_path, monkeypatch):
    _use_tmp_memory(tmp_path, monkeypatch)
    mem.ensure_memory("w1")
    match = RoleMatch(
        role_id="role.green.supply_chain_analyst", title="Supply Chain Analyst (Green Energy)",
        sector="green_energy", match_percent=83,
        missing_skills=[SkillGapItem(skill_id="data.sql_querying", label="SQL & querying",
                                     current_level=0, required_level=2, deficit=2, weight=0.7)],
    )
    mem.update_targets("w1", [match])
    md = mem.read_memory("w1")
    assert "Supply Chain Analyst (Green Energy)" in md
    assert "83% match" in md
    assert "SQL & querying" in md


def test_story_is_append_only(tmp_path, monkeypatch):
    _use_tmp_memory(tmp_path, monkeypatch)
    mem.ensure_memory("w1")
    mem.append_story("w1", "I ran three depots.")
    mem.append_story("w1", "I managed a team of 18.")
    md = mem.read_memory("w1")
    assert "I ran three depots." in md
    assert "I managed a team of 18." in md
