# athenahealth Integration Contract

**Status:** Proposed; production use is blocked until interface and scope approval.

## Request contract

- Read appointment, patient identity, insurance, procedure, medication, and allergy fields only through an approved interface.
- The workflow requests the appointment identifier plus only the fields required for the active task.
- Writes are permitted only for approved appointment status updates. Clinical fields are written only by an authorized clinician in athenahealth.
- Authentication and exact endpoint names remain vendor-confirmation blockers.
- **Credential location:** `[TODO: U-1]` Managed secret store approved by the Integration and Privacy/Security administrators.
- **Endpoint:** `[TODO: U-1]` Exact approved athenahealth API operation and base URL.
- **Request JSON:** `[TODO: U-1]` `{"appointment_id":"string","patient_id":"string","requested_fields":["string"],"service_date":"YYYY-MM-DD","correlation_id":"UUID"}`
- **Response JSON:** `[TODO: U-1]` `{"appointment_id":"string","patient_id":"string","status":"string","effective_start":"YYYY-MM-DD","effective_end":"YYYY-MM-DD","source_timestamp":"ISO8601","fields":{}}`

## Response contract

- A read is usable only when patient/appointment identifiers match the practice-approved rule.
- Missing required fields, identity conflicts, malformed fields, or stale snapshots produce `EXCEPTION`.
- A previous successful response may not be reused after an appointment is canceled or rescheduled.

## Timing and capacity

- Retry behavior is inherited from the spec's canonical integration retry table: 2 retries at 30 and 120 seconds.
- Timeout: 10 seconds, proposed.
- Retries: 2, only for timeout or transient HTTP 429/5xx responses.
- Backoff: 30 seconds, then 120 seconds.
- Maximum response age: 24 hours for a pre-visit status.
- Rate limit: pending approved athenahealth contract.
- Internal call budget: 1 appointment snapshot read plus 1 read per applicable task type; cache the snapshot for no more than 24 hours and invalidate on cancel/reschedule.
- External rate limit: `[TODO: U-1]` athenahealth vendor contract must provide a numeric limit and due date before pilot.

## Failure behavior

- Timeout or transient failure: `IN_PROGRESS` through two retries, then `EXCEPTION`.
- Permanent or malformed failure: `EXCEPTION` immediately.
- Create a named human task and preserve the last known source; do not mark the check complete.
- Manual fallback: staff use the current athenahealth record.

## Security and audit

- Dedicated least-privilege service identity.
- Encrypt in transit and at rest.
- Audit service identity, correlation key, appointment reference, fields requested, event time, and result.
- Do not copy full clinical records into operational logs.

## Field mappings

| External/source field | Internal/target field | Transform | Required |
|---|---|---|---|
| `patient.id` | `VisitIntake.patient_id` | Trim; exact string match | Yes |
| `patient.dob` | `identity.dob` | Parse ISO 8601 date | Yes |
| `appointment.id` | `appointment_id` | Exact string match | Yes |
| `appointment.date` | `visit_date` | Parse ISO 8601 date | Yes |
| `medication_list[]` | `ComparisonResult` references | Separate fields; no value rewrite | No |
| `allergy_list[]` | `ComparisonResult` references | Separate fields; no value rewrite | No |
