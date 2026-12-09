# DEFERRED: Phase 2+ Features

**Purpose:** This document tracks all features, complexities, and nice-to-haves that are explicitly OUT of the pilot (MVP) scope and pushed to Phase 2+.

**Reference:** See agent-specification.md](./agent-specification.md) for what IS in Pilot.

**Last updated:** 2026-12-09

---

## Why This Exists

The main specifications (agent-specification.md, validation-design.md, etc.) contain design for the FULL system (Pilot + Phase 2+). To keep the MVP pilot clear, we extracted all deferred work here. This prevents "scope creep in the spec" — the AI builder sees only MVP, not the future stuff.

---

## Deferred Features by Category

### 1. Advanced Integration Logic

| Feature | Why Deferred | Phase 2 Complexity | MVP Alternative |
|---|---|---|---|
| **Circuit Breaker Pattern** | Adds state management; not needed for small pilot | After 2 consecutive failures in 1-min window: open circuit, keep open 1 min, test request, then allow. Requires new CircuitBreakerState entity + backoff logic. | Simple retry: exhaust 2 retries, then escalate. No circuit-open intermediate state. |
| **Batch API Calls** | Requires vendor API change; MVP can handle per-item calls | Batch eligibility: send 10+ appointment IDs per request. Batch PA: send 5+ procedures per request. Requires vendor contract amendment. | One call per patient (eligibility), one call per procedure (PA). Vendor contract unchanged. |
| **API Rate-Limit Handling** | Pilot doesn't hit rate limits (180 visits/day << most vendor limits) | Implement dynamic backoff when hitting X-RateLimit-Remaining header; queue requests; alert ops if sustained. | Assume vendor limits are not hit in pilot; if they are, manual ops intervention to increase vendor quota. |
| **Credentials Rotation** | Security best practice; pilot uses static credentials | Automatic rotation of athenahealth/eligibility tokens every 90 days using vendor-provided refresh endpoint. Requires secure credential store + automation. | Manual rotation: ops team updates secrets in env vars every 6 months; log rotation in AuditEvent. |
| **Multi-Vendor Eligibility** | Pilot works with one eligibility source | Support 3+ eligibility vendors (different APIs, response formats). Router selects vendor based on member plan. Requires vendor abstraction layer. | One hardcoded eligibility vendor; if unavailable, escalate to Front-desk (manual). |

### 2. Advanced Workflow & Routing

| Feature | Why Deferred | Phase 2 Complexity | MVP Alternative |
|---|---|---|---|
| **Dynamic Queue Assignment** | MVP uses task_type → queue mapping; dynamic is overkill for pilot | Queue registry (role, queue_name, priority, backup, hours); multiple queues per role; dynamic priority scoring; reassignment logic (see agent-spec.md § Role and queue registry). | 3 hard-coded queues: FRONT_DESK (admin), CLINICAL_REVIEW (clinical), PRACTICE_MANAGER (unknown/overdue). No priority, no reassignment. |
| **Conditional Routing** | Pilot routes all tasks through standard paths | "If patient has chronic condition, route questionnaire to Nurse instead of Front-desk", "If medication change flagged as high-severity, escalate to Physician instead of Clinician". Still deterministic, just more routing options. | No conditional logic: every task type always routes to its one queue. |
| **Override Permissions Matrix** | Deferred pending compliance review; MVP allows overrides but simple logging | Full matrix: who can override what (Front-desk can override admin exceptions, Clinician can override clinical items), under what conditions (must have documented reason), with proof (SSO + digital signature). | Allow overrides; require reason + timestamp in AuditEvent.reason_detail; no enforcement of who can override what. |
| **Appointment Lifecycle Edge Cases** | Pilot handles basic reschedule/cancel; edge cases are rare | Duplicate appointment detection (same time, same provider, same location); "split" appointment (same visit split across two slots); "double-booked" (patient has overlapping appointments); orphan work item cleanup when appointment is deleted mid-workflow. | Basic: reschedule → reuse keys + stale old responses; cancel → cancel all tasks. No duplicate detection; no split/double-book handling; orphan cleanup is manual. |
| **Multi-Location Coordination** | Pilot is 1 location; unnecessary complexity | Support 2+ locations; coordinate shared resources (single triage queue serving both vs. per-location); cross-location escalation if one location's queue is backed up. | Hard-code location_id = pilot location; no cross-location logic. |

### 3. Data Processing & Comparison

| Feature | Why Deferred | Phase 2 Complexity | MVP Alternative |
|---|---|---|---|
| **Medication/Allergy Caching with TTL** | Performance optimization; MVP re-fetches every time (simple, fresh data) | Cache EHR medication/allergy snapshots with 24-hour TTL; invalidate on appointment reschedule or clinical update event. Requires cache invalidation logic + monitoring. | No caching: fetch EHR list every visit. Higher API load, but simpler logic and guaranteed fresh data. |
| **Questionnaire Clinical Item Flagging** | Dangerous without full clinical governance; MVP just routes uninterpreted | If practice approves: implement symptom detection (e.g., "chest pain" → flag for immediate review), severity scoring (e.g., "symptoms for 1 week" vs. "symptoms for 1 month"), clinical urgency inference (still routes to human, but flag suggests urgency). | Display submitted responses as-is; route to Clinician/Nurse queue with no summarization or classification. Human reads full text. |
| **Selective Field Highlighting** | MVP shows all fields; refinement can wait | Practice configures which medication/allergy fields are most important (e.g., emphasize "dose" changes more than "date" changes); UI highlights priority fields. Requires practice config table + UI update. | Display all fields side-by-side with equal emphasis; no selective highlighting. |
| **Medication Interaction Checking** | Potential clinical decision support; deferred to Phase 3 (requires clinical board approval) | Check patient's reported medications against known interactions (e.g., warfarin + NSAIDs). Flag potential issues for human review. High regulatory risk; requires clinical governance. | No interaction checking; just display side-by-side. Human clinician performs checks. |
| **Allergy Severity Classification** | MVP displays allergy info uninterpreted | If phase 2 approves: infer severity from reaction type (e.g., "anaphylaxis" = severe) and historical context. Still routes to human; flag suggests severity. | Display allergy info uninterpreted; human reviews severity. |

### 4. Operational & Governance

| Feature | Why Deferred | Phase 2 Complexity | MVP Alternative |
|---|---|---|---|
| **Kill-Switch Automation** | Operational complexity; not needed for 2-week pilot at 1 location | Activate kill-switch via API or dashboard button; stops all writes + automated messages within 5 seconds; in-flight tasks remain visible for manual handling. Requires kill-switch service + dashboard. | Manual: human stops workflow service (kill container/process). Takes ~30s. Acceptable for small pilot. |
| **Automated Incident Response** | MVP logs incidents; response is manual | Auto-escalate: UNAUTHORIZED_ACCESS logged 5x in 1 hour → page on-call; WORKFLOW_UNAVAILABLE > 5 min → page ops; unassigned/overdue task → alert manager. Requires alert rules + on-call integration. | Manual: human reviews logs; decides whether to page/escalate. Acceptable for 2-week pilot. |
| **SLA Enforcement & Alerting** | MVP monitors queues manually; automation can wait | Auto-alert if task overdue (e.g., eligibility task due at 12:00, now 12:30 → alert manager); queue depth alerts (if > 10 items → alert manager); escalation timeout alerts (if no ack after 15 min → alert backup). | Manual: human checks queues in dashboard; looks for overdue items; no automation. |
| **Advanced Monitoring Dashboard** | MVP uses basic logs; full monitoring is Phase 2 | Structured monitoring: API latency per vendor (p50/p95/p99), error rates by type, queue depth/aging, task routing by type, exception rates, unassigned task count, stale response detection. Real-time & historical. | Basic logging: stdout/file; human manually reviews logs via grep/tail. |
| **Anomaly Detection** | ML-based; out of scope entirely | Detect unusual patterns: unusually high exception rate for one provider, medication comparison always finding mismatches for one patient, triage queue suddenly backlogged. Alert ops. | None; human observes patterns during weekly audit samples. |
| **Performance Profiling & Tuning** | Pilot is small; tuning not needed | Profile where workflow spends time (eligibility calls? EHR queries? queue writes?); identify bottlenecks; optimize hot paths (caching, batch, async). | No profiling; MVP is fast enough for pilot scale (2,500 visits over 2 weeks). |

### 5. Data Management

| Feature | Why Deferred | Phase 2 Complexity | MVP Alternative |
|---|---|---|---|
| **Retention & Deletion Policy** (C-12) | Blocked on Privacy/Security approval; MVP just retains everything | Implement approved retention schedule (e.g., CLOSED work + audit logs: 7 years; temporary logs: 30 days; PII de-identified when possible). Requires delete job + audit of deletion. | Retain all data indefinitely. Pragmatic for 2-week pilot; production must have deletion policy. |
| **Full Audit Field History** | MVP logs transitions only; full history is expensive storage | Log every field change: medication record (old_value, new_value), allergy flag (resolved status change), queue assignment (reassignment, priority change), reason-for-visit (text change). Stored in AuditEvent.additional_fields. | Log only state transitions (from_state, to_state, reason_code); do NOT log every field delta. |
| **Audit Trail Tamper-Proofing** | Pragmatic for small pilot; full proofing is Phase 2 | Digital signatures on audit events; hash chains (each event includes hash of prior event); immutable audit store with write-lock. | Insert-only table; application does not delete/update audit rows. No signatures, no hashing. |
| **Archive & Export** | Nice-to-have for analysis; not needed for pilot | Bulk export of work items + audit logs in CSV/JSON for external analysis (research, compliance audits). | None; queries run directly against SQLite for manual analysis. |
| **GDPR Right-to-Be-Forgotten Compliance** | Blocked on U-7; production must implement | Delete or de-identify all patient PII when requested. For records under financial retention, anonymize fields but keep record. For other records, delete entirely. Requires careful legal/technical coordination. | No deletion in MVP; production gate requires GDPR compliance per U-7. |

### 6. Patient Communication (Out of Scope Initially)

| Feature | Why Deferred | Phase 2 Complexity | MVP Alternative |
|---|---|---|---|
| **Automated Patient Notifications** | Requires channel approval (U-8); deferred pending governance | Send approved email/SMS templates to patient (e.g., "Your appointment is confirmed; intake checklist is ready" or "Action needed: respond to pre-visit form by Friday"). Requires template registry + channel integration + consent tracking. | No patient messaging in MVP; all communication is staff-to-staff via work queues. If patient needs to know, staff manually contacts them. |
| **Patient Portal Integration** | Out of scope for initial release | Display patient-facing intake status (eligibility verified, questionnaire sent, medication review in progress). Patient can check status or upload documents. Requires patient authentication + UI. | None; only internal staff see queues. |
| **Automated Reminders** | Deferred pending patient communication governance | Send reminder if form not received (e.g., 24 hours after send: "Have you received our intake form?"). Auto-escalate if no response after 2 reminders. | Manual: staff calls or emails patient if form not received. |
| **Patient-Provided Data Validation** | MVP trusts submitted responses; validation is Phase 2 | Validate form responses: required fields are filled, text fields don't contain unusual characters, date fields are reasonable, etc. If validation fails, re-send form to patient or escalate to staff. | No validation; accept responses as-is; display to human for review. |

### 7. Regulatory & Compliance (Production Gates)

| Feature | Why Deferred | Phase 2 Complexity | MVP Alternative |
|---|---|---|---|
| **State Medical Records Obligations** (U-7) | Blocked; blocked on legal review | Different states have different requirements for how long medical records (including intake forms) must be retained. Map state → retention policy → deletion rules. Requires state-by-state legal analysis. | MVP uses synthetic data only; production must resolve U-7 before handling real PHI. |
| **Formal Access Control Approval** (U-9) | MVP uses simple 3-role model; production refines | Formal security review of access matrix (who can read what); approval by Privacy/Security; audit of access control enforcement. | Simple: 3 hard-coded roles (Front-desk, Clinician/Nurse, Practice Manager); no formal review. |
| **BAA (Business Associate Agreement)** (U-7) | Blocked on vendor & legal decisions | For each vendor (athenahealth, eligibility tool, PA system, form system, work queue, hosting): sign BAA or confirm vendor has existing BAA. Requires legal review. | MVP uses synthetic data; no BAA needed. Production gate: all BAAs must be signed before PHI processing. |
| **Incident Response Plan** | Operational; production must have formal playbook | Formal incident response procedure: detection trigger → investigation steps → escalation path → communication template → post-incident review template. Must be approved by Privacy/Security + clinical leadership. | Manual: on incident, human on-call reviews logs and decides next step. Acceptable for pilot. |
| **Covered Entity vs. Business Associate Status** | Out of scope; legal decision | Determine whether the practice is a covered entity (directly regulated by HIPAA) or if the workflow service is a business associate (processing PHI on behalf of covered entity). Affects compliance obligations. | MVP assumes practice is covered entity; workflow service is BA (or future BA-equivalent). No formal determination. |

### 8. Future Enhancements (Backlog)

| Feature | Why Deferred | Phase 3+ Complexity |
|---|---|---|
| **Generative AI Integration** | Current design is deterministic (no ML). AI features are Phase 3+. | If practice approves: use LLM to summarize patient-submitted free-text questionnaire responses for human review (not for clinical decision). Very high regulatory risk; requires separate clinical board review. |
| **Predictive Routing** | No ML in MVP | Predict which workflow step will generate exception; proactively alert staff. Requires ML model trained on historical data. |
| **Custom Workflow Builder** | MVP has hard-coded 6-step workflow | Let practice configure custom workflows (e.g., "for preventive visits, skip PA check; for surgery visits, require PA + medication review"). Requires workflow DSL + visual builder. |
| **Insurance Plan Intelligence** | MVP trusts eligibility tool response | ML model learns which patients/plans typically have eligibility issues; flag them proactively. High regulatory risk (infers clinical/financial patterns). |
| **Staff Performance Analytics** | Out of scope initially | Measure front-desk staff exception resolution time; identify training gaps; recommend SLA adjustments. Requires careful metrics design + privacy review. |

---

## Deferred Test Scenarios

**MVP validation:** 36 test scenarios (1 happy path + 3 edge cases + 2 failure modes per feature × 6 features)

**Deferred validation:** Additional ~40 scenarios for Phase 2+ features

| Feature | Deferred Scenarios | Why |
|---|---|---|
| **Circuit Breaker** | Circuit-open state recovery, concurrent requests during circuit-open, multiple consecutive failures | Edge cases for state management |
| **Dynamic Queue Assignment** | Multiple queues per role, priority-based assignment, reassignment logic, competing queue claims | Complex routing logic |
| **Medication Caching** | Cache invalidation on reschedule, stale cache expires at TTL boundary, concurrent cache updates | Caching edge cases |
| **Conditional Routing** | Routing branch A vs. B based on patient attribute, switching branches mid-workflow, attribute changes after routing | Conditional logic |
| **Multi-Location** | Cross-location escalation, location-specific queues, location failover | Distribution logic |
| **Anomaly Detection** | Unusually high exception rate, queue backed up beyond threshold, vendor unavailable pattern | Monitoring logic |

---

## Deferred Infrastructure & Operations

| Component | MVP (Pilot) | Phase 2+ (Production) |
|---|---|---|
| **Hosting** | Local development: FastAPI on laptop, SQLite database | Cloud production: Kubernetes + managed database (RDS/Cloud SQL), multi-region backup, CDN for static assets |
| **Credentials Management** | Environment variables in .env file | Secrets manager (AWS Secrets Manager, HashiCorp Vault, etc.); automatic rotation; audit logging |
| **Monitoring & Logging** | stdout/file logs; manual review | Structured logging (ELK, CloudWatch, Datadog); real-time dashboards; alerting rules; retention per compliance |
| **Testing** | Synthetic data only; unit + integration tests | End-to-end tests with vendor sandboxes; chaos testing (vendor failures); performance load testing |
| **Deployment** | Manual: git pull, restart process | CI/CD pipeline (GitHub Actions, GitLab CI); automatic testing + deployment; canary releases; rollback procedures |
| **Disaster Recovery** | Manual backup; restore if needed | Automated backups (daily, hourly); tested DR procedures; RTO < 1 hour, RPO < 15 minutes |
| **Security Scanning** | Manual code review | Automated: SAST (static analysis), DAST (dynamic analysis), dependency scanning, container scanning |
| **Compliance Auditing** | Manual audit samples (C-9) | Continuous compliance monitoring; automated reports for regulators; audit trail export |

---

## Deferred Known Issues & Workarounds

These are known limitations of the MVP that will be fixed in Phase 2:

| Known Issue | MVP Workaround | Phase 2 Fix |
|---|---|---|
| **No circuit breaker → retry storm risk** | If vendor is down, workflow retries 2x then escalates; may retry forever if vendor is flaky | Implement circuit breaker to stop requests after pattern of failures |
| **No caching → higher API load** | If 180 visits/day × 3 EHR reads per visit = 540 API calls to athenahealth; acceptable for small pilot, may hit rate limits in production | Implement caching with TTL + invalidation |
| **No kill-switch → manual recovery** | If security incident, human must manually stop workflow service | Implement automated kill-switch API for instant stop |
| **No incident automation → slow response** | On UNAUTHORIZED_ACCESS, human manually checks logs; response time is 15+ minutes | Implement auto-escalation; response time < 5 minutes |
| **No advanced monitoring → blind spots** | Only see errors in logs; no visibility into queue depth, task aging, vendor latency | Implement structured monitoring with dashboards |
| **Static role model → no flexibility** | If clinical staff absent, can't redirect queue to backup; human manually reassigns | Implement dynamic queue assignment with backups |
| **No GDPR compliance → cannot delete data** | MVP retains all data indefinitely; violates GDPR right-to-be-forgotten | Implement deletion + de-identification policies per compliance |

---

## How to Use This Document

**For the AI builder:**
> "If it's not in MVP-SPECIFICATION.md, it's deferred. See this document only for context. Build only what's in MVP."

**For the practice stakeholder:**
> "This is what comes AFTER the pilot. These are optimizations, enhancements, and compliance features that production will need. Pilot doesn't include these."

**For the project manager:**
> "DEFERRED = Phase 2+ roadmap. If a feature is blocked (waiting for approval), mark it here. If a feature slips from MVP, move it here. Use this to track technical debt + future work."

**For the security/compliance officer:**
> "These deferred features address production compliance gaps. U-7 (HIPAA compliance), U-9 (formal access control), U-12 (retention policy), and incident response automation are all Phase 2 requirements, not pilot requirements."

---

## Deferred Decision Records

### Why No Kill-Switch in MVP?
- Kill-switch is operational tool; pilot doesn't need it (can manual-stop service)
- Adds state management complexity (open/closed/testing states)
- 2-week pilot: if incident occurs, stopping service by hand is acceptable
- Production: implement kill-switch API for fast response to security incidents

### Why No Caching in MVP?
- Pilot scale (180 visits/day) doesn't hit vendor rate limits
- Caching adds invalidation logic (complexity for small pilot)
- Simple re-fetch guarantees fresh data (safest for pilot)
- Production: implement after measuring API load + cost

### Why No Dynamic Queue Assignment in MVP?
- MVP uses deterministic task_type → queue mapping (simple)
- Dynamic assignment requires role registry + priority scoring (complex)
- If pilot works well, production will implement for flexibility
- MVP proves the concept; dynamic is refinement

### Why Synthetic Data Only (No Production PHI in Pilot)?
- U-7 (HIPAA compliance) is production gate, not pilot gate
- Using production PHI before compliance approval is high risk
- Synthetic data proves workflow logic without regulatory risk
- Production PHI processing happens AFTER U-7 approved

---

## Related Documents

- **MVP Specification:** [MVP-SPECIFICATION.md](./MVP-SPECIFICATION.md) — What IS in pilot
- **Full Specification:** [agent-specification.md](./agent-specification.md) — Includes both MVP + deferred
- **Validation:** [validation-design.md](./validation-design.md) — Includes MVP scenarios (deferred scenarios documented here)
- **Index:** [INDEX.md](./INDEX.md) — Navigation guide (create after all docs updated)
