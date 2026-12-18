# Deliverable 1 — Problem Statement and Success Metrics



## The problem, from the Claimant's Perspective
When a policyholder reports to their insurance company through one of 3 input channels
- Email
- Phone call
- Web form submission

The issues encountered are as beloe
-Delayed responses  and acknowledgement
-Assignment to adjusters who lack context, requiring them to explain their situation again
-Late or Inconsistent communication with no clear timeline for resolution

## The problem, from Insurance Company's side 


- **Volume vs capacity:** The claims team receives average of 300 FNOL reports daily. With 12 specialists working 8 hrs a day and an average handling time of 22 minutes per claim, the team's theoretical maximum capacity is approximately 262 claims per day—meaning the operation runs consistently above 100% utilization. There is no buffer for complexity spikes, staff absences, or volume surges. 

True Capacity vs. Demand calculations based on 100% utlisation vs 85% sustainable utilisation combined for 12 specialists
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
Because intake is manual and fragmented across three channels—email, phone, and web forms—duplicate claims may not reliably detected. Claimants who do not receive timely acknowledgment within the 2-hour SLA window can often resubmit through another channel.

## What is explicitly NOT the problem
Downstream payouts, financial settlements, fraud investigation, policy underwriting changes, and legal litigation management are not the problems and are out of scope. The problem is the FNOL triage and validation layer: unstructured report in → correct severity, valid coverage, correct adjuster routing, and instant claimant acknowledgment out — with human oversight strictly retained for ambiguous or high-value claims. Missing information, Fraud detection is not the problem.

## Assumptions & Cost Basis

| Assumption | Value | Source |
|-----------|-------|--------|
| Specialist base hourly wage | $25/hr | Case-facts baseline |
| Benefits & overhead loaded rate | +40% | Standard insurance industry (benefits, payroll tax, workspace, tools) |
| **Fully-loaded specialist cost** | **$35/hr** | $25 + 40% |
| LLM/API cost per claim | $0.30–$0.50 | Pragmatic range (prior estimate was 2–3x overestimated). Validate in pilot. |
| Average specialist review time (escalated claims, post-automation) | 15 min | **Target** (M-3b): Set conservatively to allow capacity headroom. Current manual triage is 22 min/claim; specialists reviewing escalated-only claims target 15 min (25% faster due to AI pre-work). Baseline will be measured in shadow mode. |
| Average triage time (current manual, pre-automation) | 22 min | Current baseline from supervisor time study |
| **Authoritative escalation rate (specialist review required)** | **40%** | Re-estimated components: (1) HIGH severity 12%  + (2) COVERAGE_AMBIGUOUS 5%  + (3) POLICY_FAILED 3%  + (4) DUPLICATE_HELD 2%  + (5) Other holds 18% [CLASSIFICATION_HELD ~6% + INTAKE_HELD ~6%  + ESCALATED_SEVERITY ~3% (HIGH candidate from D-4) + ROUTING_HELD/FAILED ~3% (no eligible adjuster)] = **40% total escalation; 60% STP target** |
| **Configuration files defined & finalized** | **6 files** | **✅ DEFINED:** (1) `config/keywords-severity.json` (Underwriting) + 200-claim validation, (2) `config/keywords-exclusions.json` (Underwriting), (3) `config/templates-email.json` (Communications + Legal), (4) `config/extraction-schema.json` (Engineering), (5) `config/routing-rules.json` (Claims Ops), (6) `config/coverage-rules.json` (Underwriting). See agent-specification.md Integration contracts for format/ownership. |

---

## Success metrics (12 weeks post-deployment, against the baselines above)

| #   | Metric          | Baseline | Target | Measurement Method | 
|-----|-----------------|----------|--------|--------------------|


| M-1 | SLA Compliance Rate | 69% within 2 hours (31% breach) | ≥ 90% acknowledged & routed within 2 hours | CRM automated timestamp logging from FNOL ingestion to routing dispatch | 
| M-2 | Routing Error Rate  | 18% misrouted or requiring re-assignment | < 5% incorrect routing or tier assignment | Supervisor audit logs & secondary transfer tracking in CRM | 
| M-3a | STP Claims: Human Touch Time | ~0 (routed without specialist) | Trend to < 2 minutes (documentation & logging only; no active review) | Automated flagging of claims routed without specialist intervention |
| M-3b | Escalated Claims: Specialist Review Time | ~22 minutes per claim (current full manual) | < 15 minutes per escalated claim (specialist review only, no extraction/routing work) | CRM session timestamps from escalation receipt to specialist sign-off; tracked separately from M-3a |
| M-3 (blended) | Overall Average Handling Time | 22 minutes (100% manual) | < 15 minutes blended (weighted by STP% + escalation%) | (STP_count × M-3a + escalated_count × M-3b) ÷ total_claims | 
|M-4  |Human-in-the-Loop (HITL) Coverage |	300 claims consuming 110 human hours/day (100% manual review) | 60% straight-through processing (STP) for routine triage; 40% escalated for specialist review (HIGH severity, coverage ambiguity, missing data, policy failures, duplicates); 100% human oversight retained on all escalated claims | Immutable system audit log tracking routing classification (AI-Auto-Processed vs. Human-Reviewed), verified via weekly 5% randomized QA audits
| M-5 | Acknowledgment Speed | > 120 minutes average | < 60 minutes for 50% claims through STP | Timestamp delta between inbound web/email/transcript receipt and outbound confirmation |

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
- Estimated cost per claim: $0.30–$0.50 (extraction, policy lookup, coverage, severity, routing)
- **Annual LLM cost: $32,850–$54,750**

*Residual HITL labor (escalated claims only):*
- Escalated claims: 40% of 109,500 = 43,800 claims/year
- Average specialist review time (M-3b): 15 min = 0.25 hrs per claim
- Hours/year: 10,950 hours
- Fully-loaded cost: 10,950 hrs × $35/hr = **$383,250/year**

*Build & deployment cost (one-time):*
- Low estimate: $100,000 (vendor quotes + internal labor)
- High estimate: $180,000 (high-complexity build assumptions)
- **Range: $100,000–$180,000**

*Annual maintenance (ongoing, Year 2+):*
- Estimated 15–25% of build cost
- **Range: $15,000–$45,000/year**

*Total post-automation cost (Year 1):*
- LLM: $32,850–$54,750
- Residual HITL: $383,250
- Build (one-time): $100,000–$180,000
- **Year 1 total: $516,100–$618,000**

*Total post-automation cost (Year 2+, steady-state):*
- LLM: $32,850–$54,750
- Residual HITL: $383,250
- Maintenance: $15,000–$45,000
- **Annual total: $431,100–$483,000**

**Net savings (Year 1):**
- Current (pre-automation): $962,500
- Post-automation Year 1: $516,100–$618,000
- **Year 1 savings: $344,500–$446,400**

**Net savings (Year 2+, steady-state):**
- Current (pre-automation): $962,500
- Post-automation annual: $431,100–$483,000
- **Annual savings: $479,500–$531,400** (~50–55% labor cost reduction)

**Payback period:**
- Conservative case: $180K build ÷ $344.5K Year 1 savings = **6.2 months**
- Mid-range: $140K average build ÷ $395K Year 1 savings = **4.3 months**
- Optimistic case: $100K build ÷ $446K Year 1 savings = **2.7 months**
- **Target: Break-even in 4–6 months; payback well within 12 months**

**⚠️ VALIDATION CHECKPOINTS BEFORE PRODUCTION:**
- Pilot must validate actual LLM cost per extraction (measure 100 claims minimum). Prior estimate was 2–3x overestimated.
- Pilot must measure actual escalation rate. If >50%, review threshold configuration before scale.
- Pilot must measure specialist review time (target: ≤15 min per escalation). If consistently >20 min, payback extends beyond 12 months.
- Do not proceed to production until pilot validates all three metrics within acceptable ranges.

---

### C. Build & Deployment Cost
One-off cost: $100,000–$180,000 (vendor quotes + internal estimate).
Payback: 2.7–6.2 months depending on pilot results.
Proceed to production only if pilot validates payback within 12 months.

---

Annual benefit = (A) front-desk minutes saved per visit x visits per year x loaded cost per minute
+ (B) PA-related denials avoided x average denied-claim value
+ (C) procedure reschedules avoided x cost per reschedule
+ (D) physician minutes no longer spent on in-visit discoveries x physician cost per minute
Annual cost = vendor API and messaging fees + hosting and support + minutes spent on exceptions (front desk and nurses) x loaded cost + compliance work
(BAAs, security review)
Payback = one-off build and approval cost / (annual benefit - annual cost). Proceed to production only if payback is under 12 months [Assumed: C-18].
Every input comes from the C-7 baseline, billing records or a vendor quote. None is assumed.
