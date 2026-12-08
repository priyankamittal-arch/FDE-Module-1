# Pre-visit Form Integration Contract

**Status:** Proposed; production use is blocked until channel, template, consent, and identity rules are approved.

## Request contract

- Send only the approved form identifier and approved patient/appointment reference.
- Track sent and received timestamps.
- Authentication and exact endpoint remain channel-approval blockers.

## Response contract

- Sent means the approved channel confirms delivery.
- Received means a submitted response is confirmed.
- An unanswered required item becomes `EXCEPTION`  with reason for Exception
- Clinical free text is preserved verbatim and routed to authorized human review.

## Timing and capacity

- Delivery timeout: 60 seconds.
- Retries: 1 retry for a failed delivery.
- Backoff: 300 seconds.
- Maximum response age: 30 days or until appointment reschedule/cancellation, whichever occurs first.
- Channel and template exact text require practice approval.

## Failure behavior

- Delivery failure: route the form task to front-desk and alert after 15 minutes.
- Clinical answer or ambiguous answer: route to clinician/nurse without summarization or classification.
