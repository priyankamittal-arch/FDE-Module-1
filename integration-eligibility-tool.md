# Eligibility Tool Integration Contract

**Status:** Proposed; production use is blocked until API and vendor approval.

## Request contract

- Required fields: patient identifier, member identifier, group number, plan type, member date of birth, and service date.
- Service date must equal the scheduled visit date.
- Authentication, endpoint, and identifier encoding remain vendor-confirmation blockers.
- Idempotency key: appointment identifier plus task type plus eligibility request version.

## Response contract

The result is `VERIFIED` only when all conditions are true:
- active coverage;
- one unambiguous matching plan;
- service date inside the returned effective-date range;
- no conflicting or missing required field.

Every timeout, stale response, inactive response, plan mismatch, ambiguity, malformed payload, or missing field produces `EXCEPTION`  with reason for Exception and never a success-shaped result with reason.

## Timing and capacity

- Timeout: 10 seconds.
- Retries: 2 for timeout or transient HTTP 429/5xx responses.
- Backoff: 30 seconds, then 120 seconds.
- Maximum response age: 24 hours.
- Rate limit: pending vendor contract.

## Failure behavior

- Assign to the eligibility owner with due time before visit day.
- Preserve source, timestamp, raw status reference, and retry history.
- Manual fallback: front-desk confirms details through the approved eligibility process.
