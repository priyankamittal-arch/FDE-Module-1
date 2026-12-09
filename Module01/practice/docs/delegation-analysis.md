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

| Intake activity | Level | Agent autonomously performs | Human performs or approves | Rationale |
|---|---|---|---|---|
| Insurance eligibility | Agent-led with human oversight | Request a check through the approved eligibility tool; record response, timestamp, and source; flag inactive, conflicting, stale, unavailable, or non-matching results | Resolve exceptions, confirm patient/plan details, determine next administrative step; coverage is not guaranteed by the agent | Codifiability: field-match rule. Judgment density: low, deterministic. Risk/audit: administrative only; no clinical consequence. |
| Prior authorization | Agent-led with human oversight | For a procedure mapped by the practice to a PA requirement, retrieve available PA status and compare identifier, procedure/code, date window, and remaining units only where authoritative fields exist; create a task for missing, expired, mismatched, or inconclusive results | Confirm policy mapping and payer requirements; contact payer; make or submit renewal requests; resolve any ambiguity | Codifiability: field comparison. Judgment density: low; deterministic output. Risk/audit: administrative, high business impact (denied claims). |
| Questionnaire | Human-led with agent support | Track whether the approved form was sent/received and display responses to authorized staff without interpreting them; route only on explicit practice-configured administrative rules | Review answers and determine whether clinical review or follow-up is needed | Codifiability: form tracking and routing. Judgment density: high; interpretation requires clinical judgment. Risk/audit: clinical review and triage. |
| Stated reason / triage | Human-led with agent support | Preserve the text and any patient-selected category verbatim; route every stated reason to the designated human triage queue; record delivery and acknowledgement | A qualified human reviews the reason and assigns routine / urgent / same-day status and next steps | Codifiability: text routing. Judgment density: high; urgency assignment is clinical triage. Risk/audit: direct clinical triage decision. |
| Medication reconciliation | Human-led with agent support | Display a field-level comparison of patient-reported information and the EHR list as an unreviewed discrepancy; route it to an authorized reconciler | Decide whether a medication record should change and make/document any clinical-record change | Codifiability: comparison display. Judgment density: high; clinical record changes required. Risk/audit: medication safety, clinical record integrity. |
| Allergy review | Human-led with agent support | Surface a new, changed, removed, unanswered, or conflicting allergy entry for human review | Interpret and resolve the allergy information; update the clinical record and reviewed status | Codifiability: comparison and surfacing. Judgment density: high; clinical significance varies. Risk/audit: safety-critical; allergies affect clinical decisions. |
| Patient communication | Human-led with agent support | Send only an exact approved template through an approved channel after approval; log delivery | Approve template and channel; handle free-text replies and every clinical communication | Codifiability: template routing. Judgment density: variable; free-text requires human judgment. Risk/audit: communication compliance and audit trail. |
| Exceptions and audit | Agent-led with human oversight | Assign an owner, deadline, status, and escalation reason; retain action history; alert staff to failed or overdue work | Resolve the exception, reassign work, use downtime procedure, and determine whether a safety/privacy incident occurred | Codifiability: routing rules. Judgment density: low for assignment; high for incident determination. Risk/audit: operational and incident response. |

## Medication vs. Eligibility: Why the Delegation Differs

Both eligibility and medication reconciliation are field-level comparisons, but they delegate differently:

- **Eligibility (agent-led with review):** A mismatch results in an administrative next step—confirmation of patient/plan details or escalation to resolve coverage questions. The agent creates the task; a human verifies the action. No clinical record changes.

- **Medication (human-led with agent support):** A mismatch must result in a clinical-record change (correcting the EHR, updating prescriptions, or documenting a discrepancy). The agent surfaces the comparison; only a clinician or nurse can make the record change. This protects medication safety and record integrity.

## Reason-Code Ownership Registry

This table is the **source of truth** for reason-code routing. When a reason code is triggered in `agent-specification.md`, the work item is routed to the owner listed below. All escalations reference this registry.

| Task Type | Reason Code | Owner Role | Action |
|---|---|---|---|
| **ELIGIBILITY** | INACTIVE_PLAN | Front-desk eligibility staff | Verify patient/plan details; determine if patient is covered |
| **ELIGIBILITY** | PLAN_MISMATCH | Front-desk eligibility staff | Confirm plan code with patient; re-verify if needed |
| **ELIGIBILITY** | AMBIGUOUS_OR_CONFLICTING_RESPONSE | Front-desk eligibility staff | Resolve with patient or eligibility vendor; escalate to manager if unresolved |
| **ELIGIBILITY** | STALE_RESPONSE | Front-desk eligibility staff | Obtain fresh eligibility check within 24-hour window |
| **ELIGIBILITY** | ELIGIBILITY_TIMEOUT | Front-desk eligibility staff | Retry check; escalate to manager if vendor unavailable |
| **ELIGIBILITY** | MALFORMED_RESPONSE | Integration administrator (with Front-desk escalation) | Diagnose malformed response; escalate integration failure to manager if unresolved |
| **ELIGIBILITY** | IDENTITY_CONFLICT | Practice identity owner | Resolve identity mismatch; confirm DOB, member ID, name spelling |
| **PRIOR_AUTH** | MISSING_AUTHORIZATION | Front-desk PA staff | Determine if PA is required; request from payer or escalate to clinician |
| **PRIOR_AUTH** | AUTHORIZATION_EXPIRED | Front-desk PA staff | Contact payer for renewal; escalate to clinician if renewal denied |
| **PRIOR_AUTH** | PROCEDURE_MISMATCH | Front-desk PA staff | Confirm procedure code with clinician or payer; request amendment if needed |
| **PRIOR_AUTH** | DATE_OUTSIDE_VALIDITY | Front-desk PA staff | Verify visit date; request amendment from payer if outside window |
| **PRIOR_AUTH** | UNITS_EXHAUSTED | Front-desk PA staff | Contact payer to request additional units; escalate to clinician if approved units insufficient |
| **PRIOR_AUTH** | PA_SOURCE_UNAVAILABLE | Integration administrator (with Front-desk escalation) | Diagnose vendor unavailability; escalate integration failure to manager if unresolved |
| **PRIOR_AUTH** | MALFORMED_OR_AMBIGUOUS_STATUS | Front-desk PA staff | Contact payer to clarify status; escalate to manager if unresolved |
| **PRIOR_AUTH** | STALE_RESPONSE | Front-desk PA staff | Obtain fresh PA status within 24-hour window |
| **PRIOR_AUTH** | IDENTITY_CONFLICT | Practice identity owner | Resolve identity mismatch; confirm procedure code and patient identity |
| **QUESTIONNAIRE** | REQUIRED_ITEM_UNANSWERED | Clinician/Nurse queue | Review unanswered items; determine if clinical evaluation is required or if follow-up with patient is needed |
| **QUESTIONNAIRE** | CONFLICTING_RESPONSE | Clinician/Nurse queue | Review conflicting answers; determine clinical significance and next step |
| **QUESTIONNAIRE** | CLINICAL_INFORMATION_REQUIRES_REVIEW | Clinician/Nurse queue | Review collected information; determine if urgent clinical action is needed before visit |
| **QUESTIONNAIRE** | FORM_CHANNEL_UNAVAILABLE | Front-desk staff | Troubleshoot form delivery channel; use alternate channel or manual intake if needed |
| **QUESTIONNAIRE** | FORM_DELIVERY_UNCONFIRMED | Front-desk staff | Confirm form delivery with patient; resend or use alternate channel if needed |
| **QUESTIONNAIRE** | MALFORMED_RESPONSE | Integration administrator (with Front-desk escalation) | Diagnose malformed response; escalate integration failure to manager if unresolved |
| **QUESTIONNAIRE** | STALE_RESPONSE | Clinician/Nurse queue | Obtain fresh response from patient within 24-hour window |
| **QUESTIONNAIRE** | IDENTITY_CONFLICT | Practice identity owner | Resolve identity mismatch; confirm patient and form linkage |
| **QUESTIONNAIRE** | PATIENT_COMMS_NOT_APPROVED | Front-desk staff | Verify patient communication approval; re-send with approved template if needed |
| **REASON_FOR_VISIT** | REASON_FOR_VISIT_MISSING | Front-desk staff | Contact patient to obtain stated reason; document in system |
| **REASON_FOR_VISIT** | TRIAGE_QUEUE_DELIVERY_FAILED | Clinician/Nurse queue | Diagnose queue delivery failure; escalate to manager if queue unavailable; resend to alternate queue if configured |
| **REASON_FOR_VISIT** | TRIAGE_ACKNOWLEDGEMENT_TIMEOUT | Clinician/Nurse queue (backup: Practice manager) | Acknowledge receipt; alert backup if timeout expires; escalate to manager if no acknowledgement after backup alert |
| **REASON_FOR_VISIT** | TRIAGE_QUEUE_UNAVAILABLE | Clinician/Nurse queue (backup: Practice manager) | Diagnose queue unavailability; escalate integration failure to manager; use downtime procedure if needed |
| **REASON_FOR_VISIT** | IDENTITY_CONFLICT | Practice identity owner | Resolve identity mismatch; confirm patient and reason linkage |
| **MEDICATION** | REQUIRED_ITEM_UNANSWERED | Authorized medication reconciler | Review patient-reported medication list; determine if missing or unclear items require clinical follow-up |
| **MEDICATION** | MEDICATION_ADDED_OR_REMOVED | Authorized medication reconciler | Review change; confirm with patient or EHR; update record if change is accurate |
| **MEDICATION** | MEDICATION_DOSE_OR_FREQUENCY_CHANGED | Authorized medication reconciler | Review change; escalate to prescriber if change is not documented; update EHR if accurate |
| **MEDICATION** | MEDICATION_START_DATE_CHANGED | Authorized medication reconciler | Review change; confirm with prescriber if discrepancy; update EHR if accurate |
| **MEDICATION** | AMBIGUOUS_MEDICATION_TEXT | Authorized medication reconciler | Clarify medication name, dose, or frequency with patient or prescriber; resolve ambiguity before record update |
| **MEDICATION** | MEDICATION_SOURCE_UNAVAILABLE | Integration administrator (with medication reconciler escalation) | Diagnose EHR unavailability; escalate integration failure to manager if unresolved |
| **MEDICATION** | UNAUTHORIZED_MEDICATION_WRITE | Practice manager and privacy/security | Investigate unauthorized write attempt; audit logs; determine incident severity |
| **MEDICATION** | IDENTITY_CONFLICT | Practice identity owner | Resolve identity mismatch; confirm patient and medication linkage |
| **ALLERGY** | REQUIRED_ITEM_UNANSWERED | Authorized allergy reconciler | Review patient-reported allergy list; determine if missing or unclear items require clinical follow-up |
| **ALLERGY** | NEW_ALLERGY_REPORTED | Authorized allergy reconciler | Review new allergy; confirm with patient or prescriber; update EHR and reviewed status |
| **ALLERGY** | ALLERGY_REMOVED_OR_CHANGED | Authorized allergy reconciler | Review change; confirm with patient or clinical record; update EHR if change is accurate |
| **ALLERGY** | ALLERGY_CONFLICT | Authorized allergy reconciler | Review conflicting entries; determine which record is authoritative; update EHR to resolve conflict |
| **ALLERGY** | ALLERGY_SOURCE_UNAVAILABLE | Integration administrator (with allergy reconciler escalation) | Diagnose EHR unavailability; escalate integration failure to manager if unresolved |
| **ALLERGY** | UNAUTHORIZED_REVIEW_STATUS_WRITE | Practice manager and privacy/security | Investigate unauthorized write attempt; audit logs; determine incident severity |
| **ALLERGY** | IDENTITY_CONFLICT | Practice identity owner | Resolve identity mismatch; confirm patient and allergy linkage |
| **Any** | MISSING_QUEUE_ASSIGNMENT | Practice manager | Diagnose why owner could not be assigned; manually assign or escalate to manager |
| **Any** | UNAUTHORIZED_ACCESS | Privacy/security administrator | Investigate unauthorized access attempt; audit logs; determine incident severity; pause affected workflow if needed |
| **Any** | WORKFLOW_UNAVAILABLE | Integration administrator | Diagnose workflow service failure; escalate to manager; activate downtime procedure if outage exceeds SLA |
| **Any** | SOURCE_CIRCUIT_OPEN | Integration administrator | Diagnose circuit-breaker threshold crossed for affected source; escalate to manager; determine when to reset circuit |

**Key disambiguations:**
- **REQUIRED_ITEM_UNANSWERED** is split by task type: Clinician/Nurse for questionnaire (clinical interpretation); reconcilers for medication/allergy (record changes).
- **STALE_RESPONSE** is routed to the matching task owner: Front-desk for eligibility/PA; Clinician/Nurse for questionnaire.
- **MALFORMED_RESPONSE** and **SOURCE_UNAVAILABLE** entries are routed to Integration administrator as primary, with Front-desk or task owner as secondary escalation point if the administrator cannot resolve within SLA.
- **IDENTITY_CONFLICT** always routes to Practice identity owner, who confirms patient identity before any downstream action.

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
