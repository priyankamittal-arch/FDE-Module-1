from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class Source(str, Enum):
    EMAIL = "EMAIL"
    PHONE = "PHONE"
    WEB = "WEB"


class State(str, Enum):
    RECEIVED = "RECEIVED"
    NORMALISED = "NORMALISED"
    POLICY_FAILED = "POLICY_FAILED"
    POLICY_VERIFIED = "POLICY_VERIFIED"
    INTAKE_HELD = "INTAKE_HELD"
    CLASSIFICATION_HELD = "CLASSIFICATION_HELD"
    COVERAGE_CONFIRMED = "COVERAGE_CONFIRMED"
    COVERAGE_AMBIGUOUS = "COVERAGE_AMBIGUOUS"
    COVERAGE_DENIED = "COVERAGE_DENIED"
    CLASSIFIED = "CLASSIFIED"
    ESCALATED_SEVERITY = "ESCALATED_SEVERITY"
    DEDUP_CLEAR = "DEDUP_CLEAR"
    DUPLICATE_HELD = "DUPLICATE_HELD"
    MERGED = "MERGED"
    ROUTED = "ROUTED"
    ROUTING_HELD = "ROUTING_HELD"
    ROUTING_FAILED = "ROUTING_FAILED"
    ACK_HELD = "ACK_HELD"
    ACK_SENT = "ACK_SENT"
    AGENT_ERROR = "AGENT_ERROR"
    QUARANTINED = "QUARANTINED"


class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


DAMAGE_CATEGORIES = {
    "AUTO_COLLISION", "AUTO_THEFT", "AUTO_VANDALISM", "AUTO_GLASS",
    "AUTO_COMPREHENSIVE", "WATER_DAMAGE", "FIRE_DAMAGE", "WIND_HAIL",
    "THEFT_BURGLARY", "VANDALISM_PROPERTY", "BODILY_INJURY",
    "PROPERTY_DAMAGE_LIABILITY", "PERSONAL_INJURY", "FLOOD", "HURRICANE",
    "TORNADO", "LIGHTNING", "EQUIPMENT_BREAKDOWN", "LOSS_OF_USE",
    "MEDICAL_PAYMENTS", "OTHER", "UNCLASSIFIED",
}


@dataclass
class FNOLReport:
    id: str
    source: Source
    policy_id: str | None = None
    claimant_name: str | None = None
    incident_date: str | None = None
    incident_description: str = ""
    damage_category: str = "UNCLASSIFIED"
    estimated_amount: float | None = None
    severity: Severity | None = None
    flags: list[str] = field(default_factory=list)
    confidence_scores: dict[str, float] = field(default_factory=dict)
    evidence: list[dict[str, Any]] = field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
    sla_deadline: datetime | None = None
    state: State = State.RECEIVED
    last_committed_state: State | None = None
    failed_operation: str | None = None
    resume_state: State | None = None
    triggers_crossed: list[str] = field(default_factory=list)
    failure_reason: str | None = None


@dataclass(frozen=True)
class Transition:
    from_state: State
    to_state: State
    actor: str
    reason: str
    timestamp: datetime


@dataclass
class TriageResult:
    report: FNOLReport
    state: State
    transitions: list[Transition] = field(default_factory=list)
    escalated: bool = False
    payload: dict[str, Any] = field(default_factory=dict)
