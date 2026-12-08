# Work Queue Integration Contract

**Status:** Proposed internal contract.

## Request contract

- Create or update a work item using appointment identifier plus task type.
- Required fields: work item ID, state, owner role, due time, source, exception reason, visit reference.
- Resolution requires authorized actor, timestamp, disposition, and audit event.
- Authentication and exact queue API remain implementation decisions.

## Response contract

- Delivery receipt is a confirmed acknowledgement only after the queue API returns success.
- Delivery failure keeps the item `ESCALATED`  with reason for Exception in description and creates a backup task.
- Unknown owner or missing due time is rejected and produces an operational exception.

## Timing and capacity

- Timeout: 5 seconds.
- Retries: 3 for transient service failures.
- Backoff: 5 seconds, 30 seconds, then 120 seconds.
- Triage acknowledgement SLA: 15 minutes during approved queue operating hours.
- Backup alert: 15 minutes after failed delivery or missed acknowledgement.
- Capacity must support 1,080 task operations per 24 hours.

## Failure behavior

- Persist the task before alerting.
- Alert integration operations and practice operations.
- Keep the task visible in manual fallback and never close it silently.
