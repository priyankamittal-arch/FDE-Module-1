# PA System Integration Contract

**Status:** Proposed; production use is blocked until PA source and procedure mapping approval.

## Request contract

- Required fields: procedure/CPT code, authorization identifier if present, service date range, provider NPI, and facility identifier.
- The authoritative PA source and practice-approved procedure mapping must be approved before use.
- Idempotency key: appointment identifier plus task type plus PA request version.
- **Credential location:** `[TODO: U-3]` Managed secret store approved by the Integration and Privacy/Security administrators.
- **Endpoint:** `[TODO: U-3]` Approved PA/EHR operation and base URL.
- **Request JSON:** `[TODO: U-3]` `{"appointment_id":"string","procedure_code":"string","authorization_id":"string|null","service_start":"YYYY-MM-DD","service_end":"YYYY-MM-DD","provider_npi":"string","facility_id":"string","correlation_id":"UUID"}`
- **Response JSON:** `[TODO: U-3]` `{"authorization_id":"string|null","status":"active|expired|pending|unknown","procedure_code":"string","service_start":"YYYY-MM-DD","service_end":"YYYY-MM-DD","units_remaining":"integer|null","source_timestamp":"ISO8601","error_code":"string|null"}`

## Response contract

The result is `VERIFIED` only when all conditions are true:
- one practice-approved procedure mapping;
- authorization valid for the entire planned service date;
- at least one remaining unit when units apply;
- response timestamp no more than 24 hours old.

Missing, expired, mismatched, exhausted, stale, unavailable, or ambiguous status produces `EXCEPTION` with reason for Exception

## Timing and capacity

- Retry behavior is inherited from the spec's canonical integration retry table: 2 retries at 30 and 120 seconds.
- Timeout: 10 seconds.
- Retries: 2 for timeout or transient HTTP 429/5xx responses.
- Backoff: 30 seconds, then 120 seconds.
- Deadline: status or human-owned escalation must exist 2 business days before the visit.
- Rate limit: pending source approval.
- Internal call budget: 1 PA call plus at most 2 transient retries per scheduled-procedure task key.
- External rate limit: `[TODO: U-3]` PA source/vendor contract must provide a numeric limit and due date before pilot.

## Failure behavior

- Create a named front-desk task.
- Never submit a PA request.
- Never convert pending or missing status into approved status.

## Field mappings

| External/source field | Internal/target field | Transform | Required |
|---|---|---|---|
| `procedure_code` | `WorkItem.procedure_code` | Uppercase/trim; match procedure mapping | Yes |
| `authorization_id` | `WorkItem.authorization_id` | Trim; exact string match | No |
| `service_start/end` | `WorkItem.service_date_range` | Parse ISO 8601 dates | Yes |
| `units_remaining` | `PAResult.remaining_units` | Parse non-negative integer | Conditional |
| `status` | `TOOL_RESULT_STATE` | Active + mapping/date/unit pass -> `VERIFIED`; all else -> `EXCEPTION` | Yes |
