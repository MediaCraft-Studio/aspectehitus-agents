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
