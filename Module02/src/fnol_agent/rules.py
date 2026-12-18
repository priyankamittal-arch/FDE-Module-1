from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable, Mapping, Sequence

from .models import Severity


CONFIG_DIR = Path(__file__).resolve().parents[2] / "config"


def load_config(name: str) -> dict:
    with (CONFIG_DIR / name).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def whole_word_matches(text: str, keywords: Iterable[str]) -> list[str]:
    normalized = text.lower()
    matched: list[str] = []
    for keyword in keywords:
        pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
        if re.search(pattern, normalized):
            matched.append(keyword)
    return matched


def classify_severity(
    estimated_amount: float | None,
    incident_description: str,
    damage_category: str,
    severity_config: Mapping[str, object] | None = None,
) -> tuple[Severity | None, list[str]]:
    config = severity_config or load_config("keywords-severity.json")
    triggers: list[str] = []

    for section, trigger in (("injury", "INJURY_KEYWORDS"), ("fatality", "FATALITY_KEYWORDS"), ("liability", "LIABILITY_INDICATORS")):
        keywords = config.get(section, {}).get("keywords", [])
        if whole_word_matches(incident_description, keywords):
            triggers.append(trigger)

    if damage_category in {"BODILY_INJURY", "PROPERTY_DAMAGE_LIABILITY"}:
        triggers.append("HIGH_DAMAGE_CATEGORY")

    if estimated_amount is None:
        triggers.append("AMOUNT_MISSING")
        return None, triggers

    if estimated_amount > 5000:
        triggers.append("AMOUNT_HIGH")

    if estimated_amount < 1000:
        default = Severity.LOW
    elif estimated_amount <= 5000:
        default = Severity.MEDIUM
    else:
        default = Severity.HIGH

    if triggers:
        return Severity.HIGH, triggers
    return default, []


def validate_coverage(
    damage_category: str,
    incident_description: str,
    policy_status: str,
    coverage_config: Mapping[str, object] | None = None,
) -> tuple[str, list[str]]:
    config = coverage_config or load_config("coverage-rules.json")
    auto_confirmable = set(config["auto_confirmable_categories"])
    flags: list[str] = []

    if damage_category not in auto_confirmable:
        return "COVERAGE_AMBIGUOUS", flags

    status_mapping = config["policy_status_mapping"]
    if status_mapping.get(policy_status.upper()) == "ESCALATE":
        return "COVERAGE_AMBIGUOUS", flags

    category_rules = config["exclusion_keywords"].get(damage_category, {})
    matched = whole_word_matches(incident_description, category_rules.get("keywords", []))
    if matched:
        flags.append("COVERAGE_EXCLUSION")
        return "COVERAGE_AMBIGUOUS", flags

    if policy_status.upper() == "ACTIVE":
        return "COVERAGE_CONFIRMED", flags
    return "COVERAGE_AMBIGUOUS", flags


def route_adjuster(
    damage_category: str,
    incident_state: str,
    incident_region: str | None,
    adjusters: Sequence[Mapping[str, object]],
    routing_config: Mapping[str, object] | None = None,
) -> tuple[str | None, list[dict[str, object]], list[str]]:
    config = routing_config or load_config("routing-rules.json")
    weights = config["weights"]
    required = set(config["skill_requirements"].get(damage_category, ["GENERAL"]))
    threshold = int(config["workload_threshold"])

    qualified: list[dict[str, object]] = []
    failed_constraints: set[str] = set()
    for adjuster in adjusters:
        certifications = set(adjuster.get("certifications", []))
        licensed_states = set(adjuster.get("licensed_states", []))
        availability = adjuster.get("availability_status")
        open_claims = int(adjuster.get("open_claims", threshold))

        skill_match = 1.0 if required.issubset(certifications) else 0.0
        jurisdiction_match = 1.0 if incident_state in licensed_states else 0.0
        workload_balance = 1.0 if open_claims < threshold else 0.0
        availability_match = 1.0 if availability in {"AVAILABLE", "ACTIVE"} else 0.0
        adjuster_region = adjuster.get("region")
        adjacent_regions = set(adjuster.get("adjacent_regions", []))
        if incident_region and adjuster_region == incident_region:
            proximity = 1.0
        elif incident_region and adjuster_region in adjacent_regions:
            proximity = 0.5
        else:
            proximity = 0.0

        if skill_match == 0:
            failed_constraints.add("skill")
        if jurisdiction_match == 0:
            failed_constraints.add("jurisdiction")
        if availability_match == 0:
            failed_constraints.add("availability")

        if skill_match == 0 or jurisdiction_match == 0 or availability_match == 0:
            continue

        composite = (
            skill_match * float(weights["skill_match"])
            + jurisdiction_match * float(weights["jurisdiction_match"])
            + workload_balance * float(weights["workload_balance"])
            + availability_match * float(weights["availability"])
            + proximity * float(weights["geographic_proximity"])
        )
        qualified.append({
            "adjuster_id": str(adjuster["adjuster_id"]),
            "open_claims": open_claims,
            "composite_score": composite,
        })

    if not qualified:
        return None, [], sorted(failed_constraints)

    qualified.sort(key=lambda row: (-float(row["composite_score"]), int(row["open_claims"]), str(row["adjuster_id"])))
    top_id = str(qualified[0]["adjuster_id"])
    return top_id, qualified[:3], []
