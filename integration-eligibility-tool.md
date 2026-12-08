# Eligibility Tool Integration Contract

**Status:** Proposed; production use is blocked until API and vendor approval.

## Request contract

- Required fields: patient identifier, member identifier, group number, plan type, member date of birth, and service date.
- Service date must equal the scheduled visit date.
- Authentication, endpoint, and identifier encoding remain vendor-confirmation blockers.
- Idempotency key: appointment identifier plus task type plus eligibility request version.
- **Credential location:** `[TODO: U-2]` Managed secret store approved by the Integration and Privacy/Security administrators.
- **Endpoint:** `[TODO: U-2]` Vendor-approved eligibility operation and base URL.
- **Request JSON:** `[TODO: U-2]` `{"appointment_id":"string","patient_id":"string","member_id":"string","group_number":"string","plan_type":"string","member_dob":"YYYY-MM-DD","service_date":"YYYY-MM-DD","correlation_id":"UUID"}`
- **Response JSON:** `[TODO: U-2]` `{"status":"active|inactive|unknown","plan_id":"string","effective_start":"YYYY-MM-DD","effective_end":"YYYY-MM-DD","source_timestamp":"ISO8601","error_code":"string|null"}`

## Response contract

The result is `VERIFIED` only when all conditions are true:
- active coverage;
- one unambiguous matching plan;
- service date inside the returned effective-date range;
- no conflicting or missing required field.

Every timeout, stale response, inactive response, plan mismatch, ambiguity, malformed payload, or missing field produces `EXCEPTION`  with reason for Exception and never a success-shaped result with reason.

## Timing and capacity

- Retry behavior is inherited from the spec's canonical integration retry table: 2 retries at 30 and 120 seconds.
- Timeout: 10 seconds.
- Retries: 2 for timeout or transient HTTP 429/5xx responses.
- Backoff: 30 seconds, then 120 seconds.
- Maximum response age: 24 hours.
- Rate limit: pending vendor contract.
- Internal call budget: 1 eligibility call plus at most 2 transient retries per `VisitIntake` task key.
- External rate limit: `[TODO: U-2]` eligibility vendor contract must provide a numeric limit and due date before pilot.

## Failure behavior

- Assign to the eligibility owner with due time before visit day.
- Preserve source, timestamp, raw status reference, and retry history.
- Manual fallback: front-desk confirms details through the approved eligibility process.

## Field mappings

| External/source field | Internal/target field | Transform | Required |
|---|---|---|---|
| `member_id` | `patient.member_id` | Trim; exact string match | Yes |
| `group_number` | `patient.group_number` | Trim; preserve case | Yes |
| `plan_type` | `eligibility.plan_type` | Map only through approved enum | Yes |
| `effective_start/end` | `eligibility.effective_date_range` | Parse ISO 8601 dates | Yes |
| `status` | `TOOL_RESULT_STATE` | `active` -> `VERIFIED`; every other/unknown -> `EXCEPTION` | Yes |
