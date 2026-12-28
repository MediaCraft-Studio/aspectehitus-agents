# Stage 2 — contract security review (draft)

**Status:** documentation-level review of the proposed OpenAPI contract. This is not a penetration test, implementation review, legal opinion, or evidence that a running service enforces these controls.

## Verified contract properties

- Administrative operations are protected by the proposed `AdminSession` security scheme; each non-auth administrative operation carries a proposed permission code.
- The permission codes used by operations are cross-referenced against the permission matrix and data dictionary.
- Public DTOs use explicit property allowlists (`additionalProperties: false`) for materials, portfolio projects, media, pages and articles.
- The public media DTO contains only a derivative URL and alt text; it does not expose a storage key.
- The public portfolio DTO does not include a street-address field.
- Public material DTO does not define a price/cost field.
- Upload acceptance is explicitly private (`public: false`).
- Publication approval input does not accept an actor/user identifier; the authenticated session is the proposed source of actor identity.
- Public inquiry requires a phone number while email remains optional.
- Session profile schema does not expose password, token, secret or credential fields.
- CMS block content remains explicitly OPEN; the contract does not pretend an approved block catalog already exists.

## Outstanding security decisions / implementation gates

1. **CMS block payload:** `PageBlock.content` currently permits arbitrary object properties. Before implementation/public exposure, define a finite allowlist of block types and per-type schemas; validate on write and render safely. Do not treat the current generic object as a production-safe content contract.
2. **Session hardening:** cookie strategy, Secure/HttpOnly/SameSite flags, CSRF defenses, expiration, rotation, revocation semantics and optional MFA remain OPEN.
3. **Uploads:** file type allowlist, size limits, content sniffing, malware scanning, quarantine lifecycle, storage isolation, derivative generation and signed/internal URL policy remain OPEN.
4. **Publication evidence:** evidence references, client-consent rules, retention, withdrawal/revocation, file-version binding and who may be delegated publication authority remain OPEN.
5. **Authorization scope:** role assignment and resource scope rules must be enforced server-side; exact approved role-to-permission assignments remain OPEN.
6. **Public content privacy:** address/EXIF/metadata scrubbing and the process for checking each individual asset must be implemented, not inferred from DTO shape.
7. **Operational controls:** rate limits, audit retention, monitoring, backup restoration and incident response remain OPEN.

## Automated checks

The CI test `tests/contracts/test_openapi_contract.mjs` statically checks YAML uniqueness and parsing, local references, admin authentication, permission-code synchronization, public DTO allowlists, absence of selected private fields, private-by-default upload responses, publication actor provenance, optional inquiry email and explicit OPEN status of CMS blocks.

These checks validate the specification's shape and declared invariants only. They do not execute HTTP requests, authenticate users, inspect uploaded files, test database isolation, or prove runtime authorization.

## Release gate

Do not mark Stage 2 backend as implementation-ready until the OPEN decisions above are resolved, the owner-approved role/publishing policy is recorded, implementation exists, and runtime/API tests demonstrate the controls.


## Cross-contract audit — inquiry validation and response-shape gates

### Corrected invariant

The inquiry contract previously allowed `preferred_contact_method=email` while `email` was absent or null. This is now constrained with an OpenAPI conditional schema: email remains optional for phone/Telegram preferences, but is required as a non-empty valid email address when email is selected. The Russian API contract and data dictionary now state the same rule. Contract tests guard this conditional behavior and the AdminInquiry response's required fields and channel/status enums.

### Remaining OPEN release gates

1. **Public contact DTO:** `ContactResponse.data` currently permits arbitrary properties. The exact owner-approved public contact field allowlist is not known. Keep this schema explicitly OPEN and do not implement/publicly expose arbitrary stored contact fields.
2. **CMS block DTO:** `PageBlock.content` still permits arbitrary properties. This is deliberately OPEN pending approval of the finite block catalogue and per-block schemas. The current generic object is not implementation-ready.
3. **Admin page version summaries:** nested version items currently permit arbitrary properties. Define a finite allowlist before implementation; do not serialize ORM/database records directly.
4. **Pagination coverage:** cursor pagination appears on some list routes but not consistently across public catalogues and admin lists. Decide which collections are bounded, the default/maximum page sizes, stable sort keys and cursor semantics before implementation. Do not silently return unbounded collections.
5. **Inquiry idempotency:** duplicate submission behavior is described but no request-level idempotency header/key contract is defined. Decide key scope, retention, payload mismatch behavior and replay response before runtime implementation. Outbox deduplication alone does not prevent duplicate inquiry records.
6. **Inquiry consent visibility:** the data model records consent version and acceptance time, but the current AdminInquiry response does not expose consent evidence metadata. Decide which authorized staff need to inspect it and define a minimal scoped response; do not expose legal evidence publicly.
7. **List filters and bounds:** portfolio filter values and array inputs such as material/attachment IDs have no complete bound/normalization policy. Define safe limits and duplicate handling before production.
8. **Contact-channel semantics:** the conditional email rule validates the applicant's selected preference; it does not define delivery providers, Telegram automation, or guarantee that those channels are operational in V1.

### Status

The inquiry conditional-email mismatch is corrected at specification level and covered by static contract tests. The remaining items are documented OPEN decisions, not defects that can be safely resolved by inventing product policy or numeric limits. CI does not establish runtime validation, authorization, pagination, idempotency or privacy enforcement.


## Concurrency and integrity audit — contract-level findings

**Scope:** static review of the current OpenAPI, API contract notes, ERD and data dictionary. No running service or database was available to exercise races. Findings below are specification gaps, not claims of runtime defects.

### Findings and release gates

1. **Page-version creation has a partial optimistic-concurrency guard.** The API contract documents `expected_version` and HTTP 409 for stale page edits, and the page-version creation operation exposes 409. This is a useful proposed guard, but the OpenAPI request schema and every write path must be checked together before implementation. Define the authoritative version token, whether it is the page revision or draft version, and ensure the compare-and-write is atomic. An application-side read-then-write check alone is not sufficient.
2. **CMS workflow transitions have state-conflict responses but lack a complete concurrency contract.** Submit-review, approve and publish expose 409 for invalid/conflicting state. The contract does not yet define stale-state preconditions, duplicate-request behavior, or the atomic state transition and audit write. Require a conditional state transition (current state + expected revision) in one transaction; the exact token/header/body shape remains OPEN.
3. **Publication approval repeat/concurrency semantics are OPEN.** The endpoint records a decision and returns 409 for conflicts, but the model does not settle whether decisions are append-only events, whether a second decision supersedes an earlier one, or how simultaneous approve/reject requests are serialized. Do not silently overwrite an earlier decision. Define one authoritative active decision per media/review cycle (or explicitly approved append-only history), actor provenance, unique constraints and revoke/re-approval semantics before implementation.
4. **Inquiry attachment binding needs an explicit atomicity boundary.** The ERD says eligible single-use attachment IDs are atomically bound to an inquiry, but rollback behavior is not fully specified. Inquiry creation, validation/claiming of every attachment ID, and outbox event creation must commit or fail as one logical operation. A rejected/expired/already-bound ID must not leave a partially created inquiry or partially claimed attachment set. Exact DB transaction strategy depends on the selected datastore and remains OPEN.
5. **Outbox worker concurrency is not specified.** The outbox event is created transactionally with the inquiry, but worker claim/lease ownership, stale-lease recovery, attempt numbering, duplicate suppression and provider-timeout ambiguity remain OPEN. Delivery must be designed for at-least-once processing with idempotent event handling where possible; do not promise exactly-once external delivery.
6. **Inquiry updates lack an explicit lost-update guard.** The PATCH route currently has no documented expected revision / ETag precondition. Decide whether concurrent staff edits are last-write-wins or conflict-checked. For operational status and internal-note updates, prefer a conditional update and 409 on stale revision; do not invent a revision field or policy before the contract is agreed.
7. **Media rights review and publication decisions need duplicate-submission semantics.** The rights-review endpoint and publication-approval endpoint can be called more than once. Define whether each submission is a new immutable review event, a replacement, or a conflict; bind each decision to the exact media asset/version and review cycle. Repeated identical requests should not accidentally create conflicting active approvals.

### Required runtime acceptance scenarios (not yet executed)

- Two editors create/update from the same page revision: at most one conflicting write succeeds; the other receives 409 and no newer content is overwritten.
- Two requests attempt the same CMS transition concurrently: only one valid transition is committed; exactly one corresponding audit event is recorded.
- Approve and reject race for the same publication cycle: the defined serialization rule wins; no ambiguous active decision is exposed publicly.
- Two inquiries concurrently claim the same single-use attachment ID: at most one succeeds; the losing inquiry is not partially persisted.
- Inquiry persistence and outbox insertion are atomic: failure of either side leaves neither committed.
- Two workers claim the same outbox event: only one active lease/claim exists; expired claims can be recovered without losing the event.
- A provider timeout after accepting a message does not create an unsupported exactly-once guarantee; duplicate risk is tracked and mitigated according to the chosen provider's idempotency support.
- Two staff members update the same inquiry revision: stale writes are rejected or the explicitly approved merge policy is followed.

### Status

The current draft contains useful pieces (409 conflict responses, a proposed page `expected_version`, single-use attachment IDs, and transactional inquiry/outbox creation). It does **not** yet define all cross-request concurrency guarantees. These gates must remain OPEN until datastore/transaction design and owner-approved workflow semantics are settled, then be covered by integration tests against the selected database and worker implementation. Static CI can only guard that these requirements remain documented; it cannot prove race safety.
