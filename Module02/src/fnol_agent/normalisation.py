from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone

from .models import DAMAGE_CATEGORIES, FNOLReport, Source, State


POLICY_PATTERN = re.compile(r"\b[A-Z]{2}-\d{7}\b|\b[A-Z]{3}-\d{6}\b")
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
DATE_ISO_PATTERN = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
DATE_US_PATTERN = re.compile(r"\b(\d{2}/\d{2}/\d{4})\b")
AMOUNT_PATTERN = re.compile(r"\$([0-9][0-9,]*(?:\.[0-9]{2})?)")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _normalise_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    if re.fullmatch(r"20\d{2}-\d{2}-\d{2}", value):
        return value
    match = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", value)
    if match:
        month, day, year = match.groups()
        return f"{year}-{month}-{day}"
    return None


def normalise_web(payload: dict) -> tuple[FNOLReport, list[str]]:
    now = utc_now()
    incident_description = str(payload.get("incident_description") or "")
    description = incident_description[:5000]
    flags: list[str] = []
    if len(incident_description) > 5000:
        flags.append("NOTES_TRUNCATED")

    category = str(payload.get("damage_type") or "UNCLASSIFIED")
    category_candidates = payload.get("candidate_categories") or []
    if category not in DAMAGE_CATEGORIES:
        category = "UNCLASSIFIED"
        flags.append("CLASSIFICATION_UNCERTAIN")

    confidence = {}
    for field_name in ("policy_number", "claimant_name", "incident_date", "damage_category"):
        confidence[field_name] = 1.0

    report = FNOLReport(
        id=str(payload.get("id") or uuid.uuid4()),
        source=Source.WEB,
        policy_id=str(payload.get("policy_number")) if payload.get("policy_number") else None,
        claimant_name=str(payload.get("claimant_name")) if payload.get("claimant_name") else None,
        incident_date=_normalise_date(payload.get("incident_date")),
        incident_description=description,
        damage_category=category,
        estimated_amount=_parse_amount(payload.get("estimated_amount")),
        flags=flags,
        confidence_scores=confidence,
        evidence=payload.get("docs", []),
        created_at=now,
        updated_at=now,
        sla_deadline=now + timedelta(hours=2),
    )

    if not payload.get("policy_number"):
        report.confidence_scores["policy_number"] = 0.0
    if not payload.get("claimant_name"):
        report.confidence_scores["claimant_name"] = 0.0
    if not payload.get("incident_date"):
        report.confidence_scores["incident_date"] = 0.0
    if category == "UNCLASSIFIED":
        report.confidence_scores["damage_category"] = 0.0

    return report, category_candidates


def _parse_amount(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"[0-9][0-9,]*(?:\.[0-9]{2})?", str(value).replace("$", ""))
    return float(match.group(0).replace(",", "")) if match else None


def normalise_email(payload: dict) -> FNOLReport:
    body = str(payload.get("body") or "")
    description = body[:5000]
    now = utc_now()
    policy_match = POLICY_PATTERN.search(body)
    date_iso = DATE_ISO_PATTERN.search(body)
    date_us = DATE_US_PATTERN.search(body)
    amount_match = AMOUNT_PATTERN.search(body)

    if date_iso:
        incident_date = date_iso.group(1)
    elif date_us:
        month, day, year = date_us.group(1).split("/")
        incident_date = f"{year}-{month}-{day}"
    elif re.search(r"\byesterday\b", body, re.I):
        incident_date = (now - timedelta(days=1)).date().isoformat()
    elif re.search(r"\btoday\b", body, re.I):
        incident_date = now.date().isoformat()
    else:
        incident_date = None

    category = "UNCLASSIFIED"
    category_patterns = {
        "AUTO_COLLISION": r"\b(fender bender|rear bumper|car accident|collision)\b",
        "WATER_DAMAGE": r"\b(water damage|flooded|pipe burst|basement)\b",
        "FIRE_DAMAGE": r"\b(fire|burned|burning)\b",
        "THEFT_BURGLARY": r"\b(theft|stolen|burglary|break-in)\b",
    }
    for candidate, pattern in category_patterns.items():
        if re.search(pattern, body, re.I):
            category = candidate
            break

    sender = str(payload.get("sender") or "")
    email_match = EMAIL_PATTERN.search(sender)
    claimant_name = str(payload.get("claimant_name") or "") or None
    flags = ["NOTES_TRUNCATED"] if len(body) > 5000 else []
    return FNOLReport(
        id=str(payload.get("id") or uuid.uuid4()),
        source=Source.EMAIL,
        policy_id=policy_match.group(0) if policy_match else None,
        claimant_name=claimant_name,
        incident_date=incident_date,
        incident_description=description,
        damage_category=category,
        estimated_amount=_parse_amount(amount_match.group(1)) if amount_match else None,
        flags=flags,
        confidence_scores={
            "policy_number": 0.95 if policy_match else 0.0,
            "claimant_name": 1.0 if claimant_name else (0.85 if email_match else 0.0),
            "incident_date": 0.95 if incident_date else 0.0,
            "damage_category": 0.95 if category != "UNCLASSIFIED" else 0.0,
        },
        evidence=payload.get("attachments", []),
        created_at=now,
        updated_at=now,
        sla_deadline=now + timedelta(hours=2),
    )
