# PA System Integration Contract

**Status:** Proposed; production use is blocked until PA source and procedure mapping approval.

## Request contract

- Required fields: procedure/CPT code, authorization identifier if present, service date range, provider NPI, and facility identifier.
- The authoritative PA source and practice-approved procedure mapping must be approved before use.
- Idempotency key: appointment identifier plus task type plus PA request version.

## Response contract

The result is `VERIFIED` only when all conditions are true:
- one practice-approved procedure mapping;
- authorization valid for the entire planned service date;
- at least one remaining unit when units apply;
- response timestamp no more than 24 hours old.

Missing, expired, mismatched, exhausted, stale, unavailable, or ambiguous status produces `EXCEPTION` with reason for Exception

## Timing and capacity

- Timeout: 10 seconds.
- Retries: 2 for timeout or transient HTTP 429/5xx responses.
- Backoff: 30 seconds, then 120 seconds.
- Deadline: status or human-owned escalation must exist 2 business days before the visit.
- Rate limit: pending source approval.

## Failure behavior

- Create a named front-desk task.
- Never submit a PA request.
- Never convert pending or missing status into approved status.
