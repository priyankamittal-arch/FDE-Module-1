from fnol_agent.normalisation import normalise_email
from fnol_agent.rules import classify_severity, validate_coverage


payload = {
    "sender": "john.smith@email.com",
    "body": "Hi, I was in a minor fender bender yesterday. The dent is about $500. Policy number HO-2847561.",
}
report = normalise_email(payload)
severity, triggers = classify_severity(report.estimated_amount, report.incident_description, report.damage_category)
coverage, flags = validate_coverage(report.damage_category, report.incident_description, "ACTIVE")

print({
    "report_id": report.id,
    "policy_id": report.policy_id,
    "damage_category": report.damage_category,
    "incident_date": report.incident_date,
    "estimated_amount": report.estimated_amount,
    "severity": severity.value if severity else None,
    "triggers": triggers,
    "coverage_state": coverage,
    "coverage_flags": flags,
})
