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
| E4 | Duplicate check: same policy + same event date + same category, claim ≥72h old (UTC) | <72h old → `DUPLICATE_HELD`; ≥72h old → process as new claim (D-5) |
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
| F5 | Email transcript delayed > 30 min from receipt | Queue claim locally; process when transcript arrives; flag `TRANSCRIPT_DELAYED` for SLA tracking | Monitor for systematic delays; escalate claims flagged `TRANSCRIPT_DELAYED` to specialist for review |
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
| Severity accuracy | ≥ 95% exact tier agreement (agent vs specialist blind review); zero instances of agent scoring claim as MEDIUM/LOW when specialist scores HIGH |
| Coverage accuracy | ≥ 98% agreement on auto-confirmed claims (no coverage exclusions missed) |
| Routing accuracy | ≥ 95% agreement on adjuster specialization match |
| Duplicate detection | 0 false merges (zero claims incorrectly combined into one) |
| Latency | p95 < 90s from email receipt to ack sent (happy path only; E1–E10 excluded) |
| Idempotency | Stored intent ID allows safe replay of ack send without duplicate emails; verified in sandbox after CRM outage simulation |

**Rollout:** Web only (20%) → Web + Email (50%) → All channels (100%). Each phase 2 weeks.

**Rollback triggers:** Missed HIGH claim, SLA breach > baseline for 2 days, coverage error > 5%, any false merge.