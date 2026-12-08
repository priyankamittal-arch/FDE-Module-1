# Work Queue Integration Contract

**Status:** Proposed internal contract.

## Request contract

- Create or update a work item using appointment identifier plus task type.
- Required fields: work item ID, state, owner role, due time, source, exception reason, visit reference.
- Resolution requires authorized actor, timestamp, disposition, and audit event.
- Authentication and exact queue API remain implementation decisions.
- **Credential location:** `[TODO: U-9/U-10]` Managed secret store or platform-managed service identity.
- **Endpoint:** `[TODO: U-10]` Approved internal queue API operation and base URL.
- **Create/update request JSON:** `{"work_item_id":"UUID","visit_intake_id":"UUID","appointment_id":"string","task_type":"ELIGIBILITY|QUESTIONNAIRE|PRIOR_AUTH|REASON_FOR_VISIT|MEDICATION|ALLERGY","state":"PENDING|IN_PROGRESS|VERIFIED|EXCEPTION|ESCALATED|RESOLVED|CLOSED","owner_role":"string|null","due_time":"ISO8601|null","reason_code":"string|null","reason_detail":"string|null","correlation_id":"UUID"}`
- **Response JSON:** `{"queue_assignment_id":"UUID","work_item_id":"UUID","accepted":"boolean","state":"string","acknowledged_at":"ISO8601|null","error_code":"string|null"}`

## Response contract

- Delivery receipt is a confirmed acknowledgement only after the queue API returns success.
- Delivery failure keeps the item `ESCALATED`  with reason for Exception in description and creates a backup task.
- Unknown owner or missing due time is rejected and produces an operational exception.

## Timing and capacity

- Retry behavior is inherited from the spec's canonical integration retry table: 3 retries at 5, 30, and 120 seconds.
- Timeout: 5 seconds.
- Retries: 3 for transient service failures.
- Backoff: 5 seconds, 30 seconds, then 120 seconds.
- Triage acknowledgement SLA: 15 minutes during approved queue operating hours.
- Backup alert: 15 minutes after failed delivery or missed acknowledgement.
- Capacity must support 1,080 task operations per 24 hours.
- Internal call budget: 1 create/update call plus at most 3 transient retries.
- External rate limit: `[TODO: U-10]` queue platform capacity test must establish the numeric write limit before pilot.

## Failure behavior

- Persist the task before alerting.
- Alert integration operations and practice operations.
- Keep the task visible in manual fallback and never close it silently.

## Field mappings

| External/internal field | Internal/target field | Transform | Required |
|---|---|---|---|
| `queue_assignment_id` | `QueueAssignment.queue_assignment_id` | Store external UUID as opaque ID | Yes |
| `work_item_id` | `WorkItem.work_item_id` | Exact UUID match | Yes |
| `owner_role/queue_name` | `QueueAssignment.owner/queue` | Map only through role registry | Yes |
| `due_time` | `WorkItem.due_time` | Parse ISO 8601 UTC | Yes |
| `accepted/state/error_code` | `WorkItem.result/Exception` | Accepted -> state update; error -> `MISSING_QUEUE_ASSIGNMENT` or integration error | Yes |
