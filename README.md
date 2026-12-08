# Small-Clinic Patient Intake Workflow

## Overview

A six-physician family medicine practice across two locations needs reliable, per-visit intake coordination across 1,080 administrative checks daily. The workflow automates only approved deterministic steps, routes all exceptions to authorized people, and preserves the patient's stated reason for visit unmodified.

**Three design constraints:**
1. The agent makes no clinical judgments or clinical-record decisions.
2. Every stated visit reason reaches a human through a visible, accountable escalation path.
3. Production use is blocked until HIPAA, applicable state medical-records requirements, vendor terms, and practice policies have been reviewed and approved.

**Initial design:** Deterministic workflow service (no generative model) using approved system interfaces only. PHI is not sent to external AI services.

## Pilot (MVP) Scope

**What's IN the pilot (2-week, 1-location proof-of-concept):**
- ✅ All 6 intake checks (eligibility, PA, questionnaire, reason-for-visit, medication, allergy)
- ✅ Core state machine (PENDING → IN_PROGRESS → VERIFIED/EXCEPTION → ESCALATED → RESOLVED → CLOSED)
- ✅ Basic role-based escalation (3 hard-coded queues: Front-desk, Clinician/Nurse, Practice Manager)
- ✅ Deterministic rules only (no ML, no fuzzy logic, no clinical judgment)
- ✅ Core audit trail (state transitions logged)
- ✅ Simple retry logic (2 retries at 30s and 120s backoff)

**What's DEFERRED (Phase 2+, production):**
- ❌ Circuit breaker pattern (use simple retry in MVP)
- ❌ Dynamic queue assignment (use task_type → queue mapping)
- ❌ Kill-switch automation (manual stop acceptable for pilot)
- ❌ Advanced monitoring & alerting (manual review acceptable for pilot)
- ❌ Production compliance (HIPAA, formal access control, retention policy)
- ❌ Patient communications (staff-to-staff only in pilot)

**See [DEFERRED-PHASE2.md](./DEFERRED-PHASE2.md) for full Phase 2+ roadmap.**

## Deliverables

### For Building the Pilot (MVP)
- **[agent-specification.md](./agent-specification.md)** — Pilot workflow spec (entities, state machine, rules, integrations)
- **[assumptions-unknowns.md](./assumptions-unknowns.md)** — MVP decisions table (all concrete values, blockers status, Phase 2 roadmap)
- **[problem-statement.md](./problem-statement.md)** — Scenario, workload, pilot success metrics
- **[delegation-analysis.md](./delegation-analysis.md)** — Roles, task allocation, escalation paths
- **[validation-design.md](./validation-design.md)** — Pilot test scenarios (36 cases: happy path + edges + failures)

### Integration Contracts (MVP + Reference)
- **[integration-athenahealth.md](./integration-athenahealth.md)** — athenahealth API (MVP: read-only)
- **[integration-eligibility-tool.md](./integration-eligibility-tool.md)** — Eligibility tool API
- **[integration-pa-system.md](./integration-pa-system.md)** — PA system API
- **[integration-previsit-form.md](./integration-previsit-form.md)** — Pre-visit form API
- **[integration-work-queue.md](./integration-work-queue.md)** — Work queue API
- **[integration-spec-template.md](./integration-spec-template.md)** — Template for new integrations

### Reference & Planning
- **[DEFERRED-PHASE2.md](./DEFERRED-PHASE2.md)** — All Phase 2+ features (why deferred, implementation details, roadmap)
- **[FULL-SPECIFICATION.md](./FULL-SPECIFICATION.md)** — Complete system design (reference only; includes all features MVP + deferred)
- **[INDEX.md](./INDEX.md)** — Navigation guide (start here if new to this spec)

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

**To build the pilot, read in order:**
1. [agent-specification.md](./agent-specification.md) — Workflow design, entities, state machine, rules
2. [assumptions-unknowns.md](./assumptions-unknowns.md) — MVP decisions table (all [TODO] markers resolved with concrete values)
3. [delegation-analysis.md](./delegation-analysis.md) — Roles, escalation, task allocation
4. [validation-design.md](./validation-design.md) — Test scenarios
5. Integration specs — External system contracts

**All [TODO] markers resolved:** See [assumptions-unknowns.md](./assumptions-unknowns.md) § MVP Scope Decision Summary for concrete values (timeouts, retries, SLAs, thresholds).

**Phase 2+ planning:** See [DEFERRED-PHASE2.md](./DEFERRED-PHASE2.md) for what's NOT in pilot and why.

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

## 📍 Navigation Guide

### For Builders (Start Here)

**Read in this order:**

1. **[agent-specification.md](./agent-specification.md)** — Main spec
   - Entities (VisitIntake, WorkItem, QueueAssignment, etc.)
   - State machine (7 states, full transitions)
   - Decision rules for all 6 intake checks
   - Integration architecture

2. **[assumptions-unknowns.md](./assumptions-unknowns.md)** § MVP Scope Decision Summary
   - **ALL [TODO] MARKERS ARE RESOLVED HERE** ← Check this if you see [TODO] in agent-spec
   - Concrete values: timeouts (C-1=10s), retries (C-2=2x), SLAs (C-5=15min), etc.
   - Status: ✅ RESOLVED (build it), 🟠 REQUIRED FOR PILOT (must approve first), 🔴 BLOCKS PRODUCTION (pilot uses workaround)

3. **[delegation-analysis.md](./delegation-analysis.md)** — Roles & responsibilities
   - What agent does (check eligibility, track status, compare data)
   - What humans do (resolve exceptions, make decisions)
   - Escalation paths (who owns what)

4. **[validation-design.md](./validation-design.md)** — Test plan
   - 36 MVP scenarios (happy path + edge cases + failures)
   - Expected outcomes (testable, concrete)

5. **Integration Specs** — External APIs
   - [athenahealth](./integration-athenahealth.md) | [Eligibility](./integration-eligibility-tool.md) | [PA](./integration-pa-system.md) | [Forms](./integration-previsit-form.md) | [Queue](./integration-work-queue.md)

**TL;DR:** Read agent-spec + assumptions-unknowns (MVP section) + delegation-analysis. Those three have everything needed to build.

### For Phase 2+ Planning

- **[DEFERRED-PHASE2.md](./DEFERRED-PHASE2.md)** — All Phase 2+ features (why deferred, implementation details, roadmap)
- **[FULL-SPECIFICATION.md](./FULL-SPECIFICATION.md)** — Complete design reference (original agent-spec; includes all features)

### Quick Lookup

| Question | Answer |
|---|---|
| "I see [TODO] in agent-spec. What do I do?" | Go to [assumptions-unknowns.md](./assumptions-unknowns.md) § MVP Scope Decision Summary |
| "What's the state machine?" | [agent-specification.md](./agent-specification.md) § Work Item State Machine |
| "What are all the intake checks?" | [agent-specification.md](./agent-specification.md) § Workflow Steps (Steps 0-6) |
| "What's deferred and why?" | [DEFERRED-PHASE2.md](./DEFERRED-PHASE2.md) |
| "What are numeric values (timeouts, SLAs)?" | [assumptions-unknowns.md](./assumptions-unknowns.md) § MVP Scope Decision Summary (C-1 to C-11) |
| "What do I need approved before pilot?" | [assumptions-unknowns.md](./assumptions-unknowns.md) § MVP Scope Decision Summary (🟠 REQUIRED rows) |
| "Should I build feature X?" | Check [assumptions-unknowns.md](./assumptions-unknowns.md) — if ✅ RESOLVED or 🟠 REQUIRED, yes; if DEFERRED, no |

### Document Overview

| File | Purpose | Read First? |
|---|---|---|
| README.md | Overview, scope, guide (this file) | ✅ Always |
| agent-specification.md | Main spec: entities, state machine, rules | ✅ Yes (#1) |
| assumptions-unknowns.md | MVP decisions, blockers, [TODO] resolutions | ✅ Yes (#2) |
| delegation-analysis.md | Roles, task allocation, escalation | ✅ Yes (#3) |
| validation-design.md | Test plan, scenarios, success criteria | ✅ Yes (#4) |
| integration-*.md | External system API contracts | Yes (#5) |
| problem-statement.md | Context, scenario, baseline (optional) | Optional |
| DEFERRED-PHASE2.md | Phase 2+ features & roadmap | Only for Phase 2 planning |
| FULL-SPECIFICATION.md | Complete design (reference only) | Reference only |

---

**Before production deployment:** HIPAA compliance, formal access control, retention policy, production hosting, incident response procedures must be approved. See [assumptions-unknowns.md](./assumptions-unknowns.md) § Production Blockers and [DEFERRED-PHASE2.md](./DEFERRED-PHASE2.md).
