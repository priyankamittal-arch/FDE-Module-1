---
title: Small-Clinic Patient Intake Workflow
type: agentic-workflow
status: draft
created: 2026-12-03
---

# Small-Clinic Patient Intake Workflow

## Intent

Design a secure, human-supervised workflow that reduces front-desk administrative work for a six-physician, two-location family medicine practice seeing approximately 180 patients per day. The workflow coordinates pre-visit intake tasks and makes their status and unresolved issues visible before the appointment.

The solution must not make clinical judgments. It may retrieve, organize, and route information, but clinical interpretation and decisions remain with authorized practice staff.

## Problem

The four-person front-desk team coordinates several tasks for each visit:

- Insurance eligibility verification
- Prior-authorization checks for scheduled procedures
- Pre-visit questionnaire completion
- Reason-for-visit intake and triage
- Medication reconciliation
- Allergy-flag review

Missed or late intake items, especially expired prior authorizations and unreviewed medication changes, are discovered during the visit and create avoidable administrative work and delays.

## Goals

- Give staff one timely view of intake status, outstanding work, and responsible owner.
- Automate only well-defined administrative steps that are permitted by approved system integrations and practice policy.
- Route uncertain, incomplete, conflicting, expired, or clinically relevant information to a person.
- Preserve a traceable record of workflow actions and human decisions.
- Integrate with athenahealth and the practice's insurance eligibility tool, subject to technical and compliance approval.

## Non-goals

- Diagnosing, recommending treatment, assessing clinical urgency, or deciding whether a patient should receive care.
- Making or changing medication, allergy, diagnosis, procedure, or other clinical-record decisions.
- Replacing a clinician, clinical triage protocol, or front-desk staff member.
- Guaranteeing insurance coverage, payment, or authorization based solely on a successful eligibility response.
- Sending patient communications through unapproved channels or without the required human review.
- Training or operating a custom AI model on patient information.

## Users and Roles

- **Front-desk staff:** Monitor work queues, resolve administrative exceptions, and perform approved patient outreach.
- **Clinicians or designated clinical staff:** Review visit reasons, medication changes, allergy flags, and any issue requiring clinical interpretation or triage.
- **Practice manager:** Configure approved administrative policies, oversee workflow performance, and review audit records.
- **System administrator / compliance owner:** Manage access, integrations, retention, security configuration, and incident response.

Role permissions must follow the practice's approved access policy and least-privilege requirements.

## Workflow

1. **Identify an upcoming visit.** Retrieve the minimum necessary appointment and patient information from athenahealth through an approved integration.
2. **Create an intake work item.** Associate tasks with the visit, location, due time, and accountable staff queue. Avoid creating duplicate work items for the same visit and task.
3. **Check insurance eligibility.** Request eligibility from the approved insurance tool. Record the source, response time, and returned status. Present unavailable, ambiguous, or conflicting responses as requiring staff review.
4. **Check prior authorization.** For a scheduled procedure, retrieve the available authorization status and dates. Flag missing, expired, mismatched, or inconclusive results for staff. Do not represent a pending or ambiguous result as approved.
5. **Collect the questionnaire.** Use only a practice-approved collection channel and form. Track completion without interpreting answers. Route answers that require clinical review to the designated clinical queue.
6. **Capture the reason for visit.** Preserve the patient's or staff member's wording without summarizing it into a clinical conclusion. A human must review and assign any routine / urgent / same-day classification under the practice's approved process.
7. **Reconcile medication information.** Present reported medication changes alongside the available record for human review. Do not add, remove, or modify medication entries or decide whether a change is clinically significant.
8. **Review allergy flags.** Surface available allergy information and discrepancies for authorized staff. Do not resolve, suppress, or reinterpret an allergy flag.
9. **Escalate and track exceptions.** Assign unresolved work to a named role or queue, show its status and due time, and retain the handoff and resolution history.
10. **Close the intake work item.** Mark each task complete only when an approved system response or an authorized human action supports completion. Preserve incomplete tasks and their owners for the visit team.

## Agent Authority and Human Escalation

The agent is limited to administrative orchestration, retrieval, status tracking, and approved data transfer. It must not infer clinical meaning from a visit reason, questionnaire answer, medication change, or allergy information.

- Any content related to the stated visit reason must have a clear human escalation path. The default destination is a designated staff queue; a qualified human determines urgency and next steps.
- If an approved policy defines a trigger for immediate human attention, the system may route the item using that explicit trigger. It must not invent or infer a trigger from clinical content.
- When a route is unavailable, an integration fails, or staff ownership cannot be determined, show an explicit error and keep the task open. Do not silently drop, auto-close, or mark the item resolved.
- Patient-facing messages that mention or depend on the visit reason require human review before sending. Communications must use a practice-approved channel and approved wording.
- Human decisions must record the reviewer, timestamp, decision or status, and relevant workflow item. The agent must not impersonate a reviewer.

## Functional Requirements

### Intake work management

- Create and update per-visit tasks for each applicable intake area.
- Show task status, source, last-updated time, owner/queue, due time, and any error or exception.
- Support idempotent processing so retries do not create duplicate tasks or duplicate patient messages.
- Allow authorized staff to assign, reassign, resolve, and reopen work with an audit trail.
- Keep separate status for an external system response and a human-reviewed decision.

### Insurance and authorization

- Retrieve eligibility and authorization information only through approved integrations and permitted credentials.
- Display source and freshness so staff can distinguish current results from stale results.
- Treat timeouts, missing records, expired authorizations, procedure mismatches, and ambiguous responses as unresolved exceptions.
- Never infer coverage or authorization from missing data or from a prior visit's result.

### Questionnaire, reason, medication, and allergy handling

- Track questionnaire receipt and route answers designated by practice policy for human review, without clinical interpretation.
- Preserve the reason for visit as entered or supplied; any derived classification must be a human-entered decision.
- Surface reported medication changes and record discrepancies without changing the medication list.
- Surface allergy flags and discrepancies without changing or suppressing them.
- Restrict visibility and transfer of these data to authorized roles and approved systems.

### Notifications

- Notify the assigned queue about new and overdue administrative work using approved internal channels.
- Make failures and unassigned exceptions visible to staff and administrators.
- Do not include unnecessary patient or clinical details in notifications.
- Do not send a patient-facing communication automatically unless its channel, content, trigger, and approval process have been explicitly authorized by the practice.

## Data and Integrations

### Systems

- **EHR:** athenahealth is the system of record for appointments and relevant patient data, subject to available APIs, vendor terms, and practice approval.
- **Eligibility:** The practice's existing insurance eligibility tool is the source for eligibility responses.
- **Workflow service:** Coordinates work items, queues, policy checks, retries, and audit events. It must not become an independent clinical record.
- **Staff interface:** Shows work status, exceptions, and human review actions with role-appropriate access.

No integration capability, API scope, data-sharing permission, or vendor compliance status is assumed. Confirm these during discovery before implementation.

### Data minimization

Use only the patient and appointment data needed for each task. Store references to the systems of record rather than copying full records when practical. Define approved fields, retention, deletion, and backup behavior before handling production information.

## Privacy, Security, and Compliance Requirements

HIPAA and applicable state medical-records requirements are release blockers. The practice's privacy/security officer and qualified counsel must validate the final design, applicable state rules, vendor terms, and operational procedures; this specification is not a legal compliance determination.

- Complete a documented privacy and security risk assessment before production use.
- Use only approved vendors and services; execute required business associate agreements before any protected health information (PHI) is disclosed to a vendor.
- Require authenticated, role-based access and least privilege; use approved workforce identity and promptly revoke access when no longer needed.
- Encrypt PHI in transit and at rest using approved configurations; protect secrets in an approved secrets-management system.
- Maintain tamper-evident audit records for access, data transfers, workflow changes, human decisions, and administrative actions. Limit audit content to what is necessary and protect it from unauthorized access or alteration.
- Define retention, deletion, backup, access-review, incident-response, and breach-notification procedures with the practice before launch.
- Do not use PHI to train general-purpose models or for secondary purposes unless separately authorized, contractually permitted, and approved by the practice.
- Do not place PHI in development, test, analytics, or debugging environments unless specifically approved and appropriately protected; use synthetic or properly de-identified data where possible.
- Ensure patient communication, consent, disclosure, and recordkeeping practices are reviewed against applicable federal and state requirements.
- Confirm that any AI service, integration, and hosting environment is approved for the exact data and use case before connection.

## Reliability and Operational Requirements

- Target operation during the practice's configured intake hours and support both clinic locations.
- Use bounded retries and clear failure states for external integrations; retries must be safe and idempotent.
- Show the age of external data and flag stale results according to practice-approved freshness rules.
- Provide operational monitoring for failed integrations, stuck tasks, overdue work, and notification failures without exposing unnecessary PHI.
- Define recovery, downtime, and manual fallback procedures before pilot use.
- Measure task completion, exception rates, staff handoff times, and intake issues discovered at visit time. Set baseline and success thresholds with the practice before the pilot.

## Acceptance Criteria

1. **Visit work item:** Given an eligible upcoming appointment, when intake processing runs, then one work item is available to authorized staff with the applicable tasks, location, status, and source timestamps.
2. **Eligibility exception:** Given an unavailable or ambiguous eligibility response, when the check completes, then the task remains open, displays an explicit exception, and is assigned to a human queue.
3. **Authorization exception:** Given a missing, expired, mismatched, or inconclusive authorization result, when the check completes, then the workflow does not mark authorization as approved and routes the issue to staff.
4. **Human triage:** Given a stated reason for visit, when it is captured, then the wording is preserved and any routine / urgent / same-day classification is recorded only as a human decision.
5. **Medication and allergy safety:** Given a reported medication change or an allergy discrepancy, when it is surfaced, then it is routed for human review and the agent makes no clinical-record change.
6. **Questionnaire routing:** Given a completed questionnaire with a practice-designated review condition, when the response is received, then the answer is not interpreted and an authorized human review task is created.
7. **Failure visibility:** Given an integration timeout or routing failure, when the workflow cannot proceed, then the task remains unresolved and the failure is visible to the responsible staff or administrator.
8. **Auditability:** Given a staff member views or changes a work item, when the action occurs, then the system records the authorized actor, timestamp, action, and work-item reference in the protected audit trail.
9. **Access control:** Given a user without the required role, when they attempt to access restricted intake information or perform a restricted action, then access is denied and the attempt is recorded according to policy.
10. **Privacy readiness:** Before production use, required vendor approvals/agreements, risk assessment, data-retention rules, access policy, incident procedures, and state-specific compliance review are documented and approved by the practice.

## Rollout

1. **Discovery:** Map current intake steps, staff roles, exception policies, communication channels, data fields, system capabilities, state requirements, and baseline performance.
2. **Design validation:** Confirm permitted integration scopes, vendor approvals, human escalation ownership, retention, and downtime procedures.
3. **Non-production prototype:** Use synthetic data to validate queues, status transitions, idempotency, audit events, and failure handling.
4. **Staff-reviewed pilot:** Enable a limited workflow with human review of every exception and patient-facing communication. Keep the existing process available as fallback.
5. **Evaluation:** Compare against agreed baseline and thresholds; review missed items, false completion, staff burden, privacy/security events, and user feedback.
6. **Expansion:** Expand only after practice, clinical, privacy, security, and operational owners approve the pilot results.

## Open Questions

- Which athenahealth APIs and eligibility-tool interfaces are available and approved?
- Which staff roles own each task and escalation queue at each location?
- What exact existing policy determines when a questionnaire answer, visit reason, medication change, or allergy discrepancy must be escalated?
- Which channels are approved for internal and patient-facing communications, and what human approval is required?
- What data may be stored outside the systems of record, for how long, and in which approved environment?
- Which state medical-records and privacy requirements apply to the practice's locations and patient population?
- What baseline and measurable pilot success thresholds will the practice use?
