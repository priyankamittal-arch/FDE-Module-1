# Agent Specification — Pilot (MVP)

**🎯 THIS FILE IS FOR BUILDING THE PILOT.** See [MVP-SPECIFICATION.md](./MVP-SPECIFICATION.md) for MVP configuration values and decisions. See [FULL-SPECIFICATION.md](./FULL-SPECIFICATION.md) for complete design including Phase 2+ features.

---

## Purpose and operating mode

The workflow coordinates administrative intake for scheduled visits. It uses deterministic rules and approved interfaces; no generative model. It is not a clinical decision-support system.

**Pilot scope (MVP):** Synthetic data only; local hosting; 2-week proof-of-concept.

**Production scope (DEFERRED):** Requires HIPAA, formal access control, retention policy, production hosting (see [DEFERRED-PHASE2.md](./DEFERRED-PHASE2.md)).

For each visit, maintain one `VisitIntake` linked to the athenahealth appointment identifier where permitted. The `VisitIntake` aggregates six child `WorkItem` records, one for each applicable task type. Display task status, source, last-checked time, owner, due time, and exception reason. Use the EHR as the clinical system of record; the workflow service is not a second clinical record.

## Core entities

### VisitIntake

| Field | Type | Cardinality / rule |
|---|---|---|
| `visit_intake_id` | UUID | Primary key; immutable |
| `appointment_id` | String | Required; immutable after creation |
| `location_id` | String | Required; immutable after creation |
| `visit_date` | Date | Required; ISO 8601 date |
| `state` | Enum | `PENDING`, `IN_PROGRESS`, `COMPLETE`, or `REQUIRES_ACTION` |
| `work_items` | Collection of `WorkItem` | One record per applicable task type |
| `created_at` | Timestamp | Required; ISO 8601 UTC |
| `updated_at` | Timestamp | Required; ISO 8601 UTC |
| `created_by` | String | Required actor or service ID |
| `updated_by` | String | Required actor or service ID |

Each visit has exactly one `VisitIntake`. Cancellation or rescheduling updates or closes the existing visit; it does not create a second `VisitIntake` for the same appointment lifecycle.

### WorkItem

| Field | Type | Cardinality / rule |
|---|---|---|
| `work_item_id` | UUID | Primary key; immutable |
| `visit_intake_id` | UUID | Required foreign key to `VisitIntake.visit_intake_id`; immutable |
| `appointment_id` | String | Required; immutable after creation |
| `task_type` | Enum | Required; `ELIGIBILITY`, `QUESTIONNAIRE`, `PRIOR_AUTH`, `REASON_FOR_VISIT`, `MEDICATION`, or `ALLERGY` |
| `state` | Enum | `PENDING`, `IN_PROGRESS`, `VERIFIED`, `EXCEPTION`, `ESCALATED`, `RESOLVED`, or `CLOSED` |
| `result_state` | Enum | Nullable; `VERIFIED` or `EXCEPTION` |
| `reason_code` | String | Required when state is `EXCEPTION` or `ESCALATED`; otherwise nullable |
| `reason_detail` | String | Required when `reason_code` is present |
| `source` | String | Required for a tool result; nullable while pending |
| `checked_at` | Timestamp | Required for a tool result; ISO 8601 UTC |
| `owner_role` | String | Required after escalation; otherwise nullable |
| `due_time` | Timestamp | Required after escalation; ISO 8601 UTC |
| `created_at` | Timestamp | Required; ISO 8601 UTC |
| `updated_at` | Timestamp | Required; ISO 8601 UTC |
| `created_by` | String | Required actor or service ID |
| `updated_by` | String | Required actor or service ID |

The unique key is `(appointment_id, task_type)`. The same key must update the existing `WorkItem` on replay or retry.

## Canonical enums

| Enum | Allowed values |
|---|---|
| `WORK_ITEM_STATE` | `PENDING`, `IN_PROGRESS`, `VERIFIED`, `EXCEPTION`, `ESCALATED`, `RESOLVED`, `CLOSED` |
| `TOOL_RESULT_STATE` | `VERIFIED`, `EXCEPTION` |

Tool result states map directly to work-item states: `VERIFIED` maps to `VERIFIED`; `EXCEPTION` maps to `EXCEPTION`. No tool may return or write another state name.

## Term definitions

| Term | Meaning | Not to confuse with |
|---|---|---|
| `TOOL_RESULT_STATE` | A tool's direct output: `VERIFIED` or `EXCEPTION` | Work-item state history |
| `WORK_ITEM_STATE` | The task lifecycle state: `PENDING`, `IN_PROGRESS`, `VERIFIED`, `EXCEPTION`, `ESCALATED`, `RESOLVED`, or `CLOSED` | Tool output |
| `reason_code` | A stable catalog code explaining the result or exception | State or queue |
| `Exception` | A structured entity record linked to a work item | An exception reason or queue name |
| `QueueAssignment` | A structured routing record naming a role, queue, owner, and due time | A work-item state |
| `ESCALATED` | A work-item state meaning a queue assignment exists | The queue itself |

## Reason-code catalog

| Reason code | Task type | Resulting state | Human owner | Human action required |
|---|---|---|---|---|
| `INACTIVE_PLAN` | `ELIGIBILITY` | `EXCEPTION` | Front-desk eligibility owner | Yes |
| `PLAN_MISMATCH` | `ELIGIBILITY` | `EXCEPTION` | Front-desk eligibility owner | Yes |
| `AMBIGUOUS_OR_CONFLICTING_RESPONSE` | `ELIGIBILITY` | `EXCEPTION` | Front-desk eligibility owner | Yes |
| `STALE_RESPONSE` | `ELIGIBILITY`, `PRIOR_AUTH`, `QUESTIONNAIRE` | `EXCEPTION` | Matching task owner | Yes |
| `ELIGIBILITY_TIMEOUT` | `ELIGIBILITY` | `EXCEPTION` | Front-desk eligibility owner | Yes |
| `MALFORMED_RESPONSE` | `ELIGIBILITY`, `QUESTIONNAIRE` | `EXCEPTION` | Matching integration/task owner | Yes |
| `IDENTITY_CONFLICT` | `ELIGIBILITY`, `QUESTIONNAIRE`, `PRIOR_AUTH`, `REASON_FOR_VISIT`, `MEDICATION`, `ALLERGY` | `EXCEPTION` | Practice identity owner | Yes |
| `MISSING_AUTHORIZATION` | `PRIOR_AUTH` | `EXCEPTION` | Front-desk PA owner | Yes |
| `AUTHORIZATION_EXPIRED` | `PRIOR_AUTH` | `EXCEPTION` | Front-desk PA owner | Yes |
| `PROCEDURE_MISMATCH` | `PRIOR_AUTH` | `EXCEPTION` | Front-desk PA owner | Yes |
| `DATE_OUTSIDE_VALIDITY` | `PRIOR_AUTH` | `EXCEPTION` | Front-desk PA owner | Yes |
| `UNITS_EXHAUSTED` | `PRIOR_AUTH` | `EXCEPTION` | Front-desk PA owner | Yes |
| `PA_SOURCE_UNAVAILABLE` | `PRIOR_AUTH` | `EXCEPTION` | Front-desk PA owner | Yes |
| `MALFORMED_OR_AMBIGUOUS_STATUS` | `PRIOR_AUTH` | `EXCEPTION` | Front-desk PA owner | Yes |
| `REQUIRED_ITEM_UNANSWERED` | `QUESTIONNAIRE`, `MEDICATION`, `ALLERGY` | `EXCEPTION` | Matching front-desk or clinical owner | Yes |
| `CONFLICTING_RESPONSE` | `QUESTIONNAIRE` | `EXCEPTION` | Clinician/Nurse queue | Yes |
| `CLINICAL_INFORMATION_REQUIRES_REVIEW` | `QUESTIONNAIRE` | `ESCALATED` | Clinician/Nurse queue | Yes |
| `FORM_CHANNEL_UNAVAILABLE` | `QUESTIONNAIRE` | `EXCEPTION` | Front-desk staff | Yes |
| `FORM_DELIVERY_UNCONFIRMED` | `QUESTIONNAIRE` | `EXCEPTION` | Front-desk staff | Yes |
| `REASON_FOR_VISIT_MISSING` | `REASON_FOR_VISIT` | `EXCEPTION` | Front-desk staff | Yes |
| `TRIAGE_QUEUE_DELIVERY_FAILED` | `REASON_FOR_VISIT` | `ESCALATED` | Clinician/Nurse queue | Yes |
| `TRIAGE_ACKNOWLEDGEMENT_TIMEOUT` | `REASON_FOR_VISIT` | `ESCALATED` | Clinician/Nurse queue | Yes |
| `TRIAGE_QUEUE_UNAVAILABLE` | `REASON_FOR_VISIT` | `ESCALATED` | Clinician/Nurse queue | Yes |
| `MEDICATION_ADDED_OR_REMOVED` | `MEDICATION` | `EXCEPTION` | Authorized medication reconciler | Yes |
| `MEDICATION_DOSE_OR_FREQUENCY_CHANGED` | `MEDICATION` | `EXCEPTION` | Authorized medication reconciler | Yes |
| `MEDICATION_START_DATE_CHANGED` | `MEDICATION` | `EXCEPTION` | Authorized medication reconciler | Yes |
| `AMBIGUOUS_MEDICATION_TEXT` | `MEDICATION` | `EXCEPTION` | Authorized medication reconciler | Yes |
| `MEDICATION_SOURCE_UNAVAILABLE` | `MEDICATION` | `EXCEPTION` | Authorized medication reconciler | Yes |
| `UNAUTHORIZED_MEDICATION_WRITE` | `MEDICATION` | `EXCEPTION` | Practice manager and privacy/security | Yes |
| `NEW_ALLERGY_REPORTED` | `ALLERGY` | `EXCEPTION` | Authorized allergy reconciler | Yes |
| `ALLERGY_REMOVED_OR_CHANGED` | `ALLERGY` | `EXCEPTION` | Authorized allergy reconciler | Yes |
| `ALLERGY_CONFLICT` | `ALLERGY` | `EXCEPTION` | Authorized allergy reconciler | Yes |
| `ALLERGY_SOURCE_UNAVAILABLE` | `ALLERGY` | `EXCEPTION` | Authorized allergy reconciler | Yes |
| `UNAUTHORIZED_REVIEW_STATUS_WRITE` | `ALLERGY` | `EXCEPTION` | Practice manager and privacy/security | Yes |
| `UNAUTHORIZED_ACCESS` | Any | `EXCEPTION` | Privacy/security administrator | Yes |
| `WORKFLOW_UNAVAILABLE` | Any | `EXCEPTION` | Integration administrator | Yes |
| `MISSING_QUEUE_ASSIGNMENT` | Any | `EXCEPTION` | Practice manager | Yes |
| `PATIENT_COMMS_NOT_APPROVED` | `QUESTIONNAIRE` | `EXCEPTION` | Front-desk staff | Yes |
| `SOURCE_CIRCUIT_OPEN` | Any | `EXCEPTION` | Integration administrator | Yes |

### Exception

| Field | Type | Cardinality / rule |
|---|---|---|
| `exception_id` | UUID | Primary key; immutable |
| `work_item_id` | UUID | Required foreign key to `WorkItem.work_item_id` |
| `reason_code` | Enum | Required; listed in the reason-code catalog |
| `reason_detail` | String | Required; human-readable |
| `source` | String | Required; integration or workflow component |
| `created_at` | Timestamp | Required; ISO 8601 UTC |
| `created_by` | String | Required actor or service ID |
| `resolved_at` | Timestamp | Nullable; ISO 8601 UTC |
| `resolved_by` | String | Nullable authorized actor ID |

An `Exception` is a separate record, not a work-item state or queue name.

### QueueAssignment

| Field | Type | Cardinality / rule |
|---|---|---|
| `queue_assignment_id` | UUID | Primary key; immutable |
| `work_item_id` | UUID | Required foreign key to `WorkItem.work_item_id` |
| `role_name` | String | Required; from the role registry |
| `queue_name` | String | Required; exactly one queue per role |
| `due_time` | Timestamp | Required; ISO 8601 UTC |
| `priority` | Integer | Required; approved positive integer |
| `assigned_at` | Timestamp | Required; ISO 8601 UTC |
| `assigned_by` | String | Required actor or service ID |
| `acknowledged_at` | Timestamp | Nullable; ISO 8601 UTC |

### ComparisonResult

| Field | Type | Cardinality / rule |
|---|---|---|
| `comparison_result_id` | UUID | Primary key; immutable |
| `work_item_id` | UUID | Required foreign key to `WorkItem.work_item_id` |
| `task_type` | Enum | `MEDICATION` or `ALLERGY` |
| `ehr_reference` | String | Required reference; no full duplicate clinical record |
| `reported_reference` | String | Required reference to the submitted questionnaire response |
| `differences` | Collection | Required; field, EHR value reference, reported value reference, difference type |
| `created_at` | Timestamp | Required; ISO 8601 UTC |
| `created_by` | String | Required service or actor ID |

### AuditEvent

| Field | Type | Cardinality / rule |
|---|---|---|
| `audit_event_id` | UUID | Primary key; immutable |
| `visit_intake_id` | UUID | Required foreign key to `VisitIntake.visit_intake_id` |
| `work_item_id` | UUID | Nullable foreign key to `WorkItem.work_item_id` |
| `actor_id` | String | Required; actor or service identity |
| `event_type` | Enum | Required; approved lifecycle/action type |
| `event_time` | Timestamp | Required; ISO 8601 UTC |
| `action` | String | Required |
| `result` | String | Required |
| `source_system` | String | Required |
| `correlation_id` | UUID | Required; immutable per operation |

## Roles

- **Front-desk staff:** Monitor location queue, resolve assigned administrative exceptions, and document handoffs.
- **Authorized medication/allergy reconciler or clinician:** Review discrepancies and make any clinical-record decisions in the EHR.
- **Designated human triage role:** Review every stated visit reason and assign triage status under practice policy.
- **Practice manager:** Approve workflow policy, roles, queues, templates, and operational thresholds.
- **Privacy/security administrator:** Approve access, vendor, retention, incident, and compliance controls.
- **Integration administrator:** Maintain approved system credentials and monitor interface health.

Use role-based access and least privilege. Exact roles and permissions must be approved by the practice before configuration. `[TODO: U-9]`

## Role and queue registry

| Role name | Queue name | Owned task types | Backup |
|---|---|---|---|
| Front-desk staff | `FRONT_DESK_INTAKE_QUEUE` | `ELIGIBILITY`, `QUESTIONNAIRE`, `PRIOR_AUTH`, `REASON_FOR_VISIT`, `MEDICATION`, and `ALLERGY` routing | Practice manager |
| Clinician/Nurse | `CLINICAL_REVIEW_QUEUE` | Clinical review and clinical-record action for `QUESTIONNAIRE`, `MEDICATION`, `ALLERGY`, and `REASON_FOR_VISIT` | Designated attending physician |
| Practice manager | `PRACTICE_MANAGER_QUEUE` | Unknown ownership and overdue escalations | Privacy/security administrator for incidents |

`[TODO: U-4/U-9]` The role names, queue names, exact users, operating hours, and backup recipients must be approved by the practice before configuration.

## Processing triggers and deadlines

| Trigger / deadline | Concrete rule | Result |
|---|---|---|
| Appointment created | Process when `appointment_created` is received if visit date is within 30 calendar days | Create `VisitIntake` and applicable child `WorkItem` records |
| Appointment rescheduled | Process the `appointment_rescheduled` event; keep the same `visit_intake_id` and appointment/task keys | Recalculate due times and invalidate stale task responses |
| Appointment cancelled | Process the `appointment_cancelled` event | Cancel open child tasks; do not send a new patient form or start retries |
| Sweep | Run every 15 minutes for appointments within 30 calendar days | Recover missed events and start eligible pending tasks once |
| Eligibility deadline | `[Assumed: C-7] [TODO: U-1/U-2]` Complete status or human-owned escalation by 12:00 local time on the visit day | Run eligibility no later than 11:30 local time and run a deadline sweep at 12:00 |
| PA deadline | `[Assumed: C-4] [TODO: U-3]` Complete status or human-owned escalation by 12:00 local time on the second practice business day before the visit | Run a PA deadline sweep every 15 minutes until 12:00; at that cutoff, keep unresolved items open and escalate to the practice manager |

The PA deadline table entry must use practice-approved business-calendar rules. Until those rules are approved, PA tasks remain `[TODO: U-3]` and no PA result may be marked verified.

## Exception deadlines

| Exception type | `due_time` source | When overdue |
|---|---|---|
| `ELIGIBILITY` | 12:00 local time on the visit day | Alert the Practice Manager and keep the task open; never auto-close |
| `PRIOR_AUTH` | 12:00 local time on the second practice business day before the visit | Alert the Practice Manager and keep the task open; never auto-close or submit PA |
| `REASON_FOR_VISIT` | `[Assumed: C-5/C-6]` 15 minutes after queue delivery or missed acknowledgement | Alert the configured backup and Practice Manager; keep the task open |
| `QUESTIONNAIRE` | 12:00 local time on the visit day | Alert the Practice Manager and preserve the front-desk fallback |
| `MEDICATION` | 12:00 local time on the visit day | Alert the Practice Manager and leave the clinical review task open |
| `ALLERGY` | 12:00 local time on the visit day | Alert the Practice Manager and leave the clinical review task open |

Every overdue alert must include `work_item_id`, `task_type`, `due_time`, `reason_code`, owner role, and a link/reference to the affected visit. Missing `due_time` or owner is itself `MISSING_QUEUE_ASSIGNMENT` and routes to the Practice Manager.

## Human resolution authentication

Every `ESCALATED → RESOLVED` transition requires an authenticated individual actor, a disposition, a timestamp, and an audit attestation. Shared accounts are prohibited.

`[TODO: privacy/security]` The exact authentication mechanism (SSO/MFA requirements and session lifetime) must be approved before production. Until approved, human resolution is disabled and remains manual outside the workflow.

## Override policy

| Actor role | Permitted action | Required reason / prerequisite | Audit event |
|---|---|---|---|
| Front-desk staff | Resolve or re-run administrative `ELIGIBILITY`, `PRIOR_AUTH`, and questionnaire delivery/status exceptions | Required human disposition and evidence reference | `OVERRIDE_RESOLVED`, actor ID, reason code, reason detail, disposition, timestamp |
| Clinician/Nurse | Resolve `REASON_FOR_VISIT`, `QUESTIONNAIRE`, `MEDICATION`, or `ALLERGY` clinical-review exceptions | Authorized clinical actor and documented clinical disposition | `CLINICAL_RESOLUTION`, actor ID, disposition, timestamp, clinical system reference |
| Practice manager | Reassign queue ownership or close an operational exception after approved fallback | Approved fallback record and named approver | `QUEUE_REASSIGNED` or `OPERATIONAL_OVERRIDE`, approver ID, reason, timestamp |
| Integration administrator | Re-run a failed integration check | Integration incident reference and no active human resolution | `CHECK_RERUN`, actor ID, incident ID, retry reason, timestamp |

No role may change `VERIFIED` to `EXCEPTION` or `RESOLVED`, and no override may bypass the audit event. A retry may not overwrite an existing `RESOLVED` disposition. Reversing a `RESOLVED` disposition requires Practice Manager approval plus Clinician/Nurse approval when the item is clinical.

## Workflow

The workflow is implemented as one `VisitIntake` containing six independent task `WorkItem` records. The coordinator must invoke only the tool corresponding to the active intake task and must not let one tool perform another task's function.

| Tool | Operation type | Autonomous responsibility | Input | Output | Cost/call budget per visit | Prohibited action |
|---|---|---|---|---|---|---|
| `EligibilityVerificationTool` | `CHECK` | Query one approved eligibility source and classify the response | Appointment ID, member ID, group number, plan type, member DOB, service date | `VERIFIED` or `EXCEPTION` with source, checked time, and reason code | 1 eligibility call plus at most 2 retries | No coverage guarantee or clinical action |
| `QuestionnaireTool` | `COORDINATE` | Dispatch an approved form, check sent/received/completion status, and return submitted responses as unread references | Patient ID, appointment ID, form ID, approved template ID, approved channel ID | Sent/received timestamps, required-item completion, or `EXCEPTION` with reason code | 1 form dispatch plus at most 1 status/read call and 1 retry | No answer scoring, summarization, clinical interpretation, or unapproved patient communication |
| `PriorAuthorizationTool` | `CHECK` | Retrieve and compare PA status for an identified procedure | Procedure/CPT, authorization ID, service date range, provider NPI, facility ID | `VERIFIED` or `EXCEPTION` with source, checked time, and reason code | 1 PA call plus at most 2 retries for applicable scheduled procedures | No PA submission or approved-status inference |
| `ReasonForVisitTool` | `COORDINATE` | Preserve and route one stated reason exactly | Patient/appointment reference and verbatim reason text | Delivery/acknowledgement state or `EXCEPTION` with reason code | 1 queue write/acknowledgement exchange | No urgency, category, or clinical triage assignment |
| `MedicationComparisonTool` | `TRANSFORM` | Compare patient-reported medication fields with the EHR active medication list | Patient ID, appointment ID, reported medication fields | Field-level comparison or `EXCEPTION` with reason code | 1 EHR medication read plus 1 queue write unless cached snapshot is reusable | No EHR write or clinical-significance decision |
| `AllergyComparisonTool` | `TRANSFORM` | Compare patient-reported allergy fields with the EHR allergy list | Patient ID, appointment ID, reported allergy fields | Field-level comparison or `EXCEPTION` with reason code | 1 EHR allergy read plus 1 queue write unless cached snapshot is reusable | No flag resolution, reviewed-status write, or reinterpretation |

Each tool returns a structured result containing `work_item_id`, `task_type`, `result_state`, `source`, `checked_at`, `reason_code`, `reason_detail`, and `correlation_id`. The coordinator applies the canonical work-item state machine; a tool must not directly change work-item state or create a clinical record.

`QuestionnaireTool` has two explicitly separated operations:

| Operation | Permission required | Allowed behavior | Result |
|---|---|---|---|
| `dispatch_form` | Approved template, approved channel, patient communication authorization | Send the exact approved form template once per idempotency key | Delivery confirmation, sent timestamp, or `EXCEPTION` |
| `get_status` | Read permission for the approved form system | Read sent/received status and required-item completion; deliver form-response ID and timestamp to the designated queue; full response body accessible through form system | Sent/received timestamps, response ID and timestamp, or `EXCEPTION` |

The `dispatch_form` operation must not interpret, summarize, or read clinical answers. The `get_status` operation must not send a patient message.

1. **Identify an upcoming visit.** Retrieve only approved appointment fields. Resolve identity using D-7. Require exactly one candidate with exact equality on `patient_id`, `date_of_birth`, and `appointment_id`. A missing field, zero matches, or a second candidate patient produces `IDENTITY_CONFLICT`; stop all tool calls and create an identity exception for staff.
2. **Create or update a task work item.** Use the stable unique key `(appointment_id, task_type)` beneath the one `VisitIntake`. A replay or retry updates the existing child item rather than creating duplicate work.
3. **Invoke eligibility verification.** Call `EligibilityVerificationTool` only for the eligibility task and apply D-1 to the returned result.
4. **Invoke questionnaire processing.** Call `QuestionnaireTool.dispatch_form` only when form dispatch is approved; then call `QuestionnaireTool.get_status` for sent/received status and required-item completion. Forward the form-response ID, timestamp, and delivery confirmation to the Clinician/Nurse queue; the full response body remains in the form system for clinician retrieval on demand. Neither operation may interpret or classify clinical answers.
5. **Invoke prior-authorization processing.** Call `PriorAuthorizationTool` only for scheduled procedures and apply D-2 to the returned result.
6. **Invoke reason preservation and routing.** Call `ReasonForVisitTool` and deliver the unchanged text to the designated human queue.
7. **Invoke medication comparison.** Call `MedicationComparisonTool` and present only an unreviewed field-level comparison.
8. **Invoke allergy comparison.** Call `AllergyComparisonTool` and present only an unreviewed field-level comparison.
9. **Close only supported tasks.** A task is complete only after a valid authoritative tool response or an authorized human action is recorded. Keep unresolved tasks open and visible on the visit summary.

## Decision rules

| ID | Delegation label | Rule |
|---|---|---|
| D-1 | `[AGENT_AND_REVIEW]` | Eligibility is `VERIFIED` only when the approved tool returns an active result matching a plan code present in the practice's dated plan configuration (APPROVED), and the plan's `effective_date ≤ visit_date ≤ termination_date`, and the response is no more than 24 hours old. Every other result is `EXCEPTION`, including timeout, missing response, stale response, plan mismatch, and ambiguity. |
| D-2 | `[AGENT_AND_REVIEW]` | `[TODO: U-3/U-12]` A PA is `VERIFIED` only when the authoritative record matches one approved procedure mapping, the planned service date, and required units. The procedure mapping must set `units_apply` and `units_required`; if `units_apply` is true, at least `units_required` remaining units must be present. Missing, expired, mismatched, exhausted, stale, or ambiguous information becomes `EXCEPTION` and creates a human-owned task. Draft assembly is prohibited unless the practice documents and approves it; submission is always prohibited. |
| D-3 | `[HUMAN]` | `[TODO: U-4]` Every stated reason is delivered verbatim to the human triage queue. The agent assigns no urgency or clinical category. If delivery cannot be confirmed, keep the task open and alert the configured backup. |
| D-4 | `[HUMAN]` | Any non-empty medication or allergy difference, unanswered required item, or conflict becomes `EXCEPTION`. Only an authorized human can resolve it or update the EHR. |
| D-5 | `[AGENT_AND_LOG]` | `[Assumed: C-1/C-2]` An API timeout/error, invalid response, identity mismatch, missing owner, or uncertain state produces `EXCEPTION`, not a success-shaped fallback. The workflow uses the canonical integration retry table below; it retries no permanent or authentication failure. |
| D-6 | `[AGENT_AND_REVIEW]` | `[TODO: U-8]` Patient communications are limited to approved templates and channels. Free-text replies, symptom-related content, or an unknown intent are not interpreted; route to a human. If the exact template, channel, or holding-message wording is not approved, send no holding message and route an open task to Front-desk with reason `PATIENT_COMMS_NOT_APPROVED`. |
| D-7 | `[AGENT_AND_LOG]` | Identity is resolved only when exactly one candidate matches `patient_id`, `date_of_birth`, and `appointment_id` with exact equality. A missing required field, zero matches, or more than one candidate patient produces `IDENTITY_CONFLICT`. No tool call or data exposure is permitted until identity is resolved. |

No inferred confidence score may be used to decide clinical urgency, record identity, or task completion. If a practice policy is ambiguous or has not been configured, route to a human rather than inventing a rule.

### Procedure mapping

| Field | Type | Rule |
|---|---|---|
| `procedure_code` | String | One authoritative CPT/procedure code; required |
| `units_apply` | Boolean | Required; set by the practice billing/PA operations owner |
| `units_required` | Integer | Required when `units_apply` is true; otherwise zero |
| `mapping_owner` | String | Practice billing/PA operations role; required |
| `approved_at` | Timestamp | ISO 8601 UTC; required |
| `approved_by` | String | Named approval actor; required |

No PA mapping may be inferred by the workflow. A missing or unapproved procedure mapping produces `PROCEDURE_MAPPING_UNAPPROVED` and escalates to the practice billing/PA operations owner.

## Decision glossary

| Term | Measurable definition |
|---|---|
| `CLEAR` | Every required response field is present, parses to its approved type, is within its allowed enum or range, and no required field conflicts with another authoritative value. |
| `ACTIVE` | The authoritative source explicitly returns active coverage or authorization, the result is within the approved effective date range, and the result is not stale. |
| `AMBIGUOUS` | More than one candidate or record matches the identity/procedure rule, or two required authoritative values conflict and no approved precedence rule resolves the conflict. |
| `INCONCLUSIVE` | An authoritative source does not return a usable active, inactive, approved, expired, or rejected value. Timeout, no response, and an unsupported status all remain inconclusive. |
| `STALE` | A response or cached snapshot has a `checked_at` that is 24 hours old or older. |
| `APPROVED` | An exact plan, mapping, template, channel, role, threshold, or rule is present in a dated practice-approved configuration record. A proposal or implementation default does not count as approved. |
| `MALFORMED_RESPONSE` | The body cannot be parsed in the contracted format, a required field is missing, a field has the wrong type, or a value is outside an approved enum/range. A valid contract payload with a business `unknown` status is not malformed. |

## Canonical integration retry table

| Integration | Retryable conditions | Retry count | Backoff | Final state |
|---|---|---|---|---|
| athenahealth | Timeout, HTTP 429, HTTP 5xx | `[Assumed: C-1/C-2]` 2 | `[Assumed: C-2]` 30 seconds, 120 seconds | `EXCEPTION` |
| Eligibility tool | Timeout, HTTP 429, HTTP 5xx | `[Assumed: C-1/C-2]` 2 | `[Assumed: C-2]` 30 seconds, 120 seconds | `EXCEPTION` |
| PA system | Timeout, HTTP 429, HTTP 5xx | `[Assumed: C-1/C-2]` 2 | `[Assumed: C-2]` 30 seconds, 120 seconds | `EXCEPTION` |
| Pre-visit form | Timeout, HTTP 429, HTTP 5xx | `[Assumed: C-2]` 1 | `[Assumed: C-6]` 300 seconds | `EXCEPTION` |
| Work queue | Timeout, HTTP 429, HTTP 5xx | `[Assumed: C-11]` 3 | `[Assumed: C-11]` 5 seconds, 30 seconds, 120 seconds | `EXCEPTION` |

HTTP 401, 403, 404, 400, 422, and malformed payloads are not retried unless a separate contract explicitly approves a retry. Each permanent or authentication failure immediately creates `EXCEPTION` and alerts the Integration Administrator.

## Canonical HTTP status handling

| Status | Classification | Result | Alert |
|---|---|---|---|
| 400 | Permanent request/schema error | Immediate `EXCEPTION` | Integration Administrator |
| 401 | Authentication failure | Immediate `EXCEPTION` | Integration Administrator |
| 403 | Authorization/credential failure | Immediate `EXCEPTION` | Integration Administrator and Privacy/Security |
| 404 | Permanent endpoint/resource or identity failure | Immediate `EXCEPTION` | Integration Administrator |
| 422 | Permanent validation failure | Immediate `EXCEPTION` | Integration Administrator and task owner |
| 429 | Transient rate limit | Use canonical retry backoff | Integration Administrator at retry exhaustion |
| 5xx | Transient service failure | Use canonical retry backoff | Integration Administrator at retry exhaustion |
| Timeout | Transient network/service failure | Use canonical retry backoff | Integration Administrator at retry exhaustion |

## Workflow Steps

Each `VisitIntake` has one child `WorkItem` per applicable task type. Steps 1–6 are independent. An `EXCEPTION` in one task never blocks another task. Each step writes only its own child `WorkItem`; the visit summary lists all child tasks and their states. Each task returns a status and reason; the workflow does not suppress, change, or auto-approve it.

### Step 0: Appointment Identity and Intake Creation
- **Delegation:** `[AGENT_AND_LOG]`
- **Responsible component:** Workflow coordinator
- Resolve the appointment using D-7.
- Retrieve only the patient ID, name, date of birth, appointment ID, appointment date/time, scheduled provider, and visit location.
- Create one `VisitIntake` and the applicable child `WorkItem` records.
- On identity conflict or missing required appointment fields, create an identity `EXCEPTION` and create no task-tool work.

### Step 1: Insurance Eligibility Verification
- **Delegation:** `[AGENT_AND_REVIEW]`
- **Tool:** `EligibilityVerificationTool`
- Request eligibility from the approved insurance tool using insurance details from the patient record.
- Record the source, response time, and returned status.
- **Verification condition:** Clear, active result matching practice-approved plan and effective-date criteria.
- **Escalation trigger:** Unavailable, ambiguous, conflicting, stale, or error response → escalate to Front-desk queue.

### Step 2: Pre-Visit Questionnaire
- **Delegation:** `[AGENT_AND_REVIEW]`
- **Tool:** `QuestionnaireTool`
- Call `dispatch_form` only with an approved template ID and approved channel ID.
- Call `get_status` only to read sent/received state and required-item completion.
- Forward every submitted response as an unread reference to the Clinician/Nurse queue; do not determine whether it requires clinical review.
- Use only a practice-approved collection channel and form.
- Sent and received, with all required items answered.
- **Verification condition:** Form sent and received, and all required items are answered.
- **Escalation trigger:** Any submitted response → route an unread reference to the Clinician/Nurse queue. Form not received or required items unanswered → escalate to Front-desk.

### Step 3: Prior-Authorization Check (if scheduled procedure)
- **Delegation:** `[AGENT_AND_REVIEW]`
- **Tool:** `PriorAuthorizationTool`
- For a scheduled procedure, retrieve the available authorization status and dates.
- Compare procedure identifiers, validity dates, and remaining units against the approved procedure mapping.
- Use `units_apply` to determine whether unit exhaustion is tested; use `units_required` as the minimum remaining units when true.
- Do not represent a pending or ambiguous result as approved.
- **Verification condition:** Clear, active authorization matching practice-approved procedure mapping with valid dates.
- **Escalation trigger:** Missing, expired, mismatched, exhausted, stale, or inconclusive results → escalate to Front-desk queue.

### Step 4: Reason-for-Visit Triage
- **Delegation:** `[HUMAN]`
- **Tool:** `ReasonForVisitTool`
- Preserve the patient's or staff-captured wording exactly, including any patient-selected category.
- Do not paraphrase, classify, score, or infer urgency.
- Deliver every stated reason to the designated human triage queue.
- Record delivery and acknowledgement.
- **Verification condition:** Cannot be verified by the agent; always escalates.
- **Escalation trigger:** Always route to Clinician/Nurse queue. If reason is not stated, escalate to Front-desk to obtain it.

### Step 5: Medication Reconciliation
- **Delegation:** `[HUMAN]`
- **Tool:** `MedicationComparisonTool`
- Present a field-level comparison of reported medication information and EHR active list.
- Display drug name, dose, frequency, date started/changed.
- Do not add, remove, or modify medication entries or decide clinical significance.
- **Verification condition:** Exact match with EHR; no reported changes.
- **Escalation trigger:** Any non-empty difference, unanswered item, or conflict → escalate to Clinician/Nurse queue.

### Step 6: Allergy-Flag Review
- **Delegation:** `[HUMAN]`
- **Tool:** `AllergyComparisonTool`
- Surface new, changed, removed, unanswered, or conflicting allergy information.
- Display current flags (from EHR) alongside reported changes (from questionnaire).
- Do not resolve, suppress, or reinterpret an allergy flag.
- **Verification condition:** Comparison completed with zero new, changed, removed, conflicting or unanswered allergy items. No flag is marked reviewed.
- **Escalation trigger:** New, changed, removed, or conflicting flag → escalate to Authorized staff queue.

## Work Item State Machine

The transition matrix below is the canonical state machine. No other diagram or transition list defines alternate behavior.

**State Descriptions:**
- **Pending:** Work item created; awaiting agent processing.
- **IN_PROGRESS:** Agent actively retrieving data, comparing fields, or validating information.
- **Verified:** System response is clear, complete, and meets approved criteria; no human action required.
- **Exception:** System response is ambiguous, conflicting, stale, missing, or incomplete; requires human review and decision.
- **Escalated:** Exception task routed to authorized human role or queue with owner, due time, and status visibility.
- **Resolved:** Authorized human has reviewed the exception and taken appropriate action (approved, rejected, modified, deferred).
- **Closed:** Task is complete and verified information is ready for the visit team.

**Transition Rules:**
- Do not auto-transition from Exception or Escalated to Closed without explicit human action.
- Preserve incomplete tasks and their owners for the visit team to review.
- Idempotent retries restart from In-Progress; do not create duplicate work items.
- If a task remains in `ESCALATED` for 15 minutes after delivery or acknowledgement failure, alert the backup recipient and practice manager.

## Work item states

This is the only canonical work-item state machine:

`PENDING → IN_PROGRESS → VERIFIED`
or `PENDING → IN_PROGRESS → EXCEPTION → ESCALATED → RESOLVED → CLOSED`

Canonical transition rules:

| From | To | Required trigger | Required audit fields |
|---|---|---|---|
| (new) | PENDING | Appointment and task key are accepted | appointment_id, task_type, created_at, correlation_id |
| PENDING | IN_PROGRESS | A worker claims exactly one `(appointment_id, task_type)` key | task_id, worker_id, started_at, correlation_id |
| IN_PROGRESS | IN_PROGRESS | A bounded retry starts while no human resolution exists | retry_count, retry_cause, retry_started_at, correlation_id |
| IN_PROGRESS | VERIFIED | Authoritative response passes the approved feature rule | source, checked_at, response_reference |
| IN_PROGRESS | EXCEPTION | Integration, identity, data, or policy condition cannot produce a verified result | reason_code, reason_detail, source, checked_at |
| EXCEPTION | ESCALATED | Named queue owner and due time are assigned successfully | owner_role, due_time, delivery_status, assigned_at |
| ESCALATED | RESOLVED | Authorized actor records a disposition and no new retry can overwrite it | actor_id, resolved_at, disposition, audit_event_id |
| VERIFIED | CLOSED | No unresolved condition exists for the task | closed_at, resolution_reference, actor_or_service_id |
| RESOLVED | CLOSED | Resolved task no longer has an unresolved clinical or administrative condition | actor_id, closed_at, resolution_reference |
| PENDING, IN_PROGRESS, EXCEPTION, or ESCALATED | CLOSED | Appointment cancellation wins | cancellation_source, cancelled_at, audit_event_id |
| VERIFIED, RESOLVED, or CLOSED | (no transition) | Terminal or already reviewed state | No direct back-transition is permitted |

Concurrency control: the database must enforce a unique index on `(appointment_id, task_type)` and a conditional worker claim that updates `PENDING → IN_PROGRESS` only when the state is `PENDING`. A simultaneous second worker receives the existing key and must not create or start a duplicate task.

Human review moves an item to `RESOLVED` only with an authorized actor, timestamp, disposition, and audit event. `EXCEPTION` means the workflow could not produce a verified result. `ESCALATED` means a named human task exists. Neither state is equivalent to a negative result. `VERIFIED` and `CLOSED` require no unresolved exception.

## Cross-feature rules

| Trigger | Precedence | Resulting state/action | Audit fields |
|---|---|---|---|
| One task becomes `EXCEPTION` while sibling tasks are processing | Task independence | The exception does not block sibling tasks; each task continues and writes its own child `WorkItem` | `task_type`, `reason_code`, `sibling_task_count`, `correlation_id` |
| Human resolves a task while a retry is in flight | Human `RESOLVED` wins | Discard the retry result without overwriting the human disposition | `actor_id`, `resolved_at`, `disposition`, `retry_correlation_id` |
| Appointment is rescheduled | Reuse `VisitIntake` and the `(appointment_id, task_type)` keys | Mark old tool responses stale, recalculate due times. For task states: `PENDING` stays `PENDING`; `IN_PROGRESS` is marked stale and restarts from `IN_PROGRESS` on next run; `EXCEPTION` and `ESCALATED` stay open with due time recalculated | `previous_visit_date`, `new_visit_date`, `rescheduled_at`, `correlation_id` |
| Appointment is cancelled | Cancellation wins | Stop retries, cancel all open child tasks, and preserve their last audit history | `cancelled_at`, `cancellation_source`, `cancelled_task_count` |
| Multiple queues claim the same task | Task-specific owner with highest approved priority wins | Assign one owner and log the losing queue assignments as audit events; do not create duplicate tasks | `owner_role`, `queue_name`, `priority`, `assignment_at`, `competing_queue_names` |
| A task becomes overdue while another exception exists | Overdue task retains its own deadline alert | Alert the backup/practice manager for the overdue task; do not merge or suppress sibling exceptions | `due_time`, `alerted_at`, `alert_role`, `reason_code` |

## Batching and caching

The coordinator must read the EHR appointment snapshot once per `VisitIntake` and share it with every task that uses appointment/identity data. Medication and allergy tools may reuse a cached snapshot only when:

- the snapshot is no more than 24 elapsed hours old;
- it includes the required EHR source timestamp;
- the appointment has not been cancelled or rescheduled;
- no clinical source update event invalidates the snapshot.

Cache invalidation occurs immediately on `appointment_rescheduled`, `appointment_cancelled`, or a received clinical-record update event. A stale or invalidated snapshot may not be used to produce `VERIFIED`.

## Circuit breaker and kill switch

`[Assumed: C-10]` For each external integration, open the circuit after 2 consecutive failures within a 1-minute window. Keep the circuit open for 1 minute, then allow one test request. While open, create `EXCEPTION` with reason `SOURCE_CIRCUIT_OPEN`, preserve the manual fallback, and send no additional calls to that integration.

The Practice Manager or Privacy/Security administrator may activate the global kill switch. Activation must stop new processing, automated patient messages, and workflow writes within 5 seconds. In-flight tasks remain visible and may be handled manually. The kill-switch event is appended to audit storage with actor ID and timestamp.

## Economics

No generative model is used by the initial workflow, so a token budget is not applicable. Costs are limited to approved API calls, form messaging, queue operations, storage, audit retention, monitoring, and staff handling of exceptions.

Any future model proposal must include a separate operation classification, model call count, token input/output budget, cost ceiling, fallback behavior, privacy review, and approval before PHI can be processed.

## Data Minimization Details

To operationalize "retrieve the minimum necessary," each workflow step accesses only the fields required for its specific administrative task:

| Workflow Step | Required Fields | Source | Purpose |
|---|---|---|---|
| **Step 0: Appointment Identity and Intake Creation** | Patient ID, Name, DOB, Appointment ID, Appointment date/time, Scheduled provider, Visit location | athenahealth | Verify patient identity and confirm the appointment; the coordinator creates tasks for the applicable tools |
| **Step 1: Eligibility** | Patient ID, Insurance ID, Group number, Plan type, Member DOB, Service date (visit date) | `EligibilityVerificationTool` | Invoke only eligibility verification; do not call questionnaire, PA, reason, medication, or allergy tools |
| **Step 2: Questionnaire** | Patient ID, Appointment ID, Form identifier, Completion timestamp | `QuestionnaireTool` | Invoke only sent/received tracking and approved response routing |
| **Step 3: PA Check** | Procedure code/CPT, Authorization ID (if on file), Service date range, Provider NPI, Facility identifier | `PriorAuthorizationTool` | Invoke only PA status retrieval and procedure/status comparison |
| **Step 4: Reason-for-Visit** | Patient-stated reason (verbatim), Appointment reason (if populated) | `ReasonForVisitTool` | Invoke only verbatim preservation and human-queue routing |
| **Step 5: Medication Reconciliation** | Current active medication list (from EHR: drug name, dose, frequency, date started), Reported medications (from questionnaire: drug name, dose, frequency, patient-reported changes) | `MedicationComparisonTool` | Invoke only field-level comparison; do not write or interpret |
| **Step 6: Allergy Review** | Allergy flags (from EHR: allergen, reaction, severity, date recorded), Reported allergies (from questionnaire: allergen, reaction, patient-reported changes) | `AllergyComparisonTool` | Invoke only field-level comparison; do not resolve or set reviewed status |
| **Escalation & Handoff** | Work item ID, Task state, Owner role/queue, Due time, Assigned staff member, Exception reason, Source response (if applicable), Task history/handoff record | Work queue system | Route exception, track ownership, preserve audit trail |

**Data Access Controls:**
- Front-desk staff can access administrative fields (eligibility, PA dates, appointment details) but cannot access clinical details (medication list, allergy flags, questionnaire clinical responses).
- Clinician/nurse staff can access clinical fields (questionnaire clinical items, medication reconciliation, allergy flags) but cannot access insurance plan details.
- System logs all field access per role for compliance audit.

## Work Queue Visibility Matrix

| Field category | Front-desk staff | Clinician/Nurse | Practice manager | Privacy/security |
|---|---|---|---|---|
| Work-item ID, task type, state | Read | Read | Read | Audit read only |
| Owner role, due time, reason code/detail | Read | Read | Read | Audit read only |
| Eligibility/PA status and administrative fields | Read | No read | Metadata read only | Audit read only |
| Stated reason text | No clinical classification; routing reference only | Read verbatim | Metadata read only | Audit read only |
| Medication/allergy comparison values | No read | Read EHR/reference content | Metadata read only | Audit metadata only |
| Questionnaire clinical response content | No read; unread reference only | Read | No read | Audit metadata only |
| Audit event and resolution history | Operational fields only | Clinical resolution fields only | Read operational and clinical resolution metadata | Full authorized audit read |

The work queue stores references to medication/allergy comparisons and questionnaire responses. It must not duplicate full clinical record values unless the practice privacy/security owner approves that storage and documents its retention and access controls.

## Integration Architecture and Handoff Points

Each workflow step exchanges data with specific systems. No data is copied or retained beyond what is necessary for the step or for audit:

```
┌────────────────────────────────────────────────────────────────────┐
│                        Patient Appointment created                        │
└────────────────────────────────────────────────────────────────────┘
                              ↓
                   athenahealth (Read)
     Retrieve: Appointment ID, patient demographics,
               appointment date/time, provider, location
                              ↓
        ┌───────────────────────────────────────────┐
        │      CREATE INTAKE WORK ITEM              │
        └───────────────────────────────────────────┘
            ↓               ↓                ↓
            
Step 1: Eligibility       Step 2: Questionnaire   Step 3: PA Check
Verification              Collection             (if scheduled procedure)
     │                            │                      │
     ↓                            ↓                      ↓
athenahealth (Read)      Pre-visit form system    athenahealth (Read)
+ Eligibility tool       (approved channel)       + PA system (approved)
  (Query)                  (Send form)              (Query)
     │                            │                      │
     ↓                            ↓                      ↓
Record response         Track completion;         Record response
                        await submission


Step 4: Reason-for-Visit       Step 5: Med Reconciliation    Step 6: Allergy Review
     │                                  │                            │
     ↓                                  ↓                            ↓
athenahealth (Read)         athenahealth (Read)         athenahealth (Read)
+ Pre-visit form (Read)      + Pre-visit form (Read)     + Pre-visit form (Read)
                              Retrieve both records        Retrieve both records
Preserve verbatim            for comparison              for comparison
                                  │                            │
                                  ↓                            ↓
        ┌───────────────────────────────────────────┐
        │  ESCALATE EXCEPTIONS / ROUTE WORK ITEMS  to be checked on check-in │
        └───────────────────────────────────────────┘
                   ↓                     ↓
          Work Queue System       athenahealth (optional)
         (Primary destination)    (if integrated)
         Send: Task description,  
               owner role,
               due time,
               exception reason
              
              ↓
        ┌──────────────────────────────────┐
        │  STAFF RESOLUTION & CLOSURE      │
        └──────────────────────────────────┘
              ↓
        athenahealth (Approved workflow write)
        Update: Appointment status only (when an approved visit-ready action occurs)

Clinical-record updates are performed directly in athenahealth by authorized clinical staff. The workflow service never has a clinical-record write operation.
```

**System Responsibilities:**

| System | Role | Data Access | Write Permission |
|---|---|---|---|
| **athenahealth** (Primary EHR & Appointment system) | Source for appointment, patient demographics, clinical records (allergies, active meds), procedure/PA requirements | Read-only: patient ID, appointment details, active meds, allergy flags, procedure codes | Workflow identity: appointment status/task completion only. Clinical updates: authorized clinician identity in athenahealth only |
| **Eligibility Tool** (Separate insurance verification system) | Query insurance coverage; return status and dates | Read-only via approved API: insurance ID, service date | None (read-only query) |
| **PA System** (Authorization source; may be part of eligibility tool or separate) | Retrieve prior-auth status, dates, units, procedure match | Read-only via approved API: procedure code, service dates, authorization ID | None (read-only query) |
| **Pre-visit Form System** (Approved patient intake channel) | Collect questionnaire, reason-for-visit, medication changes, allergy changes | Read: questionnaire responses, patient-reported data | Write: form submission status, timestamp (approved channel only) |
| **Work Queue System** (Internal task management) | Display escalated tasks, assigned queue, owner, due time, status; track human actions and resolution | Read: active task list, task details, history | Write: task creation, state transitions, acknowledgement, resolution, audit events |

**Data Flow Rules:**
- No patient information is sent to external systems beyond the approved channels.
- Eligibility and PA queries use only approved APIs; responses are recorded with source, timestamp, and status.
- Questionnaire responses route to clinical staff only; free-text responses route uninterpreted to human review.
- Medication and allergy comparisons remain in the work queue system; clinical staff update the EHR directly.
- All handoffs between systems are logged with timestamp, requesting system, responding system, and result status.

## Integrations and data controls

- **athenahealth:** Proposed source for appointment linkage and permitted administrative display. Confirm supported interface, scopes, write restrictions, rate limits, vendor terms, and approval before implementation. Do not assume a particular API is available.
- **Eligibility tool:** Proposed source for eligibility response. Confirm permitted interface, minimum required fields, response semantics, and vendor agreement.
- **Workflow service:** Holds task state, minimal references, timestamps, routing state, and audit metadata. Avoid duplicating full clinical records. Define retention and deletion before production.
- **Patient forms and messaging:** Use only a practice-approved collection channel and templates. Confirm the permitted system and data flow before enabling.

All access is through dedicated, least-privilege service identities with managed credentials. Encrypt in transit and at rest, restrict administrative access, log reads/writes/routing, and alert on integration failures and stuck work. Do not use production PHI in development or testing; use synthetic or appropriately de-identified data under approved procedures.

## Compliance map

| Obligation | Spec requirement | Owner | Approval evidence |
|---|---|---|---|
| Access control | D-7 identity resolution; role registry; work-queue visibility matrix | Privacy/Security administrator | Approved access matrix and test evidence |
| Audit controls | AuditEvent entity and all transition audit fields | Privacy/Security administrator | Approved audit schema and tamper-protection test |
| Integrity | State transition matrix; no direct retry overwrite; approved clinical writes only in athenahealth | Practice manager and Privacy/Security | Integrity tests and clinical sign-off |
| Transmission security | Integration TLS and credential requirements | Integration administrator | Approved vendor/security configuration |
| Minimum necessary access | Data Minimization Details and field visibility matrix | Privacy/Security administrator | Approved field/role matrix |
| State medical-record obligations | `[TODO: U-7]` Applicable state rules are mapped to this spec before production | Counsel and Privacy/Security administrator | State-specific legal approval record |

This table is not a substitute for counsel review or a business associate agreement. Production handling of PHI remains blocked until U-7 is approved.

## Validation

The complete validation matrix is in [validation-design.md](./validation-design.md). The spec requires these scenario families to pass before production approval:

| Scenario family | IDs | Minimum coverage |
|---|---|---|
| Cross-cutting behavior | `CT-1` to `CT-5` | Idempotency, identity, authorization, service failure, and kill switch |
| Eligibility | `EL-H1`, `EL-E1` to `EL-E5`, `EL-F1` to `EL-F3` | 1 happy, 5 edge, 3 failure |
| Prior authorization | `PA-H1`, `PA-E1` to `PA-E5`, `PA-F1` to `PA-F3` | 1 happy, 5 edge, 3 failure |
| Questionnaire | `QU-H1`, `QU-E1` to `QU-E5`, `QU-F1` to `QU-F3` | 1 happy, 5 edge, 3 failure |
| Reason for visit | `RV-H1`, `RV-E1` to `RV-E5`, `RV-F1` to `RV-F3` | 1 happy, 5 edge, 3 failure |
| Medication reconciliation | `MR-H1`, `MR-E1` to `MR-E5`, `MR-F1` to `MR-F3` | 1 happy, 5 edge, 3 failure |
| Allergy review | `AL-H1`, `AL-E1` to `AL-E5`, `AL-F1` to `AL-F3` | 1 happy, 5 edge, 3 failure |

Validation must use synthetic or de-identified records only. Every exception expected outcome must include the catalog `reason_code` and `reason_detail`, observable persisted state, and audit evidence.

## Retention and deletion

`[TODO: C-12]` The final retention period, deletion method, legal hold, and due date require Privacy/Security approval by 2026-12-31.

- Work items in `PENDING`, `IN_PROGRESS`, `EXCEPTION`, `ESCALATED`, or `RESOLVED` are never deleted automatically.
- Open work and associated audit evidence are retained until an authorized actor closes the item or counsel approves deletion.
- `CLOSED` work and audit events may be deleted only through an approved schedule after C-12 is resolved.
- Deletion must remove or de-identify underlying PHI and preserve a non-PHI deletion audit event.
- Reschedule/cancellation does not authorize deletion of unresolved audit evidence.

## Audit and summary

Audit events use append-only database storage with insert-only service permissions. No application role may update or delete audit rows. Audit storage and backup access are restricted to the Privacy/Security administrator.

Every state transition writes one audit event with `audit_event_id`, `visit_intake_id`, `work_item_id`, `from_state`, `to_state`, `actor_id`, `correlation_id`, `event_time`, `reason_code`, `source_system`, `action`, and `result`. Additional clinical details must use references, not full duplicated records.

Audit schema validation must reject any event missing `actor_id`, `event_time`, `correlation_id`, `from_state`, or `to_state`. Retention and deletion remain `[TODO: C-12]` pending Privacy/Security approval.

The visit summary separates:

- verified administrative checks, with source and checked time;
- open or unverified tasks, with owner and due time;
- medication/allergy items awaiting a human; and
- stated reason delivery and human acknowledgement state.

The summary must state that the workflow has made no clinical assessment. An unresolved item must be conspicuous and must not be displayed as complete.
