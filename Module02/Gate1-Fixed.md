# Deliverable 1 — Problem Statement and Success Metrics

## The problem, from the Claimant's Perspective
When a policyholder reports to their insurance company through one of 3 input channels
- Email
- Phone call
- Web form submission

The issues encountered are as below
- Delayed responses and acknowledgement
- Assignment to adjusters who lack context, requiring them to explain their situation again
- Late or Inconsistent communication with no clear timeline for resolution

## The problem, from Insurance Company's side 

- **Volume vs capacity:** The claims team receives average of 300 FNOL reports daily. With 12 specialists working 8 hrs a day and an average handling time of 22 minutes per claim, the team's theoretical maximum capacity is approximately 262 claims per day—meaning the operation runs consistently above 100% utilization. There is no buffer for complexity spikes, staff absences, or volume surges. 

True Capacity vs. Demand calculations based on 100% utilisation vs 85% sustainable utilisation combined for 12 specialists
| Metric                     | Theoretical Max (100% Util.) | Sustainable Target (85% Util.) |
| -------------------------- | -----------------------------| -------------------- |
| Productive Minutes / Day   | 5,760 mins                   | 4,896 mins                     |
| Daily Claim Capacity       | ~262 claims                  | ~223 claims                    |
| Daily Backlog Deficit      | -38 claims / day             | -77 claims / day               |
| Weekly Backlog Growth.     | ~191 claims / week           | ~387 claims / week             |

- **Safety SLA:**
The company commits to acknowledging and routing claims within 2 hours of receipt. Currently, 31% of claims breach this SLA—approximately 93 claims per day fail to meet the 2-hour commitment.
- **Misclassification:**
18% of claims are routed incorrectly—approximately 54 claims per day are assigned to adjusters who lack the appropriate expertise, jurisdiction, or availability.
- **Duplicate waste:** 
Because intake is manual and fragmented across three channels—email, phone, and web forms—duplicate claims may not reliably be detected. Claimants who do not receive timely acknowledgment within the 2-hour SLA window can often resubmit through another channel.

## What is explicitly NOT the problem
Downstream payouts, financial settlements, fraud investigation, policy underwriting changes, and legal litigation management are not the problems and are out of scope. The problem is the FNOL triage and validation layer: unstructured report in → correct severity, valid coverage, correct adjuster routing, and instant claimant acknowledgment out — with human oversight strictly retained for ambiguous or high-value claims. Missing information, Fraud detection is not the problem.

## Assumptions & Cost Basis

| Assumption | Value | Source |
|-----------|-------|--------|
| Specialist base hourly wage | $25/hr | Case-facts baseline |
| Benefits & overhead loaded rate | +40% | Standard insurance industry (benefits, payroll tax, workspace, tools) |
| **Fully-loaded specialist cost** | **$35/hr** | $25 + 40% |
| LLM/API cost per claim | $0.15–$0.30 | Pragmatic range for D-1 entity extraction (subsequent policy lookup, coverage, and routing are deterministic services/rules). Validate in pilot. |
| Average specialist review time (escalated claims, post-automation) | 15 min | **Target** (M-3b): Set conservatively to allow capacity headroom. Current manual triage is 22 min/claim; specialists reviewing escalated-only claims target 15 min (25% faster due to AI pre-work). Baseline will be measured in shadow mode. |
| Average triage time (current manual, pre-automation) | 22 min | Current baseline from supervisor time study |
| **Authoritative escalation rate (specialist review required)** | **40%** | Re-estimated components: (1) HIGH severity 12% + (2) COVERAGE_AMBIGUOUS 5% + (3) POLICY_FAILED 3% + (4) DUPLICATE_HELD 2% + (5) Other holds 18% [CLASSIFICATION_HELD ~6% + INTAKE_HELD ~6% + ESCALATED_SEVERITY ~3% (HIGH candidate from D-4) + ROUTING_HELD/FAILED ~3% (no eligible adjuster)] = **40% total escalation; 60% STP target** |
| **Configuration files defined & finalized** | **6 files** | **✅ DEFINED:** (1) `config/keywords-severity.json` (Underwriting) + 200-claim validation, (2) `config/keywords-exclusions.json` (Underwriting), (3) `config/templates-email.json` (Communications + Legal), (4) `config/extraction-schema.json` (Engineering), (5) `config/routing-rules.json` (Claims Ops), (6) `config/coverage-rules.json` (Underwriting). See agent-specification.md Integration contracts for format/ownership. |

---

## Success metrics (12 weeks post-deployment, against the baselines above)

| # | Metric | Baseline | Target | Measurement Method | 
|-----|-----------------|----------|--------|--------------------|
| M-1 | SLA Compliance Rate | 69% within 2 hours (31% breach) | ≥ 90% acknowledged & routed within 2 hours | CRM automated timestamp logging from FNOL ingestion to routing dispatch | 
| M-2 | Routing Error Rate | 18% misrouted or requiring re-assignment | < 5% incorrect routing or tier assignment | Supervisor audit logs & secondary transfer tracking in CRM | 
| M-3a | STP Claims: Human Touch Time | ~0 (routed without specialist) | Trend to < 2 minutes (documentation & logging only; no active review) | Automated flagging of claims routed without specialist intervention |
| M-3b | Escalated Claims: Specialist Review Time | ~22 minutes per claim (current full manual) | < 15 minutes per escalated claim (specialist review only, no extraction/routing work) | CRM session timestamps from escalation receipt to specialist sign-off; tracked separately from M-3a |
| M-3 (blended) | Overall Average Handling Time | 22 minutes (100% manual) | < 15 minutes blended (weighted by STP% + escalation%) | (STP_count × M-3a + escalated_count × M-3b) ÷ total_claims | 
| M-4 | Human-in-the-Loop (HITL) Coverage | 300 claims consuming 110 human hours/day (100% manual review) | 60% straight-through processing (STP) for routine triage; 40% escalated for specialist review (HIGH severity, coverage ambiguity, missing data, policy failures, duplicates); 100% human oversight retained on all escalated claims | Immutable system audit log tracking routing classification (AI-Auto-Processed vs. Human-Reviewed), verified via weekly 5% randomized QA audits |
| M-5 | Acknowledgment Speed | > 120 minutes average | < 5 minutes for STP claims (p95 < 90s machine processing; < 60 mins for escalated claims) | Timestamp delta between inbound web/email/transcript receipt and outbound confirmation |

## How each baseline will be re-measured before targets are agreed

* M-1 & M-5 (SLA Breach Rate & Acknowledgment Speed): Come from system timestamps that already exist (email gateways, web form logs, CRM creation queues) — re-derivable for the last 90 days before go-live; no new instrumentation needed.
* M-2 (Routing Error Rate): Today's 18% error rate is based on internal QA audit samples and informal tallies. Before target agreement, the baseline is re-measured using the same monthly blind re-review method used for ongoing tracking, so target and baseline share one exact measurement technique.
* M-3a & M-3b (STP vs. Escalated Handling Time): STP claims incur minimal human time (auto-routed, documented, no specialist review). Escalated claims require active specialist review (average 15-20 min per Deliverable 2). The 22-minute baseline is a blended average across all claims. During build, a one-week time-motion study will separate STP and escalated paths to establish independent baselines for M-3a and M-3b; M-3 blended target is set once the STP/escalation rate is empirically measured. If STP rate materially differs from M-4's 50-60% assumption, baselines are re-cut before sign-off.
* M-4 (Human-in-the-Loop Coverage): Today's baseline of 300 claims consuming 110 hours/day is based on high-level operational estimates and self-reported timesheets. Before target agreement, the baseline is re-measured using continuous automated ingestion logging combined with a 2-week active time-motion study across all claim tiers, ensuring target setting and ongoing tracking share the exact same empirical measurement technique.

## Business case 

### A. Post-Automation Specialist Capacity vs. 2-Hour SLA

**Current state (100% manual):** 12 specialists, 22 min/claim, 300 claims/day = 110 hours/day needed; runs at 135% peak utilization (SLA breach: 31%).

**Post-automation target (M-4: 60% STP, 40% escalation):** M-3b target 15 min/escalated claim.

| Scenario | Escalation Rate | Escalated Claims/Day | Specialist Hours Needed | Available (12 spec. × 8h × 85% util.) | Headroom |
|----------|-----------------|---------------------|------------------------|---------------------------------------|----------|
| **Target (60% STP)** | **40%** | **120** | **30 hrs** | **81.6 hrs** | **+51.6 hrs (63%)** |
| Conservative (65% STP) | 35% | 105 | 26.25 hrs | 81.6 hrs | +55.35 hrs (68%) |
| Stress (55% STP) | 45% | 135 | 33.75 hrs | 81.6 hrs | +47.85 hrs (59%) |
| At-Scale (500 claims/day, 40% escalation) | 40% | 200 | 50 hrs | 81.6 hrs | +31.6 hrs (39%) |

**Capacity verdict:** Current 12-person team has **63% headroom** at target (60% STP, 40% escalation, 300 claims/day). M-3b performance is critical: every minute above 15 min erodes ~8 claims/day of capacity. Escalation rate must stay ≤45% or volume must stay ≤400 claims/day to maintain SLA compliance.

---

### B. Automation Cost vs. Residual HITL Labor Cost

**Current manual cost (pre-automation, 100% triage):**
- 110 hrs/day × $35/hr fully-loaded ($25/hr base from case-facts + 40% benefits per standard insurance industry) × 250 working days
- **Annual cost: $962,500**

**Post-automation cost (at M-4 target: 60% STP, 40% escalation):**

*LLM/API annual cost (pragmatic range):*
- 300 claims/day × 365 days = 109,500 claims/year
- Estimated cost per claim: $0.15–$0.30 (D-1 unstructured entity extraction and formatting; downstream policy lookup, coverage, and routing are deterministic services/rules)
- **Annual LLM cost: $16,425–$32,850**

*Residual HITL labor (escalated claims only):*
- Escalated claims: 40% of 109,500 = 43,800 claims/year
- Average specialist review time (M-3b): 15 min = 0.25 hrs per claim
- Hours/year: 10,950 hours
- Fully-loaded cost: 10,950 hrs × $35/hr = **$383,250/year**

*Build & deployment cost (one-time):*
- Low estimate: $140,000 (standard systems integration)
- High estimate: $240,000 (legacy SOAP/PAS integration, distributed locks, specialist queue, and security audit)
- **Range: $140,000–$240,000**

*Annual maintenance (ongoing, Year 2+):*
- Estimated 15–25% of build cost
- **Range: $21,000–$60,000/year**

*Total post-automation cost (Year 1):*
- LLM: $16,425–$32,850
- Residual HITL: $383,250
- Build (one-time): $140,000–$240,000
- **Year 1 total: $539,675–$656,100**

*Total post-automation cost (Year 2+, steady-state):*
- LLM: $16,425–$32,850
- Residual HITL: $383,250
- Maintenance: $21,000–$60,000
- **Annual total: $420,675–$476,100**

**Net savings (Year 1):**
- Current (pre-automation): $962,500
- Post-automation Year 1: $539,675–$656,100
- **Year 1 savings: $306,400–$422,825**

**Net savings (Year 2+, steady-state):**
- Current (pre-automation): $962,500
- Post-automation annual: $420,675–$476,100
- **Annual savings: $486,400–$541,825** (~50–56% labor cost reduction)

**Payback period:**
- Conservative case: $240K build ÷ $306.4K Year 1 savings = **9.4 months**
- Mid-range: $190K average build ÷ $364.6K Year 1 savings = **6.2 months**
- Optimistic case: $140K build ÷ $422.8K Year 1 savings = **4.0 months**
- **Target: Break-even in 6–9 months; payback well within 12 months**

**VALIDATION CHECKPOINTS BEFORE PRODUCTION:**
- Pilot must validate actual LLM cost per extraction (measure 100 claims minimum). 
- Pilot must measure actual escalation rate. If >50%, review threshold configuration before scale.
- Pilot must measure specialist review time (target: ≤15 min per escalation). If consistently >20 min, payback extends beyond 12 months.
- Do not proceed to production until pilot validates all three metrics within acceptable ranges.
- Pilot shall establish true baseline as the average estimates might not be correct

---

### C. Build & Deployment Cost
One-off cost: $140,000–$240,000 (standard vendor integration + legacy SOAP/PAS adaptation + security audit).
Payback: 4.0–9.4 months depending on pilot results.
Proceed to production only if pilot validates payback within 12 months.

---

# Deliverable 2 — Delegation Analysis

Levels used: **FA** = fully agentic · **AL** = agent-led + human oversight · **HL** = human-led + agent support. One part is additionally flagged as **plain automation — not an agent at all**.

| # | Part of the triage flow | Level | Justification |
|---|---|---|---|
| 1 | **Intake & normalisation** — parse the three channels (email, phone transcript, web form) into one canonical FNOL Report with extracted entities (policy number, claimant name, incident date, damage type, estimated amount) | **FA (with exception escalation to HL)** | Routine parsing runs fully agentic (FA) directly into policy lookup when all field confidence scores are ≥ 0.85 (achieving 60% STP). If any required field confidence is < 0.85 threshold or damage category is uncertain, the model escalates to specialist hold states (`INTAKE_HELD` or `CLASSIFICATION_HELD`), ensuring the model never guesses. |
| 1b | **Category confirmation (CLASSIFICATION_HELD)** | **HL** | When agent cannot confidently assign damage category from unstructured input, report transitions to CLASSIFICATION_HELD state. Specialist reviews raw input, candidate categories, and confidence scores, then confirms the correct category. Report re-enters at NORMALISED with the specialist-confirmed category, then continues through required-field validation and policy lookup. |
| 2 | **Policy lookup & history retrieval** — resolve policy number against legacy Policy Administration System, pull coverage details, deductibles, exclusions, and 36-month claims history | **FA** | Deterministic lookup once policy number is resolved; the fuzzy-match step for malformed policy numbers has an explicit confidence threshold (0.90) below which it *stops and escalates* rather than guesses. Read-only against source system. SOAP adapter handles retry logic; timeout triggers manual queue, not silent failure. |
| 3 | **Duplicate detection** — match new FNOL to open claims on same policy with same incident date and loss type | **AL** | Suppressing a report can hide a legitimate claim, therefore every candidate match is held for specialist confirmation, including exact matches. A confirmed duplicate is merged; a distinct claim proceeds as new. A wrong merge is worse than a redundant claim. |
| 4 | **Coverage validation — standard coverage confirmed** | **AL** | Rule-supported for 4 categories with complete exclusion tables (WATER_DAMAGE, AUTO_COLLISION, FIRE_DAMAGE, THEFT_BURGLARY). All other damage categories escalate to specialist for coverage confirmation. Agent confirms coverage exists on defined categories; agent never denies coverage autonomously. |
| 5 | **Coverage validation — exclusion or ambiguity detected** | **AL** | When policy exclusions may apply, coverage is unclear, or policy status is irregular (lapsed, grace period, pending cancellation), agent packages the evidence (policy terms, incident description, specific exclusion language) but a specialist confirms before proceeding. Rationale: coverage denial affects claimant's contractual rights; a missed exclusion exposes company to payment on non-covered loss. |
| 6 | **Severity classification — LOW/MEDIUM (routine claims)** | **FA** | ~70% of daily volume. Rule-supported (estimated amount thresholds, damage category matrix, no injury/fatality indicators), reversible (a wrong LOW/MEDIUM becomes a re-triage, not a missed critical claim), and monitored by outcome sampling. The 22-minute handling time reduction lives here. |
| 7 | **Severity classification — HIGH candidates** | **AL** | The agent detects and packages the candidate using injury/fatality/liability keyword list. If narrative mentions harm/impact but no keywords match (e.g., "pretty messed up"), agent escalates anyway (fail-safe-upward). Specialist confirms every HIGH before it triggers expedited handling. Rationale: under-classification moves a severe claim into routine queue where it may breach SLA; keyword absence is not sufficient to downgrade. |
| 8 | **Adjuster routing — LOW/MEDIUM severity claims** | **FA** | Routing follows codified rules: skill match (damage category → adjuster certification), jurisdiction match (claimant state → adjuster license), workload balance (current open claims < threshold), availability (not on PTO). When multiple adjusters qualify, select highest composite score. When no adjuster qualifies, escalate with `ROUTING_FAILED` flag. Near-deterministic, low stakes — a wrong route is a reassignment, not a coverage failure. |
| 9 | **Adjuster routing — HIGH severity claims** | **AL** | Routing recommendation is part of the specialist-confirmed package. HIGH claims may require senior adjuster assignment, supervisor involvement, or field inspection coordination — judgment calls that depend on context beyond codified rules. Agent proposes top 3 candidates with reasoning; specialist selects. |
| 10 | **Acknowledgment communication — routine claims** | **FA** | Template-driven generation with claim-specific field insertion (claimant name, claim number, assigned adjuster, expected contact timeframe, next steps based on damage type). Suggest Tone adjustment follows severity: empathetic for property damage, straightforward for minor auto. Output is logged, reversible (follow-up communication can correct), and within established communication guidelines. |
| 11 | **Acknowledgment communication — HIGH or injury claims** | **HL — deliberately kept human-led** | Communications to claimants involving injury, fatality, or high-value loss require human judgment on tone, timing, and content. Agent drafts (tone-adjusted template) and transitions to `ACK_HELD` state. Specialist reviews in queue task, optionally edits, and explicitly approves ("Approve" button) to send, or rejects for revision. Approval is logged. This is not a hedge; it is the correct boundary because empathetic communication in crisis moments cannot be delegated to a system that cannot feel. |
| 12 | **SLA clock management & escalation alerts** | **Plain automation — not an agent** | Timer triggered at FNOL receipt; alerts generated at threshold intervals (30 min remaining, 15 min remaining, SLA breached). Zero judgment, zero generation needed. Building an agent for this would be engineering overhead; a scheduled job and notification rule does it. Flagged so nobody pads the agent's scope with it. |
| 13 | **Email ingestion & transcript formatting** | **Plain automation — not an agent** | Email parsing (extract body, attachments, metadata), phone transcript retrieval from existing transcription service, web form JSON normalization. Deterministic transformation, no interpretation. Same reasoning as #12. |
| 14 | **Audit logging & state persistence** | **Plain automation — not an agent** | Every state transition, every agent decision, every human override logged with timestamp, actor, and payload. Compliance requirement, not intelligence requirement. Fully codified, no judgment. |
| 15 | Specialist queue routing — assign escalations to available specialists | FA | Rule-based: FIFO within priority, auto-promote near SLA deadline, return to queue on timeout. No judgment required. |

## The boundary, in one sentence

The agent owns everything **reversible and evidence-gathering**; a human owns every decision that can either **deny coverage, miss a severe claim, or communicate with a claimant in crisis**. Where the two meet (HIGH candidates, coverage ambiguity), the agent proposes with a full evidence payload and a running SLA clock, and the specialist disposes.

---

## Codifiability check, per agentic step

Each FA/AL call above rests on a claim that the step's logic can actually be written down. Making that claim explicit, because "the model will figure it out" is not a delegation argument:

| Part | What is codified | What remains model judgment |
|---|---|---|
| 1 Intake & normalisation | Output schema (canonical FNOLReport), 22-value damage category enum (21 classified + UNCLASSIFIED), required fields list, confidence threshold (0.85) for each field, notes character limit (5,000) | Mapping informal claimant language onto damage categories from free text. If confidence < floor or multiple candidates, flag `CLASSIFICATION_UNCERTAIN`, transition to `CLASSIFICATION_HELD`, and escalate with raw input, extracted fields, top 3 candidate categories, and their confidence scores. Specialist confirms category; report re-enters at `NORMALISED` with the confirmed category, then continues required-field validation and policy lookup. Do not perform coverage validation, routing, or acknowledgment until category confirmed. |
| 2 Policy lookup | Exact-match rule on policy number, the 0.90 fuzzy-match floor for OCR-damaged or mistyped numbers from PAS SearchPolicies service, "one candidate or escalate" rule, timeout threshold (10 seconds), retry logic (3 attempts) | Which portion of unstructured text contains the candidate policy number — model proposes candidate; PAS SearchPolicies similarity threshold decides, model never does |
| 3 Duplicate detection | Candidate definition (same policy + same damage category + same incident date + open claim < 72h old), hold conditions, per-policy lock with 15-minute TTL preventing race conditions and stale reservation deadlocks | Nothing — candidate detection is rule-based; model's only contribution is the category and date it extracted upstream, which is why a held duplicate shows the specialist a field-by-field diff rather than a verdict |
| 4 Coverage validation (standard) | Exclusion keyword tables (complete only for 4 categories: WATER_DAMAGE, AUTO_COLLISION, FIRE_DAMAGE, THEFT_BURGLARY), policy status rules (active, grace period, lapsed, cancelled) | For 4 defined categories: auto-confirm if no exclusion keywords match. For all other 17 classified categories: escalate to specialist for coverage review. Table lookup vs. model judgment depends on category completeness. |
| 5 Coverage validation (ambiguous) | Which conditions trigger ambiguity flag (exclusion keyword detected, policy status irregular, coverage sublimit may apply), evidence payload structure, escalation SLA | Interpreting whether incident description triggers an exclusion — "the pipe burst while we were on vacation" may invoke vacancy exclusion; model flags for review, never decides |
| 6 Severity classification (LOW/MEDIUM) | Estimated amount thresholds (<$1K = LOW, $1K-$5K = MEDIUM), damage category default severity matrix when amount is absent, injury/fatality keyword absence requirement | None — severity classification is deterministic based on extracted amount or category defaults bounded by keyword escalation rules; model judgment cannot downgrade or assign severity |
| 7 Severity classification (HIGH candidates) | Injury/fatality/liability keyword lists (60+ keywords), ambiguous-harm escalation rule (escalate if narrative implies pain/impact but no keywords match), evidence payload structure, SLA clock | Free-text interpretation bounded by keyword lists. Keyword absence does not cause downgrade; fail-safe-upward on ambiguous narratives. Decision itself codified as "propose or escalate, never downgrade" — specialist confirms every HIGH. |
| 8 Routing (LOW/MEDIUM) | Skill match table (damage category → required certifications), jurisdiction rules (claimant state → adjuster license), workload threshold (open claims < 35), availability check (PTO calendar), composite scoring weights, `ROUTING_FAILED` flag when no match | None — routing is fully rule-based once severity and damage category are established |
| 9 Routing (HIGH) | Candidate identification rules (senior adjusters, supervisor-assigned cases), evidence payload for specialist, top-3 presentation format | Specialist judgment on final selection; model proposes, never assigns |
| 10 Acknowledgment (routine) | Template library (by damage type, by severity, by channel), field insertion rules, tone guidelines, character limits, required elements (claim number, adjuster name, timeline) | Minor phrasing adjustments within template bounds; model cannot deviate from approved templates, only select and populate |

---

## What this table shows

The model's judgment is confined to **interpretation and entity extraction of unstructured text at intake, and identification of coverage ambiguity triggers**; severity assignment and routing decisions that follow are rule-driven using codified thresholds, keyword triggers, and category defaults. That is what makes the FA/AL calls defensible — and it is why quiet-failure detection (Deliverable 4) concentrates on the free-text intake and extraction steps, where model interpretation actually lives.

The 18% routing error rate in the current state exists because humans perform judgment-intensive interpretation *and* rule-based routing in a single fatigued pass. This design separates the two: model handles interpretation (where it excels), rules handle routing (where consistency matters), and humans handle accountability (where stakes are highest).


# Deliverable 3 — Agent Specification: FNOL Triage Agent

## Purpose & scope

**Purpose:** Convert every inbound first-notice-of-loss report into one of three outcomes: (a) a correctly routed claim with acknowledgment sent to claimant, (b) a specialist escalation with a complete evidence payload, or (c) a coverage denial escalation to the denial workflow owner — all within the 2-hour SLA.

**In scope:** intake & normalisation, policy lookup, coverage validation, severity classification, duplicate detection, adjuster routing (automated assignment for LOW/MEDIUM; candidate proposal for HIGH), acknowledgment generation, escalation to specialist

**Out of scope:** HIGH acknowledgment communication (human-led, Deliverable 2 #12), coverage denial communication (escalated to denial workflow owner — typically Legal/Underwriting), adjuster claim handling post-assignment, fraud detection, payment authorization, Specialist queue management, SLA clock management (plain automation), email ingestion & transcript formatting (plain automation), audit logging (plain automation).

---

## Inputs / outputs

| Input | Source | Shape |
|---|---|---|
| Email FNOL | Email gateway | `{sender, subject, body, attachments[], received_at}` — body is unstructured text, attachments may include evidences |
| Phone transcript | Transcription service | `{caller_id, transcript_text, call_duration, timestamp}` — free text, often informal, may include agent prompts |
| Web form FNOL | Customer portal | JSON: `{policy_number, claimant_name, incident_date, incident_description, damage_type (optional enum), estimated_amount (optional), contact_info{}, docs[], submitted_at}` — semi-structured, some fields may be empty |

**Outputs:**
- CRM claim record (LOW/MEDIUM automated path)
- Specialist escalation payload (HIGH candidates, coverage ambiguity, identification failures, held duplicates)
- Acknowledgment communication (LOW/MEDIUM)
- Draft acknowledgment (HIGH, held for specialist approval)
- State-transition events (consumed by SLA clock automation and audit logging)

**Operational targets (checked in Deliverable 4):**
- End-to-end agent latency < 90 seconds on happy path
- Extraction confidence alert at < 0.85 on any required field
- Policy system timeout handled gracefully (manual queue, not silent failure)
- Duplicate detection completes before acknowledgment sent

---

## Entity & state model

`FNOLReport` — `id` (UUID), `source` enum `[EMAIL, PHONE, WEB]`, `policy_id` (nullable until identified), `claimant_name`, `incident_date`, `damage_category` enum (22 values: 21 classified + `UNCLASSIFIED`), `estimated_amount` (nullable), `severity` enum `[LOW, MEDIUM, HIGH]`, `flags[]` (evidence annotations), `confidence_scores{}`, `evidence[]`, `created_at`/`updated_at` (ISO 8601 UTC), `sla_deadline`, **`last_committed_state` (enum or null; state before AGENT_ERROR, used to anchor recovery — null if no error)**, **`failed_operation` (string or null; operation name that failed, e.g., "PAS_LOOKUP", "CRM_CLAIM_CREATE", used to identify what to retry — null if no error)**, **`resume_state` (enum or null; state to resume from after recovery; defaults to last_committed_state if not explicitly overridden — null if no error)**, **`triggers_crossed[]` (list of trigger codes matched during classification; populated for ALL escalations, never for straight-through claims; values from D-4 severity rules: `INJURY_KEYWORDS`, `FATALITY_KEYWORDS`, `LIABILITY_INDICATORS`, `HIGH_DAMAGE_CATEGORY`, `AMOUNT_MISSING`, `AMOUNT_HIGH`; additional codes: `COVERAGE_EXCLUSION`, `POLICY_FAILED`, `DUPLICATE_CANDIDATE`, `REQUIRED_FIELD_MISSING`, `NO_ELIGIBLE_ADJUSTER` from D-1–D-6 as applicable; empty only for straight-through (no escalation))**.

**Damage categories and their families:**

| Family | Categories |
|--------|------------|
| Auto | `AUTO_COLLISION`, `AUTO_THEFT`, `AUTO_VANDALISM`, `AUTO_GLASS`, `AUTO_COMPREHENSIVE` |
| Property | `WATER_DAMAGE`, `FIRE_DAMAGE`, `WIND_HAIL`, `THEFT_BURGLARY`, `VANDALISM_PROPERTY` |
| Liability | `BODILY_INJURY`, `PROPERTY_DAMAGE_LIABILITY`, `PERSONAL_INJURY` |
| Weather | `FLOOD`, `HURRICANE`, `TORNADO`, `LIGHTNING` |
| Other | `EQUIPMENT_BREAKDOWN`, `LOSS_OF_USE`, `MEDICAL_PAYMENTS`, `OTHER` |
| Unclassified | `UNCLASSIFIED` |

**State transitions:**

```
RECEIVED
  ├─ invalid/unparseable input after 3 attempts → QUARANTINED [terminal]
  └─ successful parse → NORMALISED
       ├─ category missing/uncertain or confidence < 0.85 → CLASSIFICATION_HELD
       │    └─ specialist confirms category → NORMALISED
       ├─ policy number missing/low-confidence → POLICY_FAILED
       │    └─ specialist resolves input → NORMALISED
       ├─ other required field missing/low-confidence → INTAKE_HELD
       │    └─ specialist supplies/corrects fields → NORMALISED
       └─ all required fields valid → policy lookup
            ├─ exact/eligible unique fuzzy match → POLICY_VERIFIED
            └─ not found, ambiguous, or PAS unavailable → POLICY_FAILED
                 └─ specialist resolves input / PAS recovers → NORMALISED → policy lookup

POLICY_VERIFIED → COVERAGE_CONFIRMED | COVERAGE_AMBIGUOUS
COVERAGE_AMBIGUOUS
  ├─ specialist confirms coverage → COVERAGE_CONFIRMED
  └─ specialist denies coverage → COVERAGE_DENIED 
COVERAGE_CONFIRMED → CLASSIFIED
CLASSIFIED
  ├─ high-severity candidate / severity uncertain → ESCALATED_SEVERITY
  │    └─ specialist confirms or corrects severity → CLASSIFIED
  └─ severity confirmed LOW/MEDIUM, or specialist-confirmed HIGH → DEDUP_CLEAR | DUPLICATE_HELD
DUPLICATE_HELD
  ├─ specialist confirms duplicate → MERGED [terminal]
  └─ specialist confirms distinct claim → DEDUP_CLEAR
DEDUP_CLEAR
  ├─ LOW/MEDIUM with eligible adjuster → ROUTED
  ├─ HIGH → ROUTING_HELD ── specialist selects adjuster → ROUTED
  └─ LOW/MEDIUM with no eligible adjuster → ROUTING_FAILED ── specialist assigns adjuster → ROUTED
ROUTED
  ├─ routine acknowledgment → ACK_SENT [terminal]
  └─ HIGH/injury/fatality acknowledgment → ACK_HELD
       └─ specialist approves edited draft; CRM confirms send → ACK_SENT [terminal]

Any nonterminal state → AGENT_ERROR on an unhandled processing failure
AGENT_ERROR → recorded resume_state after safe retry, or remains held for specialist recovery
```

**Rules:**
- `NORMALISED` means a canonical report has been created; it does not imply every required field is valid. Held states retain the report and resume at the state specified in that hold's resolution rule (e.g., `POLICY_FAILED` resumes at `NORMALISED`; `CLASSIFICATION_HELD` resumes at `NORMALISED`; `ESCALATED_SEVERITY` resumes at `CLASSIFIED`).
- `POLICY_FAILED` is a nonterminal hold. After a specialist supplies or corrects the policy identifier, resume at `NORMALISED`, retrieve policy details, and transition to `POLICY_VERIFIED` only after a successful PAS response.
- When multiple intake fields need attention, resolve category first (re-enter `NORMALISED`), then policy number (re-enter `NORMALISED`), then other required fields (re-enter `NORMALISED`); resume validation at `NORMALISED` **after each field correction**, so dependencies are re-validated (policy lookup may change with new policy number; coverage validation may change with new category). `QUARANTINED` is reserved for repeated technical parse/normalisation failures, not ordinary missing information.
- A specialist-confirmed category or severity is recorded as such, so resuming at `NORMALISED` or `CLASSIFIED` does not repeat the same model decision or re-escalate it.
- `COVERAGE_AMBIGUOUS`, `INTAKE_HELD`, `CLASSIFICATION_HELD`, `ESCALATED_SEVERITY`, `DUPLICATE_HELD`, `ROUTING_HELD`, `ROUTING_FAILED`, and `ACK_HELD` are nonterminal review/hold states. They cannot advance until the resolution described above is recorded.
- `AGENT_ERROR` records the last committed state and failed operation. Retry only that operation using its idempotency key where supported; otherwise require specialist recovery before repeating an external side effect.
- `MERGED`, `ACK_SENT`, `COVERAGE_DENIED`, and `QUARANTINED` are terminal. A coverage denial is handled by the separate denial workflow; there is no `ACK_CANCELLED` state in this triage workflow.
- Every nonterminal hold state (`INTAKE_HELD`, `POLICY_FAILED`, `CLASSIFICATION_HELD`, `COVERAGE_AMBIGUOUS`, `ESCALATED_SEVERITY`, `DUPLICATE_HELD`, `ROUTING_HELD`, `ROUTING_FAILED`, `ACK_HELD`) must transition or escalate to supervisor within 2 hours of entry. If unresolved past 2h, supervisor alert triggers automatically (escalation trigger below).
- Every transition is logged `{report_id, from, to, actor (agent|specialist_id), reason, timestamp}`. The initial `RECEIVED` event records the channel-specific receipt timestamp used for SLA measurement.

**Flags are evidence annotations, not states:**
- `POLICY_FUZZY` — policy number resolved via fuzzy match (similarity score 0.90-0.99 from PAS `SearchPolicies`)
- `NOTES_TRUNCATED` — description exceeded 5,000 characters, truncated
- `CONFIDENCE_LOW` — one or more required fields extracted below 0.85 confidence
- `CLASSIFICATION_UNCERTAIN` — damage category missing or confidence < 0.85 with no usable candidates; report enters `CLASSIFICATION_HELD` for specialist confirmation
- `COVERAGE_SUBLIMIT` — applicable coverage has sublimit that may affect claim
- `PRIOR_CLAIMS` — claimant has >2 claims in past 36 months
- `REQUIRED_FIELDS_MISSING` — one or more required fields are absent; the report enters the relevant hold state
- `WORKLOAD_STALE` — adjuster workload data used for routing is from cache (> 5 min old); adjuster workload endpoint was unavailable at decision time
- `TRANSCRIPT_DELAYED` — phone transcript arrived > 5 minutes after call completion; temporal gap between incident and report flagged for specialist review

**Mandatory-review flag: `COVERAGE_EXCLUSION`.** A report carrying it enters `COVERAGE_AMBIGUOUS` immediately and cannot proceed to `COVERAGE_CONFIRMED` until a specialist resolves it. It never auto-completes.

**Escalation reason codes** (used in `failure_reason` and escalation payload fields):
- `SYSTEM_UNAVAILABLE` — External system (PAS, CRM, adjuster workload endpoint) timeout or unresponsive after retries; escalation due to system failure, not data issue
- `NO_ELIGIBLE_ADJUSTER` — Routing failed because no adjuster qualifies on skill, jurisdiction, availability, or workload; specialist selection required
- `MISSING_REQUIRED_FIELD` — One or more required fields (policy_number, claimant_name, incident_date, damage_category) cannot be extracted or verified; specialist correction required
- `POLICY_NOT_FOUND` — Policy number does not match any record in PAS; may be invalid policy number or data entry error
- `POLICY_AMBIGUOUS` — Fuzzy match returned multiple candidates or best score < 0.90; specialist disambiguation required

**`ACK_HELD` — specialist-approved acknowledgment (HIGH/injury claims only):**
- Agent drafts acknowledgment for HIGH/injury/fatality claims using tone-adjusted template.
- After the claim is `ROUTED`, transition to `ACK_HELD` with the draft payload.
- Specialist reviews the draft, may edit it, and explicitly approves it. CRM sends the approved message; transition to `ACK_SENT` only after send success is confirmed.
- If the specialist does not approve the draft, it remains `ACK_HELD` with revision notes until corrected and approved. A send failure remains held for safe retry and does not count as acknowledged.

---

## Decision logic (concrete thresholds)

### D-1 Normalisation

Extract from unstructured input: `policy_number`, `claimant_name`, `incident_date`, `incident_description`, `damage_category`, `estimated_amount`, `contact_info`.

| Condition | Action |
|-----------|--------|
| No policy number extractable or confidence < 0.85 | Flag `CONFIDENCE_LOW`; `POLICY_FAILED`, escalate with raw input |
| No damage category extractable or category confidence < 0.85 | `damage_category = UNCLASSIFIED` when no candidate is usable; flag `CLASSIFICATION_UNCERTAIN`, transition to `CLASSIFICATION_HELD`, escalate with raw input and candidate categories for specialist confirmation |
| `incident_description` > 5,000 characters | Truncate at 5,000, flag `NOTES_TRUNCATED`, never fail intake |
| Any other required field missing or confidence < 0.85 | Set `REQUIRED_FIELDS_MISSING` and, when applicable, `CONFIDENCE_LOW`; transition to `INTAKE_HELD` for specialist verification |
| Technical parse/normalisation failure after 3 attempts | `QUARANTINED`, daily review |

**Required fields:** `policy_number`, `claimant_name`, `incident_date`, `damage_category`.

**Extraction confidence (structural, not model-judged):**

web form field = 1.0;
regex match on known pattern = 0.95;
LLM extraction with single candidate = 0.85;
LLM extraction with multiple candidates = 0.70;
no extraction = 0.0.

Confidence < 0.85 on any required field → escalate to relevant hold state.
When multiple required fields are below threshold, escalate to single INTAKE_HELD state with all low-confidence fields listed in payload. Exception: if damage_category specifically is low-confidence, use CLASSIFICATION_HELD regardless of other field confidence.
Confidence scores are assigned to individual field.
Confidence scores are deterministic from extraction method, not model self-assessment.

### D-2 Policy Lookup

Resolve `policy_number` against legacy Policy Administration System (SOAP).

| Condition | Action |
|-----------|--------|
| Exact match in PAS `GetPolicyDetails` | Proceed, retrieve coverage details, deductibles, exclusions, 36-month claims history |
| Exact match fails → PAS `SearchPolicies` returns exactly one candidate with similarity score ≥ 0.90 | Proceed with `POLICY_FUZZY` flag |
| Exact match fails → PAS `SearchPolicies` returns zero candidates with similarity score ≥ 0.90 | `POLICY_FAILED`, escalate |
| Exact match fails → PAS `SearchPolicies` returns two or more candidates with similarity score ≥ 0.90 | `POLICY_FAILED`, escalate with all candidates for disambiguation |
| PAS unavailable (timeout > 10s after 3 retries) | `POLICY_FAILED`, escalate with `SYSTEM_UNAVAILABLE` reason; claim enters manual queue |
| Policy not found in PAS | `POLICY_FAILED`, escalate; may be invalid policy number or data entry error |

**Clearance:** `POLICY_FAILED` clears when a specialist supplies or corrects the policy identifier. Resume at `NORMALISED`, repeat required-field validation and policy lookup, and enter `POLICY_VERIFIED` only after a successful PAS response.

**Claims history retrieval:** Pull all claims on this policy in past 36 months. If >2 claims exist, flag `PRIOR_CLAIMS`. History is included in evidence payload for all escalations.

### D-3 Coverage Validation

Compare `damage_category` against policy coverage terms using configuration-driven rules.

**Coverage validation logic:**

1. Load `config/coverage-rules.json` → `auto_confirmable_categories[]` and `exclusion_keywords{}`
2. If `damage_category` NOT in `auto_confirmable_categories` → `COVERAGE_AMBIGUOUS`
3. If `damage_category` in `auto_confirmable_categories`:
   - Check `exclusion_keywords[damage_category]` against `incident_description`
   - Any keyword match → `COVERAGE_AMBIGUOUS` with `COVERAGE_EXCLUSION` flag
   - No keyword match AND policy active → `COVERAGE_CONFIRMED`
4. Policy not active (lapsed, grace period, cancelled) → `COVERAGE_AMBIGUOUS`

**Rule:** `COVERAGE_CONFIRMED` is reachable only for damage categories in `config/coverage-rules.json` → `auto_confirmable_categories[]`, and only when: (1) policy is active, (2) damage category is covered on the policy, and (3) no exclusion keywords match the incident description. For every other damage category — those not in the auto-confirmable list — the agent immediately escalates to `COVERAGE_AMBIGUOUS`. 

**Agent never confirms coverage for categories not in config.**
**Agent never denies coverage.**

Default config ships with 4 categories: WATER_DAMAGE, AUTO_COLLISION, FIRE_DAMAGE, THEFT_BURGLARY.
Adding categories requires Underwriting sign-off and exclusion keyword mapping.

### D-4 Severity Classification

**Estimated amount thresholds:**

| Estimated Amount | Default Severity |
|------------------|------------------|
| < $1,000 | LOW |
| $1,000 – $5,000 | MEDIUM |
| >$5,000 | HIGH |

**Severity escalation triggers (configuration-driven):**

| Condition | Severity | Rule Source |
|-----------|----------|-------------|
| `estimated_amount < $1,000` AND no escalation keywords | LOW | Amount threshold |
| `estimated_amount $1,000–$5,000` AND no escalation keywords | MEDIUM | Amount threshold |
| `estimated_amount > $5,000` | HIGH candidate | Amount threshold |
| Any keyword from `config/keywords-severity.json` → `injury` | HIGH candidate | Config file |
| Any keyword from `config/keywords-severity.json` → `fatality` | HIGH candidate | Config file |
| Any keyword from `config/keywords-severity.json` → `liability` | HIGH candidate | Config file |
| `damage_category` in [BODILY_INJURY, PROPERTY_DAMAGE_LIABILITY] | HIGH candidate | Category rule |
| `estimated_amount` missing or null AND `damage_category` in [AUTO_GLASS, AUTO_VANDALISM, TOWING] | LOW | Category default rule (minor damage) |
| `estimated_amount` missing or null AND `damage_category` in [THEFT_BURGLARY, VANDALISM_PROPERTY, WIND_HAIL, EQUIPMENT_BREAKDOWN] | MEDIUM | Category default rule (moderate damage) |
| `estimated_amount` missing or null AND `damage_category` in [AUTO_COLLISION, WATER_DAMAGE, FIRE_DAMAGE, FLOOD, HURRICANE, TORNADO] | ESCALATE (`ESCALATED_SEVERITY`) | High-variance category without amount requires specialist confirmation |
| `estimated_amount` missing or null AND `damage_category` not covered by defaults | ESCALATE (`ESCALATED_SEVERITY`) | Cannot classify without amount |

Keyword matching is case-insensitive, whole-word only (bounded by whitespace or punctuation). Stemming is not applied. Negation detection is not applied — 'no injury' still matches 'injury' and escalates.

**No sentiment analysis. No LLM judgment on severity.** 
Keywords match or they don't. Explicit amount exists or category default table applies. 
Agent never infers severity from arbitrary narrative tone.

**The agent can never assign HIGH finally — only propose (Deliverable 2 #7).** Every HIGH candidate is escalated with evidence payload; specialist confirms before expedited handling triggers.
After specialist confirmation, record the confirmed severity and resume at `CLASSIFIED`; only then run duplicate detection. A confirmed HIGH claim proceeds through `DEDUP_CLEAR` to `ROUTING_HELD` for specialist adjuster selection.

### D-5 Duplicate Detection

Runs after D-4 (severity known).

**Candidate definition:** Same `policy_id` + same `damage_category` + same `incident_date` + open claim created strictly less than 72 hours ago (< 72h, not ≤ 72h). A claim created at exactly 72:00:00.000 ago is NOT a duplicate candidate.

**"Open claim" definition:** An open claim is either:
- A CRM claim record (created after ROUTED transition) that has not been closed, cancelled, denied, or merged — i.e., any active claim record in the CRM system
- A local reservation `{policy_id, damage_category, incident_date, source_report_id, status: PENDING, created_at, expires_at}` created by this agent and not yet converted to a CRM record or cancelled
- An open CRM claim has status in [CREATED, ASSIGNED, IN_PROGRESS, PENDING_INFO]. Claims with status [CLOSED, DENIED, MERGED, CANCELLED] are not open.

Reservations count as open for all D-5 decisions until they transition to a CRM record or are cancelled/expired. (CRM claim statuses are owned by the CRM system; this spec defines when claims are created but not the full CRM lifecycle.)

| Condition | Action |
|-----------|--------|
| Exact match (same policy, same date, same category, same contact channel, within 72h) | `DUPLICATE_HELD`, append new evidence to existing claim escalate for specialist decision |
| Candidate match but different channel or minor date variance | `DUPLICATE_HELD`, escalate with field-by-field diff for specialist decision |
| No candidates | `DEDUP_CLEAR`, proceed |

**Reservation & Deadlock Prevention:** A report that passes D-5 as a new claim writes a reservation `{policy_id, damage_category, incident_date, source_report_id, status: PENDING, created_at: now(), expires_at: now() + 15_minutes}` to the local claims record before routing. A reservation counts as an open claim for every later D-5 decision until it becomes a CRM record, is cancelled, or its TTL expires (15 minutes). If a processing pipeline crashes before completing CRM write, the reservation automatically expires after 15 minutes, preventing permanent duplicate deadlocks. A background sweeper marks expired PENDING reservations as `ABORTED`. Two reports for the same incident produce one reservation and one `DUPLICATE_HELD`.

**Concurrency:** D-5 decision and reservation write are one atomic step under a short per-policy lock (Redis distributed lock with 5-second TTL); lock is released immediately after reservation write — never held while waiting for specialist decision or CRM write.

### D-6 Adjuster Routing (LOW/MEDIUM)

**Routing algorithm:**
1. Load `config/routing-rules.json` → `skill_requirements{}`, `weights{}`, `workload_threshold`
2. For each adjuster, calculate composite score:
   - Skill match (weight 0.30): Does adjuster have required certifications for `damage_category`?
   - Jurisdiction match (weight 0.25): Does adjuster hold license in claimant's state?
   - Workload balance (weight 0.25): Current open claims < threshold (default 35)?
   - Availability (weight 0.15): Not on PTO, not on leave, shift active?
   - Geographic proximity (weight 0.05): For field claims, is adjuster in same region?
3. Select highest-scoring qualifying adjuster; tiebreak by lowest adjuster ID

**Routing decision:**

| Condition | Action |
|-----------|--------|
| Multiple adjusters qualify | Select highest composite score |
| Two adjusters tie on composite score | Select adjuster with fewer open claims |
| Two adjusters tie on composite score AND open claims | Select adjuster with lowest adjuster ID (deterministic) |
| Exactly one adjuster qualifies | Assign |
| No adjuster qualifies on skill, jurisdiction, or availability | `ROUTING_FAILED`, escalate with reason (which constraint failed) and claim details; specialist assignment transitions to `ROUTED` |
| HIGH severity | Never auto-route; after duplicate clearance transition to `ROUTING_HELD`, include top 3 candidates for specialist selection; selection transitions to `ROUTED` |

**Scoring rules**
skill_match: 1.0 if all required certs present, else 0.0
jurisdiction_match: 1.0 if licensed in state, else 0.0
workload_balance: 1.0 if open_claims < threshold, else 0.0
availability: 1.0 if not on PTO and shift active, else 0.0
geographic_proximity: 1.0 if same region, 0.5 if adjacent, 0.0 otherwise
composite = (skill × 0.30) + (jurisdiction × 0.25) + (workload × 0.25) + (availability × 0.15) + (proximity × 0.05)

**Routing configuration:** `config/routing-rules.json`

```json
{
  "skill_requirements": {
    "AUTO_COLLISION": ["AUTO_DAMAGE"],
    "AUTO_COLLISION_HIGH": ["AUTO_DAMAGE", "AUTO_TOTAL_LOSS"],
    "AUTO_THEFT": ["AUTO_DAMAGE"],
    "AUTO_GLASS": ["AUTO_DAMAGE"],
    "AUTO_COMPREHENSIVE": ["AUTO_DAMAGE"],
    "WATER_DAMAGE": ["PROPERTY_DAMAGE", "WATER_MITIGATION"],
    "FIRE_DAMAGE": ["PROPERTY_DAMAGE"],
    "WIND_HAIL": ["PROPERTY_DAMAGE"],
    "THEFT_BURGLARY": ["PROPERTY_DAMAGE", "THEFT_INVESTIGATION"],
    "VANDALISM_PROPERTY": ["PROPERTY_DAMAGE"],
    "BODILY_INJURY": ["LIABILITY_CLAIMS", "BODILY_INJURY"],
    "PROPERTY_DAMAGE_LIABILITY": ["LIABILITY_CLAIMS"],
    "PERSONAL_INJURY": ["LIABILITY_CLAIMS"]
  },
  "weights": {
    "skill_match": 0.30,
    "jurisdiction_match": 0.25,
    "workload_balance": 0.25,
    "availability": 0.15,
    "geographic_proximity": 0.05
  },
  "workload_threshold": 35
}
```

Agent applies routing algorithm using config values.
Spec defines algorithm, not data.
Owned by: Claims Ops + Engineering

### D-7 Acknowledgment Generation (LOW/MEDIUM)

**Acknowledgment generation:**

1. Load `config/templates-email.json`
2. Match template by: `damage_category_family` + `severity` → `template_id`
3. Populate `required_fields` from `FNOLReport`
4. If any `required_field` missing → fail generation, escalate
5. Populate 'recipient_email' from PAS
6. Queue for send (LOW/MEDIUM) or hold for approval (HIGH)

**Template contract (required in every template):**
- `claimant_name`, `claim_id`, `adjuster_name`, `adjuster_contact`
- `expected_contact_hours` (derived from severity: config maps severity → hours; default LOW = 48h, MEDIUM = 24h)
- `next_steps` (template-defined per damage category)
- `missing_information_requests` (if any, from D-1)

Template content, tone guidance, and legal approval are configuration, not specification.

**Constraints:**
- Agent selects template from config; never free-generates or deviates from approved template text

**LOW/MEDIUM acknowledgment flow:**
- After routing (ROUTED state), ack payload is written to local durable queue immediately.
- Background job POSTs to CRM `POST /api/v1/communications` with idempotency key `source_report_id + "_ack_send"`.
- On CRM success (201 or 200) → claim transitions to `ACK_SENT`.
- On CRM failure (timeout, 5xx) → claim remains `ROUTED`, retry with backoff.
- **State meaning:** `ROUTED` for LOW/MEDIUM = "claim routed to adjuster, ack payload queued and pending CRM send confirmation."
- If send fails after retries, escalate to specialist with `AGENT_ERROR`; ack payload preserved for manual send.

**HIGH/injury/fatality acknowledgment flow:**
- After routing (ROUTED state), ack payload is written to specialist review queue.
- Specialist reviews draft, optionally edits (within scope defined in template), and explicitly approves.
- **State meaning:** `ACK_HELD` = "ack drafted and held pending specialist approval."
- After specialist approval, CRM send proceeds. On CRM success → claim transitions to `ACK_SENT`.
- Unapproved drafts remain in `ACK_HELD`; specialist may revise and re-approve.

**All acknowledgments:**
- Logged to DMS with approval status and approver ID
- Never sent before specialist approval (HIGH) or successful CRM POST (LOW/MEDIUM)

---

## Escalation triggers & payloads

| Trigger | To | Payload | SLA |
|---------|-----|---------|-----|
| `CLASSIFICATION_HELD` | Specialist queue | `{report_id, raw_input, extracted_fields, candidate_categories[], confidence_scores}` | Receipt + 2h |
| `INTAKE_HELD` | Specialist queue | `{report_id, raw_input, extracted_fields, missing_fields[], confidence_scores}` | Receipt + 2h |
| HIGH candidate | Specialist queue | `{report_id, policy_id, claimant_name, damage_category, severity_proposed, triggers_crossed, flags[], evidence[], claims_history_36m, sla_deadline}` | Receipt + 2h |
| `COVERAGE_AMBIGUOUS` or `COVERAGE_EXCLUSION` | Specialist queue | `{report_id, policy_id, damage_category, incident_description, policy_terms, exclusion_language, coverage_status}` | Receipt + 2h |
| `COVERAGE_DENIED` (specialist-confirmed denial) | Denial workflow owner (Legal/Underwriting) | `{report_id, policy_id, claimant_name, damage_category, incident_description, denial_reason, policy_exclusion_language, specialist_id, timestamp}` | Immediate |
| `POLICY_FAILED` | Specialist queue | `{report_id, raw_input, extraction_attempts[], confidence_scores, candidate_policies[]}` | Receipt + 2h |
| `DUPLICATE_HELD` | Specialist queue (batched) | `{new_report, existing_claim, field_by_field_diff}` | Receipt + 2h |
| `ROUTING_HELD` or `ROUTING_FAILED` unresolved > 90 min | Supervisor decision required | `{report_id, current_state, state_entry_time, reason, specialist_assigned}` — specialist must select adjuster or abandon. If abandoned, cancel source report's reservation. | Immediate |
| Any other nonterminal hold state unresolved > 2h (SLA breach) | Supervisor alert | `{report_id, current_state, state_entry_time, escalation_payload_summary, hold_duration_minutes}` | Immediate |
| No specialist ACK on HIGH within 30 min | Supervisor alert | Same payload + elapsed time | Immediate |

**The specialist queue is independent of CRM availability.** A CRM outage never delays escalation of HIGH claims.

---

## Integration contracts

### CRM System (Modern, REST)

**Create claim:** `POST /api/v1/claims`
- Auth: OAuth2 client-credentials, token from secrets manager (`CRM_CLIENT_SECRET`), never logged
- Request: `{policy_id, claimant_name, incident_date, damage_category, severity, adjuster_id, evidence_refs[], source_report_id}`
- `source_report_id` is idempotency key: repeated POST with same key returns 200 and existing `claim_id`
- 201 → `{claim_id, status}`
- 409 duplicate → route to D-6 as duplicate candidate
- 422 validation error → do not retry, escalate to specialist
- Timeout: 8s
- Retry: 3, backoff 5/8/10s; 429 per `Retry-After`
- Rate limit: 100 req/min
- Fallback: if down > 5 min, queue writes locally (durable) and alert desk; escalations continue via specialist queue

**Get adjuster workload:** `GET /api/v1/adjusters/{id}/workload`
- Returns: `{adjuster_id, open_claims, certifications[], licensed_states[], availability_status}`
- Timeout: 5s
- Cache: 60 seconds (workload changes slowly)

**Send acknowledgment:** `POST /api/v1/communications`
- Request: `{claim_id, recipient_email, template_id, field_values{}, channel, idempotency_key}`
- **Idempotency:** `idempotency_key` = `source_report_id + "_ack_send"` (derived from source FNOL report). Repeated POST with same key returns 200 and existing `communication_id` without sending duplicate email. Enables safe retry on timeout or AGENT_ERROR.
- 201 → `{communication_id, sent_at}`; 200 (idempotent replay) → `{communication_id, sent_at}` (existing record, no send)
- Logged to DMS automatically via CRM integration
- **Queue behavior:** For LOW/MEDIUM claims, immediately after ROUTED, ack payload is queued for send: **always locally first** (durable, idempotent by `source_report_id + "_ack_send"`), then background job attempts CRM POST. If CRM available and POST succeeds (201 or 200), claim transitions to `ACK_SENT` and payload removed from local queue. If CRM unavailable or POST fails, payload remains queued; on CRM recovery, retry in FIFO order using same idempotency key (safe replay, no duplicates). If retries exhausted, escalate to specialist with `AGENT_ERROR` and durable ack payload preserved.

### Specialist Queue (REST Service)
- **Endpoint:** `POST /api/v1/escalations`
- **Auth:** OAuth2 client-credentials bearer token
- **Request:** `{report_id: UUID, queue_type: string, priority: "NORMAL"|"EXPEDITED", sla_deadline: ISO8601, payload: object, idempotency_key: string}`
- **Queue Types:** `CLASSIFICATION_HELD`, `INTAKE_HELD`, `POLICY_FAILED`, `COVERAGE_AMBIGUOUS`, `ESCALATED_SEVERITY`, `DUPLICATE_HELD`, `ROUTING_HELD`, `ROUTING_FAILED`, `ACK_HELD`
- **Response (201 Created):** `{task_id: string, enqueued_at: ISO8601, status: "PENDING_SPECIALIST"}`
- **Resolution Webhook / Polling:** `GET /api/v1/escalations/{task_id}` → `{task_id, status: "RESOLVED"|"ABANDONED", specialist_id: string, resolution: object, resolved_at: ISO8601}`
- **Availability SLA:** 99.9% uptime, < 500ms p95 enqueue latency
- **Fallback if unavailable:** Write to local durable `escalation_fallback` table; background job retries every 60s with exponential backoff.

### Policy Administration System (Legacy, SOAP)

**Get policy:** `POST /PolicyService.asmx` with `GetPolicyDetails` operation
- Auth: WS-Security UsernameToken, credentials in secrets manager
- Request: `<GetPolicyDetails><PolicyNumber>{policy_number}</PolicyNumber></GetPolicyDetails>`
- Response: XML `<Policy><PolicyNumber/><Status/><EffectiveDate/><ExpirationDate/><Coverages><Coverage><Type/><Limit/><Deductible/><Exclusions/></Coverage></Coverages><ClaimsHistory><Claim/></ClaimsHistory></Policy>`
- Timeout: 10s (measured p95 is slow)
- Retry: 3 with 5/8/10s backoff
- Fallback: `POLICY_FAILED`, escalate with `SYSTEM_UNAVAILABLE`; **never auto-classify without policy verification**
- Known behavior: SOAP fault on unknown policy number treated as "no match", not error

**Fuzzy match:** When exact match fails, agent calls `SearchPolicies` operation with partial/malformed number
- Endpoint: `POST /PolicyService.asmx` with SOAPAction `SearchPolicies`
- Request: `<SearchPolicies><SearchString>{partial_or_malformed_number}</SearchString><MaxResults>5</MaxResults></SearchPolicies>`
- Response: XML `<SearchPoliciesResponse><Candidates><Candidate><PolicyNumber>{candidate_number}</PolicyNumber><SimilarityScore>0.92</SimilarityScore><PolicyholderName>{name}</PolicyholderName></Candidate></Candidates></SearchPoliciesResponse>`
- Match Score: Float between 0.0 and 1.0 (Levenshtein distance & n-gram index similarity score computed by PAS)
- Only proceed if exactly one candidate has `SimilarityScore` ≥ 0.90 (flag `POLICY_FUZZY`); zero or ≥2 candidates escalate to `POLICY_FAILED`

### Document Management System (REST)

**Store evidence:** `POST /api/v1/documents`
- Request: multipart form with `{claim_id, document_type, file, upload_id}`
- **Idempotency:** `upload_id` = client-generated identifier (e.g., UUID or `source_report_id + "_" + document_hash`). Repeated POST with same `upload_id` returns 200 and existing `document_id` without re-storing the file. Prevents duplicate evidence records on timeout/retry.
- 201 (new upload) → `{document_id, storage_url}`; 200 (idempotent replay) → `{document_id, storage_url}` (existing record)
- Timeout: 30s (large files)
- Retry: 3, backoff 5/8/10s (safe to retry with idempotency key)
- All FNOL attachments, photos, and agent evidence payloads stored here

**Retrieve document:** `GET /api/v1/documents/{id}`
- Used to attach evidence to escalation payloads

### LLM Extraction Service (Internal or External)

**Extract fields:** `POST /api/v1/extract`
- Request: `{source_type: EMAIL|PHONE|WEB, raw_input: string, extraction_schema: string}`
- Response: `{fields: {field_name: {value: string, candidates: string[], extraction_method: string}}, raw_input_hash: string}`
- `extraction_method` returns: `REGEX_MATCH` | `SINGLE_EXTRACTION` | `MULTIPLE_CANDIDATES` | `NO_EXTRACTION`
- Timeout: 30s
- Retry: 2, backoff 5/10s
- Fallback: `INTAKE_HELD` with raw input preserved

**Configuration file:** `config/extraction-schema.json`
- Defines required fields, regex patterns for known formats, field-specific instructions
- Owned by: Engineering + Claims Ops
- Hot-reload: Yes

Agent does not specify prompts, model selection, or extraction logic. 
LLM service is a black box that returns structured extractions with method metadata.
Agent applies confidence rules (Section D-1) based on `extraction_method` returned.
Delete from spec: All references to "LLM sentiment analysis," "LLM context analysis," "model-generated." Replace with explicit escalation rules.

### Integration Examples (Minimal)

**CRM Create Claim Request:**
```json
POST /api/v1/claims
Content-Type: application/json
Authorization: Bearer {oauth_token}

{
  "policy_id": "HO-2847561",
  "claimant_name": "John Smith",
  "incident_date": "2024-01-15",
  "damage_category": "AUTO_COLLISION",
  "severity": "LOW",
  "adjuster_id": "ADJ-1234",
  "source_report_id": "RPT-UUID-HERE",
  "evidence_refs": ["DOC-001", "DOC-002"]
}
```

**CRM Create Claim Response (201):**
```json
{
  "claim_id": "CLM-9876543",
  "status": "ROUTED"
}
```

**PAS Policy Lookup Request:**
```xml
POST /PolicyService.asmx
Content-Type: text/xml
SOAPAction: "GetPolicyDetails"

<soap:Envelope>
  <soap:Header>
    <wsse:Security>
      <wsse:UsernameToken>
        <wsse:Username>{username}</wsse:Username>
        <wsse:Password>{password}</wsse:Password>
      </wsse:UsernameToken>
    </wsse:Security>
  </soap:Header>
  <soap:Body>
    <GetPolicyDetails>
      <PolicyNumber>HO-2847561</PolicyNumber>
    </GetPolicyDetails>
  </soap:Body>
</soap:Envelope>
```

**PAS Policy Lookup Response (200):**
```xml
<soap:Envelope>
  <soap:Body>
    <GetPolicyDetailsResponse>
      <Policy>
        <PolicyNumber>HO-2847561</PolicyNumber>
        <Status>ACTIVE</Status>
        <EffectiveDate>2023-01-01</EffectiveDate>
        <ExpirationDate>2024-12-31</ExpirationDate>
        <Coverages>
          <Coverage>
            <Type>AUTO_COLLISION</Type>
            <Limit>50000</Limit>
            <Deductible>500</Deductible>
          </Coverage>
        </Coverages>
      </Policy>
    </GetPolicyDetailsResponse>
  </soap:Body>
</soap:Envelope>
```

Full schemas: `schemas/crm-api.json`, `schemas/pas-wsdl.xml` (external to spec).

---

## Error handling

| Error | Action |
|-------|--------|
| Unhandled exception during classification | Report parks in last good state, specialist queue entry `AGENT_ERROR` with stack reference; report is never lost and never silently completed |
| Poison input (report fails normalisation 3×) | `QUARANTINED`, daily review; does not block stream |
| All LLM outputs validated against enums before use | Out-of-enum → treat as `UNCLASSIFIED` (D-1 path) |
| PAS timeout after retries | `POLICY_FAILED` with `SYSTEM_UNAVAILABLE`; claim enters manual queue with full raw input preserved |
| CRM unavailable (general outage) | **D-6 routing:** Continue using cached workload data (≤60s old; workload endpoint cached by design). **Claim creation + ack sending:** Queue writes locally (durable); resume on CRM recovery. Continue escalations via specialist queue. Alert ops if down > 5 min. |
| CRM ack send failure (after retries) | Record `AGENT_ERROR` with ack payload preserved. Claim remains `ROUTED` until send succeeds or specialist intervention. Retry automatically on CRM recovery; if exhausted, escalate to specialist with durable ack for manual send. |
| Document upload timeout/failure | Retry using `upload_id` idempotency key (3 retries, backoff 5/8/10s). Safe to retry without creating duplicate records. If exhausted, escalate with `SYSTEM_UNAVAILABLE`; evidence preserved locally pending DMS recovery. |
| Adjuster workload cache stale (unavailable > 60s, no fresh fetch possible) | Escalate to `ROUTING_FAILED` with reason; specialist assigns adjuster. Prevents routing on data > 5 min old. |

---

## Worked examples

### Example 1: Email, routine auto claim, happy path

**Input:** Email from john.smith@email.com: *"Hi, I was in a minor fender bender on 10/10/2026 in the parking lot at Walmart. The other driver backed into my car. Minor dent on rear bumper with about $500 for the dent repair. Policy number HO-2847561. Please let me know next steps."*

**Processing:**
- D-1: Extract `policy_number = HO-2847561`, `claimant_name = John Smith`, `incident_date = 10/10/2026`, `damage_category = AUTO_COLLISION`, `estimated_amount = 500` (explicitly stated in narrative: "about $500 for the dent repair")
- D-2: Exact match in PAS → policy active, auto collision covered, $500 deductible, 0 prior claims
- D-3: Coverage confirmed, no exclusions detected
- D-4: amount = $500 (< $1,000 threshold, no injury/fatality/liability keywords) → LOW severity
- D-5: No open claims on this policy → DEDUP_CLEAR
- D-6: Route to auto adjuster in claimant's state with lowest workload → assigned to Sarah Chen
- D-7: Send `auto_minor_ack` template with claim number, Sarah Chen's contact, 48h expected contact

**Output:** Claim created, acknowledgment sent, total processing time ~45 seconds. No specialist involvement.

### Example 2: Phone transcript, water damage with exclusion trigger

**Input:** Phone transcript: *"Yeah so I came home from our two-week vacation and the whole basement is flooded. Looks like a pipe burst while we were gone. There's water everywhere, the floors are warped, I think there's mold starting to grow. This is going to be expensive. My policy number is HM-9923847."*

**Processing:**
- D-1: Extract `policy_number = HM-9923847`, `damage_category = WATER_DAMAGE`, `estimated_amount = null` ("expensive" suggests significant), `incident_date` = unclear (discovered today, occurred during 2-week absence)
- D-2: Exact match in PAS → policy active, water damage covered, $1,000 deductible, $10K mold sublimit
- D-3: "Mold" detected → flag `COVERAGE_SUBLIMIT`; "two-week vacation" may trigger vacancy exclusion on some policies → flag `COVERAGE_EXCLUSION` (mandatory review)
- D-4: No amount stated but "whole basement flooded" + "floors warped" + mold → severity MEDIUM minimum; escalate for review
- **Result:** `COVERAGE_EXCLUSION` flag triggers mandatory review → `COVERAGE_AMBIGUOUS`

**Output:** Escalated to specialist with payload: incident description, vacancy exclusion language from policy, mold sublimit details. Specialist reviews, confirms vacancy clause does not apply (< 30 day absence), clears for routing. Claim proceeds as MEDIUM.

### Example 3: Web form, HIGH severity with injury

**Input:** Web form submission:
```json
{
  "policy_number": "AU-5567123",
  "claimant_name": "Maria Garcia",
  "incident_date": "2024-01-15",
  "incident_description": "Car accident on Highway 101. Other driver ran red light and hit my passenger side. My daughter was in the car and was taken to the hospital by ambulance. She has a broken arm. The car is totaled.",
  "damage_type": "AUTO_COLLISION",
  "estimated_amount": 35000
}
```

**Processing:**
- D-1: All fields present, `damage_category = AUTO_COLLISION`, `estimated_amount = 35000`
- D-2: Exact match in PAS → policy active, collision covered, liability covered
- D-3: Coverage confirmed
- D-4: $35K → HIGH by amount; "hospital", "ambulance", "broken arm" → injury keywords → HIGH override
- D-5: No duplicates
- **Result:** HIGH candidate → `ESCALATED_SEVERITY`

**Output:** Escalated to specialist with full evidence payload, 30-min supervisor alert if no ACK. Specialist confirms HIGH, selects senior adjuster with bodily injury certification, reviews and approves acknowledgment draft (empathetic tone, immediate contact promise). Acknowledgment sent after specialist approval.

### Example 4: Duplicate submission detection

**Input:** Web form at 2:15 PM for policy AU-3341256, water damage, incident date 2024-01-14.

**Context:** Same policy submitted email FNOL at 1:30 PM for water damage, incident date 2024-01-14. First claim currently in adjuster queue, not yet contacted.

**Processing:**
- D-1 through D-5: Normal processing
- D-5: Candidate found — same policy, same category, incident date match, open claim < 72h
- Different channel (web vs email) → not exact match → `DUPLICATE_HELD`

**Output:** Escalated to specialist with field-by-field diff showing both submissions. Specialist confirms duplicate (claimant resubmitted after no acknowledgment — first claim breached SLA). Specialist merges → second submission evidence appended to first claim, single acknowledgment sent with apology for delay.

---

## Appendix A: Configuration Files Reference

Configuration content is external to this spec and owned by domain teams.
Schema definitions are in the `schemas/` directory.

| File | Contents | Owner | Update Cadence |
|------|----------|-------|----------------|
| `config/keywords-severity.json` | Injury, fatality, liability keyword arrays | Underwriting | Quarterly |
| `config/keywords-exclusions.json` | Exclusion keywords by damage category | Underwriting | Semi-annual |
| `config/routing-rules.json` | Skill requirements, routing weights | Claims Ops | Quarterly |
| `config/templates-email.json` | Email acknowledgment templates | Communications + Legal | As needed (requires legal approval) |
| `config/extraction-schema.json` | Field extraction rules, patterns | Engineering | Monthly |
| `config/coverage-rules.json` | Auto-confirmable categories, sublimit rules | Underwriting | Semi-annual |

Spec does not define configuration content. Configuration files are validated before deployment.

---

### A-5: Specialist Queue SLA & Escalation Payload Templates

**All escalation payloads include:**
- `report_id` (UUID)
- `policy_id` (or note if unresolved)
- `claimant_name`, `incident_date`, `damage_category`
- `incident_description` (raw + extracted)
- `confidence_scores{}` (all extracted fields)
- `flags[]` (all set flags: CONFIDENCE_LOW, COVERAGE_SUBLIMIT, etc.)
- `evidence[]` (attached documents, photos)
- `sla_deadline` (ISO 8601 UTC timestamp for 2h SLA from receipt)
- Trigger-specific fields (e.g., candidate_categories for CLASSIFICATION_HELD, exclusion_language for COVERAGE_AMBIGUOUS)

**Payload delivery:** Independent queue (not blocked by CRM availability). Specialist queue ingests in FIFO order; no reordering by severity or age.

---

## Appendix B — Marked Assumptions

The following assumptions anchor the design. Each assumption is explained in detail in Deliverable 5 (assumptions-unknowns.md).

| ID | Assumption | Validation Ref | Priority |
|----|------------|----------------|----------|
| A-1 | PAS SOAP endpoint returns policy status accurately (not stale) | U-1 | Critical |
| A-2 | Adjuster certifications in CRM are current and complete | U-2 | High |
| A-3 | CRM treats `source_report_id` as idempotency key (verify in sandbox) | U-3 | Critical |
| A-4 | PAS response time p95 < 10 seconds under normal load | U-4 | Critical |
| A-5 | Adjuster workload endpoint reflects real-time open claim count | U-5 | High |
| A-6 | Mold sublimit and vacancy exclusion language is consistent across policy types | U-6 | High |
| A-7 | Phone transcripts arrive within 5 minutes of call completion | U-7 | Medium |
| A-8 | Specialist queue is CRM feature that has associated SLA & prioritization (FIFO, severity, deadline, surge handling) | U-16 | High |
| A-9 | Concurrent duplicate detection: first claim wins, second marked DUPLICATE_HELD | U-17 | High |
| A-10 | Specialist can edit draft acknowledgments within defined scope (fields/tone/free-form) | U-18 | Medium |
| A-11 | Evidence versioning: immutability rules, retention period, deletion rules | U-19 | Medium |
| A-12 | Adjuster PTO data source (real-time sync vs. batch vs. manual) and freshness | U-20 | High |
| A-13 | Feedback loop for model improvement: triggers, capture method, action thresholds | U-21 | Medium |
| A-14 | Idempotency key lifetime: forever, claim lifetime, or 30 days | U-22 | High |


# Deliverable 4 — Validation Design

Validation answers two questions: **"does it work?"** (happy path + edges + failure modes) and **"how would we know when it's wrong and nobody complained?"** (quiet failure).

---

## 1. Happy path (end-to-end)

**Email FNOL, routine auto claim:**
Email with policy number HO-2847561, "minor fender bender yesterday, dent on rear bumper" → D-1: extract fields, damage_category=AUTO_COLLISION → D-2: exact PAS match, policy active → D-3: coverage confirmed, no exclusions → D-4: severity LOW → D-5: no duplicates → D-6: route to adjuster (workload-balanced by specialization) → D-7: send acknowledgment (idempotent: stored ack ID in database; replay sends same ID).

**Expected:** latency < 90s email receipt to ack send; audit log shows RECEIVED → NORMALISED → POLICY_VERIFIED → COVERAGE_CONFIRMED → CLASSIFIED → DEDUP_CLEAR → ROUTED → ACK_SENT; no specialist touch.

**State machine:** The routine path is `RECEIVED` → `NORMALISED` → `POLICY_VERIFIED` → `COVERAGE_CONFIRMED` → `CLASSIFIED` → `DEDUP_CLEAR` → `ROUTED` → `ACK_SENT`. Review states are holds, not dead ends: intake/classification holds return to `NORMALISED`; `POLICY_FAILED` retries validation and policy lookup; `COVERAGE_AMBIGUOUS` resolves to `COVERAGE_CONFIRMED` or `COVERAGE_DENIED`; severity review returns to `CLASSIFIED`; duplicate review resolves to `DEDUP_CLEAR` or `MERGED`; routing holds resolve to `ROUTED`. `COVERAGE_DENIED`, `MERGED`, `QUARANTINED`, and `ACK_SENT` are terminal.

---

## 2. Edge cases

| # | Case | Expected Outcome |
|---|---|---|
| E1 | No extractable policy number | `POLICY_FAILED` → specialist queue; after correction, resume at `NORMALISED` and retry lookup (D-2) |
| E2 | Required non-policy field confidence < 0.85 | Set `CONFIDENCE_LOW`; `INTAKE_HELD` → specialist verifies → resume at `NORMALISED` (D-1) |
| E3 | Damage type not in enum | Schema rejects → `CLASSIFICATION_HELD` → specialist confirms (D-1) |
| E4 | Duplicate check: same policy + same incident date + same category, existing open claim created < 72h ago (UTC) | Delta from existing claim `created_at` < 72h → `DUPLICATE_HELD`; ≥ 72h → process as new claim (D-5) |
| E5 | Two FNOLs arrive concurrently (same policy/date/category) | Atomic reservation prevents both becoming new claims: first reserves and continues; second becomes `DUPLICATE_HELD` for specialist merge/distinct decision. Release the short per-policy lock after reservation; do not hold it while waiting for a specialist or CRM (D-5) |
| E6 | Description > 5,000 characters | Truncate at 5,000, flag `NOTES_TRUNCATED`, continue processing (D-1) |
| E7 | Amount missing, description suggests major loss (e.g., "totaled") | Classify at least MEDIUM; if narrative makes severity uncertain, `ESCALATED_SEVERITY` → specialist confirms before proceeding (D-4) |
| E8 | Injury keyword present, but context is unclear (e.g., "no injury, minor dent") | Classify as HIGH severity candidate; specialist reviews to confirm/downgrade (D-4) |
| E9 | Policy in grace period or lapsed coverage | `COVERAGE_AMBIGUOUS` → specialist confirms coverage status (D-3) |
| E10 | No adjuster has required specialization or availability | `ROUTING_FAILED` → specialist manually assigns (D-6) |
| E11 | Boundary amounts: $999 / $1,000 / $4,999 / $5,000 / $5,001 | Classify as LOW / MEDIUM / MEDIUM / MEDIUM / HIGH respectively (D-4) |

---

## 3. Failure modes

| # | Failure | Behaviour | Recovery |
|---|---|---|---|
| F1 | PAS timeout (initial attempt plus 3 retries, 5/8/10s backoff) | After retries: `POLICY_FAILED` + `SYSTEM_UNAVAILABLE` → manual queue | Manual processing + retry on next PAS availability |
| F2 | CRM down > 5 min | Incoming claims queue in local database; escalations routed via independent backup queue; acks held in draft state | On CRM recovery: FIFO drain queued claims; ack draft state resumable from stored intent ID (idempotency) |
| F3 | LLM returns out-of-enum category | Schema validation rejects → `CLASSIFICATION_HELD` → specialist confirms | Alert team if malformed rate > 2%/day |
| F4 | Adjuster workload data stale (cache TTL > 10 min) | Use stale workload data with `WORKLOAD_STALE` flag; if no cache exists → `ROUTING_FAILED` | Specialist assigns; next workload refresh (10 min TTL) resets cache |
| F5 | Phone call transcript delayed > 30 min from receipt | Queue claim locally; process when transcript arrives; flag `TRANSCRIPT_DELAYED` for SLA tracking | Monitor for systematic delays; escalate claims flagged `TRANSCRIPT_DELAYED` to specialist for review |
| F6 | Specialist queue unavailable | Write to escalation_fallback table; background job retries every 60s | Alert ops if fallback depth > 10; manual processing until queue recovers |

---

## 4. Quiet-failure detection

Dangerous quiet failures: **under-severity** (agent classifies HIGH as MEDIUM or LOW), **missed exclusion** (agent auto-confirms despite exclusion applying), **wrong routing** (adjuster specialty mismatch or no follow-up), **swallowed duplicate** (two claims incorrectly merged).

**Four detectors:**

| Detector | Method | Alert threshold |
|----------|--------|-----------|
| **Weekly blind audit** | Stratified sample of 50 auto-processed claims (5–10 per channel; covers all severity tiers) re-triaged by specialist who cannot see agent decisions. Measure: exact severity tier agreement (agent's tier vs specialist's tier). | Severity agreement < 95% OR any claim agent scored ≤ MEDIUM that specialist scores HIGH → incident review; root-cause analysis required |
| **Outcome loop** | Auto-pull claims with: (a) customer complaint filed, (b) adjuster escalation/reassignment, or (c) coverage denial, within 30 days of agent decision. Specialist tags root cause manually: AGENT_MISS (agent error), DATA_QUALITY (bad input), or PROCESS_CORRECT (no error). | AGENT_MISS root-cause > 2% of weekly volume → incident review |
| **Distribution drift** | Daily snapshot vs 28-day rolling baseline: severity mix, auto-confirm rate, duplicate-hold rate, channel volume. | ±2σ for 3 consecutive days (not single outlier) → review; seasonal adjustments applied quarterly |
| **Override telemetry** | Every specialist change to agent-generated fields (severity, coverage decision, routing) is auto-labelled with field + change direction. | Override rate > 25% on any single field for 1 week → re-train or adjust threshold |

---

## 5. Pre-production gate

**Shadow mode (2 weeks):** Agent processes live stream in parallel; specialists work normally; outputs compared.

**Go-live requirements (measured in 2-week shadow mode):**

| Gate | Criteria |
|------|----------|
| Severity accuracy | ≥95% overall tier agreement AND zero HIGH→LOW/MEDIUM misclassifications. The 5% tolerance applies only to LOW↔MEDIUM disagreements and HIGH overclassification (agent HIGH, specialist MEDIUM/LOW) |
| Coverage accuracy | 100% agreement on auto-confirmed claims (zero coverage exclusions missed; zero tolerance for unauthorized auto-confirmation) |
| Routing accuracy | ≥ 95% agreement on adjuster specialization match |
| Duplicate detection | 0 false merges (zero claims incorrectly combined into one) |
| Latency | p95 < 90s from email receipt to ack sent (happy path only; E1–E10 excluded) |
| Idempotency | Stored intent ID allows safe replay of ack send without duplicate emails; verified in sandbox after CRM outage simulation |

**Rollout:** Web only (20%) → Web + Email (50%) → All channels (100%). Each phase 2 weeks.

**Rollback triggers:** Missed HIGH claim, SLA breach > baseline for 2 days, coverage error > 5%, any false merge.


# Deliverable 5 — Assumptions & Unknowns

Format per item: assumption/unknown → why design depends on it → what breaks if wrong → how to validate.
Marked Assumptions (A-1 through A-15) are available in agent-specification.md

Each assumption is explained in detail in the Technical Unknowns section below.

---

## Technical Unknowns — Detail & Validation (U-1 through U-23)

**U-1 — PAS policy status is real-time, not batch-loaded.** *(A-1)*
Coverage validation assumes PAS reflects current policy status (active, lapsed, cancelled).
*If wrong:* Agent confirms coverage on lapsed policy → claim proceeds → denial discovered late → claimant already acknowledged, E&O exposure.
*Validate:* Ask IT for PAS refresh cycle. Compare 100 policies against billing system. **[Flagged — blocks coverage auto-confirmation]**

---

**U-2 — Adjuster certifications in CRM are current.** *(A-2)*
Routing uses CRM `certifications[]` for skill matching (30% of routing score).
*If wrong:* Agent routes to adjuster with expired certification → reassignment required → 18% routing error persists.
*Validate:* Cross-check 50 adjusters against HR training records. **[Flagged]**

---

**U-3 — CRM treats `source_report_id` as idempotency key.** *(A-3)*
Outage recovery retries queued claims. Design assumes repeated POST returns existing claim, not duplicate.
*If wrong:* Queue drain after outage creates duplicate claims — worse than the outage itself.
*Validate:* Sandbox test with IT: send same payload twice, confirm second returns 200 + existing claim. **[Flagged — blocks outage recovery design]**

---

**U-4 — PAS response time p95 < 10 seconds.** *(A-4)*
Policy lookup is on critical path. Spec sets 10-second timeout with 3 retries.
*If wrong:* Most claims hit retry loops → 90-second happy path unreachable → SLA compliance fails.
*Validate:* Request PAS performance logs (p50, p95, p99) for past 90 days. **[Flagged — critical path]**

---

**U-5 — Adjuster workload endpoint is real-time.** *(A-5)*
Routing uses open claim count for load balancing (25% of routing score).
*If wrong:* Stale workload data → overloaded adjusters receive more claims → no improvement in response time.
*Validate:* Assign a claim, immediately query workload — does count increment? **[Flagged]**

---

**U-6 — Exclusion language is consistent across policy forms.** *(A-6)*
Coverage validation uses keyword tables for 4 damage categories. Assumes "flood", "vacancy" mean the same across HO-3, HO-5, DP-3, etc.
*If wrong:* Keyword table misses exclusions on some forms → agent auto-confirms coverage incorrectly.
*Validate:* Map exclusion language across 8-12 active policy forms. **[Flagged]**

---

**U-7 — Phone transcripts arrive within 5 minutes of call completion.** *(A-7)*
SLA clock starts at call completion. Agent cannot process until transcript arrives.
*If wrong (30+ minute delay):* Phone claims start with 30-minute handicap → SLA pressure on 25% of volume.
*Validate:* Measure delta between call end and transcript availability for 100 calls. **[Flagged]**

---

**U-8 — Is "18% routing error rate" actually measured?**
M-2 baseline comes from informal tallies. If true rate is 10%, automation benefit is overstated.
*Validate:* Blind re-review of 50 claims/week for 4 weeks before target agreement. **[Assumed]**

---

**U-9 — Duplicate submission rate.**
Spec estimates 20-30% of SLA-breached claims resubmit. Figure derived from benchmarks, not measured.
*If wrong:* Dedup logic over- or under-engineered.
*Validate:* Query CRM for same-policy, same-date claims within 72 hours over past 90 days. **[Assumed]**

---

**U-11 — API call budget is feasible within 90-second SLA.**
Happy path requires 6-10 API calls per claim:

| System | Calls per Claim | Timeout |
|--------|-----------------|---------|
| Policy lookup (PAS) | 1-2 (exact or fuzzy match) | 10s |
| Adjuster workload (CRM) | 3-5 (per candidate) | 5s |
| Create claim (CRM) | 1 | 8s |
| Send acknowledgment (CRM) | 1 | 5s |
| Store evidence (DMS) | 1+ (per attachment) | 30s |
| **Total** | **6-10 calls** | **5-30s each** |

*If wrong (retries needed):* Single PAS retry adds 10s → happy path stretches to 100s+ → 90-second target breached.
*Validate:* Load test integration layer with realistic payload mix. **[Assumed — feasible but tight]**

---

**U-12 — LLM costs are acceptable at scale.**
D-1 extraction requires LLM calls for unstructured input (D-4 severity is strictly rule and keyword-based).
Pragmatic estimate: $0.15–$0.30 per claim (see problem-statement.md Business Case).
*Validate:* Run 100-claim pilot, measure actual cost per extraction. **[Pilot measurement required]**

---

**U-13 — HITL volume allows 60% straight-through processing target.** *(A-13)*
Escalation rate depends on data quality and threshold tuning. Target: ≤ 40% escalation rate.

Escalation triggers (any one triggers escalation):
- HIGH severity candidate (D-4)
- Coverage ambiguity or exclusion flag (D-3)
- Policy lookup failure (D-2)
- Duplicate candidate (D-5)
- Required field missing or low-confidence (D-1)
- No eligible adjuster (D-6)

*Design dependency:* Escalation rate is the primary capacity lever. 
- At 40% escalation: 120 escalations/day ÷ 15 min/escalation = 30 hrs needed; 12 specialists × 8 hrs × 85% util = 81.6 hrs available → 51 hrs headroom (63%)
- At 50% escalation: 150 escalations/day ÷ 15 min/escalation = 37.5 hrs needed → SLA pressure, no headroom
- At 30% escalation: 90 escalations/day → 45+ hrs headroom, but may indicate under-detection (quality risk)

*If wrong (escalation rate >50% or <25%):* Capacity planning fails (too much HITL) or quality fails (too much STP, missed escalations).
*Validate:* Run shadow mode on 100+ claims. Measure actual escalation rate against each trigger. **[Flagged — capacity planning dependency]**
*Note:* Component rates (12% HIGH + 5% coverage + 3% policy, etc.) are operational telemetry, not design inputs. Measure empirically in pilot; spec does not decompose.

---

**U-14 — Coverage auto-confirmation applies to ~50% of claims.**
Spec assumes 4 damage categories (WATER_DAMAGE, AUTO_COLLISION, FIRE_DAMAGE, THEFT_BURGLARY) have complete exclusion tables and can auto-confirm.
*If wrong (categories cover only 30% of volume):* More claims escalate as COVERAGE_AMBIGUOUS → specialist bottleneck → M-4 target unreachable.
*Validate:* Query historical claims by damage category. Confirm top 4 categories = 50%+ of volume. **[Assumed]**

---

**U-15 — LOW/MEDIUM severity = ~70% of volume.**
Routing automation (FA) applies only to LOW/MEDIUM. HIGH requires specialist selection.
*If wrong (HIGH = 30%+):* 90+ claims/day need specialist routing → significant HITL load beyond coverage/severity review.
*Validate:* Query historical claims by estimated amount. Confirm <$5,000 = 70%+ of volume. **[Assumed]**

---

**U-16 — Specialist Queue SLA & Prioritization.** *(A-8)*
*Design dependency:* Queue discipline affects specialist workload distribution, SLA compliance, and surge handling.
*Key questions:*
- What SLA must an enqueued escalation meet to reach a specialist? (e.g., within 5 min of escalation?)
- How should escalations be prioritized? FIFO (fair, predictable) | By severity (HIGH first) | By SLA deadline (most urgent first) | By category (Underwriting priorities certain categories)
- Should HIGH claims or coverage denials jump the queue, or maintain FIFO?
- How should surge be handled? (e.g., weather event causing 200 escalations/hour)
- Should specialists see real-time queue depth, or just their assigned work?

*If wrong:* Specialist queue policy undefined → no SLA guarantee on escalation latency → claimants waiting unpredictably, compliance risk.
*Validate:* Confirm with Ops leadership, Claims leadership, Product. Test queue priority rules in shadow mode (100 claims). **[Flagged — SLA dependency]**

---

**U-17 — Concurrent Duplicate Detection (Per-Policy Lock).** *(A-9)*
*Design dependency:* Duplicate handling strategy affects false merge risk, specialist workload, and transaction consistency.
*Key questions:*
- When two identical claims arrive on the same policy/date/category simultaneously, what should happen? First one wins (creates reservation); second marked as DUPLICATE_HELD for specialist review | Both held until specialist manually reconciles | Both proceed as new claims (small window risk of duplicate merge)
- If the duplicate lock fails (e.g., system crash), what's the recovery? (Fail-safe: treat as new claim, duplicate detected later)

*If wrong:* Unclear behavior on concurrent submissions → duplicates either merged silently or escalated unpredictably → compliance & customer satisfaction risk.
*Validate:* Confirm with Claims leadership, Risk/Compliance. Load test concurrency scenario (10 simultaneous identical submissions). **[Flagged — dedup safety]**

---

**U-18 — Specialist Acknowledgment Editing.** *(A-10)*
*Design dependency:* Edit scope and audit trail affect specialist flexibility, compliance, and quality control.
*Key questions:*
- What can specialists edit in draft acks? Template field values only (claimant name, adjuster, dates) | Field values + limited text (tone adjustments within guidelines) | Full free-form customization
- What should be audited? (Original vs. edited? Why notes? Tone compliance check?)
- Specialist self-approves, or supervisor review required?
- Store original + edited, or just final version to DMS?

*If wrong:* Unclear edit authority → specialists either over-customize (tone risk) or cannot fix template errors (quality risk).
*Validate:* Confirm with Communications leadership, Compliance/Audit, Claims leadership. Test draft edit workflow with 20 HIGH claims. **[Assumed]**

---

**U-19 — Evidence Versioning & Retention.** *(A-11)*
*Design dependency:* Immutability and retention rules affect audit trail, legal hold compliance, and storage costs.
*Key questions:*
- What's immutable? (Attachments always immutable? Extracted data can change if specialist corrects?)
- Retention: How long keep evidence? (Claim lifetime? 7 years? Per regulatory requirement?)
- Deletion: Can evidence be deleted, or only by legal hold process?
- Must specialists see full evidence history, or just current state?

*If wrong:* Unclear retention rules → data deleted prematurely (legal risk) or retained forever (cost/privacy risk). Unclear immutability → audit trail unreliable.
*Validate:* Confirm with Legal/Compliance, Underwriting, Claims leadership. Document retention policy before go-live. **[Flagged — compliance dependency]**

---

**U-20 — Adjuster PTO Data Source & Freshness.** *(A-12)*
*Design dependency:* PTO data freshness affects routing accuracy; stale data may assign claims to unavailable adjusters.
*Key questions:*
- Data source: Where does PTO come from? (HR system real-time sync? Daily batch? Manual Ops entry?)
- Freshness requirement: Real-time, batch daily, or manual before shift?
- What counts as unavailable? (Annual leave, sick leave, off-shift hours, lunch breaks?)
- Fallback: If PTO data is stale/unavailable, should routing escalate to ROUTING_FAILED or use last-known PTO?

*If wrong:* Stale PTO data → assigns claims to unavailable adjusters → requires reassignment → customer delays, routing error.
*Validate:* Confirm with HR leadership, Ops leadership. Measure PTO data freshness in shadow mode; audit discrepancies. **[Flagged — routing accuracy dependency]**

---

**U-21 — Feedback Loop for Model Improvement.** *(A-13)*
*Design dependency:* Feedback mechanism drives extraction accuracy improvement; without it, model quality stagnates.
*Key questions:*
- Feedback triggers: What counts as feedback? (Specialist override? Adjuster complaints? Incorrect routing later detected?)
- Capture: Structured tags (confidence too high/low?) or free-form notes?
- Action: Log for audit, or trigger immediate re-training, or only on pattern (10+ overrides)?
- Measurement: How do we validate improvement? (Before/after accuracy on test set?)

*If wrong:* No systematic feedback → extraction quality never improves → escalation rate remains high, model stagnates.
*Validate:* Confirm with Data science leadership, Ops leadership. Design feedback form, integrate into specialist UI before go-live. **[Assumed]**

---

**U-22 — Idempotency Key Lifetime.** *(A-14)*
*Design dependency:* Key lifetime affects recovery design; too short risks duplicate operations, too long bloats state storage.
*Key questions:*
- Which operations must be idempotent? (CRM create , send ack , DMS store ✅; any others?)
- Key lifetime: Forever, for claim lifetime, or 30 days?
- Replay scope: Only agent retries, or allow manual re-send by ops?
- Logging: Should replays be silent or logged?

*If wrong:* Unclear key lifetime → retries either fail or create duplicates. Manual ops replay blocked or duplicated.
*Validate:* Confirm with Ops leadership, Engineering architecture. Test idempotency for each operation under failure scenarios. **[Flagged — recovery safety]**

---

## Validation Priority

| Priority | Unknown | Impact | Validate With |
|----------|---------|--------|---------------|
| **Critical** | U-1 (PAS staleness) | Coverage accuracy | IT + sample audit |
| **Critical** | U-3 (CRM idempotency) | Outage recovery | IT + sandbox test |
| **Critical** | U-4 (PAS response time) | 90s happy path | IT + performance logs |
| **Critical** | U-13 (HITL volume) | Capacity planning | Shadow mode pilot |
| **Critical** | U-16 (Queue SLA) | Specialist workload | Ops + shadow mode |
| **Critical** | U-19 (Evidence retention) | Legal compliance | Legal/Compliance |
| **Critical** | U-22 (Idempotency keys) | Recovery safety | Engineering test |
| **High** | U-2 (Adjuster certs) | Routing accuracy | HR + CRM audit |
| **High** | U-6 (Exclusion language) | Coverage accuracy | Underwriting + policy docs |
| **High** | U-10 (Keyword list) | Severity accuracy | Historical claims sample |
| **High** | U-12 (LLM costs) | Budget | 100-claim pilot |
| **High** | U-17 (Duplicate detection) | Safety | Concurrency test |
| **High** | U-21 (PTO freshness) | Routing accuracy | HR + Ops audit |
| **Medium** | U-5, U-7, U-8, U-9 | Various | Ops + CRM queries |
| **Medium** | U-18 (ACK editing) | Quality control | Communications test |
| **Medium** | U-21 (Feedback loop) | Improvement velocity | Data science + Ops |
| **Low** | U-11, U-14, U-15 | Capacity tuning | Historical data queries |
```