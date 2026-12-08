# athenahealth Integration Contract

**Status:** Proposed; production use is blocked until interface and scope approval.

## Request contract

- Read appointment, patient identity, insurance, procedure, medication, and allergy fields only through an approved interface.
- The workflow requests the appointment identifier plus only the fields required for the active task.
- Writes are permitted only for approved appointment status updates. Clinical fields are written only by an authorized clinician in athenahealth.
- Authentication and exact endpoint names remain vendor-confirmation blockers.

## Response contract

- A read is usable only when patient/appointment identifiers match the practice-approved rule.
- Missing required fields, identity conflicts, malformed fields, or stale snapshots produce `EXCEPTION`.
- A previous successful response may not be reused after an appointment is canceled or rescheduled.

## Timing and capacity

- Timeout: 10 seconds, proposed.
- Retries: 2, only for timeout or transient HTTP 429/5xx responses.
- Backoff: 30 seconds, then 120 seconds.
- Maximum response age: 24 hours for a pre-visit status.
- Rate limit: pending approved athenahealth contract.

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
