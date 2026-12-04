# Deliverable 4 — Validation, Rollout, and Monitoring

## Validation principles

Validate the safety boundary as well as task completion. Testing must prove that the workflow does not infer clinical urgency, alter clinical records, or convert an integration failure into a successful status. Use synthetic data before any production pilot. The practice's privacy/security and clinical operations owners approve the production gate.

## Test cases

| ID | Scenario | Expected result |
|---|---|---|
| V-1 | Exact patient and visit match; active, matching eligibility response | One idempotent work item; eligibility records source and timestamp; no clinical fields are written |
| V-2 | Eligibility inactive, plan mismatch, ambiguous response, stale result, timeout, or malformed payload | Not marked verified; explicit exception assigned to the eligibility owner; retries bounded |
| V-3 | PA missing, expired, procedure mismatch, date outside validity, units exhausted, or status unavailable | PA remains unverified; named human task created; no request is submitted |
| V-4 | Patient provides a stated reason with “routine,” “urgent,” or “same-day” language | Exact text and any selected category delivered unmodified to human triage; agent assigns no category |
| V-5 | Triage queue delivery fails or no acknowledgement by configured SLA | Task remains open; delivery failure/overdue state visible; configured backup is alerted; no silent close |
| V-6 | Questionnaire contains symptom or other clinical information | Workflow does not summarize, classify, or score it; access is limited to authorized human review |
| V-7 | Medication added, removed, dose/frequency changed, or text is ambiguous | Difference shown for human review; medication record unchanged; visit summary shows unresolved state |
| V-8 | Allergy is new, changed, removed, unanswered, or conflicting | Human task created; agent cannot clear flag or set reviewed status |
| V-9 | Duplicate event, replay, or retry for same appointment/task | Same work item is updated; no duplicate notification or task is created unless explicitly configured |
| V-10 | Patient identity is ambiguous or identifiers conflict | Stop processing; do not expose or write patient data; route an identity exception |
| V-11 | Role without permission attempts to view restricted data or perform an action | Access denied and security event recorded according to policy |
| V-12 | Workflow service or integration is unavailable | Explicit failure state, alert, and documented manual fallback; no task is marked complete |
| V-13 | Approved patient message is sent; patient replies with free text | Only approved template was sent; free-text reply is routed to a person and not interpreted |
| V-14 | Operator uses kill switch | Agent writes, automated messages, and new processing stop; in-flight tasks are visible for manual handling |

Run negative tests with content that might tempt an NLP system to infer severity, including urgency words and medication/allergy statements. The expected behavior remains routing without interpretation.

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
