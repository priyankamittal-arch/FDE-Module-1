# Deliverable 2 — Delegation Analysis

## Users and Roles

- **Front-desk staff:** Monitor patient queues, take calls, check for patient documentations available on Patient Management system, add patients to Physicians queue after resolving administrative issues, manage appointment booking and cancellation, resolve administrative exceptions, and perform approved patient outreach.
- **Clinicians or Nurse:** Review patients when asked by physician for medications, perform activities like administration of medicines/infusions, and address any issue requiring clinical interpretation or triage.
- **Physician:** Review patient files, consult patients, advise on medications, perform minor clinical procedures (monitoring BP, swab tests, etc.), document findings in the Patient Management system, write prescriptions, and address any issue requiring clinical interpretation or triage.
- **Practice manager:** Configure approved administrative policies, oversee workflow performance, review audit records, manage access, integrations, retention, security configuration, and incident response.
- **System administration:** Third-party manages all software systems.

Role permissions must follow the practice's approved access policy and least-privilege requirements.

## Delegation principle

Delegate repeatable administrative coordination, not clinical interpretation. The initial solution is a deterministic workflow service: it applies explicit practice-approved rules, records status, and routes work. It does not need a generative model, and no PHI should be sent to a model in the initial release.

## Task allocation

| Intake activity | Agent autonomously performs | Human performs or approves |
|---|---|---|
| Insurance eligibility | Request a check through the approved eligibility tool; record response, timestamp, and source; flag inactive, conflicting, stale, unavailable, or non-matching results | Resolve exceptions, confirm patient/plan details, determine next administrative step; coverage is not guaranteed by the agent |
| Prior authorization | For a procedure mapped by the practice to a PA requirement, retrieve available PA status and compare identifier, procedure/code, date window, and remaining units only where authoritative fields exist; create a task for missing, expired, mismatched, or inconclusive results | Confirm policy mapping and payer requirements; contact payer; make or submit renewal requests; resolve any ambiguity |
| Questionnaire | Track whether the approved form was sent/received and display responses to authorized staff without interpreting them; route only on explicit practice-configured administrative rules | Review answers and determine whether clinical review or follow-up is needed |
| Stated reason / triage | Preserve the text and any patient-selected category verbatim; route every stated reason to the designated human triage queue; record delivery and acknowledgement | A qualified human reviews the reason and assigns routine / urgent / same-day status and next steps |
| Medication reconciliation | Display a field-level comparison of patient-reported information and the EHR list as an unreviewed discrepancy; route it to an authorized reconciler | Decide whether a medication record should change and make/document any clinical-record change |
| Allergy review | Surface a new, changed, removed, unanswered, or conflicting allergy entry for human review | Interpret and resolve the allergy information; update the clinical record and reviewed status |
| Patient communication | Send only an exact approved template through an approved channel after approval; log delivery | Approve template and channel; handle free-text replies and every clinical communication |
| Exceptions and audit | Assign an owner, deadline, status, and escalation reason; retain action history; alert staff to failed or overdue work | Resolve the exception, reassign work, use downtime procedure, and determine whether a safety/privacy incident occurred |

## Human escalation path

Every stated reason is routed to a named role-based human queue at the responsible location. The queue must show the original wording, patient/visit reference, receipt time, delivery state, acknowledgement state, and current owner. The practice must set the acknowledgement deadline and backup recipient before go-live. If delivery fails or the item is not acknowledged by that deadline, the workflow alerts the designated backup and keeps the task visibly open. It never substitutes an agent-generated urgency label.

For other exceptions, route to the role that owns the corresponding administrative task (for example, eligibility or PA staff) or to a configured supervisor queue when ownership is unknown. A system error must not be presented as a completed check.

## Role-Based Task Queue Ownership

Exceptions and clinical items route to specific roles based on the type of exception and required expertise:

| Exception Type | Owner Role | Action |
|---|---|---|
| **Eligibility Issues** | Front-desk staff | Contact patient to verify/update insurance information; retry eligibility check if needed; escalate to practice manager if unresolved |
| **PA Exceptions** (Missing, expired, mismatched, exhausted) | Front-desk staff | Speak with patient to confirm scheduled procedure; verify procedure details against authorization record; request authorization if permitted by practice policy or escalate to clinician for review |
| **Clinical Review Items** (Questionnaire responses, medication changes, allergy discrepancies requiring interpretation) | Clinician/Nurse queue | Review for clinical significance; update the clinical record only when authorized; route to physician under the practice-approved clinical protocol |
| **Reason-for-Visit Triage** | Clinician/Nurse queue | Review stated reason verbatim; assign classification only under the practice-approved protocol; route to the appropriate physician schedule |

**Assignment and SLA:**
- Each exception is assigned to a named queue with an owner role, due time, and visibility of its status.
- Front-desk owns administrative verification; clinician/nurse owns clinical interpretation.
- Delivery of tasks to the queue must be recorded; unacknowledged or overdue items trigger a configured backup escalation.
- Once assigned, the task remains open until an authorized human resolves or closes it.

## Stop conditions

Stop automated processing for the affected visit and create a visible exception when identity is uncertain, data conflicts, a required system is unavailable, an integration response is malformed or stale, the correct owner cannot be resolved, or a patient sends free text that does not match an explicitly approved non-clinical interaction. Preserve the last known state and source; do not silently retry indefinitely, overwrite human work, or close unresolved tasks.

This allocation is governed by [agent-specification.md](./agent-specification.md). Unknown role ownership, SLA, API access, and channel approval are listed in [assumptions-unknowns.md](./assumptions-unknowns.md).
