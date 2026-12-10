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


- **Volume vs capacity:** The claims team receives 300 FNOL reports daily. With 12 specialists working 8 hrs a day and an average handling time of 22 minutes per claim, the team's theoretical maximum capacity is approximately 262 claims per day—meaning the operation runs consistently above 100% utilization. There is no buffer for complexity spikes, staff absences, or volume surges. 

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
| LLM/API cost per claim | $1.00–$1.50 | Agent-specification.md decision-logic complexity estimate |
| Average specialist review time (escalated claims, post-automation) | 15 min | **Target** (M-3b): Set conservatively to allow capacity headroom. Current manual triage is 22 min/claim; specialists reviewing escalated-only claims target 15 min (25% faster due to AI pre-work). Baseline will be measured in shadow mode. |
| Average triage time (current manual, pre-automation) | 22 min | Current baseline from supervisor time study |
| **Authoritative escalation rate (specialist review required)** | **40%** | Re-estimated components: (1) HIGH severity 12%  + (2) COVERAGE_AMBIGUOUS 5%  + (3) POLICY_FAILED 3%  + (4) DUPLICATE_HELD 2%  + (5) Other holds 18% [CLASSIFICATION_HELD ~6% + INTAKE_HELD ~6%  + ESCALATED_SEVERITY ~3% (HIGH candidate from D-4) + ROUTING_HELD/FAILED ~3% (no eligible adjuster)] = **40% total escalation; 60% STP target** |
| **Configuration files defined & finalized** | **4 files TBD** | **⏳ MUST COMPLETE BEFORE GO-LIVE:** (1) `config/keywords-severity.json` (Underwriting) + 200-claim validation, (2) `config/keywords-exclusions.json` (Underwriting), (3) `config/templates-email.json`, `templates-sms.json`, `templates-ivr.json` (Communications + Legal approval). See agent-specification.md Appendix A for format/ownership. |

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

**Annual LLM/API cost** (from agent-specification.md estimates): 
- 300 claims/day × 365 days = 109,500 claims/year
- Estimated cost per claim: $1.00–$1.50 (extraction, policy lookup, coverage validation, severity classification, routing decision)
- **Annual LLM cost: $109,500 – $164,250**

**Current manual cost (pre-automation, 100% triage):**
- 110 hrs/day × $35/hr fully-loaded ($25/hr base from case-facts + 40% benefits per standard insurance industry) × 250 working days
- **Annual cost: $962,500**

**Post-automation cost (at M-4 target: 60% STP, 40% escalation):**

*LLM/API annual cost:*
- 300 claims/day × 365 days = 109,500 claims/year
- Cost per claim: $1.00–$1.50 (extraction, policy lookup, coverage, severity, routing)
- **LLM annual cost: $109,500–$164,250**

*Residual HITL labor (escalated claims only):*
- Escalated claims: 40% of 109,500 = 43,800 claims/year
- Average specialist review time (M-3b): 15 min = 0.25 hrs per claim
- Hours/year: 10,950 hours
- Fully-loaded cost: 10,950 hrs × $35/hr = **$383,250/year**

*Total post-automation cost:*
- LLM: $109,500–$164,250
- Residual HITL: $383,250
- **Total: $492,750–$547,500/year**

**Net savings (year 1):**
- Current (pre-automation): $962,500
- Post-automation: $492,750–$547,500
- **Annual savings: $415,000–$469,750** (~43–49% labor cost reduction)
- Payback period on $45K build cost: **~1.2 weeks** (highly favorable)

---

### C. Build & Deployment Cost
One-off cost: $45,000 (assumed per C-18).
Payback: ~1.7 months (annual savings $319K).

---

Annual benefit = (A) front-desk minutes saved per visit x visits per year x loaded cost per minute
+ (B) PA-related denials avoided x average denied-claim value
+ (C) procedure reschedules avoided x cost per reschedule
+ (D) physician minutes no longer spent on in-visit discoveries x physician cost per minute
Annual cost = vendor API and messaging fees + hosting and support + minutes spent on exceptions (front desk and nurses) x loaded cost + compliance work
(BAAs, security review)
Payback = one-off build and approval cost / (annual benefit - annual cost). Proceed to production only if payback is under 12 months [Assumed: C-18].
Every input comes from the C-7 baseline, billing records or a vendor quote. None is assumed.
