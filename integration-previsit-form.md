# Pre-visit Form Integration Contract

**Status:** Proposed; production use is blocked until channel, template, consent, and identity rules are approved.

## Request contract

- Send only the approved form identifier and approved patient/appointment reference.
- Track sent and received timestamps.
- Authentication and exact endpoint remain channel-approval blockers.
- **Credential location:** `[TODO: U-8]` Managed secret store approved by the Privacy/Security and Integration administrators.
- **Endpoint:** `[TODO: U-8]` Approved form send/status/read operation and base URL.
- **Dispatch request JSON:** `[TODO: U-8]` `{"appointment_id":"string","patient_reference":"string","form_id":"string","template_id":"string","channel_id":"string","correlation_id":"UUID"}`
- **Status/response JSON:** `[TODO: U-8]` `{"form_id":"string","sent_at":"ISO8601|null","received_at":"ISO8601|null","required_items_total":"integer","required_items_answered":"integer","response_reference":"string|null","source_timestamp":"ISO8601","error_code":"string|null"}`

## Response contract

- Sent means the approved channel confirms delivery.
- Received means a submitted response is confirmed.
- An unanswered required item becomes `EXCEPTION`  with reason for Exception
- Clinical free text is preserved verbatim and routed to authorized human review.

## Timing and capacity

- Retry behavior is inherited from the spec's canonical integration retry table: 1 retry at 300 seconds.
- Delivery timeout: 60 seconds.
- Retries: 1 retry for a failed delivery.
- Backoff: 300 seconds.
- Maximum response age: 30 days or until appointment reschedule/cancellation, whichever occurs first.
- Channel and template exact text require practice approval.
- Internal call budget: 1 form dispatch plus at most 1 retry per appointment/form key.
- External rate limit: `[TODO: U-8]` form vendor/channel contract must provide a numeric limit and due date before pilot.

## Failure behavior

- Delivery failure: route the form task to front-desk and alert after 15 minutes.
- Clinical answer or ambiguous answer: route to clinician/nurse without summarization or classification.

## Field mappings

| External/source field | Internal/target field | Transform | Required |
|---|---|---|---|
| `form_id` | `WorkItem.form_id` | Exact approved form ID | Yes |
| `sent_at` | `QuestionnaireStatus.sent_at` | Parse ISO 8601 UTC | Conditional |
| `received_at` | `QuestionnaireStatus.received_at` | Parse ISO 8601 UTC | Conditional |
| `required_items_answered/total` | `QuestionnaireStatus.completion` | Store integers; answered equals total for complete | Yes |
| `response_reference` | `QuestionnaireResponse.reference` | Store opaque reference; no answer text in queue metadata | Conditional |
