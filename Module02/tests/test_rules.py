from fnol_agent.models import Severity
from fnol_agent.rules import classify_severity, route_adjuster, validate_coverage, whole_word_matches


def test_severity_boundaries():
    assert classify_severity(999, "minor dent", "AUTO_COLLISION")[0] == Severity.LOW
    assert classify_severity(1000, "minor dent", "AUTO_COLLISION")[0] == Severity.MEDIUM
    assert classify_severity(4999, "minor dent", "AUTO_COLLISION")[0] == Severity.MEDIUM
    assert classify_severity(5000, "minor dent", "AUTO_COLLISION")[0] == Severity.MEDIUM
    assert classify_severity(5001, "minor dent", "AUTO_COLLISION")[0] == Severity.HIGH


def test_negation_still_matches_injury_keyword():
    severity, triggers = classify_severity(500, "no injury, minor dent", "AUTO_COLLISION")
    assert severity == Severity.HIGH
    assert "INJURY_KEYWORDS" in triggers


def test_missing_amount_always_escalates():
    severity, triggers = classify_severity(None, "the car was totaled", "AUTO_COLLISION")
    assert severity is None
    assert "AMOUNT_MISSING" in triggers


def test_whole_word_only_keyword_matching():
    assert whole_word_matches("the injury was minor", ["injury"])
    assert not whole_word_matches("injuries were reported", ["injury"])


def test_coverage_exclusion_is_mandatory_hold():
    state, flags = validate_coverage("WATER_DAMAGE", "surface water entered the basement", "ACTIVE")
    assert state == "COVERAGE_AMBIGUOUS"
    assert flags == ["COVERAGE_EXCLUSION"]


def test_coverage_active_category_without_exclusion_confirms():
    state, flags = validate_coverage("WATER_DAMAGE", "pipe burst under sink", "ACTIVE")
    assert state == "COVERAGE_CONFIRMED"
    assert flags == []


def test_coverage_category_outside_auto_list_is_hold():
    state, flags = validate_coverage("FLOOD", "river overflow", "ACTIVE")
    assert state == "COVERAGE_AMBIGUOUS"
    assert flags == []


def test_routing_tiebreak_is_by_open_claims_then_id():
    adjusters = [
        {"adjuster_id": "ADJ-2", "certifications": ["AUTO_DAMAGE"], "licensed_states": ["CA"], "availability_status": "AVAILABLE", "open_claims": 10, "region": "west"},
        {"adjuster_id": "ADJ-1", "certifications": ["AUTO_DAMAGE"], "licensed_states": ["CA"], "availability_status": "AVAILABLE", "open_claims": 10, "region": "west"},
    ]
    selected, candidates, failures = route_adjuster("AUTO_COLLISION", "CA", "west", adjusters)
    assert selected == "ADJ-1"
    assert failures == []
