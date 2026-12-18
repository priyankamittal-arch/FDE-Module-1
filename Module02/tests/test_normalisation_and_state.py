from fnol_agent.normalisation import normalise_email, normalise_web
from fnol_agent.state_machine import FNOLStateMachine
from fnol_agent.models import State


def test_web_normalisation_truncates_description():
    report, candidates = normalise_web({
        "policy_number": "HO-2847561",
        "claimant_name": "John Smith",
        "incident_date": "2024-01-15",
        "incident_description": "x" * 5001,
        "damage_type": "AUTO_COLLISION",
    })
    assert len(report.incident_description) == 5000
    assert "NOTES_TRUNCATED" in report.flags


def test_email_normalisation_extracts_policy_and_relative_date():
    report = normalise_email({
        "sender": "john@example.com",
        "body": "Policy number HO-2847561. I had a minor fender bender yesterday. It cost $500.",
    })
    assert report.policy_id == "HO-2847561"
    assert report.damage_category == "AUTO_COLLISION"
    assert report.estimated_amount == 500
    assert report.incident_date is not None


def test_category_hold_takes_precedence_over_policy_hold():
    report, _ = normalise_web({
        "incident_description": "some incident",
        "damage_type": "UNKNOWN_CATEGORY",
    })
    result = FNOLStateMachine().enter_normalisation_holds(report)
    assert report.state == State.CLASSIFICATION_HELD
    assert result.escalated


def test_policy_hold_follows_valid_category():
    report, _ = normalise_web({
        "claimant_name": "John Smith",
        "incident_date": "2024-01-15",
        "incident_description": "minor dent",
        "damage_type": "AUTO_COLLISION",
    })
    result = FNOLStateMachine().enter_normalisation_holds(report)
    assert report.state == State.POLICY_FAILED
    assert result.escalated
