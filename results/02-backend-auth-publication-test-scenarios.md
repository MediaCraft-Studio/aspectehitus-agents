# Stage 2 — authorization and publication test scenarios

**Status:** proposed acceptance scenarios derived from the current Master Spec and draft permission workflow. These are test cases, not test execution results. No backend implementation is claimed.

## A. Authentication and session lifecycle

| ID | Setup / action | Expected result | Basis / status |
|---|---|---|---|
| AUTH-01 | Request any protected admin route without a session | 401; no protected data returned | Direct requirement binding; runtime test pending |
| AUTH-02 | Login with invalid credentials | 401; no account-existence disclosure | Security proposal; exact error policy OPEN |
| AUTH-03 | Repeated login attempts exceed configured limit | 429 or safe throttling response | OpenAPI contract; limit/window OPEN |
| AUTH-04 | Read session profile with expired/revoked session | 401 | Proposed session behavior; expiry policy OPEN |
| AUTH-05 | Logout, then reuse the same session | 401 | Master Spec §27 session revocation; implementation pending |
| AUTH-06 | Session profile response inspection | No password, token, secret or credential fields | Contract invariant; runtime test pending |
| AUTH-07 | Cross-site state-changing request with cookie session | Rejected unless valid CSRF defense is present | Security gate; CSRF mechanism OPEN |
| AUTH-08 | Session cookie flags inspected in deployment | Secure, HttpOnly and suitable SameSite policy; TLS only | Security gate; transport choice OPEN |

## B. Permission and resource-scope enforcement

| ID | Setup / action | Expected result | Basis / status |
|---|---|---|---|
| ACL-01 | Authenticated account lacks operation permission | 403; action not performed | Master Spec §§12, 27 |
| ACL-02 | Account has permission but resource is outside its assigned scope | 403 or policy-approved 404; no data leak | Master Spec §10.2; scope details OPEN |
| ACL-03 | Unknown permission code or missing assignment | Deny by default | Proposed fail-closed invariant |
| ACL-04 | Editor submits permitted draft for review | State becomes Pending Review, not Published | Master Spec §12.3 |
| ACL-05 | Editor calls publish endpoint directly | 403; state unchanged | Master Spec §12.3 |
| ACL-06 | AI account attempts approve, publish, role assignment or critical settings change | 403; audit event without secrets | Master Spec §12.4 |
| ACL-07 | Manager attempts a delegated action without the exact assigned permission | 403; state unchanged | Master Spec §12.2 |
| ACL-08 | User changes role assignment without role.assign | 403; assignments unchanged | Master Spec §27; proposed code |
| ACL-09 | User with role.assign attempts to grant a privilege beyond their own allowed delegation scope | Deny; no privilege escalation | Security gate; delegation policy OPEN |
| ACL-10 | Authorization service or scope lookup times out | Deny; never fail open | Proposed fail-closed invariant |

## C. Media upload, review and publication

| ID | Setup / action | Expected result | Basis / status |
|---|---|---|---|
| MED-01 | Authorized upload accepted | Stored in private quarantine; response declares public=false | Master Spec §10.3; contract invariant |
| MED-02 | Upload accepted but technical scan is pending | No public URL or public portfolio visibility | Master Spec §§10.3, 10.4 |
| MED-03 | Usage rights are unknown, denied or review service unavailable | Public visibility denied | Master Spec §10.3; fail-closed proposal |
| MED-04 | Client permission is required but missing | Public visibility denied | Master Spec §10.3 |
| MED-05 | Rights and consent checks pass but publication approval is absent | Public visibility denied | Master Spec §10.3 |
| MED-06 | Project is approved but a newly attached asset is not | New asset remains private | Master Spec §§10.3, 10.5 |
| MED-07 | Asset bytes or publication-relevant metadata change after approval | Prior approval invalidated; re-review required | Proposed version-binding rule; OPEN |
| MED-08 | Approval request includes a forged actor/user identifier | Ignore/reject it; actor comes from authenticated session | Contract invariant |
| MED-09 | Exact private address or EXIF location is present without permission | Strip/withhold sensitive location before public response | Master Spec §27; processing policy OPEN |
| MED-10 | Public media URL is requested | Return only public derivative URL, never internal storage key | Master Spec §10.4; contract invariant |
| MED-11 | Previously approved permission/consent is withdrawn | Unpublish or block asset pending review according to approved policy | Required policy decision OPEN |
| MED-12 | User without media.publication.approve calls approval endpoint directly | 403; no approval record | Master Spec §10.3, §12 |

## D. CMS workflow and audit trail

| ID | Setup / action | Expected result | Basis / status |
|---|---|---|---|
| CMS-01 | Draft submitted for review | Pending Review | Master Spec §11.4 |
| CMS-02 | Reviewer approves a pending version | Approved; not yet Published | Master Spec §11.4 |
| CMS-03 | Authorized publisher publishes an Approved version | Published only after server rechecks state and permission | Master Spec §11.4 |
| CMS-04 | Publish attempted from Draft or Pending Review | 409 or policy-approved conflict; no publication | Proposed state guard |
| CMS-05 | Restore an older version | Create a new Draft; never auto-publish | Proposed workflow; matrix ACL-18 |
| CMS-06 | Significant action succeeds or is denied | Audit entry identifies actor/action/target/time without secrets | Master Spec §27 |
| CMS-07 | Audit viewer lacks audit.read | 403; audit data not disclosed | Proposed permission code |

## Execution requirements

For every scenario, implementation tests must assert both the HTTP result and persisted state. Negative tests must confirm no side effect occurred. Tests must run against an isolated test database and non-production storage. Never use real customer data or production credentials in test fixtures.

## Unresolved decisions

- Exact role assignments and resource scopes.
- Whether publication review and approval may be performed by one person.
- Delegation boundaries for managers and role administrators.
- Session expiry, rotation, cookie flags, CSRF and MFA.
- Upload allowlist, limits, malware scanning and storage provider.
- Evidence format and retention for usage rights/client consent.
- Approval invalidation and consent-withdrawal behavior.
- Exact audit retention and privacy-safe event fields.

Until those decisions are approved and runtime tests pass, this document remains a proposed acceptance suite and must not be used to claim production readiness.
