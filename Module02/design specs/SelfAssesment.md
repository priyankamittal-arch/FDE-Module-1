# Senior FDE Review: FNOL Triage Agent Specification

## Executive Summary

This is a well-structured specification that demonstrates genuine thinking about edge cases and failure modes. However, it contains several critical gaps that would block implementation, some economically questionable assumptions, and areas where the delegation model is either over-cautious or under-specified. The document reads like a strong first draft that needs one more iteration with engineering and operations stakeholders.

---

## 1. DELEGATION ANALYSIS

### Appropriately Delegated
- **Intake & normalization (AL)**: Correct. Unstructured text → structured data is exactly where LLMs excel, and the confidence threshold (0.85) with escalation provides appropriate guardrails.
- **Policy lookup (FA)**: Correct. Deterministic lookup with fuzzy-match threshold is well-bounded.
- **Duplicate detection (AL)**: Correct. The "wrong merge is worse than redundant claim" reasoning is sound.
- **Severity classification LOW/MEDIUM (FA)**: Correct. Rule-based with keyword escalation triggers.

### Over-Delegated (Should Require More Human Oversight)
1. **Coverage validation for "auto-confirmable" categories (AL → should be more cautious)**
   
   The spec allows auto-confirmation for 4 categories when "no exclusion keywords match." This is dangerous because:
   - Exclusion language is notoriously context-dependent ("flood" from a burst pipe vs. "flood" from a hurricane)
   - The spec acknowledges in U-6 that exclusion consistency across policy forms is *unknown*
   - A missed exclusion = E&O exposure + claimant already acknowledged
   
   **Recommendation**: Until U-6 is validated, all coverage confirmations should be AL with specialist review, not FA for any category.

2. **Routing for LOW/MEDIUM (FA)**
   
   The spec treats routing as "near-deterministic, low stakes." But:
   - Routing affects claimant experience (wrong adjuster = delayed resolution)
   - The 18% current error rate suggests the problem isn't just fatigue—it's data quality (U-2, U-5, U-20)
   - If adjuster certs are stale, workload is stale, and PTO is batch-updated, FA routing will replicate existing errors at scale
   
   **Recommendation**: Until U-2, U-5, and U-20 are validated, routing should be AL with specialist confirmation for the first 4 weeks post-launch.

### Under-Delegated (Could Be More Agentic)
1. **HIGH severity acknowledgment (HL)**
   
   The spec requires specialist review of *every* HIGH acknowledgment, citing "empathetic communication in crisis moments cannot be delegated to a system that cannot feel."
   
   This is philosophically defensible but operationally problematic:
   - At 12% HIGH rate + 300 claims/day = 36 HIGH acks/day requiring specialist review
   - If specialists spend 5 min per ack review, that's 3 hours/day of acknowledgment review alone
   - Many HIGH claims are HIGH by amount ($6K car repair), not by trauma
   
   **Recommendation**: Split HIGH into HIGH-AMOUNT (>$5K, no injury keywords) and HIGH-SEVERITY (injury/fatality/liability). HIGH-AMOUNT can use template with specialist spot-check (10%); HIGH-SEVERITY retains full review.

2. **Duplicate detection always escalates, even exact matches**
   
   The spec says "every candidate match is held for specialist confirmation, including exact matches." For true exact matches (same policy, same date, same category, same channel, same contact info, within 24 hours), auto-merge with notification is defensible. The claimant clearly double-submitted.
   
   **Recommendation**: Auto-merge exact matches (same channel, <24h); escalate near-matches.

---

## 2. AMBIGUITY ANALYSIS

### Critical Ambiguities (Would Block Implementation)

**A1. Confidence score calculation is contradictory**

> "Confidence scores are assigned to individual field."
> "Confidence scores are deterministic from extraction method, not model self-assessment."

But earlier:
> "LLM extraction with single candidate = 0.85"

This conflates two things:
- Extraction *method* (regex vs. LLM)
- Extraction *confidence* (how certain is the extracted value correct?)

If the LLM extracts a policy number with high confidence but it's wrong, the method-based score (0.85) won't catch it. The spec needs to clarify: is this a method confidence or a value confidence?

**A2. "Specialist" is undefined**

The term "specialist" appears 80+ times but is never defined:
- Is this a Claims Specialist role? A Senior Adjuster? A dedicated Triage Specialist?
- Are all 12 current specialists equivalent, or do they have specializations?
- Who handles escalations during surge (45% spike)?
- What's the specialist's SLA for responding to escalations?

**A3. What happens when PAS returns multiple coverages?**

> "D-3: Coverage confirmed, no exclusions detected"

A policy may have multiple coverage types. If I report water damage on a policy with both HO-3 (dwelling) and personal property coverage, which one is "confirmed"? The spec assumes one coverage per claim but doesn't handle multi-coverage scenarios.

**A4. "Incident date" extraction from phone transcripts**

> "incident_date = unclear (discovered today, occurred during 2-week absence)"

The worked example acknowledges this ambiguity but doesn't resolve it. For duplicate detection (D-5), incident date is a matching criterion. If the agent can't reliably extract incident date from transcripts, the duplicate detection will either:
- Over-match (using "discovery date" as incident date)
- Under-match (escalating everything with uncertain dates)

The spec needs a rule: "If incident date cannot be determined, use [X]."

**A5. "Same incident date" in duplicate detection**

> "Candidate definition: Same policy_id + same damage_category + same incident_date"

What tolerance? 
- If I report a car accident on "January 15" and later "1/15/2024" — same date?
- If I report "last Tuesday" and later "January 14" — same date?
- If incident occurred over multiple days (burst pipe over weekend) — which date?

**A6. Reservation vs. CRM claim lifecycle**

> "A reservation counts as an open claim for every later D-5 decision until it becomes a CRM record or is cancelled."

But also:
> "CRM claim statuses are owned by the CRM system; this spec defines when claims are created but not the full CRM lifecycle."

This creates a gap: When does a reservation become a CRM record? After ROUTED? After ACK_SENT? What if CRM is down—does the reservation persist indefinitely? Can a reservation be cancelled, and by whom?

**A7. "Eligible adjuster" definition is incomplete**

> "When no adjuster qualifies, escalate with ROUTING_FAILED flag."

But the routing algorithm (D-6) has 5 criteria with weights. "Qualifies" suggests a binary pass/fail, but the algorithm is a scoring function. 

Is an adjuster with 36 open claims (threshold = 35) disqualified, or just scored lower? Is an adjuster without required certification disqualified, or scored at 0.0 for skill_match?

**A8. What is "specialist review time"?**

> "M-3b: Specialist Review Time... < 15 minutes per escalated claim"

Does this include:
- Time to pick up the escalation from queue?
- Time to read evidence payload?
- Time to make decision?
- Time to document decision?
- Time waiting for PAS if re-lookup needed?

The spec says "CRM session timestamps from escalation receipt to specialist sign-off" but doesn't define what counts as "receipt" (queue assignment? first click? first action?).

### Minor Ambiguities (Could Be Resolved During Build)

**B1.** "Template-driven generation with claim-specific field insertion" — Are templates per damage_category, per severity, or per category×severity matrix?

**B2.** "Tone adjustment follows severity: empathetic for property damage, straightforward for minor auto" — Contradicts earlier statement that templates are pre-approved. Can the agent adjust tone, or only select from pre-defined templates?

**B3.** "Flag WORKLOAD_STALE" — At what age is workload data considered stale? The cache TTL is 60 seconds, but U-4 mentions "10 min TTL." Which is authoritative?

**B4.** "Daily review" for QUARANTINED claims — Who reviews? What's the expected action? Re-process, or manual FNOL creation?

**B5.** "Supervisor alert" on SLA breach — What's the supervisor's expected action? The spec defines the alert but not the response.

---

## 3. BUILDABILITY ANALYSIS

### Questions an AI Coding Agent Would Need Answered

**Integration Questions:**
1. What authentication does the specialist queue use? The spec mentions CRM OAuth2 but specialist queue is "Implementation TBD."
2. How does the agent receive inbound FNOLs? Polling? Webhook? Message queue? The spec describes inputs but not the trigger mechanism.
3. What's the schema for `config/extraction-schema.json`? The spec says "field extraction rules, patterns" but doesn't provide structure.
4. How does the agent communicate state transitions to the SLA clock automation? Event bus? Database trigger? API call?
5. What's the format of phone transcripts? Raw text? JSON with speaker labels? The spec mentions "transcript_text" but transcription services often include metadata.

**Data Model Questions:**
6. Where is `FNOLReport` persisted? Local database? CRM? Both?
7. What's the schema for `evidence[]`? Document references? Inline content? URLs?
8. How are `flags[]` stored and queried? Append-only? Can flags be removed?
9. What's the relationship between `FNOLReport` and CRM claim? 1:1? The spec allows duplicate detection to merge reports—does this change the relationship?

**Logic Questions:**
10. In D-6, geographic proximity scoring says "1.0 if same region, 0.5 if adjacent." What defines a region? State? ZIP prefix? Custom territory?
11. For fuzzy policy matching, what algorithm should be used? Levenshtein? Jaro-Winkler? The spec says "fuzzy match in LLM Extraction Service" but also says LLM service is "a black box."
12. How should the agent handle multiple attachments from email? Process all? Only first? Only certain MIME types?
13. What happens if a specialist corrects severity from MEDIUM to HIGH after the claim is already ROUTED? Does routing change?

**Operational Questions:**
14. How does the agent handle configuration file updates? Hot reload mentioned for extraction-schema but not others.
15. What's the deployment model? Containerized? Serverless? This affects timeout handling and retry logic.
16. How are secrets rotated? The spec mentions secrets manager but not rotation procedures.

### Missing Specifications for Buildability

1. **No API contract for specialist queue.** The spec details CRM and PAS but says specialist queue is "Implementation TBD." This is 40% of the agent's output path.

2. **No error response schemas.** The spec lists HTTP status codes but not error payloads. A 422 from CRM could mean many things—how does the agent parse and act on it?

3. **No observability specification.** Metrics, logging format, tracing correlation IDs, and alerting thresholds are mentioned in validation but not specified for implementation.

4. **No rate limiting strategy.** The spec mentions "100 req/min" for CRM but doesn't address burst handling, queue depth limits, or backpressure.

5. **No deployment specification.** Shadow mode is mentioned but not how to run parallel processing, compare outputs, or switch traffic.

---

## 4. ECONOMICS ANALYSIS

### Cost Model Assessment

**LLM Costs: Underestimated**

The spec estimates $0.30–$0.50 per claim for LLM extraction. Let's validate:

| Step | Input Tokens (est.) | Output Tokens (est.) | Model | Cost |
|------|---------------------|----------------------|-------|------|
| D-1 Extraction (email body ~500 words) | ~750 | ~200 | GPT-4o | $0.0045 |
| D-1 Extraction (phone transcript ~1500 words) | ~2250 | ~200 | GPT-4o | $0.013 |
| D-4 Severity keyword matching | ~500 | ~50 | GPT-4o | $0.003 |

Total per claim: ~$0.02–$0.05 for GPT-4o, or ~$0.003–$0.008 for GPT-4o-mini.

The spec's $0.30–$0.50 estimate is **10-20x higher** than actual costs for extraction alone. Either:
- The spec assumes much larger context windows (full policy documents?)
- The spec assumes multiple LLM calls per claim (not specified)
- The spec includes contingency that should be explicit

**Either way, the economic analysis is conservative on LLM costs, which is fine—but it means the ROI is actually *better* than stated.**

**HITL Costs: Realistic but Sensitive**

The spec assumes:
- 40% escalation rate → 120 escalations/day
- 15 min/escalation → 30 specialist-hours/day
- 81.6 available specialist-hours (12 × 8 × 85%)
- 51+ hours headroom (63%)

This is reasonable *if* the assumptions hold. But:

**Sensitivity analysis (not in spec):**

| Scenario | Escalation Rate | Escalations/Day | Hours Needed | Headroom |
|----------|-----------------|-----------------|--------------|----------|
| Optimistic | 30% | 90 | 22.5 | 72% |
| Target | 40% | 120 | 30 | 63% |
| Realistic (first 4 weeks) | 55% | 165 | 41.25 | 49% |
| Stress (data quality issues) | 65% | 195 | 48.75 | 40% |

At 65% escalation, the team has only 40% headroom—enough to function but no buffer for spikes or absences.

**The spec should include a decision rule: "If escalation rate exceeds 50% for 5 consecutive days during pilot, pause rollout and tune thresholds."**

**Integration Complexity: Underestimated**

The spec lists 5 integrations:
1. CRM (REST, OAuth2) — straightforward
2. PAS (SOAP, WS-Security) — moderate complexity, error handling tricky
3. DMS (REST) — straightforward
4. LLM Service (REST) — moderate, depends on prompt engineering
5. Specialist Queue (TBD) — **unknown complexity**

The build estimate of $100K–$180K assumes:
- ~2000-3600 engineering hours at ~$50/hr (or 1000-1800 at $100/hr)
- 3-6 months of full-time engineering work

For a system with:
- 3 input channels
- 5 integrations (one undefined)
- 15 decision points
- 14+ states
- Shadow mode + phased rollout

This is **tight but feasible** with experienced engineers. With a typical team (mix of senior and junior), plan for the high end ($180K) and 6 months.

### Missing Economic Factors

1. **Configuration maintenance cost.** Six config files owned by 4 different teams. Each update requires coordination, testing, and deployment. Estimate: 0.5 FTE ongoing.

2. **Specialist training cost.** Current specialists don't use escalation queues with evidence payloads. Training and change management: ~$20K one-time.

3. **CRM/PAS change risk.** If either system changes API contracts, the agent breaks. The spec doesn't address API versioning or change management.

4. **Opportunity cost of specialists.** The spec assumes specialists will handle escalations. But freed capacity (51+ hours/day) needs to go somewhere—what's the plan? If specialists are reassigned, who handles escalations during surge?

---

## 5. VALIDATION ANALYSIS

### Failure Modes Covered

**Well-Covered:**
- PAS timeout/failure (F1) — clear escalation path
- CRM outage (F2) — local queue with idempotent retry
- Out-of-enum LLM responses (F3) — schema validation with escalation
- Duplicate detection concurrency (E5) — atomic reservation with lock

**Partially Covered:**
- **Quiet under-severity (D4 severity)** — Weekly blind audit catches it, but only after a week of potential HIGH claims in LOW queue. Add real-time monitoring: "Alert if any claim classified LOW/MEDIUM has >3 escalation trigger keywords in raw text."

- **Missed exclusions (D3 coverage)** — Outcome loop catches it in 30 days. That's too late for a coverage error. Add: "Flag all auto-confirmed coverage for 24-hour specialist spot-check during first 2 weeks."

- **Stale adjuster data (F4)** — Flag is set but no alert. Add: "Alert if >10% of daily routings use stale data."

**Not Covered:**

1. **LLM service degradation.** The spec covers timeout but not:
   - Partial responses (truncated JSON)
   - High latency but not timeout (20s response)
   - Confidence drift (model update changes confidence distribution)
   
   Add: "Monitor LLM p50/p95 latency and extraction confidence distribution daily. Alert on 2σ drift."

2. **Configuration file corruption.** Hot-reload of config files could introduce invalid rules. Add: "Schema validation on config load; reject and alert on invalid config; never deploy invalid config to production."

3. **Specialist queue saturation.** If escalations exceed specialist capacity, queue grows unbounded. Add: "Alert if queue depth exceeds 50 claims; auto-notify supervisor to reassign resources."

4. **Cascading PAS/CRM failures.** If PAS fails, all claims fail policy lookup. If 100 claims hit manual queue in 10 minutes, specialists are overwhelmed. Add: "Circuit breaker: If >10 PAS failures in 60 seconds, pause FNOL ingestion and alert ops."

5. **Claimant-initiated duplicates after acknowledgment.** The spec covers resubmission before ack. But what if claimant receives ack, doesn't hear from adjuster, and calls to check status—and the agent creates a new FNOL from the call transcript? The duplicate detection window (72h) catches it, but the ack is already sent for the "new" claim.

### Validation Gate Concerns

**The 95% severity accuracy gate is insufficient for HIGH claims.**

> "Severity accuracy: ≥95% overall tier agreement AND zero HIGH→LOW/MEDIUM misclassifications."

This allows:
- 5% LOW↔MEDIUM disagreements (acceptable)
- HIGH overclassification, i.e., agent says HIGH, specialist says MEDIUM (acceptable—conservative)
- **Zero tolerance for HIGH underclassification** (correct)

But in shadow mode, how do you catch a HIGH that the agent missed if the agent didn't flag it? The shadow mode compares agent output to specialist output—but specialists only see escalations. If the agent sends a true HIGH to the LOW queue, the specialist never reviews it in shadow mode.

**Add: "During shadow mode, randomly route 10% of agent-classified LOW/MEDIUM claims to specialist for blind review, regardless of agent confidence."**

---

## 6. ADDITIONAL CONCERNS

### Regulatory and Compliance Gaps

1. **No mention of state-specific requirements.** Insurance is state-regulated. Some states require specific acknowledgment language, timeframes, or disclosures. The spec's template-driven approach should work, but the config ownership section doesn't mention Legal/Compliance review for state-specific templates.

2. **No mention of data retention for FNOL reports.** The spec covers evidence retention (U-19) but not the FNOL reports themselves. If a claimant disputes acknowledgment timing, can the company prove when the FNOL was received and processed?

3. **No mention of accessibility.** Acknowledgment emails should comply with accessibility standards (plain text alternative, appropriate reading level). Not specified.

### Operational Gaps

1. **No runbook for common issues.** What does a specialist do when they see `ROUTING_FAILED` with reason `NO_ELIGIBLE_ADJUSTER`? The spec defines the state but not the response.

2. **No capacity planning for seasonal variation.** Insurance claims spike during weather events and holidays. The spec models 300 claims/day steady-state but doesn't address a 3x spike during hurricane season.

3. **No rollback procedure.** The spec says "Rollback triggers: Missed HIGH claim, SLA breach > baseline for 2 days..." but doesn't specify *how* to roll back. Manual processing? Previous version? Hybrid?

### Technical Debt Risks

1. **Legacy PAS dependency.** The spec works around PAS limitations (SOAP, slow response, staleness) but doesn't address modernization. This agent will cement PAS as a critical dependency for years.

2. **Config file sprawl.** Six config files owned by 4 teams creates coordination overhead and drift risk. Consider a unified config service with versioning and rollback.

3. **Specialist queue as TBD.** Building an agent that depends on a system that doesn't exist yet is high-risk. Either specify the queue requirements or use an existing workflow tool (ServiceNow, Jira Service Management, etc.).

---

## SCORE: 68/100

### Scoring Rationale

| Category | Weight | Score | Notes |
|----------|--------|-------|-------|
| Delegation Model | 20% | 72 | Mostly sound; coverage auto-confirm and HIGH ack splitting need revision |
| Specification Clarity | 25% | 60 | Critical ambiguities around confidence scoring, specialist definition, and incident date handling |
| Buildability | 20% | 55 | Specialist queue TBD is a blocker; missing integration details for trigger mechanism |
| Economic Model | 15% | 75 | Conservative and reasonable; sensitivity analysis needed |
| Validation Design | 15% | 70 | Good quiet-failure detection; shadow mode has blind spot for missed HIGHs |
| Production Readiness | 5% | 50 | No runbook, no rollback procedure, no capacity planning for spikes |

**A near-pass is a fail.** This specification is not ready for a build handoff. It needs:

1. **Resolution of Critical Ambiguities** (A1-A8) — 1-2 days of stakeholder sessions
2. **Specialist Queue Specification** — Either build it into CRM or specify requirements for a standalone service
3. **Shadow Mode Blind Spot Fix** — Random sampling of agent-classified LOW/MEDIUM to specialist review
4. **Sensitivity Analysis and Decision Rules** — Explicit thresholds for escalation rate, queue depth, and rollback
5. **Runbook for Specialist Actions** — What to do for each escalation type

With these addressed, this would score 80+ and be ready for build.