
# Deliverable 5 — Assumptions & Unknowns

Format per item: assumption/unknown → why design depends on it → what breaks if wrong → how to validate.

---

## Marked Assumptions (A-1 through A-15)

| ID | Assumption | Validation Ref | Priority |
|----|------------|----------------|----------|
| A-1 | PAS SOAP endpoint returns policy status accurately (not stale) | U-1 | Critical |
| A-2 | Adjuster certifications in CRM are current and complete | U-2 | High |
| A-3 | CRM treats `source_report_id` as idempotency key (verify in sandbox) | U-3 | Critical |
| A-4 | PAS response time p95 < 10 seconds under normal load | U-4 | Critical |
| A-5 | Adjuster workload endpoint reflects real-time open claim count | U-5 | High |
| A-6 | Mold sublimit and vacancy exclusion language is consistent across policy types | U-6 | High |
| A-7 | Phone transcripts arrive within 5 minutes of call completion | U-7 | Medium |
| A-8 | Specialist queue SLA & prioritization (FIFO, severity, deadline, surge handling) | U-16 | High |
| A-9 | Concurrent duplicate detection: first claim wins, second marked DUPLICATE_HELD | U-17 | High |
| A-10 | Confidence score re-calibration cadence (quarterly/monthly/after 1K claims) | U-18 | High |
| A-11 | Specialist can edit draft acknowledgments within defined scope (fields/tone/free-form) | U-19 | Medium |
| A-12 | Evidence versioning: immutability rules, retention period, deletion rules | U-20 | Medium |
| A-13 | Adjuster PTO data source (real-time sync vs. batch vs. manual) and freshness | U-21 | High |
| A-14 | Feedback loop for model improvement: triggers, capture method, action thresholds | U-22 | Medium |
| A-15 | Idempotency key lifetime: forever, claim lifetime, or 30 days | U-23 | High |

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

**U-10 — Injury keyword list is complete.**
Severity classification uses 60+ keywords to detect injury claims.
*If wrong:* Claimant uses unlisted language ("got banged up") → injury claim misclassified as MEDIUM.
*Validate:* Run keyword list against 200 historical injury claims. Measure recall. **[Flagged]**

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
D-1 extraction requires generative model for every FNOL. Estimated token usage:

| Channel | Volume | Tokens/Claim | Daily Tokens |
|---------|--------|--------------|--------------|
| Email (50%) | 150 claims | ~1,000 | 150,000 |
| Phone (25%) | 75 claims | ~1,300 | 97,500 |
| Web (25%) | 75 claims | ~150 | 11,250 |
| **Total** | **300 claims** | — | **~260,000** |

At $0.003/1K tokens (Claude 3.5 Sonnet input): **~$78/day** or **~$2,300/month** for extraction alone.
D-4 severity inference (non-keyword cases) adds unknown cost.
*Total estimate:* $120-180/day ($3,600-5,400/month) at 300 claims/day.
*If wrong (phone transcripts longer, more retries):* Costs scale to $400-600/day at 1,000 claims/day.
*Validate:* Run 100-claim pilot, measure actual token consumption. **[Unbudgeted — add to cost model]**

---

**U-13 — HITL volume allows 50-60% straight-through processing.**
Escalation rate depends on data quality and threshold tuning:

| Escalation Trigger | Estimated Rate | Daily Volume (300 claims) |
|--------------------|----------------|---------------------------|
| HIGH severity (>$5,000 or injury) | ~15% | 45 claims |
| COVERAGE_AMBIGUOUS | ~5% | 15 claims |
| POLICY_FAILED | ~3% | 9 claims |
| DUPLICATE_HELD | ~2% | 6 claims |
| CONFIDENCE_LOW | ~5% | 15 claims |
| **Total Escalations** | **~30%** | **~90 claims** |
| **Straight-Through** | **~70%** | **~210 claims** |

*If wrong (escalation rate is 40%+):* 120 specialist reviews/day ÷ 2-hour SLA = 60 reviews/hour = 1 review/minute across team. At 15 mins/review average, need 15 specialists just for HITL — more than current 12-person team.
*Validate:* Run shadow mode on 100 claims. Measure actual escalation triggers. **[Flagged — capacity planning dependency]**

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

**U-18 — Confidence Score Re-Calibration.** *(A-10)*
*Design dependency:* Re-calibration cadence affects model accuracy over time and downstream escalation rates.
*Key questions:*
- How often should extraction accuracy be reviewed? (Quarterly, monthly, after every 1,000 claims?)
- What's the target accuracy goal? (Current extraction ≥90%? ≥95%? ≥98%?)
- Scheduled review, or when accuracy drops below threshold?
- Specialist overrides only, or also claims routed incorrectly but not escalated?
- Who owns re-training? (Data science? Ops? Underwriting?)

*If wrong:* Model accuracy drifts over time → escalation rate increases silently → specialist overload develops gradually, undetected.
*Validate:* Confirm with Data science leadership, Ops leadership. Run 100-claim pilot, track extraction accuracy before/after first re-calibration cycle. **[Assumed]**

---

**U-19 — Specialist Acknowledgment Editing.** *(A-11)*
*Design dependency:* Edit scope and audit trail affect specialist flexibility, compliance, and quality control.
*Key questions:*
- What can specialists edit in draft acks? Template field values only (claimant name, adjuster, dates) | Field values + limited text (tone adjustments within guidelines) | Full free-form customization
- What should be audited? (Original vs. edited? Why notes? Tone compliance check?)
- Specialist self-approves, or supervisor review required?
- Store original + edited, or just final version to DMS?

*If wrong:* Unclear edit authority → specialists either over-customize (tone risk) or cannot fix template errors (quality risk).
*Validate:* Confirm with Communications leadership, Compliance/Audit, Claims leadership. Test draft edit workflow with 20 HIGH claims. **[Assumed]**

---

**U-20 — Evidence Versioning & Retention.** *(A-12)*
*Design dependency:* Immutability and retention rules affect audit trail, legal hold compliance, and storage costs.
*Key questions:*
- What's immutable? (Attachments always immutable? Extracted data can change if specialist corrects?)
- Retention: How long keep evidence? (Claim lifetime? 7 years? Per regulatory requirement?)
- Deletion: Can evidence be deleted, or only by legal hold process?
- Must specialists see full evidence history, or just current state?

*If wrong:* Unclear retention rules → data deleted prematurely (legal risk) or retained forever (cost/privacy risk). Unclear immutability → audit trail unreliable.
*Validate:* Confirm with Legal/Compliance, Underwriting, Claims leadership. Document retention policy before go-live. **[Flagged — compliance dependency]**

---

**U-21 — Adjuster PTO Data Source & Freshness.** *(A-13)*
*Design dependency:* PTO data freshness affects routing accuracy; stale data may assign claims to unavailable adjusters.
*Key questions:*
- Data source: Where does PTO come from? (HR system real-time sync? Daily batch? Manual Ops entry?)
- Freshness requirement: Real-time, batch daily, or manual before shift?
- What counts as unavailable? (Annual leave, sick leave, off-shift hours, lunch breaks?)
- Fallback: If PTO data is stale/unavailable, should routing escalate to ROUTING_FAILED or use last-known PTO?

*If wrong:* Stale PTO data → assigns claims to unavailable adjusters → requires reassignment → customer delays, routing error.
*Validate:* Confirm with HR leadership, Ops leadership. Measure PTO data freshness in shadow mode; audit discrepancies. **[Flagged — routing accuracy dependency]**

---

**U-22 — Feedback Loop for Model Improvement.** *(A-14)*
*Design dependency:* Feedback mechanism drives extraction accuracy improvement; without it, model quality stagnates.
*Key questions:*
- Feedback triggers: What counts as feedback? (Specialist override? Adjuster complaints? Incorrect routing later detected?)
- Capture: Structured tags (confidence too high/low?) or free-form notes?
- Action: Log for audit, or trigger immediate re-training, or only on pattern (10+ overrides)?
- Measurement: How do we validate improvement? (Before/after accuracy on test set?)

*If wrong:* No systematic feedback → extraction quality never improves → escalation rate remains high, model stagnates.
*Validate:* Confirm with Data science leadership, Ops leadership. Design feedback form, integrate into specialist UI before go-live. **[Assumed]**

---

**U-23 — Idempotency Key Lifetime.** *(A-15)*
*Design dependency:* Key lifetime affects recovery design; too short risks duplicate operations, too long bloats state storage.
*Key questions:*
- Which operations must be idempotent? (CRM create ✅, send ack ✅, DMS store ✅; any others?)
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
| **Critical** | U-20 (Evidence retention) | Legal compliance | Legal/Compliance |
| **Critical** | U-23 (Idempotency keys) | Recovery safety | Engineering test |
| **High** | U-2 (Adjuster certs) | Routing accuracy | HR + CRM audit |
| **High** | U-6 (Exclusion language) | Coverage accuracy | Underwriting + policy docs |
| **High** | U-10 (Keyword list) | Severity accuracy | Historical claims sample |
| **High** | U-12 (LLM costs) | Budget | 100-claim pilot |
| **High** | U-17 (Duplicate detection) | Safety | Concurrency test |
| **High** | U-21 (PTO freshness) | Routing accuracy | HR + Ops audit |
| **Medium** | U-5, U-7, U-8, U-9 | Various | Ops + CRM queries |
| **Medium** | U-18 (Re-calibration cadence) | Model accuracy | Data science review |
| **Medium** | U-19 (ACK editing) | Quality control | Communications test |
| **Medium** | U-22 (Feedback loop) | Improvement velocity | Data science + Ops |
| **Low** | U-11, U-14, U-15 | Capacity tuning | Historical data queries |
