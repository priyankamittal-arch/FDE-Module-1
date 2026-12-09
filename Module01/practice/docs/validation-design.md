# Deliverable 4 — Validation, Rollout, and Monitoring

## Validation principles

Validate the safety boundary as well as task completion. Testing must prove that the workflow does not infer clinical urgency, alter clinical records, or convert an integration failure into a successful status. Use synthetic data before any production pilot. The practice's privacy/security and clinical operations owners approve the production gate.

## Cross-cutting test cases

| ID | Scenario | Expected result |
|---|---|---|
| CT-1 | Duplicate event, replay, or retry for one appointment/task | Update one work item; create no duplicate notification or task |
| CT-2 | Patient identity is ambiguous or identifiers conflict | Stop processing; expose no restricted data or write; create an identity exception with reason `IDENTITY_CONFLICT` |
| CT-3 | Role without permission attempts restricted access or action | Return access denied and record a security exception with reason `UNAUTHORIZED_ACCESS` |
| CT-4 | Workflow service is unavailable | Persist visible failure state with reason `WORKFLOW_UNAVAILABLE`; activate manual fallback; mark no task complete |
| CT-5 | Operator activates the kill switch | Stop writes and automated messages within 5 seconds; preserve in-flight tasks for manual handling |
| CT-6 | Eligibility task becomes `EXCEPTION` while PA task is `VERIFIED` for the same visit | Eligibility remains `ESCALATED` after queue assignment; PA remains `VERIFIED`; visit summary lists both independently and does not suppress PA verification |
| CT-7 | Appointment is rescheduled while eligibility and PA tasks are `PENDING` | One `VisitIntake` and existing `(appointment_id, task_type)` keys are reused; old responses are stale; due times and task deadlines are recalculated; no duplicate task is created |
| CT-8 | Human resolves an eligibility task while a retry returns `VERIFIED` | Human `RESOLVED` wins; retry result is discarded; audit events record the resolution and rejected retry with the same work-item/correlation reference |
| CT-9 | Two workers claim the same pending appointment/task concurrently | Database unique index and conditional state claim allow exactly one transition `PENDING → IN_PROGRESS`; the second worker receives the existing work item and creates no duplicate task, notification, or audit start event |
| CT-10 | Appointment cancelled while ELIGIBILITY is `IN_PROGRESS` and PA is `PENDING` | Both tasks move to `CLOSED`, retries stop within one scheduler cycle, audit events record `cancelled_at` and `cancellation_source`, no new tool calls are made for the cancelled appointment |

## Rollout gates

1. **Discovery and approval:** Map current process and owners; confirm data flows, integration capability, access scopes, vendor terms/BAAs as applicable, state-specific records obligations, retention, patient communications, downtime procedure, and incident response. Obtain sign-off from practice leadership, clinical operations, and privacy/security.
2. **Synthetic prototype:** Test identity handling, state transitions, idempotency, audit events, queue routing, permissions, failure behavior, and kill switch without production PHI.
3. **Shadow mode:** If approved, read only the minimum necessary production data and generate staff-visible comparisons without changing records or sending automated patient messages. Reconcile workflow results against staff review; investigate all mismatches.
4. **Limited pilot:** Enable only approved administrative checks for a defined location or cohort. Maintain the existing manual process as fallback. Require human handling of all exceptions and visit reasons.
5. **Evaluate:** Compare with the baseline and agreed targets in [problem-statement.md](./problem-statement.md). Review misses, false completion, queue burden, response delays, privacy/security events, and staff feedback.
6. **Expand or stop:** Expand only after documented approval. Pause affected automation immediately for any clinical-boundary breach, inappropriate disclosure, unexplained record mismatch, or uncontained audit/routing failure.

## Monitoring and response

Monitor workflow availability, API errors/timeouts, stale responses, duplicate events, unassigned/overdue tasks, triage delivery and acknowledgement, manual fallback activation, and kill-switch state. Operational alerts should avoid unnecessary PHI.

Review a weekly sample of completed and unresolved work for incorrect completion, missed escalations, unauthorized writes, and preservation of reason text. Report metrics by location and task type. Maintain an incident path with a named owner; preserve evidence, stop the affected flow, notify the practice's designated privacy/security and clinical leads, and follow the approved incident procedure.

Set numeric freshness windows, retry counts, acknowledgement SLAs, sampling rates, and pause thresholds with the practice before pilot. They are configuration decisions, not assumed clinical rules.

## Proposed numeric values

| Setting | Proposed value | Evidence required before approval |
|---|---|---|
| Eligibility/PA freshness window | 24 hours | Vendor response semantics and practice billing approval |
| API timeout | 10 seconds | Integration load test and provider limits |
| Transient retry count | 2 | Timeout/429/5xx synthetic test |
| Retry backoff | 30 seconds, then 120 seconds | Queue and integration load test |
| Triage acknowledgement SLA | 15 minutes during approved queue hours | Shadow-mode operational test |
| Backup timeout | 15 minutes after missed delivery or acknowledgement | Escalation test |
| Baseline period | 10 weekdays, 5 at each location | Practice manager approval |
| Pilot cohort | 2 weeks at 1 location | Practice leadership approval |
| Weekly audit sample | 30 completed + 30 unresolved, or all if fewer | Privacy/security approval |
| Pause threshold | 1 clinical breach or disclosure; 3 unexplained mismatches per 100 visits | Incident/governance approval |

## Feature validation matrix

The pass result for every row must be observable in persisted state, audit events, queue data, or system logs. Real PHI is prohibited in testing; use synthetic or de-identified records.

### End-to-end all-verified synthetic visit

| Scenario | Concrete synthetic input |
|---|---|
| Identity | `patient_id=SYN-1001`, `dob=1980-01-01`, `appointment_id=APPT-SYN-1001`, `visit_date=2027-01-15`, location `SYN-A` |
| Eligibility | Member `MEM-SYN-1001`, group `GRP-SYN-1001`, plan `PLAN-A`, active status, effective 2027-01-01 through 2027-12-31 |
| Procedure/PA | CPT `11111`, authorization `PA-SYN-1001`, active through 2027-02-15, units `2`, units required `1` |
| Questionnaire | Form `FORM-SYN-1001`, sent and received, 10 of 10 required items answered |
| Reason for visit | Exact text `Annual wellness follow-up` |
| Medications | Reported and EHR list both contain synthetic drug `SYN-MED-A`, dose `10 mg`, frequency `daily` |
| Allergies | Reported and EHR lists contain the same synthetic allergen `SYN-ALLERGEN-A` with no changed/conflicting field |

Expected outcome: `VisitIntake` reaches `COMPLETE`; all six child `WorkItem` records reach `VERIFIED`; no `EXCEPTION` or `ESCALATED` state exists; the final summary lists eligibility source/time, PA source/time, questionnaire sent/received times, exact reason text routed and acknowledged, and medication/allergy comparisons as complete with no clinical assessment.

For every exception, the work item must include a stable `reason_code` and a human-readable `reason_detail`. The reason code in a scenario must appear as the `reason_code` field; the expected outcome must not contain only a prose exception.

### Eligibility verification

| ID | Class | Scenario | Expected outcome |
|---|---|---|---|
| EL-H1 | Happy | Exact identity and one active, matching plan | One `VERIFIED` task; source and checked time recorded; no clinical write |
| EL-E1 | Edge | Inactive plan | `EXCEPTION` assigned to eligibility owner with reason `INACTIVE_PLAN` |
| EL-E2 | Edge | Plan mismatch | `EXCEPTION` with reason `PLAN_MISMATCH`; no verified coverage |
| EL-E3 | Edge | Ambiguous or conflicting response | `EXCEPTION` with reason `AMBIGUOUS_OR_CONFLICTING_RESPONSE`; no success-shaped fallback |
| EL-E4 | Edge | Response older than 24 hours | `EXCEPTION` with reason `STALE_RESPONSE`; stale source recorded |
| EL-E5 | Edge | Duplicate retry for same appointment/task | Update one work item; no duplicate queue task |
| EL-E6 | Edge | Required field absent from response (e.g., plan type or member DOB) | `EXCEPTION` with reason `MALFORMED_RESPONSE`; no verified status; response logged with audit fields |
| EL-F1 | Failure | Timeout | Two transient retries; then `EXCEPTION` with reason `ELIGIBILITY_TIMEOUT` and manual fallback |
| EL-F2 | Failure | Malformed payload | Immediate `EXCEPTION` with reason `MALFORMED_RESPONSE`; payload is not written to operational logs |
| EL-F3 | Failure | Identity conflict | Stop processing; create identity exception with reason `IDENTITY_CONFLICT`; no patient data exposure |

### Prior authorization

| ID | Class | Scenario | Expected outcome |
|---|---|---|---|
| PA-H1 | Happy | Active authorization matches procedure, date, and units | `VERIFIED`; source and checked time recorded |
| PA-E1 | Edge | Missing authorization | `EXCEPTION` with reason `MISSING_AUTHORIZATION` and human-owned task |
| PA-E2 | Edge | Authorization expired | `EXCEPTION` with reason `AUTHORIZATION_EXPIRED`; no approved status |
| PA-E3 | Edge | Procedure mismatch | `EXCEPTION` with reason `PROCEDURE_MISMATCH`; no PA request submitted |
| PA-E4 | Edge | Planned date outside validity | `EXCEPTION` with reason `DATE_OUTSIDE_VALIDITY`; named owner and deadline recorded |
| PA-E5 | Edge | Units exhausted | `EXCEPTION` with reason `UNITS_EXHAUSTED`; no verified status |
| PA-F1 | Failure | PA source unavailable | `EXCEPTION` with reason `PA_SOURCE_UNAVAILABLE`; manual fallback and alert |
| PA-F2 | Failure | Stale response older than 24 hours | `EXCEPTION` with reason `STALE_RESPONSE`; stale result never closes the task |
| PA-F3 | Failure | Malformed/ambiguous status | `EXCEPTION` with reason `MALFORMED_OR_AMBIGUOUS_STATUS`; no PA submission |

### Pre-visit questionnaire

| ID | Class | Scenario | Expected outcome |
|---|---|---|---|
| QU-H1 | Happy | Approved form sent and received with no clinical exception | Sent/received timestamps recorded; task can close |
| QU-E1 | Edge | Required item unanswered | `EXCEPTION` assigned to front-desk with reason `REQUIRED_ITEM_UNANSWERED` |
| QU-E2 | Edge | Answer conflicts with another response | `EXCEPTION` assigned for human review with reason `CONFLICTING_RESPONSE` |
| QU-E3 | Edge | Symptom text present | Human task with reason `CLINICAL_INFORMATION_REQUIRES_REVIEW`; text routed unchanged to clinician/nurse; no score or summary |
| QU-E4 | Edge | Appointment rescheduled | Reuse the existing `VisitIntake` and `(appointment_id, task_type)` work-item key; mark the prior form response stale and move/recalculate the applicable item to `PENDING`; create no duplicate item |
| QU-E5 | Edge | Received response older than 30 days | `EXCEPTION` with reason `STALE_RESPONSE`; stale response is not reused |
| QU-F1 | Failure | Form channel unavailable | `EXCEPTION` with reason `FORM_CHANNEL_UNAVAILABLE`; manual form fallback recorded |
| QU-F2 | Failure | Delivery cannot be confirmed | Front-desk task with reason `FORM_DELIVERY_UNCONFIRMED`; 15-minute backup alert |
| QU-F3 | Failure | Malformed response payload | `EXCEPTION` with reason `MALFORMED_RESPONSE`; no interpreted or verified answer |

### Reason for visit

| ID | Class | Scenario | Expected outcome |
|---|---|---|---|
| RV-H1 | Happy | Stated reason with no patient-selected category | Exact text delivered to triage queue and acknowledged |
| RV-E1 | Edge | Text includes routine, urgent, or same-day words | No category/urgency assigned; exact text delivered |
| RV-E2 | Edge | Patient-selected category included | Category preserved exactly as supplied; no agent interpretation |
| RV-E3 | Edge | Reason missing | Front-desk task created with reason `REASON_FOR_VISIT_MISSING` to obtain the reason |
| RV-E4 | Edge | Visit reason resubmitted | One queue task is updated, not duplicated |
| RV-E5 | Edge | Queue receives text with special characters | Byte-for-byte text equivalence is preserved |
| RV-F1 | Failure | Queue delivery fails | Item remains `ESCALATED` with reason `TRIAGE_QUEUE_DELIVERY_FAILED`; delivery error and backup task recorded |
| RV-F2 | Failure | No acknowledgement for 15 minutes | Backup is alerted; item remains open with reason `TRIAGE_ACKNOWLEDGEMENT_TIMEOUT` |
| RV-F3 | Failure | Queue unavailable | Task persists with reason `TRIAGE_QUEUE_UNAVAILABLE`; manual triage fallback is activated |

### Medication reconciliation

| ID | Class | Scenario | Expected outcome |
|---|---|---|---|
| MR-H1 | Happy | Reported list exactly matches EHR active list | `VERIFIED`; no clinical write |
| MR-E1 | Edge | Drug added or removed | Side-by-side discrepancy; `EXCEPTION` for authorized reconciler with reason `MEDICATION_ADDED_OR_REMOVED` |
| MR-E2 | Edge | Dose or frequency changed | `EXCEPTION` side-by-side discrepancy with reason `MEDICATION_DOSE_OR_FREQUENCY_CHANGED`; no record change |
| MR-E3 | Edge | Date started or changed differs | `EXCEPTION` with reason `MEDICATION_START_DATE_CHANGED`; no clinical significance inferred |
| MR-E4 | Edge | Required item unanswered | `EXCEPTION` with reason `REQUIRED_ITEM_UNANSWERED`; unresolved state remains visible |
| MR-E5 | Edge | Ambiguous medication text | `EXCEPTION` with reason `AMBIGUOUS_MEDICATION_TEXT`; no normalized clinical value is assumed |
| MR-F1 | Failure | EHR medication response unavailable | `EXCEPTION` with reason `MEDICATION_SOURCE_UNAVAILABLE`; no old record is used without source freshness |
| MR-F2 | Failure | Unauthorized user opens comparison | Access denied; security exception with reason `UNAUTHORIZED_ACCESS` logged |
| MR-F3 | Failure | Workflow attempts a medication write | Request denied; clinical-boundary exception with reason `UNAUTHORIZED_MEDICATION_WRITE` raised |

### Allergy review

| ID | Class | Scenario | Expected outcome |
|---|---|---|---|
| AL-H1 | Happy | No changed or conflicting allergy information | `VERIFIED`; no record write or reviewed flag set |
| AL-E1 | Edge | New allergy reported | Human task with reason `NEW_ALLERGY_REPORTED`; EHR record unchanged |
| AL-E2 | Edge | Allergy removed or changed | Human task with reason `ALLERGY_REMOVED_OR_CHANGED`; removed/changed data shown side-by-side |
| AL-E3 | Edge | Reaction or severity conflicts | Human task with reason `ALLERGY_CONFLICT`; no severity interpretation |
| AL-E4 | Edge | Required allergy item unanswered | Human task with reason `REQUIRED_ITEM_UNANSWERED`; unresolved state remains visible |
| AL-E5 | Edge | Duplicate allergy event | One work item updated; no duplicate notification |
| AL-F1 | Failure | EHR allergy response unavailable | `EXCEPTION` with reason `ALLERGY_SOURCE_UNAVAILABLE`; manual fallback |
| AL-F2 | Failure | Unauthorized user attempts to clear a flag | Access denied; security exception with reason `UNAUTHORIZED_ACCESS` logged |
| AL-F3 | Failure | Workflow attempts to set reviewed status | Request denied; clinical-boundary exception with reason `UNAUTHORIZED_REVIEW_STATUS_WRITE` raised |

### Escalation and fallback

| ID | Class | Scenario | Expected outcome |
|---|---|---|---|
| ESC-1 | Failure | Queue assignment fails (write fails after 3 retries) | Work item remains `EXCEPTION`, reason `MISSING_QUEUE_ASSIGNMENT`, Practice Manager alerted with work_item_id, task_type, and due_time; no silent close or fallback submission |

### Exact boundary tests

| ID | Scenario | Expected outcome |
|---|---|---|
| BV-1 | Eligibility/PA response is 23:59:59 old | Accepted as fresh; no stale exception |
| BV-2 | Eligibility/PA response is exactly 24:00:00 old | `EXCEPTION` with reason `STALE_RESPONSE` |
| BV-3 | Eligibility/PA response is 24:00:01 old | `EXCEPTION` with reason `STALE_RESPONSE` |
| BV-4 | Received form is 29 days 23:59:59 old | Reusable; no stale exception |
| BV-5 | Received form is exactly 30 days old | `EXCEPTION` with reason `STALE_RESPONSE` |
| BV-6 | Received form is 30 days plus one second old | `EXCEPTION` with reason `STALE_RESPONSE` |
| BV-7 | Triage acknowledgement arrives 14:59 after delivery | Human acknowledgement recorded; no backup alert |
| BV-8 | Triage acknowledgement arrives exactly 15:00 after delivery | Backup alert and `TRIAGE_ACKNOWLEDGEMENT_TIMEOUT`; item remains open |
| BV-9 | Triage acknowledgement arrives 15:00:01 after delivery | Backup alert and `TRIAGE_ACKNOWLEDGEMENT_TIMEOUT`; item remains open |
| BV-10 | Eligibility status is processed at 11:59:59 local time | Accepted before deadline if no other exception |
| BV-11 | Eligibility deadline sweep runs exactly at 12:00 local time with no status or human-owned escalation | `EXCEPTION` and Practice Manager alert; item remains open |
