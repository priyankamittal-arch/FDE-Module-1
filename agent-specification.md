# Deliverable 3 — Agent Specification

## Purpose and operating mode

The workflow coordinates administrative intake for scheduled visits at two practice locations. It uses deterministic rules and approved interfaces; a language model is not part of the initial workflow. It is not a clinical decision-support system.

For each visit, maintain an intake work item linked to the athenahealth appointment identifier where permitted. Display task status, source, last-checked time, owner, due time, and exception reason. Use the EHR as the clinical system of record; the workflow service is not a second clinical record.

## Roles

- **Front-desk staff:** Monitor location queue, resolve assigned administrative exceptions, and document handoffs.
- **Authorized medication/allergy reconciler or clinician:** Review discrepancies and make any clinical-record decisions in the EHR.
- **Designated human triage role:** Review every stated visit reason and assign triage status under practice policy.
- **Practice manager:** Approve workflow policy, roles, queues, templates, and operational thresholds.
- **Privacy/security administrator:** Approve access, vendor, retention, incident, and compliance controls.
- **Integration administrator:** Maintain approved system credentials and monitor interface health.

Use role-based access and least privilege. Exact roles and permissions must be approved by the practice before configuration.

## Workflow

The workflow is implemented as a coordinator plus six independent tools. The coordinator must invoke only the tool corresponding to the active intake step and must not let one tool perform another step's function.

| Tool | Autonomous responsibility | Input | Output | Prohibited action |
|---|---|---|---|---|
| `EligibilityVerificationTool` | Query one approved eligibility source and classify the response | Appointment ID, member ID, group number, plan type, member DOB, service date | `verified` or `exception` with source, checked time, and reason code | No coverage guarantee or clinical action |
| `QuestionnaireTool` | Send or inspect one approved form and record completion state | Patient ID, appointment ID, form ID | Sent/received timestamps or `exception` with reason code | No answer scoring, summarization, or clinical interpretation |
| `PriorAuthorizationTool` | Retrieve and compare PA status for an identified procedure | Procedure/CPT, authorization ID, service date range, provider NPI, facility ID | `verified` or `exception` with source, checked time, and reason code | No PA submission or approved-status inference |
| `ReasonForVisitTool` | Preserve and route one stated reason exactly | Patient/appointment reference and verbatim reason text | Delivery/acknowledgement state or `exception` with reason code | No urgency, category, or clinical triage assignment |
| `MedicationComparisonTool` | Compare patient-reported medication fields with the EHR active medication list | Patient ID, appointment ID, reported medication fields | Field-level comparison or `exception` with reason code | No EHR write or clinical-significance decision |
| `AllergyComparisonTool` | Compare patient-reported allergy fields with the EHR allergy list | Patient ID, appointment ID, reported allergy fields | Field-level comparison or `exception` with reason code | No flag resolution, reviewed-status write, or reinterpretation |

Each tool returns a structured result containing `work_item_id`, `task_type`, `result_state`, `source`, `checked_at`, `reason_code`, `reason_detail`, and `correlation_id`. The coordinator applies the canonical work-item state machine; a tool must not directly change work-item state, create a clinical record, or communicate with a patient.

1. **Identify an upcoming visit.** Retrieve only approved appointment fields. Match using the practice-approved identifiers. If the match is not exact or fields conflict, do not access or modify a record; create an exception for staff.
2. **Create or update one work item.** Use a stable appointment ID plus task type as the idempotency key. A replay or retry updates the same item rather than creating duplicate work.
3. **Invoke eligibility verification.** Call `EligibilityVerificationTool` only for the eligibility task and apply D-1 to the returned result.
4. **Invoke questionnaire processing.** Call `QuestionnaireTool` only for sent/received status and field-preserving routing. Clinical answers remain inaccessible to this tool unless authorization is separately approved.
5. **Invoke prior-authorization processing.** Call `PriorAuthorizationTool` only for scheduled procedures and apply D-2 to the returned result.
6. **Invoke reason preservation and routing.** Call `ReasonForVisitTool` and deliver the unchanged text to the designated human queue.
7. **Invoke medication comparison.** Call `MedicationComparisonTool` and present only an unreviewed field-level comparison.
8. **Invoke allergy comparison.** Call `AllergyComparisonTool` and present only an unreviewed field-level comparison.
9. **Close only supported tasks.** A task is complete only after a valid authoritative tool response or an authorized human action is recorded. Keep unresolved tasks open and visible on the visit summary.

## Decision rules

| ID | Rule |
|---|---|
| D-1 | Eligibility is `VERIFIED` only when the approved tool returns an active result matching one approved plan and effective-date criterion, and the response is no more than 24 hours old. Every other result is `EXCEPTION`, including timeout, missing response, stale response, plan mismatch, and ambiguity. |
| D-2 | A PA is `VERIFIED` only when the authoritative record matches one approved procedure mapping, the planned service date, and required units. Missing, expired, mismatched, exhausted, stale, or ambiguous information becomes `EXCEPTION` and creates a human-owned task. Draft assembly is prohibited unless the practice documents and approves it; submission is always prohibited. |
| D-3 | Every stated reason is delivered verbatim to the human triage queue. The agent assigns no urgency or clinical category. If delivery cannot be confirmed, keep the task open and alert the configured backup. |
| D-4 | Any non-empty medication or allergy difference, unanswered required item, or conflict becomes `EXCEPTION`. Only an authorized human can resolve it or update the EHR. |
| D-5 | An API timeout/error, invalid response, identity mismatch, missing owner, or uncertain state produces `EXCEPTION`, not a success-shaped fallback. The workflow retries each transient integration failure twice at 30 and 120 seconds, then escalates. |
| D-6 | Patient communications are limited to approved templates and channels. Free-text replies, symptom-related content, or an unknown intent are not interpreted; route to a human and use a holding message only if the practice has approved its exact wording and use. |

No inferred confidence score may be used to decide clinical urgency, record identity, or task completion. If a practice policy is ambiguous or has not been configured, route to a human rather than inventing a rule.

## Workflow Steps

Each visit creates one intake work item. The workflow processes the following steps in sequence; if a step produces an exception, the task is escalated and the workflow does not suppress or auto-approve it.

### Step 1: Insurance Eligibility Verification
- **Tool:** `EligibilityVerificationTool`
- Request eligibility from the approved insurance tool using insurance details from the patient record.
- Record the source, response time, and returned status.
- **Verification condition:** Clear, active result matching practice-approved plan and effective-date criteria.
- **Escalation trigger:** Unavailable, ambiguous, conflicting, stale, or error response → escalate to Front-desk queue.

### Step 2: Pre-Visit Questionnaire
- **Tool:** `QuestionnaireTool`
- Use only a practice-approved collection channel and form.
- Track sent/received state; retrieve responses for clinical review only.
- **Verification condition:** Form sent and received; no responses require clinical interpretation.
- **Escalation trigger:** Responses requiring clinical review → escalate to Clinician/Nurse queue. Form not received → escalate to Front-desk.

### Step 3: Prior-Authorization Check (if scheduled procedure)
- **Tool:** `PriorAuthorizationTool`
- For a scheduled procedure, retrieve the available authorization status and dates.
- Compare procedure identifiers, validity dates, and remaining units only where authoritative data exists.
- Do not represent a pending or ambiguous result as approved.
- **Verification condition:** Clear, active authorization matching practice-approved procedure mapping with valid dates.
- **Escalation trigger:** Missing, expired, mismatched, exhausted, stale, or inconclusive results → escalate to Front-desk queue.

### Step 4: Reason-for-Visit Triage
- **Tool:** `ReasonForVisitTool`
- Preserve the patient's or staff-captured wording exactly, including any patient-selected category.
- Do not paraphrase, classify, score, or infer urgency.
- Deliver every stated reason to the designated human triage queue.
- Record delivery and acknowledgement.
- **Verification condition:** Cannot be verified by the agent; always escalates.
- **Escalation trigger:** Always route to Clinician/Nurse queue. If reason is not stated, escalate to Front-desk to obtain it.

### Step 5: Medication Reconciliation
- **Tool:** `MedicationComparisonTool`
- Present a field-level comparison of reported medication information and EHR active list.
- Display drug name, dose, frequency, date started/changed.
- Do not add, remove, or modify medication entries or decide clinical significance.
- **Verification condition:** Exact match with EHR; no reported changes.
- **Escalation trigger:** Any non-empty difference, unanswered item, or conflict → escalate to Clinician/Nurse queue.

### Step 6: Allergy-Flag Review
- **Tool:** `AllergyComparisonTool`
- Surface new, changed, removed, unanswered, or conflicting allergy information.
- Display current flags (from EHR) alongside reported changes (from questionnaire).
- Do not resolve, suppress, or reinterpret an allergy flag.
- **Verification condition:** All flags reviewed; no new or changed information.
- **Escalation trigger:** New, changed, removed, or conflicting flag → escalate to Authorized staff queue.

## Work Item State Machine

```
                    ┌─────────────┐
                    │   PENDING   │ ← Task created on appointment scheduling, awaiting processing
                    └──────┬──────┘
                           │
                           ▼
                    ┌─────────────────┐
                    │  IN-PROGRESS    │ ← Agent actively processing step as soon as task is created
                    └──┬──────────┬───┘
                       │          │
              Success   │          │ Issue/Ambiguity
                    ┌──▼──┐    ┌──▼─────────┐
                    │     │    │             │
                    ▼     ▼    ▼             ▼
            ┌──────────┐  ┌──────────┐  ┌───────────┐
            │ VERIFIED │  │EXCEPTION │  │ESCALATED  │ ← Sent to human queue
            └────┬─────┘  └────┬─────┘  └─────┬─────┘
                 │             │              │
                 │             │          Reviewed by
                 │             │          Authorized Staff
                 │             │              │
                 │        ┌────▼─────────────┘
                 │        │
                 │        ▼
                 │   ┌─────────────┐
                 │   │  RESOLVED   │ ← Human decision/action taken
                 │   └────┬────────┘
                 │        │
                 ├────────┤
                 │        │
                 ▼        ▼
            ┌───────────────────┐
            │     CLOSED        │ ← Task complete, ready for visit
            └───────────────────┘
```

**State Descriptions:**
- **Pending:** Work item created; awaiting agent processing.
- **In-Progress:** Agent actively retrieving data, comparing fields, or validating information.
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
| PENDING | IN_PROGRESS | Processing worker starts exactly once per idempotency key | task_id, worker_id, started_at |
| IN_PROGRESS | VERIFIED | Authoritative response passes the approved feature rule | source, checked_at, response reference |
| IN_PROGRESS | EXCEPTION | Integration, identity, data, or policy condition cannot produce a verified result | exception_reason, source, checked_at |
| EXCEPTION | ESCALATED | Named queue owner and due time are assigned successfully | owner_role, due_time, delivery status |
| ESCALATED | RESOLVED | Authorized actor records a disposition | actor_id, resolved_at, disposition |
| RESOLVED | CLOSED | Resolved task no longer has an unresolved clinical or administrative condition | actor_id, closed_at, resolution reference |

Human review moves an item to `RESOLVED` only with an authorized actor, timestamp, disposition, and audit event. `EXCEPTION` means the workflow could not produce a verified result. `ESCALATED` means a named human task exists. Neither state is equivalent to a negative result. `VERIFIED` and `CLOSED` require no unresolved exception.

## Data Minimization Details

To operationalize "retrieve the minimum necessary," each workflow step accesses only the fields required for its specific administrative task:

| Workflow Step | Required Fields | Source | Purpose |
|---|---|---|---|
| **Patient Check-in** | Patient ID, Name, DOB, Appointment ID, Appointment date/time, Scheduled provider, Visit location | athenahealth | Verify patient identity and confirm the appointment; the coordinator creates tasks for the applicable tools |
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
        athenahealth (Write)
        Update: Patient record (if clinical staff approves)
                Appointment status (when visit ready)
```

**System Responsibilities:**

| System | Role | Data Access | Write Permission |
|---|---|---|---|
| **athenahealth** (Primary EHR & Appointment system) | Source for appointment, patient demographics, clinical records (allergies, active meds), procedure/PA requirements | Read-only: patient ID, appointment details, active meds, allergy flags, procedure codes | Write-only: appointment status, task completion, clinical updates (by authorized clinician only) |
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

## Audit and summary

Audit events include actor/service identity, event time, visit/work-item reference, action, result, source system, and correlation/idempotency key. Log enough to reconstruct decisions without copying unnecessary PHI into operational logs. Protect audit records from unauthorized alteration and apply the retention schedule approved by the practice.

The visit summary separates:

- verified administrative checks, with source and checked time;
- open or unverified tasks, with owner and due time;
- medication/allergy items awaiting a human; and
- stated reason delivery and human acknowledgement state.

The summary must state that the workflow has made no clinical assessment. An unresolved item must be conspicuous and must not be displayed as complete.
