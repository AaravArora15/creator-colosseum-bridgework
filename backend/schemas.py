"""Pydantic models: LLM structured outputs, core domain objects, and API I/O.

LLM-output models are kept flat (no recursion) so they round-trip reliably through Groq
JSON mode (`response_format={"type": "json_object"}`) and validate with Pydantic. Numeric
ranges (e.g. levels 1-5) are validated by Pydantic here and reinforced in the prompt.
"""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------- LLM structured-output models ----------
class WorkerSkill(BaseModel):
    skill_id: str
    level: int = Field(ge=1, le=5)
    evidence: str = ""
    label: str = ""  # human-readable taxonomy label; filled by the API at serve time


class ExtractedProfile(BaseModel):
    """What the LLM returns after reading a worker's career story."""

    summary: str
    prior_occupation: str = ""
    years_experience: Optional[int] = None
    skills: list[WorkerSkill] = Field(default_factory=list)


class AdjacencyNote(BaseModel):
    role_id: str
    note: str


class AdjacencyNoteList(BaseModel):
    notes: list[AdjacencyNote] = Field(default_factory=list)


class BridgeRationale(BaseModel):
    why_this_bridge: str


# ---------- Core domain models (computed in Python) ----------
class SkillRef(BaseModel):
    skill_id: str
    label: str


class SkillGapItem(BaseModel):
    skill_id: str
    label: str
    current_level: int
    required_level: int
    deficit: int
    weight: float


class CostBand(BaseModel):
    currency: str = "GBP"
    amount: int = 0


class RoleMatch(BaseModel):
    role_id: str
    title: str
    sector: str
    short_description: str = ""
    coverage_score: float = 0.0
    adjacency_score: float = 0.0
    final_score: float = 0.0
    match_percent: int = 0
    matched_skills: list[SkillRef] = Field(default_factory=list)
    missing_skills: list[SkillGapItem] = Field(default_factory=list)
    salary_band: Optional[CostBand] = None
    demand_signal: int = 0
    adjacency_note: str = ""


class BridgeModule(BaseModel):
    module_id: str
    title: str
    provider_id: str
    provider_name: str
    provider_outcome_score: int
    closes_skills: list[SkillRef] = Field(default_factory=list)
    duration_weeks: int = 0
    cost: CostBand = Field(default_factory=CostBand)
    delivery: str = ""
    order: int = 0


class BridgePlan(BaseModel):
    worker_id: str
    target_role_id: str
    target_role_title: str
    modules: list[BridgeModule] = Field(default_factory=list)
    optional_followon: list[BridgeModule] = Field(default_factory=list)
    total_duration_weeks: int = 0
    total_cost: CostBand = Field(default_factory=CostBand)
    coverage_before: float = 0.0
    coverage_after: float = 0.0
    why_this_bridge: str = ""


class SkillsProfile(BaseModel):
    """The worker's profile as stored and served."""

    worker_id: str
    summary: str = ""
    prior_occupation: str = ""
    years_experience: Optional[int] = None
    skills: list[WorkerSkill] = Field(default_factory=list)


# ---------- Outcomes ----------
OutcomeState = Literal["saved", "applied", "interview", "offer", "placed", "rejected", "withdrawn"]


class OutcomeEventIn(BaseModel):
    worker_id: str
    role_id: str
    state: OutcomeState
    salary_offered: Optional[int] = None
    provider_ids: list[str] = Field(default_factory=list)


class OutcomeEvent(BaseModel):
    id: Optional[int] = None
    worker_id: str
    role_id: str
    state: OutcomeState
    salary_offered: Optional[int] = None
    provider_ids: list[str] = Field(default_factory=list)
    timestamp: str = ""


# ---------- API request/response ----------
class CreateSessionRequest(BaseModel):
    worker_id: Optional[str] = None
    name: Optional[str] = None


class SessionResponse(BaseModel):
    worker_id: str
    resumed: bool
    has_profile: bool
    name: str = ""


class ChatRequest(BaseModel):
    worker_id: str
    message: str


class AccountUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    location: Optional[str] = None


class ProviderOut(BaseModel):
    id: str
    name: str
    accreditation: str = ""
    outcome_score: int = 0
    seed_outcome_score: int = 0
    modules: list[dict] = Field(default_factory=list)
