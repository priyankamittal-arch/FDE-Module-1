# Assumptions, Unknowns, and MVP Decisions

## MVP Scope Decision Summary

**This section replaces all [TODO] and [Assumed] markers in agent-specification.md. Use this table to understand what's IN the pilot vs. DEFERRED.**

| Assumption/Unknown | MVP Status | MVP Value | Validation/Approval | Phase 2+ |
|---|---|---|---|---|
| **C-1: API Timeout** | ✅ RESOLVED | 10 seconds | Industry standard; will validate in shadow testing | Tune based on production metrics |
| **C-2: Transient Retry Strategy** | ✅ RESOLVED | 2 retries at 30s and 120s backoff | Standard exponential backoff; synthetic test validates recovery | Add circuit breaker in Phase 2 |
| **C-3: Eligibility/PA Freshness Window** | ✅ RESOLVED | 24 hours | Common healthcare practice; vendor to confirm | Monitor freshness in production |
| **C-4: PA Escalation Deadline** | ✅ RESOLVED | 2 business days before visit | Aligns with typical practice scheduling; practice to confirm | Tune based on baseline measurements |
| **C-5: Triage Acknowledgement SLA** | ✅ RESOLVED | 15 minutes during queue hours | Reasonable for clinical staff; shadow-mode will validate | Enforce automatically in Phase 2 |
| **C-6: Backup Escalation Timeout** | ✅ RESOLVED | 15 minutes after missed delivery/ack | Matches C-5; on-call to agree | Auto-escalation in Phase 2 |
| **C-7: Baseline Period** | ✅ RESOLVED | 10 weekdays (5 at each location) | Sufficient for pilot; practice to schedule | Extend if needed for production baseline |
| **C-8: Pilot Cohort Size** | ✅ RESOLVED | 2 weeks at 1 location | Minimal risk; proves concept; fast iteration | Expand to 2 locations in Phase 2 |
| **C-9: Weekly Audit Sample** | ✅ RESOLVED | 30 completed + 30 unresolved (or all if fewer) | Statistically meaningful for 2-week pilot | Automate sampling in Phase 2 |
| **C-10: Pause Threshold** | ✅ RESOLVED | 1 clinical breach OR 1 disclosure OR 3 mismatches per 100 visits | Conservative; errs on side of safety | Tune based on pilot data |
| **C-11: Queue Write Timeout & Retry** | ✅ RESOLVED | 5-second timeout, 3 retries (5s, 30s, 120s) | Work queue is internal; shorter timeout acceptable | Monitor queue latency in production |
| **C-12: Audit Retention** | 🟠 DEFERRED | Retain indefinitely (MVP pragmatic approach) | Production: requires legal/compliance approval by 2027-02-28 | Implement formal retention schedule |
| **U-1: athenahealth API Availability** | 🟠 REQUIRED FOR PILOT | Confirm read-only access to: appointment details, patient ID/DOB, medication list, allergy flags | Integration admin to sign vendor contract | Add write access for future integrations |
| **U-2: Eligibility API Contract** | 🟠 REQUIRED FOR PILOT | Confirm: endpoint, request/response format, timeout, auth method | Eligibility vendor to provide; billing ops to validate semantics | Support multiple vendors in Phase 2 |
| **U-3: PA Procedure Mapping** | 🟠 REQUIRED FOR PILOT | Practice to provide mapping table: procedure code → unit requirements | Billing/PA owner to deliver before pilot start | Automate mapping updates in Phase 2 |
| **U-4: Triage Queue Ownership** | 🟠 REQUIRED FOR PILOT | Identify named Clinician/Nurse who owns queue; confirm 15-min SLA acceptable | Clinical ops to assign queue owner | Dynamic queue assignment in Phase 2 |
| **U-5: Miss Definition & Measurement** | 🟠 DEFERRED | Use existing manual audit data for baseline | Established by practice before pilot | Automate measurement in Phase 2 |
| **U-6: Front-Desk Time Study** | 🟠 DEFERRED | Measure during baseline period (C-7: 10 weekdays) | Practice manager to track time; compare pre/post pilot | Detailed staffing analysis in Phase 2 |
| **U-7: HIPAA/BAA Compliance** | 🔴 BLOCKS PRODUCTION | MVP: Use synthetic data only (SYN-1001, SYN-A, etc.); no production PHI | Legal/Privacy to review by 2027-02-28 | Full compliance required before production deployment |
| **U-8: Questionnaire Templates & Consent** | 🟠 REQUIRED FOR PILOT | Practice provides 1 approved template; identifies approved send channel | Practice operations to deliver template | Support multiple templates in Phase 2 |
| **U-9: Role Access Matrix & Audit** | 🟠 REQUIRED FOR PILOT | 3 hard-coded roles (Front-desk, Clinician/Nurse, Practice Manager); basic audit logging | Privacy/Security to approve; audit schema frozen | Formal access control in Phase 2 |
| **U-10: Hosting & Backup** | 🟠 DEFERRED | Local development: FastAPI + SQLite on laptop; manual backup | For production: vendor + DR plan needed by 2027-02-28 | Cloud hosting + automated backup in Phase 2 |
| **U-11: Appointment Lifecycle Rules** | 🟠 REQUIRED FOR PILOT | Confirm: reschedule events arrive from athenahealth; cancellation handling; ID stability | Integration admin to test with vendor | Handle edge cases (duplicates, splits) in Phase 2 |
| **U-12: Numeric Thresholds** | ✅ RESOLVED | All defaults in MVP Decision Summary table above | Measure baseline against C-7; validate thresholds in pilot | Tune based on pilot observations |
| **U-13: Appointment ID Stability** | 🟠 REQUIRED FOR PILOT | Confirm appointment_id does NOT change on reschedule (critical for idempotency) | Integration admin: test with athenahealth | Add duplicate detection in Phase 2 |
| **U-14: EHR Medication/Allergy Freshness** | 🟠 REQUIRED FOR PILOT | Assume EHR updates within 24 hours; test with vendor | Clinical ops + Integration admin to validate | Monitor actual freshness in Phase 2 |
| **U-15: Questionnaire Completeness Rules** | 🟠 REQUIRED FOR PILOT | Practice defines which fields are "required"; what "complete" means | Practice operations to document rules | Configurable validation rules in Phase 2 |

**How to use this table:**
- ✅ **RESOLVED**: MVP uses this value; build it in. Validation happens during pilot.
- 🟠 **REQUIRED FOR PILOT**: Must get this approved/delivered before pilot starts; blocks pilot if missing.
- 🔴 **BLOCKS PRODUCTION**: OK to defer; pilot uses workaround (synthetic data). Production deployment cannot happen until resolved.
- 🟠 **DEFERRED**: Phase 2 work; pilot has manual workaround.

---

## Assumptions & unknowns (Original)
- `[Assumed: U-6]` Two front-desk staff are allocated to each clinic location.
- `[Assumed: U-6]` Intake work is estimated at 8–10 minutes per visit. This estimate is not used for capacity math or production staffing until measured.
- `[Assumed: U-6]` Three physicians are assigned to each clinic.
- `[Assumed: U-6]` One nurse is assigned to each clinic to support physicians.
- `[Assumed: U-1]` Athenahealth is the patient management system used to store and retrieve patient information.
- `[Assumed: U-12]` One physician also acts as Practice Manager on Saturdays.
- `[Assumed: U-11]` Standard appointments are scheduled for 15 minutes.
- `[Assumed: U-11]` Long appointments are scheduled for 30 minutes.
- `[Assumed: U-12]` Only two physicians are considered when scheduling Saturday appointments.
- `[Assumed: U-12]` Clinic operating hours are Monday–Friday 09:00–17:00 and Saturday 09:00–13:00.


No item below is treated as an established clinic fact unless it appears in the scenario. Resolve the production blockers before processing PHI.

| ID | Statement | Status | Owner | What breaks if wrong | Evidence | Due date | Blocking scope | Manual fallback |
|---|---|---|---|---|---|---|---|---|
| U-1 | Supported athenahealth interface availability and permitted scopes are unknown. | OPEN | Integration administrator | Appointment, appointment-status, EHR read/write behavior may be unavailable or unapproved. | Approved endpoint/scopes/terms record | 2026-12-31 | Appointment and clinical-source automation | Manual athenahealth workflow |
| U-2 | Eligibility API, field semantics, response freshness, and vendor agreement are unknown. | OPEN | Billing/operations owner | Eligibility can be misclassified or guaranteed incorrectly. | Vendor contract and response test record | 2026-12-31 | Eligibility verification | Front-desk manual eligibility process |
| U-3 | PA procedure mapping, PA source, units, and available fields are unknown. | OPEN | Billing/PA owner | A procedure may be falsely verified or escalated incorrectly. | Approved mapping table and source test record | 2026-12-31 | PA verification | Manual PA review |
| U-4 | Triage role, queue, backup, hours, and acknowledgement SLA are unknown. | OPEN | Clinical operations owner | Stated reasons may lack accountable review or backup. | Approved role/queue/SLA record | 2026-12-31 | Reason-for-visit routing | Clinician/Nurse manual queue |
| U-5 | Miss definition, medication/allergy review window, and baseline denominator are unknown. | OPEN | Practice manager | Pilot improvement cannot be measured consistently. | Baseline protocol and observed data | 2026-12-31 | Success measurement | Existing manual metric review |
| U-6 | Front-desk intake time and exception workload are unmeasured. | OPEN | Practice manager | Staffing and staff-time targets may be wrong. | Representative time-study record | 2026-12-31 | Pilot staffing and economics | Existing manual scheduling |
| U-7 | HIPAA/BAA, state records, retention, deletion, and notice obligations are unconfirmed. | OPEN | Privacy/security lead and counsel | Production PHI processing may be unlawful or noncompliant. | Legal/compliance approval record | 2026-12-31 | All production PHI flows | No production PHI processing |
| U-8 | Questionnaire channel, templates, identity, consent, and messaging rules are unknown. | OPEN | Practice operations/privacy/security | Forms or patient messages may be sent without authorization. | Approved template/channel/consent record | 2026-12-31 | Questionnaire and patient communication | Staff-managed approved form |
| U-9 | Role access, audit retention, and service-account administration are unspecified. | OPEN | Privacy/security administrator | Unauthorized access or insufficient audit evidence may occur. | Approved access matrix and credential record | 2026-12-31 | Work queue and integrations | Manual role-based process |
| U-10 | Hosting vendor, support, backup, and disaster recovery are undecided. | OPEN | Practice manager/procurement | Workflow may lose data or lack an accountable service. | Architecture, vendor, and DR approval record | 2026-12-31 | Production hosting | Existing manual process |
| U-11 | Appointment lifecycle rules for reschedule, cancellation, duplicate, and late booking are unknown. | OPEN | Front-desk lead | Stale or duplicate tasks may remain open. | Approved lifecycle/event specification | 2026-12-31 | Appointment/task synchronization | Staff cancel/recreate work manually |
| U-12 | Numeric thresholds, retry limits, freshness windows, pilot cohort, and pause thresholds are unapproved. | OPEN | Practice manager | Configuration may cause false closure or noisy escalation. | Approved configuration record and test evidence | 2026-12-31 | Pilot and rollout | Existing manual thresholds/process |
| U-13 | Appointment IDs remain stable across reschedule operations. | OPEN | Integration administrator | Rescheduling could create duplicate visits or orphan tasks. | Athenahealth reschedule event test record | 2026-12-31 | Appointment/task rescheduling | Staff reconcile and link tasks manually |
| U-14 | EHR medication/allergy lists reflect the current clinical record or are stale for no more than 24 hours. | OPEN | Clinical operations and integration administrator | Comparisons may use outdated clinical values. | EHR timestamp/freshness test and clinical approval | 2026-12-31 | Medication/allergy comparison | Manual clinical record review |
| U-15 | Submitted patient forms are complete and authoritative until a conflict, unanswered-required-item rule, or expiry rule applies. | OPEN | Practice operations owner | Partial or stale forms may be treated as complete. | Form completion/completeness test record | 2026-12-31 | Questionnaire verification | Staff obtains and validates the form manually |
| U-16 | Appointment processing begins only for visits scheduled within 30 calendar days. The practice's booking horizon and policy for appointments >30 days out are unknown. | OPEN | Practice manager | Tasks for distant appointments may be missed, or the 30-day window may not match practice needs. | Booking horizon analysis and practice policy approval | 2026-12-31 | Appointment intake trigger | Manual sweep for distant appointments |
| U-17 | athenahealth API scope includes writing appointment status, and writes are recorded in the practice's audit log under a workflow service identity. | OPEN | Integration administrator and privacy/security | Appointment status may not update, or workflow writes may lack audit visibility. | Approved API scope document and audit-log test | 2026-12-31 | Appointment lifecycle updates | Manual appointment status updates by front-desk |
| U-18 | EHR update latency for medication and allergy changes is measured separately from eligibility freshness; both use the same 24-hour window (C-3). | OPEN | Clinical operations and integration administrator | Medication/allergy comparisons may use outdated or fresh data inconsistently; the 24-hour window may not apply equally. | EHR latency test record and clinical approval | 2026-12-31 | Medication/allergy comparison freshness | Manual clinician/nurse review of EHR and form |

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
