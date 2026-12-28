# Stage 2 — inquiry notification delivery specification (draft)

**Status:** proposed backend design derived from the requirement that a saved inquiry initiates a notification to the company email. This is not a configured mail provider, deployed queue, delivery guarantee, or approved retention policy.

## 1. Scope

- Persist the inquiry independently of email delivery.
- Create a durable notification work item as part of the same database transaction as inquiry creation.
- Deliver a notification to an owner-confirmed company-controlled destination.
- Record delivery attempts without copying credentials or unnecessary inquiry data into logs.
- Keep provider selection, destination address, retry schedule, retention and operational ownership OPEN.

This specification does not send an email directly from the public HTTP request and does not expose internal notification status to the anonymous applicant.

## 2. Required transaction boundary

When an inquiry is accepted, the application should commit the inquiry and a pending notification-outbox record atomically.

- If the transaction rolls back, neither inquiry nor outbox event is committed.
- If the transaction commits, the inquiry remains saved even when email delivery is unavailable.
- A background worker claims pending work using a concurrency-safe mechanism.
- The worker marks an item delivered only after the provider reports successful acceptance.
- A provider timeout or ambiguous result must not create an unbounded burst of duplicate sends.

The exact database locking/claim strategy is stack-dependent and OPEN.

## 3. Idempotency and duplicate handling

- Assign a server-generated event ID and a stable deduplication key for the inquiry-created notification.
- Enforce uniqueness for the notification event type and inquiry ID, so a retried HTTP request or worker execution does not create unlimited identical outbox records.
- Reprocessing the same outbox item must be safe.
- Provider-side idempotency support is preferred when available, but provider choice is OPEN.
- The system must distinguish a retryable transport failure from a permanent rejection where the provider supplies a reliable classification.
- Exact retry count, delay/backoff, maximum age and dead-letter handling are OPEN configuration decisions.

Do not promise exactly-once email delivery: external email systems may accept a message while the sender experiences a timeout.

## 4. Message content and privacy

- Recipient must come from owner-approved server configuration, never from a field submitted by an anonymous applicant.
- Applicant email is optional and is not the company notification destination.
- The message should contain only the minimum information needed for staff to identify and open the inquiry in the authenticated admin panel.
- Do not attach uploaded files to notification emails. Link to the authenticated admin workflow only after the backend exists; never include quarantine URLs, storage keys or temporary attachment IDs in public email.
- Do not put passwords, session identifiers, API keys, provider credentials or full attachment contents in the message or logs.
- The admin panel remains the source of truth for full inquiry details.
- Email subject/body templates require RU/ET/EN and owner review before production use; exact wording is OPEN.

## 5. Failure and operational behavior

| Condition | Required behavior |
|---|---|
| Mail provider unavailable | Keep inquiry and outbox record; retry according to approved policy |
| Invalid/unconfigured company recipient | Do not discard inquiry; mark notification configuration failure and alert through an approved operational channel |
| Provider rate limit | Respect provider response and retry policy; avoid rapid repeated sends |
| Permanent provider rejection | Record safe failure category; preserve inquiry for admin handling |
| Worker crashes after provider acceptance | Reconcile/retry using deduplication controls; duplicate email remains possible and must be considered |
| Notification processing is delayed | Inquiry remains visible in admin panel independently of notification |

The operational alert channel, provider, retry values, dead-letter review owner and service-level target are OPEN.

## 6. Audit and data minimization

- Record event ID, inquiry ID, attempt number, timestamps, delivery state and a safe provider result category.
- Do not record message bodies, authentication headers, provider secrets, full recipient lists or uploaded file contents in general application logs.
- Restrict notification-attempt visibility to authorized administrative roles.
- Define retention and deletion together with the inquiry retention policy; do not invent a retention period in this draft.
- Use synthetic inquiry data in tests.

## 7. Proposed acceptance tests

| ID | Scenario | Expected result |
|---|---|---|
| NOTIFY-01 | Inquiry transaction commits | Inquiry and one pending outbox event both exist |
| NOTIFY-02 | Inquiry transaction rolls back | Neither inquiry nor outbox event exists |
| NOTIFY-03 | Worker retries same event | No second logical outbox event is created |
| NOTIFY-04 | Provider is unavailable | Inquiry remains stored; event remains retryable |
| NOTIFY-05 | Provider accepts message | Attempt and event state record accepted delivery |
| NOTIFY-06 | Provider times out after possible acceptance | No unbounded retry loop; duplicate possibility is recorded in design |
| NOTIFY-07 | Applicant submits their own email address | It is never used as the company notification recipient |
| NOTIFY-08 | Inquiry includes quarantined attachment IDs | Notification contains no file, quarantine URL, storage key or temporary attachment ID |
| NOTIFY-09 | Logs and audit record are inspected | No credentials, session secrets or message body are present |
| NOTIFY-10 | Mail configuration is absent | Inquiry still persists and failure is visible to authorized operations staff |

These are proposed tests, not execution results.

## 8. Open decisions and release gates

- Mail provider and approved sender identity.
- Owner-confirmed company destination address.
- Worker/runtime and durable queue mechanism.
- Retry/backoff values, dead-letter policy and operational alert route.
- RU/ET/EN message templates and content approval.
- Retention, deletion, access scope and audit policy.
- Provider data-processing terms and transfer assessment before sending personal data.

Do not enable production notification delivery until the provider, destination, privacy review and operational controls are approved.