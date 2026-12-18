# Deliverable 3 — Agent Specification: FNOL Triage Agent

## Purpose & scope

**Purpose:** Convert every inbound first-notice-of-loss report into one of three outcomes: (a) a correctly routed claim with acknowledgment sent to claimant, (b) a specialist escalation with a complete evidence payload, or (c) a coverage denial escalation to the denial workflow owner — all within the 2-hour SLA.

**In scope:** intake & normalisation, policy lookup, coverage validation, severity classification, duplicate detection, adjuster routing (automated assignment for LOW/MEDIUM; candidate proposal for HIGH), acknowledgment generation, escalation to specialist

**Out of scope:** HIGH acknowledgment communication (human-led, Deliverable 2 #12), coverage denial communication (escalated to denial workflow owner — typically Legal/Underwriting), adjuster claim handling post-assignment, fraud detection, payment authorization,Speacialist queue management, SLA clock management (plain automation), email ingestion & transcript formatting (plain automation), audit logging (plain automation).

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

`FNOLReport` — `id` (UUID), `source` enum `[EMAIL, PHONE, WEB]`, `policy_id` (nullable until identified), `claimant_name`, `incident_date`, `damage_category` enum (21 values + `UNCLASSIFIED`), `estimated_amount` (nullable), `severity` enum `[LOW, MEDIUM, HIGH]`, `flags[]` (evidence annotations), `confidence_scores{}`, `evidence[]`, `created_at`/`updated_at` (ISO 8601 UTC), `sla_deadline`, **`last_committed_state` (enum or null; state before AGENT_ERROR, used to anchor recovery — null if no error)**, **`failed_operation` (string or null; operation name that failed, e.g., "PAS_LOOKUP", "CRM_CLAIM_CREATE", used to identify what to retry — null if no error)**, **`resume_state` (enum or null; state to resume from after recovery; defaults to last_committed_state if not explicitly overridden — null if no error)**, **`triggers_crossed[]` (list of trigger codes matched during classification; populated for ALL escalations, never for straight-through claims; values from D-4 severity rules: `INJURY_KEYWORDS`, `FATALITY_KEYWORDS`, `LIABILITY_INDICATORS`, `HIGH_DAMAGE_CATEGORY`, `AMOUNT_MISSING`, `AMOUNT_HIGH`; additional codes: `COVERAGE_EXCLUSION`, `POLICY_FAILED`, `DUPLICATE_CANDIDATE`, `REQUIRED_FIELD_MISSING`, `NO_ELIGIBLE_ADJUSTER` from D-1–D-6 as applicable; empty only for straight-through (no escalation))**.

**Damage categories and their families:**

| Family | Categories |
|--------|------------|
| Auto | `AUTO_COLLISION`, `AUTO_THEFT`, `AUTO_VANDALISM`, `AUTO_GLASS`, `AUTO_COMPREHENSIVE` |
| Property | `WATER_DAMAGE`, `FIRE_DAMAGE`, `WIND_HAIL`, `THEFT_BURGLARY`, `VANDALISM_PROPERTY` |
| Liability | `BODILY_INJURY`, `PROPERTY_DAMAGE_LIABILITY`, `PERSONAL_INJURY` |
| Weather | `FLOOD`, `HURRICANE`, `TORNADO`, `LIGHTNING` |
| Other | `EQUIPMENT_BREAKDOWN`, `LOSS_OF_USE`, `MEDICAL_PAYMENTS`, `OTHER` |
| Unclassified | `UNCLASSIFIED`  |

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
- `COVERAGE_AMBIGUOUS`, `INTAKE_HELD`, `CLASSIFICATION_HELD`, `ESCALATED_SEVERITY`, `DUPLICATE_HELD`, `ROUTING_HELD`, and `ROUTING_FAILED` are nonterminal review/hold states. They cannot advance until the resolution described above is recorded.
- `AGENT_ERROR` records the last committed state and failed operation. Retry only that operation using its idempotency key where supported; otherwise require specialist recovery before repeating an external side effect.
- `MERGED`, `ACK_SENT`, `COVERAGE_DENIED`, and `QUARANTINED` are terminal. A coverage denial is handled by the separate denial workflow; there is no `ACK_CANCELLED` state in this triage workflow.
- Every nonterminal hold state (`INTAKE_HELD`, `POLICY_FAILED`, `CLASSIFICATION_HELD`, `COVERAGE_AMBIGUOUS`, `ESCALATED_SEVERITY`, `DUPLICATE_HELD`, `ROUTING_HELD`, `ROUTING_FAILED`, `ACK_HELD`) must transition or escalate to supervisor within 2 hours of entry. If unresolved past 2h, supervisor alert triggers automatically (escalation trigger below).
- Every transition is logged `{report_id, from, to, actor (agent|specialist_id), reason, timestamp}`. The initial `RECEIVED` event records the channel-specific receipt timestamp used for SLA measurement.

**Flags are evidence annotations, not states:**
- `POLICY_FUZZY` — policy number resolved via fuzzy match (confidence 0.90-0.99)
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
Confidence scores are deterministic from extraction method, not model self-assessment.

### D-2 Policy Lookup

Resolve `policy_number` against legacy Policy Administration System (SOAP).

| Condition | Action |
|-----------|--------|
| Exact match in PAS | Proceed, retrieve coverage details, deductibles, exclusions, 36-month claims history |
| Fuzzy match: exactly one candidate with score ≥ 0.90 | Proceed with `POLICY_FUZZY` flag |
| Fuzzy match: zero candidates with score ≥ 0.90 | `POLICY_FAILED`, escalate |
| Fuzzy match: two or more candidates with score ≥ 0.90 | `POLICY_FAILED`, escalate with all candidates for disambiguation |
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
| `estimated_amount` missing or null | ESCALATE | Cannot classify without amount |

Keyword matching is case-insensitive, whole-word only (bounded by whitespace or punctuation). Stemming is not applied. Negation detection is not applied — 'no injury' still matches 'injury' and escalates.

**No sentiment analysis. No LLM judgment on severity.** 
Keywords match or they don't. Amount exists or it doesn't. 
Missing amount always escalates — agent never infers severity from narrative tone.

**The agent can never assign HIGH finally — only propose (Deliverable 2 #7).** Every HIGH candidate is escalated with evidence payload; specialist confirms before expedited handling triggers.
After specialist confirmation, record the confirmed severity and resume at `CLASSIFIED`; only then run duplicate detection. A confirmed HIGH claim proceeds through `DEDUP_CLEAR` to `ROUTING_HELD` for specialist adjuster selection.

### D-5 Duplicate Detection

Runs after D-4 (severity known).

**Candidate definition:** Same `policy_id` + same `damage_category` + same `incident_date`  + open claim created strictly less than 72 hours ago (< 72h, not ≤ 72h). A claim created at exactly 72:00:00.000 ago is NOT a duplicate candidate.

**"Open claim" definition:** An open claim is either:
- A CRM claim record (created after ROUTED transition) that has not been closed, cancelled, denied, or merged — i.e., any active claim record in the CRM system
- A local reservation `{policy_id, damage_category, incident_date, source_report_id, status: PENDING}` created by this agent and not yet converted to a CRM record or cancelled
-An open CRM claim has status in [CREATED, ASSIGNED, IN_PROGRESS, PENDING_INFO]. Claims with status [CLOSED, DENIED, MERGED, CANCELLED] are not open.

Reservations count as open for all D-5 decisions until they transition to a CRM record or are explicitly cancelled. (CRM claim statuses are owned by the CRM system; this spec defines when claims are created but not the full CRM lifecycle.)

| Condition | Action |
|-----------|--------|
| Exact match (same policy, same date, same category, same contact channel, within 72h) | `DUPLICATE_HELD`, append new evidence to existing claim escalate for specialist decision |
| Candidate match but different channel or minor date variance | `DUPLICATE_HELD`, escalate with field-by-field diff for specialist decision |
| No candidates | `DEDUP_CLEAR`, proceed |


**Reservation:** A report that passes D-5 as a new claim writes a reservation `{policy_id, damage_category, incident_date, source_report_id, status: PENDING}` to the local claims record before routing. A reservation counts as an open claim for every later D-5 decision until it becomes a CRM record or is cancelled. Two reports for the same incident produce one reservation and one `DUPLICATE_HELD`.

**Concurrency:** D-5 decision and reservation write are one atomic step under a short per-policy lock; lock is released immediately after reservation write — never held while waiting for specialist decision or CRM write.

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

### Policy Administration System (Legacy, SOAP)

**Get policy:** `POST /PolicyService.asmx` with `GetPolicyDetails` operation
- Auth: WS-Security UsernameToken, credentials in secrets manager
- Request: `<GetPolicyDetails><PolicyNumber>{policy_number}</PolicyNumber></GetPolicyDetails>`
- Response: XML `<Policy><PolicyNumber/><Status/><EffectiveDate/><ExpirationDate/><Coverages><Coverage><Type/><Limit/><Deductible/><Exclusions/></Coverage></Coverages><ClaimsHistory><Claim/></ClaimsHistory></Policy>`
- Timeout: 10s (measured p95 is slow)
- Retry: 3 with 5/8/10s backoff
- Fallback: `POLICY_FAILED`, escalate with `SYSTEM_UNAVAILABLE`; **never auto-classify without policy verification**
- Known behavior: SOAP fault on unknown policy number treated as "no match", not error

**Fuzzy match:** When exact match fails, agent calls `SearchPolicies` operation with partial number
- Returns candidate list with match scores
- Only proceed if exactly one candidate ≥ 0.90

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

**Input:** Email from john.smith@email.com: *"Hi, I was in a minor fender bender yesterday in the parking lot at Walmart. The other driver backed into my car. Minor dent on rear bumper. Policy number HO-2847561. Please let me know next steps."*

**Processing:**
- D-1: Extract `policy_number = HO-2847561`, `claimant_name = John Smith`, `incident_date = yesterday` (resolve to actual date), `damage_category = AUTO_COLLISION`, `estimated_amount = null` (not stated, but "minor dent" suggests LOW)
- D-2: Exact match in PAS → policy active, auto collision covered, $500 deductible, 0 prior claims
- D-3: Coverage confirmed, no exclusions detected
- D-4: No amount stated, "minor fender bender" + "minor dent" → severity LOW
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