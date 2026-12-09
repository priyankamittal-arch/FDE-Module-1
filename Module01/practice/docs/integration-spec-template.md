# Integration Specification Template

## Identity and ownership

- Integration ID
- Source-system owner
- Integration owner
- Production approval authority
- Vendor contract or data-processing agreement reference

## Request contract

- Operation and exact endpoint/interface
- Request JSON or form fields, types, required/optional status
- Authentication method and required credentials
- Identity-match fields
- Idempotency key or header
- Maximum request size

## Response contract

- Success statuses and payload fields
- Transient error statuses
- Permanent error statuses
- Field meanings and workflow-state mapping
- Malformed-response criteria
- Malformed means: non-parseable body, missing required field, wrong field type, or out-of-range/out-of-enum value. A valid unknown business status is not malformed.
- HTTP 400/401/403/404/422: no retry; immediate `EXCEPTION` and integration alert.
- HTTP 429/5xx/timeout: retry only under the canonical retry table.

## Timing and capacity

- Timeout in seconds
- Retry count
- Backoff schedule
- Maximum total processing time
- Rate limit
- Concurrency limit
- Response freshness threshold

## Failure behavior

- Exact state for timeout
- Exact state for permanent error
- Exact state for malformed/partial response
- Manual fallback
- Stop condition
- Alert recipient and deadline

## Security and audit

- Minimum necessary fields
- Encryption requirement
- Credential owner and rotation rule
- Service identity and permissions
- Logged fields
- Forbidden log fields
- Audit retention period

## Validation

- One happy path
- Five edge cases
- Three failure modes
- Synthetic test data and pass/fail assertions