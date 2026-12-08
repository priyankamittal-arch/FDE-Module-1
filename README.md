# Small-Clinic Patient Intake Workflow

## Overview

A six-physician family medicine practice across two locations needs reliable, per-visit intake coordination across 1,080 administrative checks daily. The workflow automates only approved deterministic steps, routes all exceptions to authorized people, and preserves the patient's stated reason for visit unmodified.

**Three design constraints:**
1. The agent makes no clinical judgments or clinical-record decisions.
2. Every stated visit reason reaches a human through a visible, accountable escalation path.
3. Production use is blocked until HIPAA, applicable state medical-records requirements, vendor terms, and practice policies have been reviewed and approved.

**Initial design:** Deterministic workflow service (no generative model) using approved system interfaces only. PHI is not sent to external AI services.

## Deliverables

| File | Purpose |
|---|---|
| [problem-statement.md](./problem-statement.md) | Scenario, workload framing, and success metrics |
| [delegation-analysis.md](./delegation-analysis.md) | Roles, task allocation, and what agents can/cannot do |
| [agent-specification.md](./agent-specification.md) | Workflow design, decision rules, state machines, escalation logic, and integration details |
| [validation-design.md](./validation-design.md) | Validation approach, success metrics measurement, and rollout plan |
| [assumptions-unknowns.md](./assumptions-unknowns.md) | Assumptions, unknowns, vendor approvals, and discovery plan |
| [integration-spec-template.md](./integration-spec-template.md) | Required integration contract structure |
| [integration-athenahealth.md](./integration-athenahealth.md) | athenahealth interface contract |
| [integration-eligibility-tool.md](./integration-eligibility-tool.md) | Eligibility tool interface contract |
| [integration-pa-system.md](./integration-pa-system.md) | PA system interface contract |
| [integration-previsit-form.md](./integration-previsit-form.md) | Pre-visit form interface contract |
| [integration-work-queue.md](./integration-work-queue.md) | Work queue interface contract |

## Design Boundary

**The workflow autonomously performs:**
- Retrieve approved administrative data (appointment details, insurance information, medication/allergy records)
- Track task status and route exceptions to authorized people
- Compare patient-reported data with EHR records for human review
- Preserve the patient's stated reason for visit verbatim and route it to a human queue

**The workflow prohibits:**
- Interpret questionnaire answers or medical information
- Classify symptoms or assign urgency/acuity
- Make clinical-record decisions or update the EHR
- Determine whether a medication or allergy change is clinically significant
- Submit prior-authorization requests or guarantee coverage
- Send unapproved patient communications

**All time windows, escalation SLAs, retention periods, access scopes, and vendor approvals must be confirmed by the practice before production.** See [assumptions-unknowns.md](./assumptions-unknowns.md).

## Workflow Overview

The workflow coordinates six intake checks for each visit:
1. **Insurance eligibility verification**
2. **Prior-authorization check** (for scheduled procedures)
3. **Pre-visit questionnaire completion**
4. **Reason-for-visit triage**
5. **Medication reconciliation**
6. **Allergy-flag review**

Each check produces a verified status or routes to an authorized human. Exceptions never auto-close.

**See [agent-specification.md](./agent-specification.md) for:**
- Detailed workflow steps and state machine
- Decision rules for each step
- Escalation paths and when each step routes to a human
- Data minimization details (which fields are retrieved from which systems)
- Integration architecture and system handoff points

**See [delegation-analysis.md](./delegation-analysis.md) for:**
- Task allocation (what agents do, what humans retain)
- Role-based task queue ownership
- Stop conditions and escalation principles

## Success Metrics

**Baseline metrics (measured before the agent operates):**
- Visits where a missed intake item is found during the appointment (expired PA, unreviewed med change)
- Scheduled-procedure visits with PA status verified before the agreed lead time
- Visits with intake checked before the visit day
- Front-desk minutes spent on the six intake activities per visit

**Pilot targets:**
- ≥50% reduction in missed intake items
- ≥95% of scheduled-procedure visits have PA verified or escalated by deadline
- ≥98% of visits have eligibility checked by 12:00 local time on the visit day
- 100% of actionable escalation samples must include one named owner, one due time, and one explicit exception reason
- 100% of stated visit reasons reach human queue unmodified
- 0 agent actions that constitute clinical judgment

**See [problem-statement.md](./problem-statement.md) and [validation-design.md](./validation-design.md) for the full baseline and measurement approach.**

## Key Principles

- **No clinical judgment:** The agent routes work; humans make clinical decisions.
- **Clear escalation:** Every exception is visible, owned, and tracked to resolution.
- **Data minimization:** Only approved fields are retrieved; comparisons are shown to humans, never altered by the agent.
- **Audit trail:** All escalations, handoffs, and human decisions are logged.
- **Deterministic:** No generative models. Explicit rules only. PHI does not leave approved channels.

---

**Before production:** HIPAA, state medical-records requirements, vendor approvals, role ownership, SLAs, retention periods, and fallback procedures must be documented and approved. See [assumptions-unknowns.md](./assumptions-unknowns.md).
