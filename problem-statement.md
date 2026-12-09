# Deliverable 1 — Problem Statement and Success Metrics

## Scenario

A six-physician family medicine practice across two locations schedules 180 patients per day. Four front-desk staff coordinate intake for each visit: insurance eligibility, prior authorization (PA) for scheduled procedures, pre-visit questionnaire, reason-for-visit triage, medication reconciliation, and allergy-flag review. Physicians regularly find missed items during the visit, especially expired PAs and unreviewed medication changes.

The proposed workflow reduces administrative coordination while preserving three constraints:

1. The agent makes no clinical judgments or clinical-record decisions.
2. Every stated visit reason reaches a human through a visible, accountable escalation path.
3. Production use is blocked until HIPAA, applicable state medical-records requirements, vendor terms, and practice policies have been reviewed and approved.

The practice uses athenahealth and a separate eligibility tool; their specific API capabilities, permissions, and contractual status are not yet confirmed. The practice has no AI infrastructure. The initial design therefore uses a deterministic workflow service and does not send PHI to a generative AI model.

### Sample Clinic Facts

The brief is the scenario above plus the given facts below; there is no longer clinic brief behind these samples.

| Given Case Fact | Used In |
|---|---|
| Six physicians, two locations, approximately 180 patients per day | Workload calculation; scope |
| Four-person front-desk team coordinates intake | Workload framing; delegation analysis |
| Each visit includes eligibility verification, PA check for scheduled procedures, questionnaire, reason-for-visit triage, medication reconciliation, and allergy-flag review | Workload framing; workflow design |
| Physicians discover missed items during visits, most commonly expired PA or unreviewed medication change | Problem statement and proposed measures |
| Practice uses athenahealth and a separate insurance eligibility tool | Integration proposal and design unknowns |
| No AI infrastructure today | Design boundary; model-free initial design |
| Hard constraints: no agent clinical judgment; any stated visit reason needs a clear human escalation path; HIPAA and applicable state medical-records requirements are non-negotiable | All deliverables; especially release blockers |

| Invented Detail or Design Choice | Used In |
|---|---|
| Approximately 1,080 intake task instances per day (180 visits × 6 activities) | Workload calculation |
| Proposed pilot targets (50% reduction in missed items, 95% PA verified, 98% eligibility checked) | Success metrics; validation approach |
| Deterministic, model-free workflow service | Architecture; delegation analysis |
| Work-item states, idempotency, role queues, audit fields, test scenarios | Specification and validation |
| Role allocations, task ownership, questionnaire handling, patient messaging | Delegation analysis and specification |

**Note:** Everything in the second table is a sample-author calculation, proposed target, or design choice—not an established clinic fact. Targets are candidates to agree only after measuring a baseline. API availability, role ownership, SLAs, state-specific obligations, vendor agreements, and operational policies remain unknown and are tracked in [assumptions-unknowns.md](./assumptions-unknowns.md).

## Problem
*Business Requirements:*
The practice sees about 180 visits a day across 2 sites, which is about 30 per physician per day. 
Each visit needs 6 intake checks as below, roughly 1,080 check-instances a day. 

- Insurance eligibility verification
- Prior-authorization checks for scheduled procedures
- Pre-visit questionnaire completion
- Reason-for-visit intake and triage
- Medication reconciliation
- Allergy-flag review

Four front-desk staff handle about 45 visits each per day. the problem faced by business is Missed or late intake items, especially expired prior authorizations and unreviewed medication changes, are discovered during the visit and create avoidable administrative work and delays.

Hypothesis: PA and medication checks are the items most often deferred under load. Test: tag missed items by task type during the 10-day baseline (C-7). 
These failures cause denied claims, rescheduled procedures, and visit delays. 

*User Requirements:*
Front desk users struggle with finding details and a convoluted systems with no clear place to find things make then hard to find the status of each check. As staff, its important to get easy and fast details about each patient on check-in.

## Desired outcome

Staff has clear view of intake items status for each appointment, time to handle each item is reduced and the customer experience is clear communication with evidences of whats missing and hnext steps before the appointment. Automate only approved, deterministic administrative steps. Route all clinical interpretation and unresolved information to authorized people.

This is not a request to automate clinical triage. In particular, the agent must not infer urgency from the visit reason, questionnaire, medication information, or allergy information. The patient's stated reason must be preserved and routed to a human without alteration, with ownership and acknowledgement visible to staff.

## Scope and boundaries

**In scope:** Approved retrieval of appointment and administrative data; eligibility and PA status checks where supported; checklist/status tracking;  structured comparison of patient-reported and recorded medication/allergy data for human review; exception routing; audit and operational reporting.

**Out of scope:** diagnosis, symptom interpretation, urgency classification, treatment advice, clinical-record changes, autonomous PA submission, eligibility or coverage guarantees, and unapproved patient communications.

The design assumes neither API availability nor compliance approval for athenahealth, the eligibility tool, a hosting provider, or any other vendor. Production handling of PHI is blocked pending documented privacy, security, contractual, and state-specific review. See [assumptions-unknowns.md](./assumptions-unknowns.md).

## Success measures

Establish a baseline during 10 representative practice weekdays, including 5 weekdays at each location, before the pilot. Baseline measurement is not an agent success claim and must be completed before pilot targets are used to judge the pilot.

| Measure | Baseline method | Proposed pilot target |
|---|---|---|
| Visits where a missed intake item is first discovered during the appointment (track expired/missing PA and unreviewed medication changes separately) | Weekly review of visit records and staff/physician reports using an agreed definition and denominator | Reduce the combined rate by at least 50% from baseline without increasing missed items in any subgroup |
| Denied claims or rescheduled procedures attributable to expired PA | Billing records review for the 10-day baseline period, categorized by root cause | Establish baseline; pilot must show measurable reduction |
| Scheduled-procedure visits with PA status verified or explicitly escalated 2 business days before the visit | Timestamped work-item audit; report verified, escalated, and unresolved separately | At least 95% have verified status or a documented human-owned escalation by the deadline |
| Visits with eligibility status checked before 12:00 local time on the visit day | Eligibility-tool response and appointment timestamps | At least 98% checked, with unavailable/ambiguous results reported as exceptions, not verified |
| Front-desk minutes spent on the six intake activities per visit | Time sample across 10 representative shifts, 5 at each location | Set a numeric target after the baseline time study; until then the pilot must not report a target as met |
| Stated visit reasons delivered to the designated human queue unmodified | Compare captured and queued text plus delivery/acknowledgement logs | 100% delivered unmodified; no reason is marked reviewed without a human action |
| Agent clinical decisions or clinical-record changes | Weekly audit of workflow actions and access logs | 0 agent outputs that assign urgency, category, or clinical significance, measured on the C-9 weekly sample of 30 completed and 30 unresolved items |
| Exception handoff quality | Human reviewers label sampled escalations actionable / not actionable and record reason | Agree threshold after baseline; report volume and precision together |
| PHI or access-control incidents attributable to the workflow | Incident and audit-log review | Zero; any incident pauses the affected workflow pending review |

For each metric, define denominator, exclusions, source of truth, and missing-data treatment before pilot. A missing log or response is not counted as success. Compare results by location and task type to avoid hiding a local failure in an aggregate.

## Acceptance conditions

The pilot is successful only if it improves the agreed administrative measures while maintaining zero agent clinical decisions, preserving a human path for every stated visit reason, and passing the compliance and safety gates in [validation-design.md](./validation-design.md). No performance target overrides those gates.


