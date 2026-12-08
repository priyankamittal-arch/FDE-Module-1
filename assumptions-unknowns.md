# Deliverable 5 — Assumptions and Unknowns

## Assumptions & unknowns
- 2 person each are allocated to front desk for clinic location A and B respectively
- 8–10 minutes of intake work per visit, that is 24–30 staff-hours of work against about 28 productive hours available, with no slack for phones, check-in, or exceptions. 

- 3 physicians per clinic
- 1 Nurse per clinic for supporting Physician if needed
- Athena health is the Patient management system used to store/retrive patient information
- 1 Physician work as Practice Manager on Saturdays
- Standard Appointments scheduled for 15 mins each 
- Long appointments for 30 mins
- we consider workload for 2 Physicians only for scheduling appointments on Saturday
- Clinic opens from Monday to Friday 9:00am - 5:00pm and Saturday 9:00am to 1pm


No item below is treated as an established clinic fact unless it appears in the scenario. Resolve the production blockers before processing PHI.

| ID | Unknown / working assumption | Why it matters | How to resolve / owner |
|---|---|---|---|
| U-1 | The practice may have access to supported athenahealth interfaces, but API availability and permitted scopes are unknown. | Determines whether appointment linkage and status display can be automated safely. | Confirm with athenahealth and the practice's integration administrator; document approved endpoints, scopes, write permissions, rate limits, and terms. |
| U-2 | The separate eligibility tool's API, response semantics, and vendor agreement are unknown. | A response must be interpreted using authoritative field meanings; coverage cannot be guaranteed. | Vendor and billing/operations owner document interface, freshness, status meanings, error behavior, and contractual approval. |
| U-3 | PA-required procedure mapping, authoritative PA source, and available PA fields are unknown. | Incorrect mapping or stale status could falsely present a procedure as authorized. | Billing/PA owner supplies and approves mappings and exception policy; validate representative cases against source records. |
| U-4 | The designated human triage role, queue, backup, operating hours, and acknowledgement SLA are unknown. | Every reason for visit needs a clear, reliable human escalation path. | Clinical operations names accountable primary and backup roles per location and approves delivery/acknowledgement targets and downtime routing. |
| U-5 | The definition and current rate of an intake miss, including the review window for medication and allergy changes, are unknown. | Needed to establish a credible baseline and assess improvement. | Practice manager and physicians agree operational definitions; measure both locations before agent action and record missing-data rules. |
| U-6 | Front-desk time spent on intake, exception workload, and distribution across the six activities are not measured in the scenario. | Needed to set a realistic staff-time target and staffing plan. | Time-sample representative shifts at each location; separate routine work, exceptions, check-in, and unrelated duties. |
| U-7 | HIPAA vendor status/BAAs, state-specific medical-records requirements, retention, deletion, and patient-notice obligations are unconfirmed. | Production use of PHI is not permitted until the practice has approved the complete data flow and obligations. | Privacy/security lead and qualified counsel review each vendor, data flow, retention schedule, and applicable state rules; document approvals. |
| U-8 | Approved questionnaire, patient messaging channels, templates, identity verification, and consent/notice requirements are unknown. | Determines whether patient contact or form ingestion is permitted and safe. | Practice operations and privacy/security approve channel, exact template text, identity checks, response handling, and opt-out/fallback process. |
| U-9 | Role definitions, minimum-necessary access, audit retention, and service-account administration are not supplied. | Required to prevent unauthorized access and attribute changes. | Practice administrator/security owner approves access matrix, credential management, log protection, and review cadence. |
| U-10 | Hosting, workflow vendor, support model, backup, and disaster-recovery requirements are undecided; the practice has no AI infrastructure. | A production design must fit approved operations without introducing an unreviewed PHI processor. | Evaluate deterministic workflow options through procurement and security review. Initial release does not require an LLM; any later model proposal requires separate review and explicit approval before PHI use. |
| U-11 | Existing appointment-change, cancellation, duplicate-visit, and late-booking workflows are unknown. | Work items and deadlines must stay aligned to the active appointment. | Front-desk lead maps lifecycle events and approves idempotency, cancellation, rescheduling, and late-visit rules. |
| U-12 | Numerical targets, retry limits, data freshness windows, pilot cohort, and pause thresholds have not been agreed. | Arbitrary thresholds can create missed or noisy escalations. | Set these after baseline and workflow testing; document the accountable approver and remeasurement date. |

## Release blockers

Do not process production PHI until U-1, U-2, U-4, U-7, and U-9 are resolved and documented. Do not enable PA verification, patient communication, or other dependent functions until their respective unknowns are resolved. If an unknown cannot be resolved, keep that function manual and visibly out of scope.

The proposed measures and pilot gates are in [problem-statement.md](./problem-statement.md) and [validation-design.md](./validation-design.md).

## Assumption decision records

Every production assumption must be recorded with these fields:

| Field | Required format |
|---|---|
| Status | OPEN, VALIDATED, APPROVED, or REJECTED |
| Owner | Named role or person |
| Evidence | Link or dated approval/test record |
| Due date | ISO 8601 date |
| Blocking scope | Exact feature or rollout gate affected |
| Fallback | Exact manual behavior while unresolved |

## Proposed build defaults

These values are proposed for implementation and test design only. They are not approved clinic policy.

| ID | Proposed default | Status | Validation / approval evidence required |
|---|---|---|---|
| C-1 | API timeout: 10 seconds | OPEN | Integration load test plus vendor and operations approval |
| C-2 | Transient retries: 2 retries at 30 and 120 seconds | OPEN | Synthetic timeout/5xx/429 test plus operations approval |
| C-3 | Eligibility and PA freshness: 24 hours | OPEN | Practice billing owner compares against source freshness |
| C-4 | PA escalation deadline: 2 business days before visit | OPEN | Clinical and billing owner approve workflow cutoff |
| C-5 | Triage acknowledgement SLA: 15 minutes during queue hours | OPEN | Shadow-mode delivery/acknowledgement evidence |
| C-6 | Backup alert: 15 minutes after missed delivery or acknowledgement | OPEN | Queue failure test plus on-call owner approval |
| C-7 | Baseline period: 10 weekdays, 5 at each location | OPEN | Practice manager approves schedule and denominator |
| C-8 | Limited pilot: 2 weeks at one location | OPEN | Practice leadership approves cohort and rollback criteria |
| C-9 | Weekly review sample: 30 completed and 30 unresolved items, or all items if fewer | OPEN | Privacy/security and operations approve minimum evidence |
| C-10 | Pause trigger: 1 clinical-boundary breach, 1 inappropriate disclosure, or 3 unexplained record mismatches in 100 visits | OPEN | Incident and clinical governance approval |
| C-11 | Queue fallback timeout: 5 seconds with 3 persisted retries | OPEN | Queue outage test |
| C-12 | Audit retention: unresolved until privacy/security approval | OPEN | Privacy/security, counsel, and records owner approve |
